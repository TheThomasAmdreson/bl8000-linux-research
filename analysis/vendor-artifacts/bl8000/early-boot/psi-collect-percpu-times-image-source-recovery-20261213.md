# Factory PSI per-CPU snapshot and aggregation source recovery

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory `collect_percpu_times`: `0xffffff80082997a4..0xffffff8008299a1f`  
Saved export SHA-256: `d70716f341b80cecf09e5271c7b44aa14276230f35a8a45fe323bc7580e75e32`; xrefs SHA-256: `1ab1cd5b0ba41504a9192425d2f3e4a1479d339c89d40ee2fabbfcd0660c29f2`.

## Factory-derived source behavior

The full factory pseudocode and raw instructions show a `cpumask_next()` loop over possible CPUs. For each CPU, the inlined snapshot code retries around the per-CPU seqcount, samples `sched_clock()`, copies the six `times` buckets, and snapshots `state_mask` and `state_start`. It adds elapsed time to each currently active state, calculates unsigned deltas against `times_prev[aggregator]`, updates the previous buckets, and accumulates the bits for states with nonzero deltas.

The collector converts the NONIDLE nanosecond delta to jiffies using the captured HZ=250 conversion (`/ 4,000,000`). For each of the five reported PSI states it accumulates `time_delta * nonidle_jiffies`, divides by `max(total_nonidle_jiffies, 1)`, and adds the result to `group->total[aggregator][state]`. It writes the union of per-CPU changed-state bits only when the optional output pointer is non-NULL. These operations correspond to the retained Image export; function entry/call refs are listed in `image-export-index.json`.

## Corrected donor mismatch and active recovery

The prior `psi-collect-percpu-times-image-source-review-20261212.md` correctly recorded the factory snapshot's `sched_clock()` and seqcount behavior but described it as matching the donor implementation. That comparison was too broad: the BL8000 pseudo-source's `get_recent_times()` uses `cpu_clock(cpu)` at line 252, whereas the factory inlined code calls `sched_clock()` at each per-CPU snapshot. This is a confirmed donor divergence; factory behavior takes precedence.

Added `get_recent_times()` and `collect_percpu_times()` to active `kernel/sched/psi.c`. The reconstructed helper uses `sched_clock()` and otherwise follows the Image's snapshot/delta/weighting/output sequence. `psi_avgs_work()` and other PSI consumers now call the active collector. This closes only the collector/snapshot helper slice. Active file SHA-256: ca635ebb77ffb983ba7687ae7ec8c62c8fe31d348807ddfe86bd5260863cce04.

## Limits

The factory compiler inlined the snapshot helper into `collect_percpu_times()`, so no separate binary symbol is asserted for `get_recent_times()`. The source-level decomposition follows 4.19 APIs, but its compiled layout and behavior have not been tested or compiled. `update_averages()`, initialization, reporting/triggers, and other PSI interfaces remain open. No runtime or attempt #103 behavior is claimed. No build, test, config generation, device action, boot, or flash was performed; checklist row 942 remains Partial.
