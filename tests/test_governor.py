import unittest

from governor import IDLE_SHARES, PROTECTED_SHARES, Decision, Governor, Observation, SimulatedAdapter


class GovernorTests(unittest.TestCase):
    def setUp(self):
        self.original_shares = {"alpha": 768, "bravo": 1280}
        self.adapter = SimulatedAdapter(self.original_shares)
        self.governor = Governor(self.adapter)

    def poll_idle(self, now):
        observations = {name: Observation("idle", now) for name in self.original_shares}
        return self.governor.poll(now, observations)

    def keep_idle_through(self, start, end):
        for now in range(start, end, 12):
            self.poll_idle(now)
        return self.poll_idle(end)

    def test_idle_samples_downgrade_only_at_cooldown_boundary(self):
        before = self.keep_idle_through(0, 54)
        self.assertEqual(before.decisions["alpha"], Decision("cooldown", PROTECTED_SHARES))
        at = self.poll_idle(55)
        self.assertEqual(at.decisions["alpha"], Decision("idle", IDLE_SHARES))
        self.assertEqual(self.adapter.read_shares(), {"alpha": IDLE_SHARES, "bravo": IDLE_SHARES})

    def test_activity_raises_shares_on_first_poll_and_restarts_idle(self):
        self.keep_idle_through(0, 55)
        result = self.governor.poll(
            56, {"alpha": Observation("active", 56), "bravo": Observation("idle", 56)}
        )
        self.assertEqual(result.decisions["alpha"], Decision("active", PROTECTED_SHARES))
        self.assertEqual(result.decisions["bravo"], Decision("idle", IDLE_SHARES))
        self.assertEqual(self.adapter.read_shares(), {"alpha": PROTECTED_SHARES, "bravo": IDLE_SHARES})
        before = self.keep_idle_through(57, 111)
        self.assertEqual(before.decisions["alpha"], Decision("cooldown", PROTECTED_SHARES))
        self.assertEqual(self.poll_idle(112).decisions["alpha"], Decision("idle", IDLE_SHARES))

    def test_stale_idle_protects_a_downgraded_workload(self):
        self.keep_idle_through(0, 55)
        result = self.governor.poll(56, {"alpha": Observation("idle", 47)})
        self.assertEqual(result.decisions["alpha"], Decision("stale", PROTECTED_SHARES))
        self.assertEqual(self.adapter.read_shares()["alpha"], PROTECTED_SHARES)
        self.assertEqual(self.poll_idle(57).decisions["alpha"], Decision("cooldown", PROTECTED_SHARES))

    def test_missing_observation_protects_and_restarts_only_that_workload(self):
        self.keep_idle_through(0, 55)
        result = self.governor.poll(56, {"bravo": Observation("idle", 56)})
        self.assertEqual(result.decisions["alpha"], Decision("missing", PROTECTED_SHARES))
        self.assertEqual(result.decisions["bravo"], Decision("idle", IDLE_SHARES))
        restart = self.keep_idle_through(57, 111)
        self.assertEqual(restart.decisions["alpha"], Decision("cooldown", PROTECTED_SHARES))
        self.assertEqual(restart.decisions["bravo"], Decision("idle", IDLE_SHARES))
        self.assertEqual(self.poll_idle(112).decisions["alpha"], Decision("idle", IDLE_SHARES))

    def test_overlap_protects_both_and_requires_two_fresh_active_samples(self):
        self.keep_idle_through(0, 55)
        result = self.governor.poll(
            56, {"alpha": Observation("active", 48), "bravo": Observation("active", 56)}
        )
        self.assertTrue(result.overlap)
        self.assertEqual(self.adapter.read_shares(), {"alpha": PROTECTED_SHARES, "bravo": PROTECTED_SHARES})
        stale = self.governor.poll(
            57, {"alpha": Observation("active", 48), "bravo": Observation("active", 57)}
        )
        self.assertFalse(stale.overlap)
        self.assertEqual(stale.decisions["alpha"], Decision("stale", PROTECTED_SHARES))

    def test_future_or_indeterminate_sample_protects(self):
        self.keep_idle_through(0, 55)
        result = self.governor.poll(
            56, {"alpha": Observation("idle", 57), "bravo": Observation("unknown", 56)}
        )
        protected = {name: Decision("uncertain", PROTECTED_SHARES) for name in self.original_shares}
        self.assertEqual(result.decisions, protected)
        self.assertEqual(self.adapter.read_shares(), {"alpha": PROTECTED_SHARES, "bravo": PROTECTED_SHARES})

    def test_long_poll_gap_discards_prior_idle_evidence(self):
        self.keep_idle_through(0, 55)
        after_gap = self.poll_idle(68)
        self.assertEqual(after_gap.decisions["alpha"], Decision("cooldown", PROTECTED_SHARES))
        self.assertEqual(self.adapter.read_shares()["alpha"], PROTECTED_SHARES)

    def test_restore_recovers_each_original_value(self):
        self.keep_idle_through(0, 55)
        self.governor.poll(
            56, {"alpha": Observation("active", 56), "bravo": Observation("idle", 56)}
        )
        self.assertEqual(self.adapter.read_shares(), {"alpha": PROTECTED_SHARES, "bravo": IDLE_SHARES})
        self.governor.restore()
        self.assertEqual(self.adapter.read_shares(), self.original_shares)
        self.governor.restore()
        self.assertEqual(self.adapter.read_shares(), self.original_shares)
