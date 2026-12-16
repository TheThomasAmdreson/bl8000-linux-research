# Factory reclaim retry watermark and congestion branch

## Identity and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory function: `__alloc_pages_nodemask`, `0xffffff800839815c`; its slowpath
is inlined. Evidence is the saved full raw listing and pseudocode
`page-alloc-nodemask-stock-disassembly-20261212.s` and
`page-alloc-nodemask-stock-pseudocode-20261212.c`, plus the exact target
lookup `page-alloc-retry-helper-targets-stock-20261212.txt`. Factory config
SHA-256 is `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`;
it sets `CONFIG_HZ=250`, `CONFIG_PREEMPT=y`, and leaves
`CONFIG_DEBUG_ATOMIC_SLEEP` unset.

## Factory branches checked

After the matching progress-counter update and high-atomic threshold, the
factory slowpath traverses the eligible zonelist and computes the “available
if reclaim succeeded” amount. The saved pseudocode calls
`zone_reclaimable_pages()` at `0xffffff80083aa01c`, combines that value with
free-page accounting, and passes the result with order, minimum watermark,
classzone and allocation flags to `__zone_watermark_ok()` at
`0xffffff8008397d58`. The predicate's own Image/source comparison is recorded
in `zone-watermark-ok-image-source-review-20261212.md`.

When a zone cannot meet the watermark even after considering reclaimable
pages, the Image advances to another eligible zone. When a zone can meet it:

* If reclaim made no progress, it compares `2 * NR_ZONE_WRITE_PENDING` with
  the reclaimable-page estimate. If the pending-write side is larger, it calls
  `congestion_wait(BLK_RW_ASYNC, 25)` at `0xffffff8008398bd8` and retries.
  The target is exact KALLSYMS `congestion_wait` at `0xffffff80083bc3d0`; the
  inputs are `(0, 0x19)`. Under captured `CONFIG_HZ=250`, `HZ/10` is 25.
* Otherwise, if the current task has the workqueue-worker flag, the Image calls
  `schedule_timeout_uninterruptible(1)` at `0xffffff8008398bec`, then retries.
  The target resolves to the same named KALLSYMS function at
  `0xffffff8009241534`.
* The non-worker edge goes directly back to the retry label. This agrees with
  the active `cond_resched()` source under the captured config: with
  `CONFIG_PREEMPT=y`, `_cond_resched()` is an inline no-op, and with
  `CONFIG_DEBUG_ATOMIC_SLEEP` unset the sleep annotation is also a no-op.

If no eligible zone can satisfy the tested watermark, the Image leaves this
retry decision for the later cpuset-race and OOM handling. This report does
not close those later edges.

## Active-source comparison

The checked sequence maps to active `should_reclaim_retry()` in
`mm/page_alloc.c:4053–4104` and `zone_reclaimable_pages()` in `mm/vmscan.c:319`
onward: iterate the zonelist, sum reclaimable and free pages, run the minimum
watermark predicate, then apply the no-progress/write-pending wait and
workqueue scheduling choice. The captured config explains the direct
non-worker retry edge; the absence of an Image call here is not a source
discrepancy. No source patch was warranted.

## Limits and next step

This closes the per-zone eligibility/watermark and the selected congestion /
worker-scheduling branches at bounded source-semantic scope, using the
separately reviewed watermark predicate and exact KALLSYMS targets. It does
not close all trace callback internals, `try_to_free_pages()` / `vmscan`
behavior, cpuset retry, OOM/no-fail, or the complete allocator function.
No runtime reclaim result or execution is inferred, and attempt #103 is not
an audit gate. No build, test, config generation, device access, boot, or flash
was performed.

Next follow the all-zones watermark-failure edge into the factory cpuset-race
and OOM decision, using the same saved function export.
