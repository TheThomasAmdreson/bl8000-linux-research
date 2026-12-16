# Factory migration page unlock and success-reference tail — 2026-12-13

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Caller: `migrate_pages()` VA `0xffffff80083f3a68`; retained full raw/pseudo
  export `migrate-pages-stock-export-20261212.txt`, SHA-256
  `88ce27cf44dbb5f5c5bc00665e8314a838c09ae7896c1129dfa716b01b4552a8`.
- Factory KALLSYMS exact callee identities from the Image's decoded table:
  `unlock_page` `0xffffff800838ebe8`, `__put_anon_vma`
  `0xffffff80083dc558`, `putback_lru_page` `0xffffff80083aab60`,
  `__put_page` `0xffffff80083a425c`.
- Captured config SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.

## Branch and cleanup order

The saved factory listing's cleanup tail matches active
`mm/migrate.c::__unmap_and_move()` at lines 1119–1143:

- After the destination lock was obtained, `out_unlock_both` calls factory
  `unlock_page(newpage)`. The path then drops the optional anon_vma reference
  through exact `__put_anon_vma` and calls `unlock_page(page)`. Failed
  destination trylock enters `out_unlock` directly, so it does not unlock a
  destination page that it never acquired.
- On `MIGRATEPAGE_SUCCESS`, the tail checks the old page's movable mapping
  tag. The movable-page case drops the destination reference through
  `__put_page`; the LRU case calls `putback_lru_page(newpage)`. This matches
  `if (!is_lru) put_page(newpage); else putback_lru_page(newpage);`.
- Non-success returns preserve the error/retry result and do not run the
  success destination-reference/putback tail.

The Image's direct call targets and conditions match the active source at
bounded caller/control-flow scope. No source change was warranted.

## Limits

This verifies static lock/refcount cleanup ordering only. It does not infer a
runtime migration result, refcount value, page mapping state, or whether the
page is LRU/movable. The helper bodies have separate or remaining scopes; this
does not close the enclosing allocator/GIC row, remaining slowpath/reclaim,
memory/FDT or USB/provider closure. Static only; no build/config generation,
test or device operation.
