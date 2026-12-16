# Page allocator costly-order `NORETRY` compaction result branch

## Artifact identity

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory symbol: `__alloc_pages_nodemask`, VA `0xffffff800839815c`  
Saved evidence: `page-alloc-nodemask-stock-disassembly-20261212.s`,
`page-alloc-nodemask-stock-pseudocode-20261212.c`, and
`page-alloc-nodemask-image-export-20261212.json`.

## Checked branch

After the adjusted-flags freelist retry at `0xffffff8008398618` fails, the
factory Image makes the direct-compaction call at `0xffffff800839867c`, passing
the compact-result output pointer at frame offset `-0x54` and priority value
`2`. If compaction returns a page, the result joins the common return path at
`0xffffff800839907c`. Otherwise the following pseudocode branch is explicit:

```c
if ((gfp_mask & 0x1000) == 0 || order < 4)
	continue_to_reclaim_retry;
if (compact_result == 2)
	go_to_no_page_path;
compact_priority = 2;
continue_to_reclaim_retry;
```

The flag is `__GFP_NORETRY` (`0x1000`) in the active 4.19 definitions;
`order >= 4` is the costly-order condition because `PAGE_ALLOC_COSTLY_ORDER`
is 3; and compaction result 2 is `COMPACT_DEFERRED`. The deferred result
therefore suppresses further costly `NORETRY` reclaim, while another result
sets the next compaction priority to `INIT_COMPACT_PRIORITY` before entering
the reclaim/retry loop. The Image checks both the flag and order before this
special handling.

## Active-source comparison

This matches `mm/page_alloc.c` in the active tree at the direct-compaction
handling inside `__alloc_pages_slowpath()` (the `costly_order &&
(__GFP_NORETRY)` block following `__alloc_pages_direct_compact()`). Its
`COMPACT_DEFERRED` branch goes to `nopage`; otherwise it selects
`INIT_COMPACT_PRIORITY` and continues to retry/reclaim. No source correction
was indicated by this branch.

## Limits and next edge

This closes only the post-direct-compaction `NORETRY` decision and its
priority selection at bounded control-flow/source-semantic scope. It does not
close the retry loop, direct reclaim body, compaction-retry policy, cpuset
retry, OOM/no-fail handling, other inlined factory policy, or all instructions
of `__alloc_pages_nodemask()`. It establishes no allocation result or branch
execution on a boot and does not use attempt #103 as an audit criterion. No
build, test, config generation, device access, boot, or flash was performed.

Next compare the factory direct-reclaim return and `should_reclaim_retry()`
decision within the same saved function export against the active slowpath.
