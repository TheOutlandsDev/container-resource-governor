# Source provenance

The policy and tests adapt an earlier Linux workload governor. The adapted behavior covers per-workload idle cooldowns, protection when readings are uncertain, overlapping activity, and restoration of original CPU-share settings.

The replay, simulated clock, fictional workloads, and in-memory adapter were written for this demo. Sample-age classification, explicit missing observations, and a per-run baseline make the policy decisions and their effects visible in the replay. The shares and timings are fictional demo settings.
