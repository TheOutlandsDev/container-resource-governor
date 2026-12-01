"""Replay the fictional workload scenario on a simulated clock."""

import json
from pathlib import Path

from governor import Governor, Observation, SimulatedAdapter


FIXTURE = Path(__file__).resolve().parent / "fixtures" / "shared_host.json"


def main() -> None:
    scenario = json.loads(FIXTURE.read_text(encoding="utf-8"))
    adapter = SimulatedAdapter(scenario["initial_shares"])
    governor = Governor(adapter)
    print("Simulated seconds | phase / CPU shares")
    try:
        for poll in scenario["polls"]:
            now = poll["at"]
            observations = {
                workload: Observation(sample["state"], sample.get("observed_at", now))
                for workload, sample in poll["observations"].items()
            }
            result = governor.poll(now, observations)
            phases = " | ".join(
                f"{workload} {decision.phase} / {decision.shares}"
                for workload, decision in result.decisions.items()
            )
            overlap = "yes" if result.overlap else "no"
            print(f"t={now:>3} | {phases} | overlap {overlap}")
    finally:
        governor.restore()
    restored = " | ".join(
        f"{workload} {shares}" for workload, shares in adapter.read_shares().items()
    )
    print(f"Restored | {restored}")


if __name__ == "__main__":
    main()
