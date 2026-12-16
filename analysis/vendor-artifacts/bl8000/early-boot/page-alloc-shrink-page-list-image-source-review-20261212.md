# Factory `shrink_page_list()` page-reclaim decision path

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS symbol: `shrink_page_list`, VA `0xffffff80083aad84`, Image
offset `0x32ad84`; body ends at VA `0xffffff80083abc97`.  
Active source at review time: `mm/vmscan.c` SHA-256
`8941df3077aed8ecefd43fc4ccbab29d7a1aa30fa1f3a24f0bea9f51ef51d3c2`.

## Evidence and allocator call edge

One focused Ghidra 12.2 read-only/no-analysis request exported the body’s
pseudocode and raw instructions to `shrink-page-list-ghidra-export-20261212.txt`;
incoming references are in `shrink-page-list-ghidra-xrefs-20261212.txt`.
Factory KALLSYMS resolves the important call targets: `page_mapping`
(`0xffffff80083b76ac`), `inode_congested` (`0xffffff8008444184`),
`page_referenced` (`0xffffff80083dc71c`), `try_to_unmap`
(`0xffffff80083dd244`), `add_to_swap` (`0xffffff80083e5dac`),
`try_to_release_page` (`0xffffff8008392064`), `__remove_mapping`
(`0xffffff80083aa9a4`), `clear_page_dirty_for_io` (`0xffffff80083a1268`),
`try_to_free_swap` (`0xffffff80083e83c8`), and `free_unref_page_list`
(`0xffffff8008397858`). Exact addresses and all entry refs are recorded in
`shrink-page-list-stock-kallsyms-targets-20261212.txt` and the xref export.

The boot allocator route is the direct call from factory `shrink_inactive_list`
at `0xffffff80083b0738`. Its static arguments match active
`mm/vmscan.c:1950–1951`: `ttu_flags=0`, non-null reclaim-stat output, and
`force_reclaim=false`. Other callers are `reclaim_clean_pages_from_list`
(`0xffffff80083aabb0`, call at `0xffffff80083aad10`) and the vendor
`reclaim_pages_from_list` (`0xffffff80083abc98`, call at
`0xffffff80083abdb4`). The latter is described separately as a non-boot-path
source gap below.

Factory config SHA-256 is
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`;
`CONFIG_SWAP=y`, `CONFIG_MEMCG=y`, and
`# CONFIG_TRANSPARENT_HUGEPAGE is not set`. This explains why the source’s
transparent-hugepage split/flag branches are absent from this Image body; the
other ordinary page-reclaim decisions remain present. Config does not prove
compiler or object identity.

## Branch comparison

| Factory Image range / evidence | Verified behavior | Active source correspondence |
|---|---|---|
| Factory body `0xffffff80083aad84..0xffffff80083abc97`, entry/pseudocode | Empty list returns zero. Otherwise the loop removes one page, validates/locks it, accounts scan pressure, handles unevictable or disallowed-unmap pages, and doubles scan pressure for mapped/swapcache pages under the source condition. | `shrink_page_list()`, `mm/vmscan.c:1093–1146`. List/lock helper calls resolve in the Image; no page or lock runtime result is asserted. |
| Same body; raw branch around page/writeback counters | Builds dirty/writeback, unqueued-dirty and congestion counters. For writeback pages it has the kswapd immediate-reclaim path, the mark-for-reclaim/activate path, and the unlock/wait/requeue path. It then performs the reference check unless force-reclaim was requested, with activate/keep/reclaim outcomes. | `page_check_dirty_writeback()` and `shrink_page_list()`, `:1061–1089`, `:1144–1262`. In the allocator caller, `force_reclaim=false`. Branch occurrence depends on runtime page/writeback/task state. |
| Same body; factory `add_to_swap` call `0xffffff80083ab6b8` | For anonymous swap-backed pages, requires IO permission before swap allocation; handles `add_to_swap()` failure; refreshed mapping follows swap insertion. File hugepage split code is absent under the captured THP-disabled config. | `:1264–1310`. THP-only conditions are compile-time absent under factory config. |
| Same body; factory `try_to_unmap` call `0xffffff80083ab218` | If mapped, calls factory `try_to_unmap()` with batch-flush flags; failure increments the unmap-failure count and activates the page. Dirty file-cache pages not eligible for immediate kswapd writeback are marked for later reclaim. | `:1312–1351`; `TTU_SPLIT_HUGE_PMD` addition at `:1319–1320` is compiled out with factory THP disabled. |
| Same body; factory `page_referenced` call `0xffffff80083ab574`, dirty-pageout calls `0xffffff80083ab920` and indirect writepage callback | Dirty pages are kept unless reference, filesystem/IO, and may-writepage gates allow writeback. The inlined `pageout()` path checks freeability/mapping/writepage support, applies the inode write gate, clears dirty-for-IO, sets reclaim, invokes the mapping `writepage` callback, propagates synchronous errors, handles `AOP_WRITEPAGE_ACTIVATE`, and records writeback/pageout accounting. | `shrink_page_list()`, `:1250–1388`; `pageout()` / `handle_write_error()`, `:761–866` / `:772–779`. The mapping callback and disk result are runtime-dependent. |
| Same body; factory `try_to_release_page` call `0xffffff80083ab250`, `__remove_mapping` call `0xffffff80083ab810` | Attempts private-buffer release; for anonymous lazyfree pages freezes the refcount and rejects dirty pages; for mapped pages calls `__remove_mapping()`. Reclaimed pages are freed/deferred, while non-candidates are activated or returned to the caller’s list. | `:1391–1484`; factory `__remove_mapping` target is exact KALLSYMS identity. |
| Same body; cleanup calls `mem_cgroup_uncharge_list` / `free_unref_page_list` at `0xffffff80083aae40/0xffffff80083aae48` | Uncharges and frees the freed-page list, flushes batched unmaps, splices retained pages back, counts activation, writes each optional reclaim-stat output field, and returns reclaimed-page count. | `:1486–1503`. `shrink_inactive_list()` supplies a non-null `struct reclaim_stat`; the other Image callers use different arguments and are not covered by this allocator-route result. |

## Separate factory caller outside the allocator route

Factory KALLSYMS contains `reclaim_pages_from_list` at
`0xffffff80083abc98`; it is absent from the active reconstruction source
search. Its exact entry refs at `0xffffff800849ce78` and
`0xffffff800849cf6c` are from `reclaim_pte_range` at
`0xffffff800849cde0`. Its saved body calls `shrink_page_list()` with
`ttu_flags=0x10`, no reclaim-stat output, and `force_reclaim=true`, then updates
node page-state counts and returns leftover pages. This is a separate
page-table/madvise caller, not the `__alloc_pages_nodemask()` → direct-reclaim
route. It is recorded in
`reclaim-pages-from-list-image-source-gap-20261212.md`; no source patch was
made as part of this boot-path audit.

## Result and limits

The factory allocator caller’s page-list scan, writeback and dirty-page gates,
swap/unmap/pageout branches, mapping removal, activation/keep/free outcomes,
and final accounting match active `mm/vmscan.c` at bounded control-flow scope.
No boot-path source discrepancy was found and no source patch was made.
The mapped-page callback edge `try_to_unmap()` and its
`try_to_unmap_one()` PTE callback now have separate bounded reports:
`page-alloc-try-to-unmap-image-source-review-20261212.md` and
`page-alloc-try-to-unmap-one-image-source-review-20261212.md`.
Runtime page attributes, writeback status, writepage callback results, mapping
state, memory availability and reclaimed-page count remain unknown. Compiler
layout/object parity is not claimed. Static only; no build, test, config
generation, device operation, boot, or flash.
