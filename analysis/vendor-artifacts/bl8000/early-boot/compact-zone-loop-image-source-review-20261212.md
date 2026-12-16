# Factory `compact_zone()` scan, migration, and exit loop — Image/source review (2026-12-12)

## Binary and saved evidence

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `compact_zone` to VA `0xffffff80083c7ab4`
(Image offset `0x347ab4`), with body ending at `0xffffff80083c85b7`.
Arguments are `struct zone *zone` in x0 and `struct compact_control *cc`
in x1, as established by the inlined `compact_zone_order()` caller and the
previous entry/setup report. Existing read-only Ghidra 12.2 export
`compact-zone-order-stock-export-20261212.txt` contains pseudocode and the
complete raw listing; SHA-256
`9efabe354b1585331b016daf23de33eda5160c1f690fd25e40171c99227a3432`.
Existing xrefs `compact-zone-order-stock-xrefs-20261212.tsv` SHA-256
`47b03369b836de31c05ad061c228568d5f65f743db2d67137a32a333d392ae72`
records six references, including `try_to_compact_pages()` at
`0xffffff80083c6cdc` and `kcompactd` at `0xffffff80083c74e4`. No new Ghidra
operation was needed.

The saved Image KALLSYMS table independently resolves the loop's direct
helpers: `find_suitable_fallback()` `0xffffff8008397078`,
`__pageblock_pfn_to_page()` `0xffffff8008396bc8`,
`get_pfnblock_flags_mask()` `0xffffff8008396510`,
`isolate_migratepages_block()` `0xffffff80083c5f44`,
`migrate_pages()` `0xffffff80083f3a68`,
`putback_movable_pages()` `0xffffff80083f2990`,
`drain_local_pages()` `0xffffff800839712c`, and `__free_pages()`
`0xffffff8008396d7c`.

## Compared source slice and branch

Compared factory raw/pseudocode ranges `0xffffff80083c7d14` through
`0xffffff80083c8324`, and `0xffffff80083c8324` through
`0xffffff80083c855c`, against active `mm/compaction.c:1224–1301` and
`1312–1413`, `1604–1708`, with `include/linux/compaction.h` result enums.
This is the Image's `CONFIG_COMPACTION=y`, `CONFIG_CMA=y`,
`CONFIG_DEBUG_VM=n` branch from the captured factory config.

* The inlined `compact_finished()` gate checks contention/fatal-signal and
  scanner meeting, then walks the requested-order free lists, CMA fallback,
  and `find_suitable_fallback()`. `COMPACT_NO_SUITABLE_PAGE` is normalized to
  `COMPACT_CONTINUE`; success/complete/partial/contended exits agree with
  active `__compact_finished()`/`compact_finished()`. The factory invokes the
  finished trace callback before the normalization branch.
* The migration scanner walks pageblocks only while the migrate cursor remains
  below the free cursor; it applies the configured async/suitable-source and
  pageblock checks, resolves the pageblock PFN, calls
  `isolate_migratepages_block()`, and stores the resulting cursor. A zero
  helper result or contention puts back isolated pages and exits contended;
  otherwise the migration-page count selects migrate versus continue. This
  matches the control flow in `isolate_migratepages()` and its caller.
* The factory `migrate_pages()` call passes the migrate list, the compaction
  alloc/free callbacks, `cc` as callback data, `cc->mode`, and
  `MR_COMPACTION`, matching the active call. It emits the migrate-pages trace,
  clears the isolated count, and on error puts pages back. The `-ENOMEM` plus
  scanners-not-met case exits contended. For direct asynchronous compaction,
  an unsuccessful order-aligned block advances the migrate cursor and clears
  `last_migrated_pfn`; this matches the active error branch.
* The order-positive drain path checks that the scanner moved past the last
  migrated block, then pins the CPU, drains its LRU additions and local pages,
  unpins it and clears the marker, matching `check_drain`.
* Exit cleanup returns remaining isolated free pages, clears their count,
  pageblock-aligns the highest returned PFN and only advances the cached free
  cursor. It then accounts migrated/free scans and emits the compaction-end
  trace with the same start/current/end cursors, sync flag, and result. The
  factory build has `DEBUG_VM=n`; debug-only assertions are not treated as
  runtime checks.

The distinct call signatures and result paths are visible in the raw listing;
the helper addresses above are exact KALLSYMS matches. Dynamic tracepoint
callbacks are present in the Image export and do not establish that a trace
key was enabled at runtime.

## Disposition and limits

The selected factory `compact_zone()` main-loop and cleanup control flow
matches active source at bounded semantic scope. No confirmed discrepancy was
found and no source patch is warranted. This does **not** close the internal
algorithms of `isolate_migratepages_block()`, `migrate_pages()`, compaction
allocation/free callbacks, page migration, or allocator/reclaim alternatives;
those remain separate edges in the allocator/GIC checklist row. No runtime
zone state, page migration outcome, allocation success, virq, or #103 event is
inferred. Static only; no config generation, build, test, or device operation.
