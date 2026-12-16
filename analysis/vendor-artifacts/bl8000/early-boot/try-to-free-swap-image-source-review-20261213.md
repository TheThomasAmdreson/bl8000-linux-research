# Factory `try_to_free_swap()` Image/source review — 2026-12-13

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact factory KALLSYMS: `try_to_free_swap` at
  `0xffffff80083e83c8`; the checked `scan_swap_map_slots()` caller is
  `0xffffff80083e7368`.
- Read-only Ghidra export:
  `try-to-free-swap-ghidra-evidence-20261213.json`; 44 instructions,
  pseudocode, eight incoming references (seven calls and one data ref). Other
  callers are outside the selected swap-map path. Exact symbol lookup:
  `try-to-free-swap-kallsyms-lookup-20261213.txt`.
- Active source: `mm/swapfile.c:1585–1618` and the inline page helpers.
  `delete_from_swap_cache()` is exact factory KALLSYMS at
  `0xffffff80083e5e5c`; `page_swapcount()` is exact at
  `0xffffff80083e7e10`. `__ll_sc_atomic64_or` at `0xffffff800864e840` is the
  dirty-bit update. Source hashes: `mm/swapfile.c`
  `5d9a09a121ca95b5dec1dfc64dd80558555e05b5f99f3b07b6637f206511c534`;
  `include/linux/page-flags.h` and `mm/swap_state.c` are the active source
  definitions used for the flag and cache-delete comparison. Their SHA-256
  values are `3a63506234b806164b8e95688c557ad6b46fedbd505532957a4edf8ebdf03ac1`
  and `82d6a89f1888eb4763d16d9c30bc22127df44643f8c3b84297ccd7193a33d1d3`;
  `mm/page_alloc.c` is `e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`.

## Checked branch

Factory `try_to_free_swap()` matches the active source at bounded scope:

1. The Image resolves a compound-tail input to its head where needed. Its
   factory page-flag reads correspond to `PageSwapBacked` on the head and
   `PageSwapCache` on the original page. If either is clear, return zero.
2. The Image returns zero when the page is under writeback or when exact
   `page_swapcount()` reports a remaining swap mapping. This is the active
   `PageWriteback(page)` / `page_swapped(page)` gate for the ordinary-page
   specialization. The THP-specific `page_swapped()` branch is absent in this
   body.
3. It tests the inlined `pm_suspended_storage()` condition from active
   `mm/page_alloc.c:229–235`; while storage is suspended, it returns zero to avoid
   deleting a hibernation image's swap entry.
4. On the success path, the Image normalizes to the compound head, calls exact
   `delete_from_swap_cache()`, sets the page dirty through the atomic flag
   update, and returns one. This matches the final source sequence.

The source's `VM_BUG_ON_PAGE(!PageLocked(page), page)` has no assertion branch
in the exported body. The separate captured running-stock config has
`CONFIG_DEBUG_VM` unset, but its exact equivalence to this Image is not
independently proven; the compared result is limited to the body present in
this Image. No runtime page state, reclaim success or hibernation state is
inferred.

## Disposition and limits

No confirmed Image/source discrepancy was found; no source patch is justified.
The cache-presence, writeback, outstanding-swap-reference, suspended-storage
and delete/dirty/return branches match. `delete_from_swap_cache()` internals,
`pagecache_get_page()`/mapping lookup, and additional callers of
`try_to_free_swap()` are not closed here. Static audit only; no config
generation, build, test, device operation, boot or flash.
