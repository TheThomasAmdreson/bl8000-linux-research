# Factory migration null-mapping/private-buffer branch — 2026-12-13

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Caller: `migrate_pages()` VA `0xffffff80083f3a68`; null-mapping branch at
  `0xffffff80083f3da8–0xffffff80083f3dc0`, release helper call
  `0xffffff80083f3db8`.
- Release target: Ghidra auto-name `FUN_ffffff80084574d8`, VA
  `0xffffff80084574d8`, Image offset `0x3d74d8`; KALLSYMS identity unresolved.
- Saved-project Ghidra 12.2 pass used `-readOnly -noanalysis` for only this
  target plus exact incoming refs. Export body:
  `try-free-buffers-stock-export-20261213.txt`, SHA-256
  `41387ed274bf014883a4bee2e84dc1788723327e1610afddb5d55acfc202e135`.
  Xrefs:
  `try-free-buffers-stock-xrefs-20261213.tsv`, SHA-256
  `93aef66e8a2c687773a9bdcf8af045c1ebb856ea1c199b9c0350f41ae761a4ce`;
  Ghidra records 14 incoming refs. This review uses only the `migrate_pages()`
  callsite.

## Factory caller and callee behavior

When the source page has no `mapping`, the factory caller tests the private
state-byte mask `0x60` at byte offset `+1` of the page flags. If neither
private bit is set, it continues toward the no-mapping handling. If either is
set, it calls the auto-named target and retains the initial `-EAGAIN` result
for cleanup. Active `mm/migrate.c::__unmap_and_move()` has the same
`!page->mapping` / `page_has_private(page)` / `try_to_free_buffers(page)` /
`goto out_unlock_both` order at lines 1097–1102. With the factory MT6877 flag
ordering, `PG_private` and `PG_private_2` are bits 13 and 14; the Image mask
selects these positions.

The target's own body checks the page-lock bit, returns zero immediately when
writeback bit 15 is set, and otherwise follows the mapping-present versus
mapping-NULL branches. With a mapping it acquires the mapping private lock,
attempts to drop buffers, clears dirty state when buffers were released,
unlocks, and frees the detached buffer ring. These operations/order correspond
to active `fs/buffer.c::try_to_free_buffers()` at lines 3264–3307. The caller,
flag gate and helper body therefore match at bounded static semantic scope.
No source patch was warranted.

## Limits

The helper's KALLSYMS name is not established by this export; its mapping to
`try_to_free_buffers()` is a source/behavior match supported by the exact
caller and body operations, not a symbol-table identity claim. Subordinate
buffer-ring, private-lock, dirty-cancel and free-buffer helpers are not closed
here. The result is ignored by the migration caller, and no runtime buffer or
page state is inferred. This does not close other `__unmap_and_move()` paths,
migration-PTE restoration internals or allocator/reclaim. Static only; no
build/config generation/test/device/boot/flash.
