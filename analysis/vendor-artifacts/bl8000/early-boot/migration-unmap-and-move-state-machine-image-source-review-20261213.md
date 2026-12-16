# Factory migration `__unmap_and_move()` state machine — Image/source review

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Active source: `sources/linux-4.19.191-stock-reconstruction/mm/migrate.c`,
SHA-256 `7f24050003ea24c173a484dda7f678e1fe1015a29f1016f2baff36283711baeb`.

## Evidence reused

The selected factory code is compiler-expanded into the retained
`migrate_pages()` export at `0xffffff80083f3a68`. Its full saved listing and
pseudocode are `migrate-pages-stock-export-20261212.txt`, SHA-256
`88ce27cf44dbb5f5c5bc00665e8314a838c09ae7896c1129dfa716b01b4552a8`; the
focused caller slice is `try-to-unmap-migrate-callsite-ghidra-export-20261212.txt`.
No new Ghidra request was needed. Existing branch reports were checked against
the active `__unmap_and_move()` body at `mm/migrate.c:1001–1144` and its wrapper
at `unmap_and_move():1161–1196`:

- `page-lock-slowpath-image-source-review-20261213.md`
- `page-writeback-migration-gate-image-source-review-20261213.md`
- `migrate-page-anon-vma-acquire-image-source-review-20261213.md`
- `migration-newpage-lock-gate-image-source-review-20261213.md`
- `migration-null-mapping-private-buffer-release-image-source-review-20261213.md`
- `migration-unmap-and-pte-restore-caller-image-source-review-20261213.md`
- `move-to-new-page-image-source-review-20261213.md`
- `migration-page-lock-release-and-success-ref-image-source-review-20261213.md`
- `putback-lru-page-image-source-review-20261213.md`

The active-source line references in those reports were reconciled to the
current tree during this review; several had drifted after edits to
`mm/migrate.c`. The branch map below uses the present file and does not infer a
runtime migration.

## Checked state machine

| Factory-expanded branch | Active source | Result |
|---|---|---|
| Initialize the migration result to `-EAGAIN`, `page_was_mapped=0`, `anon_vma=NULL`, and retain the source page's LRU-vs-movable classification | `migrate.c:1004–1007` | Match at the caller-state level; later cleanup branches use the saved source-page classification |
| If the source page is locked, return unless `force` is true and mode is not `MIGRATE_ASYNC`; reject `PF_MEMALLOC`; otherwise run the lock-page wait/acquire path | `migrate.c:1009–1030` | Match; the wait helper's exact local KALLSYMS identity and config/architecture internals remain unresolved |
| For writeback pages, permit only `MIGRATE_SYNC`/`MIGRATE_SYNC_NO_COPY`, return `-EBUSY` for other modes, skip the wait when not forced, otherwise wait | `migrate.c:1032–1050` | Match; helper internals are a separate scope |
| Acquire an anon-vma reference only for anonymous, non-KSM source pages | `migrate.c:1066–1067` | Match for captured `CONFIG_KSM=n`; anon-vma helper lifecycle is separately scoped |
| Lock the destination page; failure goes to old-page cleanup with the initial `-EAGAIN` | `migrate.c:1077–1078`, `1121–1125` | Match; it does not unlock a destination page whose trylock failed |
| For a non-LRU/movable source page, call `move_to_new_page()` directly and enter dual-page cleanup | `migrate.c:1080–1083` | Match; operation callbacks inside `move_to_new_page()` are separately scoped |
| For a NULL mapping, reject anonymous-page debug invariant when enabled; if private buffers exist, call `try_to_free_buffers()` and leave via dual-page cleanup. Otherwise continue | `migrate.c:1097–1102` | Match for captured `CONFIG_DEBUG_VM=n`; the helper's subordinate buffer operations remain separate |
| For a mapped source page, establish migration PTEs with `try_to_unmap(page, 0x19, NULL)` and set `page_was_mapped`; if mappings remain, keep the current failure result, otherwise call `move_to_new_page()` | `migrate.c:1103–1117` | Match; `0x19` is `TTU_MIGRATION|TTU_IGNORE_MLOCK|TTU_IGNORE_ACCESS`; PTE callback internals are separately scoped |
| If PTEs had been removed, restore them to the destination on migration success or the original page on failure | `migrate.c:1115–1117` | Match; factory caller passes the old page as walk-control argument through the reviewed rmap path |
| Cleanup unlocks destination only on the dual-lock label, drops anon-vma if acquired, then unlocks source; a successful non-LRU migration drops the destination reference, while successful LRU migration uses `putback_lru_page()` | `migrate.c:1119–1143` | Match; exact line references corrected in the focused report |

No confirmed source mismatch or patch resulted from this function-level
branch reconciliation.

## Limits

This closes the compiler-expanded caller state machine against the active
`__unmap_and_move()` source at bounded control-flow and source-semantic scope.
It does not close the internals of lock/wait primitives, every rmap/PTE/page
table helper, MMU/TLB operations, filesystem migration callbacks, lower page
allocator/reclaim accounting, or compiled-object/layout parity. The captured
config disables KSM and DEBUG_VM; no claims are made for those alternate
branches. A branch being statically present does not establish that it ran or
that any migration succeeded during boot. The larger GIC/allocator checklist
row remains Partial. No build, test, config generation, device action, boot,
or flash was performed.
