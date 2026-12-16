# Factory `unset_migratetype_isolate()` — Image/source review

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `unset_migratetype_isolate` to
`0xffffff80084009e8` (Image offset `0x3809e8`); its next symbol is
`undo_isolate_page_range` at `0xffffff8008400bec`. Raw listing:
`unset-migratetype-isolate-stock-disassembly-20261213.txt`, SHA-256
`993266488d6068995bac59290e9e420426668a2134cb70464f5479baf606989d`.
Focused target lookup:
`unset-migratetype-isolate-kallsyms-lookup-20261213.txt`, SHA-256
`dd2f7d7c077447278865121fb1a1b05ad45d37a9ed5655a1781bc2e3ef7a56c3`.
Image-resolved helper targets include `get_pfnblock_flags_mask`
(`0xffffff8008396510`), `move_freepages_block` (`0xffffff8008396e94`),
`__mod_zone_page_state` (`0xffffff80083b816c`),
`set_pageblock_migratetype` (`0xffffff80083965e8`), `__isolate_free_page`
(`0xffffff8008397a60`), `__free_pages` (`0xffffff8008396d7c`), and the
zone-lock helpers.

## Checked branch

The helper takes the page and original migratetype. It acquires the zone lock
with IRQ save and returns through unlock if the pageblock is no longer
`MIGRATE_ISOLATE`. For an isolated block, the Image tests whether the page is
a buddy page with order at least 10 (`pageblock_order` for the captured
factory branch). It computes the buddy PFN; if that PFN is valid and its
pageblock is no longer isolated, it calls `__isolate_free_page(page, order)`
and records the large buddy as isolated. The active source's corresponding
`PageBuddy`/order/buddy-valid/not-isolate gate matches.

If the large-buddy case did not isolate a page, the Image calls
`move_freepages_block(zone, page, migratetype, NULL)`, adds the result to
`NR_FREE_PAGES`, and when the requested migratetype is CMA also updates
`NR_FREE_CMA_PAGES`. It then calls `set_pageblock_migratetype(page,
migratetype)` and decrements `zone->nr_isolate_pageblock`. The active
`mm/page_isolation.c` and `__mod_zone_freepage_state()` in
`include/linux/vmstat.h` match those branches; the factory enum values are
`MIGRATE_ISOLATE=5` and `MIGRATE_CMA=3`.

After releasing the zone lock, the large-buddy path runs the
`post_alloc_hook(page, order, __GFP_MOVABLE)` cleanup and frees the isolated
buddy with `__free_pages(page, order)`, allowing the pages to merge under the
restored migratetype. This matches the active source ordering. The generic
page-free and captured-config hook behavior has separate focused reviews;
this comparison does not reopen those helper internals.

## Disposition and limits

No Image/source discrepancy was confirmed; no source patch is indicated. The
pageblock-type restoration, free-page accounting, isolate-block counter
decrement, and special large-buddy reintegration path match active source at
bounded scope. This does not establish runtime page/buddy state or successful
CMA allocation. The raw instructions were decoded from the authenticated
Image; no new Ghidra export was needed. No build, test, config generation,
device operation, boot, or flash was performed.
