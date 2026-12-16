# Aggressive idle-pull running-task migration review — 2026-12-08

## Scope and evidence

Factory authority: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The exact Image helper `0xffffff800829a74c` is preserved in
`aggressive-idle-pull-helper-image-pseudocode-20261206.c` and
`aggressive-idle-pull-image-instructions-20261206.txt`. The active comparison
is `sources/linux-4.19.191-stock-reconstruction/kernel/sched/fair.c`,
`migrate_running_task()` and its `idle_pull_cpu_stop()` callback.

## Image-to-source control-flow mapping

The Image's running-task helper locks the source runqueue, then gates on an
idle `active_balance`, that the task still belongs to the source runqueue, and
task state not equal to `TASK_DEAD` (the observed state value is `0x80`). The
active source checks `!src_rq->active_balance`, `task_rq(p) == src_rq`, and
`p->state != TASK_DEAD` under `raw_spin_lock_irqsave()`.

On the accepted path both versions acquire a task reference, set the
destination CPU in the source runqueue, publish the per-CPU migration task,
emit the four-argument `sched_migrate` event with force mode 2, set
`active_balance` to 2, release the runqueue lock, and request a stop-machine
callback on the source CPU. The Image's inlined tracepoint callback ABI is
`(trace_data, task, source_cpu, destination_cpu, force)`; this matches
`TRACE_EVENT(sched_migrate)` in `include/trace/events/sched.h` plus the
tracepoint data pointer.

If the stop callback cannot be queued, both implementations drop the added
task reference, reacquire the source runqueue lock, clear `active_balance` and
the per-CPU task pointer, then return failure. If queued, both return success;
`idle_pull_cpu_stop()` calls `active_load_balance_cpu_stop()` and drops the
retained task reference.

## Result and limits

The inspected source control flow matches the bounded Image helper for its
acceptance gate, reference lifetime, trace arguments, stop-work request and
queue-failure rollback. The caller-side `sched_migrate` event is separate and
is emitted before the runnable/running migration attempt in both the current
source candidate and recovered caller flow.

This is source-level control-flow agreement only. Exact `rq`/`task_struct`
layout, generated callback/lock code, object parity, and runtime migration are
not verified. It does not close the overall scheduler or boot audit. No build,
test, boot, reboot, or device operation was performed.
