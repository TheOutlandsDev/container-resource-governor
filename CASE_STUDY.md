# Case study · Sharing CPU on a Linux host

When independent workloads share a host, I want active work to get CPU priority as soon as the controller sees it. A brief idle reading can occur between bursts, so I require fresh idle samples across the cooldown, with a limit on the gap between polls. A missing or stale reading resets idle tracking and sends the affected workload back to protected shares.

I track idle time for each workload. If two workloads are active at the same time, each stays protected. I also capture each workload’s original shares before applying policy so the controller can restore those values when it finishes.

In the offline replay, both fictional workloads drop to 400 shares once fresh idle samples span 55 seconds. The render worker returns to 1600 on its first active poll and the indexer joins it one poll later. After both cool down again, a stale render reading and a missing indexer reading restore protection on the same poll. The in-memory adapter restores the original 768 and 1280 share settings when the replay finishes.
