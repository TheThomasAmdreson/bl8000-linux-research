# Factory migration unmap and PTE-restore caller path — 2026-12-13

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Caller: `migrate_pages()` VA `0xffffff80083f3a68`; retained complete export
  `migrate-pages-stock-export-20261212.txt`, SHA-256
  `88ce27cf44dbb5f5c5bc00665e8314a838c09ae7896c1129dfa716b01b4552a8`.
- Focused caller listing: `try-to-unmap-migrate-callsite-ghidra-export-20261212.txt`,
  SHA-256 `ad4db1d84cd849bb1ae06f797b9284c66df40a774678c1bc4e01388eee6413a4`.
- Factory callees: `try_to_unmap` at `0xffffff80083dd244` (resolved in
  `rmap-walk-target-vma-image-source-review-20261212.md`); `page_mapped` at
  `0xffffff80083b7600` (KALLSYMS mapping in
  `rmap-walk-anon-file-kallsyms-targets-20261212.txt`).
- The compiler-expanded migration-PTE restoration tail reaches factory
  `rmap_walk()` at `0xffffff80083dca64`, exact KALLSYMS identity. Its 16-
  instruction anon/file dispatcher is reviewed in
  `rmap-walk-dispatch-image-source-review-20261212.md`.

## Verified caller branches

After destination-page lock succeeds and the ordinary LRU/mapping path is
selected, the Image checks whether the source page is mapped. If so, it calls
`try_to_unmap(page, 0x19, NULL)` at `0xffffff80083f3d68`. The flag word is
`TTU_MIGRATION (0x1) | TTU_IGNORE_MLOCK (0x8) | TTU_IGNORE_ACCESS (0x10)`;
the third argument is explicitly zero. This matches the active call in
`mm/migrate.c::__unmap_and_move()` at lines 1103–1110. The existing factory
`try_to_unmap()` review and migration-callsite review independently confirm
the dispatch and NULL target-VMA/all-VMA walk.

Immediately after the call, the Image sets the local `page_was_mapped` state,
then checks `page_mapped(page)` again. If mappings remain, it selects
`-EAGAIN`; otherwise it calls `move_to_new_page()`. This matches active
`mm/migrate.c:1112–1117`: set `page_was_mapped`, then move only if no mapping
remains. If the prior unmap path was entered, the Image's cleanup tail selects
the new page on migration success or the old page on failure and runs the
migration-PTE restoration path. The inlined `remove_migration_ptes()` setup
places the old page in the walk-control argument, then calls the exact
KALLSYMS `rmap_walk()` target. This matches active `mm/migrate.c:290–300` and
the caller arguments at lines 1122–1124. The `rmap_walk()` dispatch itself is
already checked against `mm/rmap.c:1916–1925` in the linked report.

At these caller branches the Image and active source agree; no source patch
was warranted. The helper bodies and exact factory name for the expanded
migration-PTE tail are separate evidence items.

## Limits

The review does not establish that the call executes for any runtime page,
that all PTEs were removed, or that migration succeeds. It does not close
`remove_migration_pte()`'s callback body, reverse-map callback effects,
page-table locking, TLB behavior, allocator/reclaim, or compiled-object parity.
The general anon/file `rmap_walk()` dispatch has a separate bounded review;
this report does not claim its runtime page type or callback outcome. Static only; no build/config
generation/test/device/boot/flash.
