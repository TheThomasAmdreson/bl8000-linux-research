# Factory allocator OOM lock and pre-kill allocation retry

## Artifact identity

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory caller: inlined slowpath in `__alloc_pages_nodemask`, entry
`0xffffff800839815c`. Saved pseudocode/raw are
`page-alloc-nodemask-stock-pseudocode-20261212.c` and
`page-alloc-nodemask-stock-disassembly-20261212.s`. The exact helper names are
in `page-alloc-cpuset-oom-helper-targets-stock-20261212.txt`.

## Checked OOM entry slice

After the cpuset retry gate, the Image initializes a stack `oom_control` with
the allocation-context zonelist and nodemask, null memcg, original GFP mask,
and order. It then calls `mutex_trylock()` at `0xffffff8008398e04`, target
`0xffffff800923e870`.

* If the trylock fails, the Image calls
  `schedule_timeout_uninterruptible(1)` at `0xffffff8008398e34`, target
  `0xffffff8009241534`. Its subsequent memcg/OOM control flow is not closed by
  this slice.
* If the trylock succeeds, it first retries the allocation through
  `get_page_from_freelist()` at `0xffffff8008398e1c`, target
  `0xffffff8008399164`, with `(__GFP_HARDWALL | (gfp_mask &
  ~__GFP_DIRECT_RECLAIM), order, 0x42, &ac)`. Here `0x42` is
  `ALLOC_WMARK_HIGH | ALLOC_CPUSET`. A returned page joins the common return;
  a miss proceeds to the OOM guard/kill decision.

## Active-source comparison

The lock-failure prefix and pre-kill allocation attempt match active
`__alloc_pages_may_oom()` in `mm/page_alloc.c:3547–3582`: on lock contention,
record progress, sleep one tick and return; after acquiring the lock, try a
high-watermark freelist allocation with hardwall enabled and direct reclaim
disabled before invoking OOM policy. The Image-specific post-contention and
subsequent kill guards remain to be checked. No source correction was
indicated for this slice.

## Limits and next step

This closes only OOM-control initialization, the mutex contention wait prefix,
and the pre-kill high-watermark freelist retry. It does not close the
post-contention memcg branch, OOM guards, `out_of_memory()` body, OOM-victim
retry, `__GFP_NOFAIL`, or final failure path. The Image's exact runtime OOM
branch is unknown; no attempt #103 attribution is made. Static only; no build,
test, config generation, device access, boot, or flash.

The OOM guard and no-fail reserve fallback sequence is now compared in
`page-alloc-oom-guards-image-source-review-20261212.md`. Next follow the
factory `out_of_memory()` call into its bounded selection and return path.
