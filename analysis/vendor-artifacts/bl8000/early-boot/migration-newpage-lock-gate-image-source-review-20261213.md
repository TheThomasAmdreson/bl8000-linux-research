# Factory migration destination-page lock gate — 2026-12-13

## Evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Caller: `migrate_pages()` at `0xffffff80083f3a68`; retained raw/pseudocode
  export `migrate-pages-stock-export-20261212.txt`, SHA-256
  `88ce27cf44dbb5f5c5bc00665e8314a838c09ae7896c1129dfa716b01b4552a8`.
- Destination-page lock attempt: raw range
  `0xffffff80083f3d18–0xffffff80083f3d78`.
- The caller and `page_get_anon_vma()` xref evidence identify the preceding
  anon_vma acquisition call at `0xffffff80083f3d00`.

## Branch and source mapping

After the optional anon_vma reference acquisition, the factory path tests the
destination page's `PG_locked` bit (bit 0) and attempts an atomic
test-and-set. If the bit is already set or the attempt loses a race, it selects
`-EAGAIN`, releases the anon_vma reference if one was acquired, then follows
the old-page cleanup path. It does not enter the `lock_page()` slow path for
the destination page.

This matches active `mm/migrate.c::__unmap_and_move()` immediately after the
anon_vma acquisition at lines 1077–1083: `trylock_page(newpage)` failure goes
to `out_unlock`, where any anon_vma reference is dropped and the source page
is unlocked; `rc` retains its initial `-EAGAIN`. Successful destination lock
continues into the movable/mapping/unmap branches. Factory and active source
match at bounded semantic scope. No source patch.

## Limits

No runtime lock race or specific page migration is claimed. This closes only
the destination-page trylock/failure edge; destination success behavior,
`try_to_unmap()`, migration-PTE restoration and allocator/GIC closure remain
open. Static only; no build/config generation/test/device/boot/flash.
