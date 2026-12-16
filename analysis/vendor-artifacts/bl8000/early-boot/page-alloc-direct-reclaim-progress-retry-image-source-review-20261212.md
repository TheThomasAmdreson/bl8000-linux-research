# Factory direct-reclaim progress and freelist retry

## Artifact identity and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory caller: `__alloc_pages_nodemask`, VA `0xffffff800839815c`  
Saved raw/pseudocode: `page-alloc-nodemask-stock-disassembly-20261212.s` and
`page-alloc-nodemask-stock-pseudocode-20261212.c`; the export contains 1,021
instructions and 99 incoming refs. Factory KALLSYMS names the helper targets
`get_page_from_freelist` (`0xffffff8008399164`),
`unreserve_highatomic_pageblock` (`0xffffff800839e210`),
`drain_all_pages` (`0xffffff80083971e4`), and
`__alloc_pages_direct_compact` (`0xffffff800839e014`). Addresses resolve from
the retained KALLSYMS lookups and caller listing.

## Branch checked in the Image

Following `try_to_free_pages()` at `0xffffff80083988c8`, the return value is
retained as reclaim progress (`w22`/`iVar9` in the saved decompiler output).
The branch at `0xffffff80083988f8` skips the immediate post-reclaim freelist
attempts when progress is zero. When progress is nonzero, Image calls
`get_page_from_freelist()` at `0xffffff800839890c`. If that misses, it calls
`unreserve_highatomic_pageblock(ac, false)` at `0xffffff800839891c`, then
`drain_all_pages(NULL)` at `0xffffff8008398924`, and calls
`get_page_from_freelist()` again at `0xffffff8008398938`. A successful
allocation reaches the common return; otherwise it proceeds to
`__alloc_pages_direct_compact()` at `0xffffff8008398958`.

This verifies the order and progress gate of the immediate retry; it does not
claim that reclaim made progress or that any retry occurred on a boot.

## Active-source comparison

Active `mm/page_alloc.c::__alloc_pages_direct_reclaim()` implements the same
sequence: `__perform_reclaim()` stores `did_some_progress`; zero progress
returns without a freelist retry. Nonzero progress enters `retry`, calls
`get_page_from_freelist()`, and, on the first miss only, calls
`unreserve_highatomic_pageblock(ac, false)`, drains all per-CPU pages, and
retries once. Its caller then proceeds to direct compaction when no page was
obtained. No source discrepancy or patch was indicated for this slice.

The immediately following retry counter gate is also now checked. Factory
Image resets the no-progress counter when reclaim made progress and the request
order is at most 3; otherwise it increments the counter. At 17 it calls
`unreserve_highatomic_pageblock(ac, true)` and retries only if that call
reports success. The active `should_reclaim_retry()` uses the same reset rule,
`MAX_RECLAIM_RETRIES` value 16 (`> 16` is reached at 17), and high-atomic
fallback return. The relevant Image instructions are
`0xffffff8008398968–0xffffff80083989a8`; the active mapping is
`mm/page_alloc.c:4024–4044` and `mm/internal.h:87`. This closes the counter and
threshold edge, not the subsequent per-zone reclaimability/watermark test.

The adjacent PSI memstall bracket around `__perform_reclaim()` was separately
corrected from factory evidence in
`page-alloc-direct-reclaim-psi-image-source-review-20261212.md`.

## Limits and next step

This closes only the progress-gated freelist/unreserve/drain retry slice at
bounded source-semantic scope. The body of `try_to_free_pages()`, subsequent
`should_reclaim_retry()` equivalent, reclaim/compaction policy, cpuset retry,
OOM/no-fail, and the complete inlined `__alloc_pages_nodemask()` body remain
open. No #103 runtime attribution, build, test, config generation, device
access, boot, or flash was used.

The per-zone reclaimability/watermark and progress-sensitive
congestion/scheduling branches are now recorded in
`page-alloc-reclaim-watermark-retry-image-source-review-20261212.md`. Next
follow the all-zones watermark-failure edge into the factory cpuset-race and
OOM decision.
