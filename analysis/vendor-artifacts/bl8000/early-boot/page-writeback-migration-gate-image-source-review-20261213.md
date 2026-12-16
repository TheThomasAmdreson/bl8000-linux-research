# Factory migration PageWriteback gate — 2026-12-13

## Evidence identity

- Binary: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Caller/function: factory `migrate_pages()` VA `0xffffff80083f3a68`; examined
  raw range `0xffffff80083f3c94–0xffffff80083f3da4` in the retained complete
  export `migrate-pages-stock-export-20261212.txt`.
- Relevant target: `FUN_ffffff8009241a18` at the wait edge; identity unresolved
  in KALLSYMS. Its focused pseudocode/raw and xrefs are separately saved in
  `page-wait-bit-0f-stock-export-20261213.txt` and
  `page-wait-bit-0f-stock-xrefs-20261213.tsv`.

## Confirmed branch

The caller first tests page flag bit 15. When clear, it continues. When set,
it allows the wait only when the mode with its low async/light discriminator
masked (`mode & ~1`) is 2 (the `MIGRATE_SYNC` / `MIGRATE_SYNC_NO_COPY`
class) and the pass-derived `force` condition is true. Otherwise it exits
without waiting: invalid mode returns the previously selected `-EBUSY`, while
full-sync mode before the forced pass retains the default `-EAGAIN`. The
allowed branch rechecks bit 15, calls `FUN_ffffff8009241a18(page, 0xf)`, then
returns to the page-state decision path.

The active counterpart is `mm/migrate.c::__unmap_and_move()` at
`sources/linux-4.19.191-stock-reconstruction/mm/migrate.c:1032–1050`:
`PageWriteback()` permits only `MIGRATE_SYNC` and `MIGRATE_SYNC_NO_COPY`,
returns `-EBUSY` for other modes, skips waiting when `force` is false, and
otherwise calls `wait_on_page_writeback(page)`. The page-flag correction
report establishes factory bit 15 as `PG_writeback`; the helper report
establishes that argument `0xf` is consumed as a page-bit index. Factory
control flow and active source match at bounded semantic scope. No source
patch was warranted.

## Limits

This verifies the static state/mode/pass branch, not whether it runs on a
particular boot or page. The wait helper's exact KALLSYMS identity remains
unresolved. Its unrelated callers, the remainder of `__unmap_and_move()`,
anon-vma/rmap/PTE handling, and allocator/reclaim closure remain open. No
build, generated config, test or device operation was performed.
