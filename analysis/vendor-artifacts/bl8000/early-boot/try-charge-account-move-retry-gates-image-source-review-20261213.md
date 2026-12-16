# Factory `try_charge()` account-move wait and retry gates — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory symbol: `try_charge`, VA `0xffffff80083f738c`, range
`0xffffff80083f738c–0xffffff80083f7d73`.  
Active source: reconstructed `mm/memcontrol.c` and `include/linux/gfp.h`.

## Evidence and checked branches

Used the retained full read-only Ghidra export for `try_charge()`:
`try-charge-ghidra-evidence-20261213.s`, `.c`, `.json`, and
`try-charge-ghidra-evidence-20261213-xrefs.tsv`. The binary SHA-256 was
rechecked. No Ghidra export was repeated.

The saved pseudocode and raw instructions at `0xffffff80083f7604–0xffffff80083f7a20`
show the account-move gate. If the factory `mc.moving_task` pointer is null or
is the current task, execution continues without waiting. Otherwise the code
checks the `mc.from`/`mc.to` relationship under the move lock; if the selected
over-limit memcg is affected by the move, it initializes a wait entry, queues
it on `mc.waitq` with state `TASK_INTERRUPTIBLE`, checks whether the moving task
is still present, conditionally schedules, removes the wait entry, and retries
the charge. This matches `mem_cgroup_under_move()` and
`mem_cgroup_wait_acct_move()` at active `mm/memcontrol.c:1261–1297`. The Image
also shows the helper-level wait queue setup/finish sequence at
`0xffffff80083f79d0–0xffffff80083f7a10`, matching the active wait macros. The
relationship check's inlined hierarchy walk and runtime values are not
independently closed here.

The retry counter is initialized to 5 in the function prologue/setup (also
recorded in `try-charge-stock-and-counter-prefix-image-source-review-20261213.md`).
After the optional account-move wait, Image retries while the counter is
nonzero, decrementing once per pass (`0xffffff80083f7704–0xffffff80083f7718`,
with the retry backedge through `0xffffff80083f79a8`). This matches
`nr_retries--` / `MEM_CGROUP_RECLAIM_RETRIES=5` at active
`mm/memcontrol.c:82,2197,2289–2294`.

When that retry budget is exhausted, factory code tests GFP bit 10 and the
recorded OOM-success state, then GFP bit 11 and fatal-signal state
(`0xffffff80083f770c–0xffffff80083f7730`). Active
`include/linux/gfp.h:29–30` defines `__GFP_RETRY_MAYFAIL=0x400` and
`__GFP_NOFAIL=0x800`; `mm/memcontrol.c:2296–2304` sends
`RETRY_MAYFAIL && oomed` to `nomem`, `NOFAIL` to `force`, and fatal signal to
`force`, in the same order. The next factory operations update the OOM event
and enter the memcg-OOM decision path; that internal path and its outcome
switch are left for a separate comparison.

## Result and limits

The selected account-move predicate/wait/retry edge and post-budget flag gates
match active source at bounded scope. No discrepancy or source patch was found.
This report does not close the inlined `mem_cgroup_oom()` implementation,
`OOM_SUCCESS`/`OOM_FAILED`/async outcome dispatch, final `nomem`/force-charge
accounting, or restocking. It establishes no runtime task-move, wait-queue,
retry, or OOM state. Static only; no build, test, config generation, device
operation, boot, or flash.
