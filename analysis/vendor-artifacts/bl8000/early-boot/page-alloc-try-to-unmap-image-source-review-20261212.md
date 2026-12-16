# Factory `try_to_unmap()` dispatch in direct page reclaim

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS `try_to_unmap`: VA `0xffffff80083dd244`, Image offset
`0x35d244`; body ends `0xffffff80083dd35b`.  
Active source at review time: `mm/rmap.c` SHA-256
`45b4166870b9835ccbc5075d7df1877f03539805572af7a4b7a3a0b6e3bb4941`.

## Evidence and route

The saved Ghidra 12.2 project was used read-only with analysis disabled. The
focused export `try-to-unmap-ghidra-export-20261212.txt` contains pseudocode
and raw instructions; exact incoming refs are in
`try-to-unmap-ghidra-xrefs-20261212.txt`; helper identities and call context
are in `try-to-unmap-stock-kallsyms-targets-20261212.txt`.

The selected allocator path calls the function from factory
`shrink_page_list()` at `0xffffff80083ab218`. Its `ttu_flags` argument is
zero; `shrink_page_list()` adds `TTU_BATCH_FLUSH`, so the factory flags are
`0x40`. The second incoming call is from a migration path and is not included
in the allocator-specific conclusion.

## Bounded source comparison

| Factory Image evidence | Active source correspondence | Result |
|---|---|---|
| Initializes `rmap_walk_control` with callback pointer `try_to_unmap_one`, flags argument, `page_mapcount_is_zero` completion predicate, and `page_lock_anon_vma_read` lock callback. Installs `invalid_migration_vma` only if flags intersect `0x101` and the page is anonymous but not KSM. | `try_to_unmap()`, `mm/rmap.c:1700–1724`. `TTU_MIGRATION|TTU_SPLIT_FREEZE` is `0x101`; `PageKsm`/`PageAnon` gate matches. | Matches at bounded body/control-data scope. For the allocator caller's `0x40`, invalid-migration filtering is not selected. |
| Dispatches unlocked anon/file reverse-map walk when `TTU_RMAP_LOCKED` (`0x80`) is clear; locked dispatch is selected only when that flag is set. Factory KALLSYMS resolves the two call targets as `rmap_walk_anon` (`0xffffff80083dd9cc`) and `rmap_walk_file` (`0xffffff80083ddc60`). | `rmap_walk()` / `rmap_walk_locked()`, `mm/rmap.c:1898–1916`; the wrapper's call is inlined into the Image body. | The allocator caller's `0x40` selects unlocked walking. Which anon/file branch runs depends on the page type at runtime. |
| After the walk, returns whether the page mapcount is zero. Raw instructions at `0x35d310..0x35d340` compute the boolean through the inline mapcount case or `__page_mapcount()` (`0xffffff80083b77dc`). | `return !page_mapcount(page)`, `mm/rmap.c:1727`. | Machine-level return behavior matches. Ghidra inferred a `void` return type in the pseudocode, so the raw return instructions and callsite test take precedence for the ABI conclusion. |

## Result and limits

The selected factory dispatch and return condition match active `mm/rmap.c`
at bounded scope. No source discrepancy or patch was found. The per-PTE
callback `try_to_unmap_one()` has a separate bounded review in
`page-alloc-try-to-unmap-one-image-source-review-20261212.md`. This dispatch
review does not cover the full anon/file rmap walk loops, TLB flush execution,
page table state, runtime page mapping, or the other migration caller. No
compiler/object parity is claimed. Static only; no build/test/generated
config/device/boot/flash.
