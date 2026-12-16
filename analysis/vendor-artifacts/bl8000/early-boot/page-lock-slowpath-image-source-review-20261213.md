# Factory `__unmap_and_move()` page-lock slow path review — 2026-12-13

## Identity and evidence

- Factory binary: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Caller: `migrate_pages()` at VA `0xffffff80083f3a68`; call at
  `0xffffff80083f3c90`.
- Target: Ghidra auto-named `FUN_ffffff8009241e58`, VA
  `0xffffff8009241e58`; name not resolved by factory KALLSYMS in the saved
  evidence reviewed here.
- Ghidra 12.2 saved project queried `-readOnly -noanalysis`.
- Full target pseudocode/raw export:
  `page-lock-slowpath-stock-export-20261213.txt`, SHA-256
  `412e7318b0ca20d2e303ffa8ecf36005032f33233f1ad3f2f01735cc55a1459e`.
- Incoming refs:
  `page-lock-slowpath-stock-xrefs-20261213.tsv`, SHA-256
  `bafd54cd312dac1da5252cd9d4cada0dd6303e464df217316edc8ee3163b3cd9`.
  It records 81 references, including three calls from `migrate_pages()` and
  one from `move_to_new_page()`; the listing does not establish that every
  runtime call reaches the same argument state.

## Factory branch and source comparison

In `migrate_pages()` raw instructions, the first atomic test-and-set uses
mask `1` at `0xffffff80083f3c10` (the `PG_locked` bit in the active enum).
If the page was already locked, the branch checks the inlined `force` gate,
then the task flag bit corresponding to `PF_MEMALLOC`, then calls the target
at `0xffffff80083f3c90`. The target hashes the page into a wait-queue bucket,
links a stack waiter when needed, sets the current task uninterruptible,
rechecks the page lock, sleeps/retries while bit 0 remains set, and atomically
acquires bit 0 before returning. This is the lock-acquiring wait path, not a
plain wait-on-bit call.

The active source counterpart is `mm/migrate.c::__unmap_and_move()` at
`sources/linux-4.19.191-stock-reconstruction/mm/migrate.c:1001–1030`, where a
failed `trylock_page(page)` returns unless `force` is true and mode is not
`MIGRATE_ASYNC`, rejects `PF_MEMALLOC`, then calls `lock_page(page)`. The
inline wrapper in `include/linux/pagemap.h:479–484` calls `__lock_page()` if
the second trylock fails. The generic queue/wait/acquire sequence is
`mm/filemap.c:1097–1148` (`wait_on_page_bit_common`, lock=true) and
`mm/filemap.c:1289–1298` (`__lock_page`, `PG_locked`, uninterruptible state).
The factory helper's protocol and caller order match that source path at
bounded semantic scope. No confirmed source discrepancy was found; no source
patch was made.

## Limits

The helper target's exact KALLSYMS name and instruction-level mapping to the
generic source helper are not asserted. The source mapping is based on the
factory callsite, lock-bit protocol, waitqueue/acquire behavior, and the
active source's `lock_page()` expansion. The function also contains config-
and architecture-dependent waitqueue/PSI bookkeeping; this review does not
close those helper internals or the subsequent anon-vma/rmap/PTE migration
path. It establishes a static branch, not that any particular runtime
migration took it.
