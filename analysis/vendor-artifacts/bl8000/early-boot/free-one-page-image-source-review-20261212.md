# Factory `free_one_page()` and buddy merge path — Image/source review — 2026-12-12

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `free_one_page()` to
`0xffffff800839c3d4`, body end `0xffffff800839c71b` (210 instructions).
The body was exported once from the saved Ghidra project in read-only/no-
analysis mode. JSON, raw instructions, pseudocode and three incoming refs are
saved in `free-one-page-ghidra-export-20261212.{json,s,c}` and
`free-one-page-ghidra-export-20261212-xrefs.tsv`. The Ghidra function object
remains unnamed; KALLSYMS supplies the symbol identity. No function-specific
data table is referenced by this body.

Captured factory config:
`diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
Relevant values are `FORCE_MAX_ZONEORDER=11`, `HOLES_IN_ZONE=y`, `CMA=y`,
`MEMORY_ISOLATION=y`, `DEBUG_VM=n`, `DEBUG_PAGEALLOC=n`, and
`HUGETLBFS` unset. With the active tree's `pageblock-flags.h` rules,
`pageblock_order=MAX_ORDER-1=10`; the compiled base buddy merge ceiling is
therefore order 10. The captured config disables the guard-page and VM assertion
branches that are absent from this Image path.

Active source hashes at review:

- `mm/page_alloc.c`: `e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`
- `include/linux/mmzone.h`: `e9ab664372d7c48f16b5b9d92621663cde3b37bbbd4d0cc571eae1a88fd1e6ee`
- `include/linux/pageblock-flags.h`: `7cd74733adb89a1e310388b3c59ea6706d72f1ebaa5d731ee7bf54f4b1ccd779`
- `include/linux/vmstat.h`: `0b942952f933e4d052b0085276cea22a9a4e1417b0573d7c52fb1fa93cc7381a`

## Checked branches

The two direct code callers are the higher-order `__free_pages_ok()` route at
`0xffffff8008396978` and the isolate-page route in
`free_unref_page_commit()` at `0xffffff8008397850`. The active source signature
is `free_one_page(zone, page, pfn, order, migratetype)` at
`mm/page_alloc.c:1250–1263`; the factory arguments follow the same roles.

| Factory Image branch | Active source correspondence | Finding |
|---|---|---|
| Acquire the zone spinlock; if the input migratetype is `MIGRATE_ISOLATE` or the zone has isolated pageblocks, look up the pageblock migratetype from `(page, pfn)`. | `free_one_page()` at `mm/page_alloc.c:1257–1261`. | Branch condition and lock scope match. The derived pageblock type is passed to the buddy routine. |
| Unless the effective migratetype is isolate, add `1 << order` pages to `NR_FREE_PAGES`; when the type is CMA, also add the count to `NR_FREE_CMA_PAGES`. | Inlined `__mod_zone_freepage_state()` at `mm/page_alloc.c:863` and `include/linux/vmstat.h:379–384`; `MIGRATE_CMA` enum branch in `include/linux/mmzone.h:39–73`. | Image calls `__mod_zone_page_state()` with item 0 and conditional item 12 for CMA. This matches the selected source/config branch. |
| Starting at the input order, find each XOR buddy, require `pfn_valid_within()` and `page_is_buddy()`, remove a mergeable buddy from its order list, decrement that order's `nr_free`, clear its buddy/order metadata, combine PFNs, and advance order up to the compiled ceiling. | Inlined `__free_one_page()` at `mm/page_alloc.c:846–893`, with `page_is_buddy()` and buddy/list helpers. The captured `HOLES_IN_ZONE=y` path uses the factory `pfn_valid` target. | The loop, validity and buddy-state gates, list removal, order counter and combined-PFN progression match. The `DEBUG_PAGEALLOC` guard-page arm and `DEBUG_VM` assertions are absent under the captured config. |
| If `max_order < MAX_ORDER`, protect an isolate pageblock boundary before extending the merge ceiling. | `mm/page_alloc.c:894–913`. | With `MAX_ORDER=11` and `pageblock_order=10`, `max_order` is 11, so this source arm is compile-time unreachable; the Image likewise has no extra boundary-extension branch. The wrapper's isolate-aware migratetype selection remains active. |
| Store the resulting order. For orders below `MAX_ORDER-2`, test whether the next-higher buddy is already free; place the page at the tail if such a merge is likely, otherwise at the head. Increment `free_area[order].nr_free`, then release the zone lock. | `mm/page_alloc.c:915–953`, followed by the unlock in `free_one_page()`. | The Image's order-9 lookahead threshold, buddy validation, list-head/tail choice, free-area count increment and unlock match the active source. |

Factory KALLSYMS resolves the exact helper calls at `0xffffff8009242b58`
(`_raw_spin_lock`), `0xffffff80083b816c` (`__mod_zone_page_state`),
`0xffffff800822283c` (`pfn_valid`), `0xffffff8008663c64`
(`__list_del_entry_valid`), `0xffffff8008663b9c` (`__list_add_valid`), and
`0xffffff8009242cac` (`_raw_spin_unlock`). Their addresses and caller evidence
are retained in `free-one-page-kallsyms-lookup-20261212.txt`.

## Result and limits

The factory implementation and config-selected buddy merge branches match
active Linux 4.19.191 source at bounded scope. The next helper review,
`mod-zone-page-state-image-source-review-20261212.md`, found a separate
confirmed config omission: factory has `ZSMALLOC=y` and `ZRAM=y`, while the
active defconfig had neither. Those two entries were added because they also
select the factory `NR_FREE_CMA_PAGES` enum index used by this body. The
`free_one_page()` implementation itself required no source change. This report
does not audit the internal algorithms of `pfn_valid`, list corruption
checking, atomic operations, or runtime zone/pageblock/list state. It does not
establish compiled-object parity. The broader allocator and loading audit
remain open. No generated config, build, test, phone operation, boot or flash
was performed; attempt #103 runtime events are not a closure criterion.
