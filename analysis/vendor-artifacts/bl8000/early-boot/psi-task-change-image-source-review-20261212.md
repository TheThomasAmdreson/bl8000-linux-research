# Factory `psi_task_change()` source review

> **Active reconstruction status update (2026-12-13):** this report's
> historical statement that the active tree has no `kernel/sched/psi.c` is no
> longer current. That file now exists but contains only the two reviewed
> memstall wrappers and remains unwired. `task_struct.psi_flags` was restored
> under `CONFIG_PSI` based on this function's `task+0x8d8` access; its compiled
> offset and the `psi_task_change()` implementation remain open. The related
> `psi_group` interpretation at `+0x60/+0x90` is corrected in
> `psi-average-workqueue-image-source-correction-20261213.md`.

Date: 2026-12-12  
Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`

## Address evidence and exports

Factory KALLSYMS resolves `psi_task_change` to VA `0xffffff8008298d40` (Image
offset `0x218d40`). In the saved Ghidra program, this entry had no imported
name and is displayed as `FUN_ffffff8008298d40`; the exact KALLSYMS address is
the name attribution. Its body is `0xffffff8008298d40..0xffffff8008299127`.
The saved corrected Ghidra project was queried once using Ghidra 12.2
`analyzeHeadless -readOnly -noanalysis`; no Image import or reanalysis was
performed.

- `psi-task-change-stock-export-20261212.txt`: decompiler pseudocode and raw
  listing (SHA-256 `89648c67edbbfb5beeefac4cc483df37ea8f30b4f32ba43c54790390a107f537`).
- `psi-task-change-stock-xrefs-20261212.tsv`: 11 Ghidra incoming references,
  comprising 10 call references and one data reference (SHA-256
  `0f9279ea7d0cdb69243b7c344096b3ab179ca45758d3496d913c84284af36756`).
- `psi-task-change-call-targets-20261212.txt`: exact factory KALLSYMS lookup
  for all direct callees in this body (SHA-256
  `a02f0b2dfcdf39f7bcf4a1d1be321e2cf035f7a07b4a709603e6c98a3dba6cee`).
- `psi-task-change-data-lock-lookups-20261212.txt` and
  `psi-task-change-caller-lookup-20261212.txt`: exact KALLSYMS mappings for
  selected data, lock and caller addresses.

The selected call-site arguments are independently present in the retained
`page-alloc-psi-memstall-stock-exports-20261212.txt`: factory
`psi_memstall_enter()` calls `psi_task_change(current, 0, 2)` and
`psi_memstall_leave()` calls `psi_task_change(current, 2, 0)`. Here bit 1
(`0x2`) is the task's memory-stall PSI state; the wrappers separately set and
clear `PF_MEMSTALL` (`0x01000000`). The wrapper xrefs and bodies are in the
same export set. This proves call shape and static dataflow, not execution on
any particular boot.

## Compared source behavior

The exact factory body implements the following source-level operations:

1. Read the task CPU and return for the idle task (`pid == 0`). Check that the
   task's stored PSI flags agree with the requested clear/set masks; on the
   first inconsistency, call factory `printk_deferred` and latch `psi_bug`.
2. Update the task PSI flags with `(old & ~clear) | set`. When clearing the
   running bit for a workqueue worker, use factory `kthread_data` and suppress
   the aggregation-clock wake if the worker's last function is PSI's
   aggregation worker. This is the anti-ping-pong condition.
3. Walk the task's cgroup ancestors and finally the global `psi_system`
   group. The Image references the task cgroup set, follows parent links,
   selects each group's per-CPU PSI storage, and uses `sched_clock` to account
   elapsed time against the active state bits.
4. Under the per-CPU sequence counter, apply clear/set task-count deltas,
   diagnose counter underflow once, derive the active PSI state mask from the
   counters, publish it, and close the sequence-counter write section.
5. If the new state intersects the group's poll mask, use the factory
   `__ll_sc___cmpxchg_case_mb_4` gate and RCU-protected poll-worker lookup;
   queue poll work with `kthread_queue_delayed_work` when a worker exists, or
   reset the scheduled flag if it does not. Schedule the average worker with
   factory `queue_delayed_work_on` when `wake_clock` permits and no average
   work is pending.

This maps to `psi_task_change()`, `psi_group_change()`, `iterate_groups()` and
`psi_schedule_poll_work()` in the available 4.19 comparison files
`sources/bl8000-linux-4.19/kernel/sched/psi.c:556–792` and
`sources/xiaomi-kernel-ruby/kernel/sched/psi.c:556–792`. The corresponding
task flag/state names are in their `include/linux/psi_types.h` and
`include/linux/psi.h`. The code in both reference trees is corroborating
source material only; its provenance does not make it factory truth. The
factory Image instructions above independently establish the reviewed
behavioral points. In particular, the active tree
`sources/linux-4.19.191-stock-reconstruction` still has no
`kernel/sched/psi.c`, so the function and its support subsystem have not yet
been restored there.

## Xrefs, scope, and limits

Ghidra's 10 call references come from `try_to_wake_up`, `activate_task`,
`rt_mutex_setprio`, `deactivate_task`, `move_queued_task`, two call sites in
`cgroup_move_task`, and the two memstall wrappers. The remaining incoming
reference is a data reference at `0xffffff800928d308` with no containing
function in the saved reference listing. Caller names were resolved against
the exact factory KALLSYMS and are recorded in the lookup sidecar. Computed or
otherwise unrecorded references remain possible.

The body includes inlined group iteration, group-counter updates and polling
selection; no separate factory function body is implied for those inlined
source helpers. This review does not close their other callers, PSI setup and
configuration, cgroup PSI allocation/free, reporting/triggers, scheduler
enqueue/dequeue/switch integration, or all PSI functions. The active source
tree remains incomplete and the earlier declaration-only `include/linux/psi.h`
plus `page_alloc.c` wrappers do not make PSI build-complete. No build, test,
configuration generation, device access, boot, or flash was performed.
