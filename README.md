# Container Resource Governor

A portable demonstration of how I manage CPU priority for workloads sharing a Linux host. A render worker and a search indexer replay fictional activity on a simulated clock. An in-memory adapter applies and restores their CPU-share settings.

## Run locally

[![CI on main](https://github.com/TheOutlandsDev/container-resource-governor/actions/workflows/verify.yml/badge.svg?branch=main&event=push)](https://github.com/TheOutlandsDev/container-resource-governor/actions/workflows/verify.yml?query=branch%3Amain+event%3Apush)

Use Python 3.10 or later. The demo and tests use the standard library and run offline from this directory.

```sh
python3 -B demo.py
python3 -B -m unittest discover -s tests -v
```

## What the replay shows

The demo uses 1600 shares for protected workloads and 400 after a 55-second span of fresh idle samples with no poll gap greater than 12 seconds. Readings older than 8 seconds are stale. Stale, missing, or uncertain readings invalidate idle evidence for the affected workload. A gap of more than 12 seconds resets idle evidence for all workloads. The first fresh idle reading after activity or a reset starts a new cooldown.

| Simulated time | Adapter result |
| --- | --- |
| 54–55 s | Both workloads are protected at 54 s and drop to 400 shares at 55 s. |
| 56 s | The render worker reports activity and returns to 1600 on that poll. The indexer stays at 400. |
| 57 s | Both report activity. Both have 1600 shares and the trace reports overlap. |
| 58–61 s | The render worker starts a cooldown. The indexer stays protected through a stale reading and a missing reading, then starts its own cooldown when a fresh idle sample arrives. |
| 113–116 s | The render worker and indexer finish their cooldowns at 113 s and 116 s respectively. |
| 117 s | A stale render observation and a missing indexer observation both raise shares from 400 to 1600 on that poll. |
| End of replay | The adapter restores 768 shares for the render worker and 1280 for the indexer. |

CPU shares are relative scheduling weights when workloads compete for CPU. A weight provides no reservation of cores or CPU time and imposes no CPU cap. The trace and tests verify simulated policy decisions and share updates. Kernel scheduling, recovery after abrupt termination, and workload latency are outside the scope of this demo.

See the [case study](CASE_STUDY.md) and [source provenance](PROVENANCE.md).

## License

The code, documentation, and fictional fixtures are available under the [MIT License](LICENSE).
