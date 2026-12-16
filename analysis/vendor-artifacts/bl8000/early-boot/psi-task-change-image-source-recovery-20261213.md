# Factory `psi_task_change()` source recovery

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory function: `psi_task_change`, `0xffffff8008298d40..0xffffff8008299127`  
Saved export SHA-256: `89648c67edbbfb5beeefac4cc483df37ea8f30b4f32ba43c54790390a107f537`

## Recovered function branches

Restored the whole bounded task-change function in active `kernel/sched/psi.c` from the saved factory raw listing and pseudocode, using the earlier focused reports for each inlined helper/field:

1. Compute task CPU, then return for PID zero (`task+0x5b0`; the source CPU/PID member placement is not treated as proof of the whole compiled `task_struct` layout).
2. Compare the old 32-bit task PSI mask against `clear` and `set`; emit the one-time deferred inconsistency diagnostic; update `psi_flags` as `(old & ~clear) | set` at factory offset `task+0x8d8`.
3. Set `wake_clock=false` only when `clear` contains `TSK_RUNNING`, the task has `PF_WQ_WORKER`, and its last executed callback equals `psi_avgs_work`. This now uses the separately restored `wq_worker_last_func()` accessor and `worker.last_func`; see `wq-worker-last-func-image-source-review-20261213.md`.
4. Iterate each non-root default-hierarchy cgroup PSI group and then `psi_system`; apply `psi_group_change()` using the task CPU and masks.
5. If the returned state mask intersects `group->poll_states`, request the one-jiffy RCU-protected poll-work queue path. If `wake_clock` is true and the delayed-average work pending bit is clear, queue `group->avgs_work` on the system workqueue with 501 jiffies (`2*HZ+1`, captured HZ=250).

These branches correspond respectively to saved raw ranges `0xffffff8008298d64..0xffffff8008298db8`, `0xffffff8008298dbc..0xffffff8008298df8`, cgroup iteration `0xffffff8008298dfc..0xffffff8008298e54`, per-CPU transition from `0xffffff8008298e54`, poll scheduling around `0xffffff8008299050..0xffffff800829907c`, and average-work queueing around `0xffffff8008299084..0xffffff80082990a0`. The complete raw/pseudocode export remains the authority for exact control flow; these addresses identify the audited portions.

## Source reconciliation

The active helpers used here have separate Image-backed reviews:

- task PSI state field: `psi-task-flags-image-source-correction-20261213.md`;
- per-CPU counters, buckets and `state_start`: `psi-group-cpu-layout-image-review-20261213.md`;
- `record_times()` uses factory `sched_clock()`: `psi-record-times-image-source-review-20261213.md`;
- counter transition/state-mask recompute: `psi-group-change-image-source-review-20261213.md`;
- cgroup-to-global iteration: `psi-group-iteration-image-source-review-20261213.md`;
- poll-work branch: `psi-poll-work-scheduling-image-source-review-20261213.md`;
- average delayed-work base and 501-jiffy call: `psi-average-workqueue-image-source-correction-20261213.md`;
- last-worker-callback producer/accessor: `wq-worker-last-func-image-source-review-20261213.md`.

Factory `psi_task_change` contains these helpers inline. Active source now composes the reviewed helpers and retains the factory function's early PID check, inconsistency diagnostic, task flag transition, worker anti-ping-pong gate, group loop, poll state gate, and average-work pending gate. The available BL8000 source was consulted for ordinary 4.19 API names/control idioms, not as evidence for this device's behavior.

Active file SHA-256 after this recovery: `2057b93788aa4c270ffa1577bd12bdaf7021b5b1bac66bdc297a325ecd1b6d15`.

## Limits and next work

This closes `psi_task_change()` at bounded source-semantic scope, not the PSI subsystem or boot audit. `psi_avgs_work()` is forward-declared for the verified callback identity but its body remains to be reconstructed; PSI group initialization, average collection/update, reporting/triggers, complete cgroup lifecycle, Kbuild wiring and remaining caller paths are still open. No compiled ABI or runtime outcome is claimed, including on attempt #103. No build, test, config generation, device action, boot, or flash was performed. Checklist row 942 remains Partial.
