# Factory allocator reclaim-retry to OOM sequence — Image/source review

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `__alloc_pages_nodemask`, VA `0xffffff800839815c`; its
slowpath is compiler-inlined.  
Active source: `mm/page_alloc.c`, SHA-256
`e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`.

## Evidence and checked sequence

This integration review uses the existing complete saved Ghidra export
`page-alloc-nodemask-stock-disassembly-20261212.s` and
`page-alloc-nodemask-stock-pseudocode-20261212.c` (1,021 instructions),
without a new Ghidra request. Focused source-comparison records cover the
following connected decision path:

1. Factory enters `try_to_free_pages()` at `0xffffff80083988c8`. A zero
   progress result skips the immediate freelist retry; positive progress
   reaches `get_page_from_freelist()` at `0xffffff800839890c`, then the
   high-atomic unreserve / `drain_all_pages()` / second freelist retry at
   `0xffffff800839891c..0xffffff8008398938`, before the direct-compaction call
   at `0xffffff8008398958`. Active `__alloc_pages_direct_reclaim()` has the
   same progress-gated retry sequence.
2. The no-progress counter is reset for progress at non-costly order or
   incremented otherwise. The 17th no-progress iteration attempts
   `unreserve_highatomic_pageblock(ac, true)` and retries only when successful.
   If that does not retry, factory scans the zonelist using reclaimable plus
   free pages and the minimum watermark predicate. The successful-watermark,
   no-progress pending-write congestion wait (`HZ/10`), worker one-tick sleep,
   and retry edges match active `should_reclaim_retry()`.
3. If reclaim retry is declined, the inlined compact-retry policy is evaluated
   for prior reclaim progress. The costly `__GFP_NORETRY` / `COMPACT_DEFERRED`
   exit and `should_compact_retry()` result/priority/retry-count path match
   active source at their separately reviewed bounded scopes.
4. The next fall-through performs the cpuset nodemask-validity and sequence
   cookie retry before OOM. Invalid nodemask clears `ac->nodemask`; a changed
   cookie restarts preparation. This is the active `check_retry_cpuset()`
   order.
5. OOM entry initializes `oom_control`, takes the OOM mutex, and on lock
   contention sleeps before returning to the retry loop. On lock success it
   performs the high-watermark/cpuset freelist retry, applies the
   `PF_DUMPCORE`, costly-order, `__GFP_RETRY_MAYFAIL`, low-zone,
   suspended-storage and `__GFP_THISNODE` guards, then calls `out_of_memory()`.
   A positive OOM result sets progress; the OOM no-fail reserve retries use
   flags `0x44` then `0x04`.
6. The post-OOM victim/progress gate stops reserve-only or `__GFP_NOMEMALLOC`
   retries for an OOM victim. Otherwise progress returns to the retry loop.
   The common no-page path repeats cpuset race handling; `__GFP_NOFAIL` then
   uses `ALLOC_HARDER|ALLOC_CPUSET` (`0x50`) followed by `ALLOC_HARDER`
   (`0x10`), and retries if both miss. Ordinary
   failure reaches the `warn_alloc()` / NULL tail.

The saved listings show this ordering in the same factory function. Active
counterparts are `__alloc_pages_slowpath()` (`mm/page_alloc.c:4145–4388`),
`should_reclaim_retry()` (`:4021–4109`), `check_retry_cpuset()` (`:4112–4141`),
`__alloc_pages_may_oom()` (`:3547–3640`), and the direct-reclaim helpers
(`:3852–3907`). The branch semantics and call arguments were previously
checked in `page-alloc-direct-reclaim-progress-retry-image-source-review-20261212.md`,
`page-alloc-reclaim-watermark-retry-image-source-review-20261212.md`,
`compaction-zonelist-suitable-image-source-review-20261212.md`,
`page-alloc-noretry-compaction-result-image-source-review-20261212.md`,
`page-alloc-cpuset-retry-image-source-review-20261212.md`,
`page-alloc-oom-entry-retry-image-source-review-20261212.md`,
`page-alloc-oom-guards-image-source-review-20261212.md`,
`page-alloc-out-of-memory-selection-image-source-review-20261212.md`, and
`page-alloc-oom-victim-retry-and-nofail-image-source-review-20261212.md`.

## Disposition and limits

The connected retry → cpuset → OOM → no-page control-flow sequence agrees
with the active source at the reviewed bounded scope; no new discrepancy or
source patch was indicated. This consolidates existing helper/callsite
evidence; it is not a claim that every instruction in the 1,021-instruction
function, every trace/accounting helper, or every compile-time alternative is
closed. It does not infer a runtime reclaim/OOM branch, page allocation
result, or branch occurrence on attempt #103. Other allocator/migration
branches and object/layout parity remain open. No build, test, generated
config, device action, boot, or flash was performed.
