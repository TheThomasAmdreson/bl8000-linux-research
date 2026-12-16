# Factory `try_to_release_page()` Image/source review — 2026-12-13

## Identity and facets

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS names `0xffffff8008392064` as `try_to_release_page` (Image offset `0x312064`, base `0xffffff8008080000`). Ghidra 12.2's exact-entry function is auto-named `FUN_ffffff8008392064`, body `0xffffff8008392064..0xffffff8008392123`. The saved project was queried once with `-readOnly -noanalysis` for this single address; no reanalysis or project mutation occurred.

Retained evidence:

* `try-to-release-page-ghidra-evidence-20261213.json`, SHA-256 `fd73b327a5cb20570ccefa4e6bb04702ad9b0ff23ca3d0245688747ad71cb352`.
* `try-to-release-page-ghidra-disassembly-20261213.s`, SHA-256 `1eb7fb6c867926689a6d35d3a951ea0273e8e744a305084961111d576dcc26db`.
* `try-to-release-page-ghidra-pseudocode-20261213.c`, SHA-256 `b21b4994d848992d2743896a9dd3083dbc0b95245e76e8ca3f40dc2309f7b1c9`.
* `try-to-release-page-ghidra-xrefs-20261213.tsv`, SHA-256 `1f5b09b45a0d26cb56b4361b9fdf381a40f4e980a4a1e4a5f23a29b65ae6aca9`.

The export contains 48 body instructions and 13 entry references (12 calls and one data reference). The selected allocator caller is `shrink_page_list()` at `0xffffff80083ab250`.

## Checked factory branch and call arguments

At the factory `shrink_page_list()` callsite, `x0` is the page and `w1` is loaded from the scan-control GFP field immediately before the call (`0xffffff80083ab248`); the next instruction branches on the helper result. This is the allocator caller corresponding to active `mm/vmscan.c:1419`, `try_to_release_page(page, sc->gfp_mask)`.

Inside the factory helper, the page is normalized to its compound head when needed and the locked-page invariant is checked; the failure branch reaches the factory breakpoint at `0xffffff8008392124`. The next gate tests factory page flag bit 15 (`PG_writeback` in the reconstructed active flag map) and returns zero while writeback is set. Otherwise it loads `page->mapping`; when the mapping and `mapping->a_ops->releasepage` callback are present, it checks the factory CFI signature and calls the callback with `(page, gfp_mask)`. If the mapping or callback is absent, it dispatches to `0xffffff80084574d8`, whose operations are compared with `try_to_free_buffers()` in `drop-buffers-image-source-review-20261213.md`.

## Active-source comparison and limits

Active `mm/filemap.c` SHA-256: `6ac8855e4f2a69a249c7faefb58d4736b224df0baa694a630944755aa116974e`.
The factory branches match active `try_to_release_page()` at `mm/filemap.c:3354–3367`: `BUG_ON(!PageLocked(page))`, return zero for `PageWriteback`, dispatch `mapping->a_ops->releasepage(page, gfp_mask)` when available, otherwise call `try_to_free_buffers(page)`. The boot-path caller and GFP argument correspond to active `mm/vmscan.c:1419`; its surrounding private-page gate is at `:1418–1420`. No source discrepancy or patch was found.

The indirect filesystem callback identity/result and page/writeback/mapping runtime state are unknown. This closes only the generic helper body and the selected `shrink_page_list()` call edge. It does not close subordinate buffer helpers, other caller-specific behavior, broader reclaim, or checklist row 845. No build, test, config generation, device access, boot or flash was performed.
