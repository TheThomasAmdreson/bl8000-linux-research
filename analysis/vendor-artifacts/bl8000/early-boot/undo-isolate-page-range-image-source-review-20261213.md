# Factory `undo_isolate_page_range()` — Image/source review

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `undo_isolate_page_range` to
`0xffffff8008400bec` (Image offset `0x380bec`); its next symbol is
`test_pages_isolated` at `0xffffff8008400cfc`. Raw listing:
`undo-isolate-page-range-stock-disassembly-20261213.txt`, SHA-256
`84955d4c4b66c00b95a033f5b3abf097ade5d6a0eb0dc3f6a3f234ccb5ff84b5`.
KALLSYMS record:
`undo-isolate-page-range-kallsyms-lookup-20261213.txt`, SHA-256
`a7a4356c7a716777f167dc6940572779bdeeb0f64560cb128e474127dd00a0c8`.
Its direct caller is the common cleanup tail of `alloc_contig_range()` at
`0xffffff800839c0ac`, previously exported in
`alloc-contig-range-stock-disassembly-20261213.txt`.

## Checked branch

At the common `done` tail, `alloc_contig_range()` passes its aligned-down
start PFN, aligned-up end PFN, and original migratetype to
`undo_isolate_page_range()`. The call is reached after successful initial
pageblock isolation on both later success and failure paths; an error from
`start_isolate_page_range()` returns earlier.

The helper asserts both endpoints are pageblock-aligned. For each pageblock
step (factory instructions advance by `0x400` PFNs), it finds the first valid
page, skips absent blocks and blocks whose migratetype is not
`MIGRATE_ISOLATE`, and calls `unset_migratetype_isolate(page, migratetype)` on
the remaining blocks. The Image compares the pageblock migration type to
value 5 (`MIGRATE_ISOLATE`) and calls the helper at
`0xffffff80084009e8`; it then advances to the next block and returns zero.
This matches active `mm/page_isolation.c::undo_isolate_page_range()` at lines
224–242, `is_migrate_isolate_page()` in `include/linux/page-isolation.h`, and
the `alloc_contig_range()` cleanup in `mm/page_alloc.c` lines 8110–8112.

## Disposition and limits

No Image/source discrepancy was confirmed; no patch is indicated. This closes
the block selection and call/return behavior of the cleanup wrapper at bounded
scope. The internals of `unset_migratetype_isolate()` and its free-list/zone
state effects are not covered here, and this does not establish runtime
pageblock state or CMA success. Raw exact-Image instructions and the existing
caller listing were sufficient; no additional Ghidra export was needed. No
build, test, config generation, device operation, boot, or flash was
performed.
