"""CPU-share policy and its in-memory adapter."""

from dataclasses import dataclass


PROTECTED_SHARES = 1600
IDLE_SHARES = 400
COOLDOWN_SECONDS = 55
MAX_OBSERVATION_AGE_SECONDS = 8
MAX_POLL_GAP_SECONDS = 12


@dataclass(frozen=True)
class Observation:
    state: str
    observed_at: int


@dataclass(frozen=True)
class Decision:
    phase: str
    shares: int


@dataclass(frozen=True)
class PollResult:
    decisions: dict[str, Decision]
    overlap: bool


class SimulatedAdapter:
    def __init__(self, initial_shares: dict[str, int]):
        self._shares = initial_shares.copy()

    def read_shares(self) -> dict[str, int]:
        return self._shares.copy()

    def set_shares(self, workload: str, shares: int) -> None:
        if workload not in self._shares:
            raise KeyError(workload)
        self._shares[workload] = shares


class Governor:
    def __init__(self, adapter: SimulatedAdapter):
        self._adapter = adapter
        self._baseline = adapter.read_shares()
        self._idle_since: dict[str, int] = {}
        self._last_poll: int | None = None

    def poll(self, now: int, observations: dict[str, Observation]) -> PollResult:
        if self._last_poll is not None:
            gap = now - self._last_poll
            if gap < 0:
                raise ValueError("Poll time must be monotonic")
            if gap > MAX_POLL_GAP_SECONDS:
                self._idle_since.clear()
        self._last_poll = now

        decisions = {}
        for workload, current_shares in self._adapter.read_shares().items():
            phase = observation_phase(observations.get(workload), now)
            if phase == "idle":
                idle_since = self._idle_since.setdefault(workload, now)
                if now - idle_since < COOLDOWN_SECONDS:
                    phase = "cooldown"
            else:
                self._idle_since.pop(workload, None)

            shares = IDLE_SHARES if phase == "idle" else PROTECTED_SHARES
            if shares != current_shares:
                self._adapter.set_shares(workload, shares)
            decisions[workload] = Decision(phase, shares)

        overlap = sum(decision.phase == "active" for decision in decisions.values()) > 1
        return PollResult(decisions, overlap)

    def restore(self) -> None:
        for workload, shares in self._baseline.items():
            self._adapter.set_shares(workload, shares)
        self._idle_since.clear()
        self._last_poll = None


def observation_phase(observation: Observation | None, now: int) -> str:
    if observation is None:
        return "missing"
    age = now - observation.observed_at
    if age > MAX_OBSERVATION_AGE_SECONDS:
        return "stale"
    if age < 0 or observation.state not in {"active", "idle"}:
        return "uncertain"
    return observation.state
