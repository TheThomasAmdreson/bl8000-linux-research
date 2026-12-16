# Factory `alloc_contig_range()` → strict free-page isolation — Image/source review

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS identifies `alloc_contig_range` at
`0xffffff800839bd84` and the target `isolate_freepages_range` at
`0xffffff80083c5638`. The complete bounded caller listing is
`alloc-contig-range-stock-disassembly-20261213.txt`, SHA-256
`1900a4f7f8aaf101b62cbd600faa207194a910f531224ddd5cc014949fe9176d`;
its end is the next KALLSYMS function, `free_contig_range`, at
`0xffffff800839c13c`. The target listing/hash and strict helper export are
recorded in `isolate-freepages-range-strict-cma-image-source-review-20261213.md`.

## Checked branch

`alloc_contig_range(start, end, migratetype, gfp_mask)` builds its local
`compact_control` with synchronous migration mode and skip-hint suppression,
isolates the aligned pageblock range, runs the migration helper, drains LRU
and per-CPU page lists, and derives `outer_start` to include any larger buddy
page containing `start`. The selected path passes `test_pages_isolated()` at
`0xffffff800839c034`; its zero return branches to the free-page grab at
`0xffffff800839c05c`.

At `0xffffff800839c068`, the Image calls `isolate_freepages_range()` with
`x0 = &cc` (local object at `sp+8`), `x1 = outer_start` (`x24`), and
`x2 = end` (`x23`). This is the strict route whose internal call passes
`strict=1` to `isolate_freepages_block()`. A zero return becomes `-EBUSY`
(`-16`) and enters common cleanup, including `undo_isolate_page_range()`.
Success frees any aligned head/tail pages outside the requested interval and
then restores pageblock migratetype through the same cleanup tail. These
arguments, success/failure branches and cleanup order match active
`mm/page_alloc.c::alloc_contig_range()` (source lines 7983–8120) and its call
to `mm/compaction.c::isolate_freepages_range()` (lines 592–657).

## Disposition and limits

No Image/source discrepancy was confirmed; no patch is indicated. This closes
the upstream call/argument/result edge for the strict CMA isolation path at
bounded scope. It does not prove that `test_pages_isolated()` succeeds on a
boot, that a CMA allocation is requested, or that the PFNs are free. The
disassembly is from authenticated Image bytes; no pseudocode or incoming-xref
export was needed for the selected direct call and its branch. No build, test,
configuration generation, device operation, boot, or flash was performed.
