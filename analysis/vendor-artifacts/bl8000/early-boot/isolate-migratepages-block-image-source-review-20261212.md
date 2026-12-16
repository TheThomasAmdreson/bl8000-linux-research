# Factory `isolate_migratepages_block()` — Image/source review (2026-12-12)

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS names `0xffffff80083c5f44` (`Image offset 0x345f44`)
`isolate_migratepages_block`; the function ends at
`0xffffff80083c67a3`. Its arguments are `struct compact_control *cc` (x0),
`low_pfn` (x1), `end_pfn` (x2), and `isolate_mode` (w3), matching the active
prototype in `mm/compaction.c`.

The saved Ghidra 12.2 project was queried once with `-readOnly -noanalysis` for
the function's pseudocode, raw instructions, and incoming references. Export:
`isolate-migratepages-block-stock-export-20261212.txt`, SHA-256
`e44147354e84db4163c0b324c2cc686756c03acfbf10aa4aad7afb31d5f24b58`;
xrefs: `isolate-migratepages-block-stock-xrefs-20261212.tsv`, SHA-256
`d40e726d7d3981fdd5b61bc065f9c139f9012fdd527a82b2a5e756c15d4f3f74`.
Ghidra lists three incoming refs: the caller in `compact_zone()` at
`0xffffff80083c8014`, `isolate_migratepages_range()` at
`0xffffff80083c5ef4`, and one data reference without a containing function.
The bounded caller under review is `compact_zone()`'s direct-compaction path;
its selected caller mode is `MIGRATE_ASYNC` as documented in
`try-to-compact-pages-image-source-review-20261212.md`.

## Compared source behavior

Compared the factory function body and its branch/call sequence with active
`mm/compaction.c:674–970`, `include/linux/vmstat.h`'s `node_page_state()` and
the captured factory `CONFIG_COMPACTION=y`, `CONFIG_CMA=y`,
`CONFIG_DEBUG_VM=n` branch.

* The isolated-page throttle computes nonnegative active+inactive and isolated
  node counters, waits with `congestion_wait(BLK_RW_ASYNC, HZ/10)` for
  synchronous compaction, aborts asynchronous compaction immediately, and
  checks the task/signal abort condition. Factory calls
  `congestion_wait(0, 0x19)`; the captured HZ is 250, and the node counter
  reads clamp negative SMP differentials to zero as active `node_page_state()`
  does. The corresponding source is `too_many_isolated()` plus the entry
  guards in `isolate_migratepages_block()`.
* For direct asynchronous compaction the factory initializes the
  order-aligned `next_skip_pfn`; the scan advances/adjusts that boundary when
  a prior block yields no migration candidate and stops at a block boundary
  after finding isolated pages. The 32-PFN periodic abort/unlock check,
  `pfn_valid()` gate and scanner-bound clamp are present in the same order as
  active source.
* The page classification order matches: skip free buddy extents using a
  bounded page order; skip compound extents; for non-LRU movable pages, drop
  the LRU lock if needed and call `isolate_movable_page()`; otherwise reject
  non-LRU, pinned anonymous, and `!__GFP_FS` file-backed pages. LRU pages are
  isolated under the zone LRU lock, with `PageLRU`/`PageCompound` rechecks,
  then removed from the appropriate memcg LRU list and counted as isolated.
* Successful isolation appends to `cc->migratepages`, increments
  `cc->nr_migratepages` and the local isolated count, records the first
  `last_migrated_pfn`, and stops at `COMPACT_CLUSTER_MAX`. On an asynchronous
  block failure, already isolated pages are put back and the migrate count
  and last-PFN marker are reset; the scan then skips to the next
  order-aligned block. These branches correspond to active `isolate_fail`
  handling.
* At exit, the factory bounds the returned cursor to `end_pfn`, releases any
  held LRU lock, updates the pageblock skip/cached migrate cursor only after a
  fully scanned block with no isolated pages and when skip hints are honored,
  emits the isolate-migratepages trace, adds scanned-page accounting, records
  isolated-page events, and returns the bounded cursor. This matches the
  active function's cleanup and trace/accounting tail.

KALLSYMS confirms the principal callees used to identify these operations:
`congestion_wait` `0xffffff80083bc3d0`, `pfn_valid`
`0xffffff800822283c`, `isolate_movable_page`
`0xffffff80083f27b0`, `page_mapping` `0xffffff80083b76ac`,
`__page_mapcount` `0xffffff80083b77dc`, `mem_cgroup_page_lruvec`
`0xffffff80083f5cb0`, `__isolate_lru_page` `0xffffff80083abea4`,
`__mod_node_page_state` `0xffffff80083b81ec`, `__mod_zone_page_state`
`0xffffff80083b816c`, `mem_cgroup_update_lru_size`
`0xffffff80083f5cfc`, `inc_node_page_state` `0xffffff80083b8f8c`,
`set_pfnblock_flags_mask` `0xffffff8008396560`, and
`putback_movable_pages` `0xffffff80083f2990`.

## Disposition and limits

The reviewed `isolate_migratepages_block()` caller-selected direct-compaction
path matches the active source at bounded semantic scope; no confirmed source
discrepancy or patch was found. This review does not close the internal
implementations of the listed helpers, the separate synchronous/kcompactd
runtime branch, actual page state, or whether any migration succeeds. It makes
no claim about attempt #103. Static only; no config generation, build, test,
or device operation.
