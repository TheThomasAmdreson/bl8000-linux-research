# Factory `__isolate_free_page()` — Image/source review

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `__isolate_free_page` to
`0xffffff8008397a60` (Image offset `0x317a60`); the next symbol is
`zone_watermark_ok` at `0xffffff8008397d38`. Raw function listing:
`isolate-free-page-stock-disassembly-20261213.txt`, SHA-256
`28dfc281483a448dc15680a814507be0cf9c52e936de10996edfcc8ff56c50f8`.
KALLSYMS target inventory:
`isolate-free-page-kallsyms-lookup-20261213.txt`, SHA-256
`8de648bde2df69b5ae0d86b6054cd961f36c38aab3c1c50fc84e3f3776c29587`.

## Checked branch

The Image first enforces `PageBuddy(page)`, derives the zone and pageblock
migratetype, and—unless that type is `MIGRATE_ISOLATE`—checks the zone
watermark with order zero, watermark `min_wmark_pages(zone) + (1 << order)`,
and the CMA allocation flag. Watermark failure returns zero before removing
the buddy. On success it subtracts the block size from `NR_FREE_PAGES`, and
also from `NR_FREE_CMA_PAGES` when the pageblock is `MIGRATE_CMA`.

The function then removes the page from its free list, decrements that order's
free-area count, and clears buddy/order state. For blocks at least half a
pageblock in size (`order >= pageblock_order - 1`), it visits each covered
pageblock. It leaves `MIGRATE_ISOLATE`, `MIGRATE_CMA`, and high-atomic blocks
unchanged; other pageblocks are changed to `MIGRATE_MOVABLE` with the
factory's atomic pageblock-flag update. The successful return is `1 << order`.
These gates and updates match active `mm/page_alloc.c::__isolate_free_page()`
at lines 2935–2989, including `__mod_zone_freepage_state()` accounting and
`set_pageblock_migratetype()`.

This is the callee branch used by `unset_migratetype_isolate()` when a large
buddy spans an isolated block and a neighboring block that is no longer
isolated; after the block type is restored, the caller's later
`__free_pages()` permits the buddy to merge. The other caller,
`isolate_freepages_block()`, has a separate bounded report. The
`zone_watermark_ok()`, pageblock atomic update, and free-list helpers have
separate focused evidence; this report checks their use/order and does not
claim their entire implementation again.

## Disposition and limits

No Image/source discrepancy was confirmed; no patch is indicated. This closes
the free-buddy removal/accounting and pageblock-retyping branch at bounded
scope. It does not show that the watermark passes or that a given PFN/buddy is
present at runtime. Raw instructions were decoded from the authenticated
Image; no new Ghidra export was needed. No build, test, config generation,
device operation, boot, or flash was performed.
