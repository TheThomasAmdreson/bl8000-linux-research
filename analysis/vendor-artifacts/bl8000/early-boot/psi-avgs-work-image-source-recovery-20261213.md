# Factory `psi_avgs_work()` source recovery

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory symbol: `psi_avgs_work$5f3b665b42b6b1c9ff56950e58dcdcd8`, VA `0xffffff8008299128`  
Saved raw range SHA-256: see index record for `psi-avgs-work-stock-range-20261212.txt`; range `0xffffff8008299128..0xffffff80082991fb`, 53 instructions.

## Why this was reconstructed from raw

The exact KALLSYMS function begins at this address, but the retained Ghidra project has no Function object at the entry; the focused pseudocode query therefore returned `NO_FUNCTION`. The saved raw listing was already present, so no additional Ghidra analysis/export was requested. The BL8000 pseudo-source provided API names and an initial behavioral hypothesis only; each operation below was checked against the factory instruction sequence and known factory helper addresses.

## Factory sequence and active source

- `0xffffff800829913c..0xffffff8008299154`: loads the lockdep key and calls mutex lock for the group at `work - 0x60`. Since factory `psi_group.avgs_work` begins at `group+0x60`, this recovers `container_of(dwork, struct psi_group, avgs_work)` followed by `mutex_lock(&group->avgs_lock)`.
- `0xffffff8008299158`: calls factory `sched_clock()`; `x21` retains `now`.
- `0xffffff8008299160..0xffffff800829916c`: calls `collect_percpu_times(group, 0, &changed_states)`. Factory enum value 0 is `PSI_AVGS`; helper VA `0xffffff80082997a4` is separately reviewed in `psi-collect-percpu-times-image-source-review-20261212.md`.
- `0xffffff8008299170..0xffffff800829918c`: loads `group->avg_next_update` (work pointer minus 8), compares it to `now`, calls `update_averages(group, now)` only when the deadline has arrived, and stores the returned next deadline at group offset `+0x58`. Helper VA `0xffffff8008299a20` is separately reviewed; its factory-specific fixed two-second behavior is documented in `psi-init-averaging-period-image-review-20261212.md`.
- `0xffffff8008299190`: tests `changed_states` bit 5, `PSI_NONIDLE`. Only non-idle activity proceeds to another delayed-work queue.
- `0xffffff8008299194..0xffffff80082991c4`: computes `(group->avg_next_update - now)` in jiffies, adds one, and calls `queue_delayed_work_on` at `0xffffff800824e814` with CPU 8 (`WORK_CPU_UNBOUND` for captured `NR_CPUS=8`), `system_wq` global `0xffffff8009d731d0`, and the `group->avgs_work` object. The multiply-high constant `0x431bde82d7b634db` and shift 20 implement the captured HZ=250 nanoseconds-to-jiffies conversion; the explicit `+1` in the listing is preserved by `nsecs_to_jiffies(...) + 1`.
- `0xffffff80082991c8..0xffffff80082991f4`: unlocks the group average mutex and returns on the normal branch. The final conditional call at `0xffffff80082991f8` is the lockdep changed-key slow path associated with mutex unlock instrumentation; it is retained by the source mutex API rather than hand-coded.

Restored `psi_avgs_work()` in active `kernel/sched/psi.c`, with forward declarations for the still-open `collect_percpu_times()` and `update_averages()` bodies. The function uses the factory-confirmed `PSI_AVGS` type, fixed factory queue delay conversion, and non-idle rescheduling gate. Active source SHA-256 after this addition: `c67538b59e9f2bbca79d295a6a8e3d97ff418db6dda55188cc92b6ace827b240`.

## Limits and next step

This recovers the callback's bounded body but does not close the PSI core. The two called helper definitions, group initialization and setup, lifecycle/reporting/triggers, and Kbuild integration remain required. In particular, keep the factory `psi_period` marker/fixed-two-second semantics; do not copy donor interval logic. This does not establish a runtime branch or #103 behavior. No build, test, config generation, device action, boot, or flash was performed; checklist row 942 remains Partial.
