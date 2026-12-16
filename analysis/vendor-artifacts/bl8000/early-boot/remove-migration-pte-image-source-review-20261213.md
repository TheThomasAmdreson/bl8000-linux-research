# Factory `remove_migration_pte()` callback — Image/source review (2026-12-13)

## Binary and saved evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory captured config SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
- Exact factory KALLSYMS identity:
  `remove_migration_pte$6311d717071270ab9821324202a3f988` at
  `0xffffff80083f2b9c` (Image offset `0x372b9c`), body through
  `0xffffff80083f2d6b`.
- Ghidra 12.2 saved project was used with `-readOnly -noanalysis`. Because the
  project had no existing function definition at this KALLSYMS-confirmed
  address, a transient entry was defined for decompilation; the analyzer
  reported discarding all changes to the read-only Image.
- Pseudocode/raw export:
  `remove-migration-pte-stock-export-20261213.txt`, SHA-256
  `687a981c4b4fce452c8b05c4dfd7c7ab2877a21f9334a07daf676665dceee584`.
- Incoming refs:
  `remove-migration-pte-stock-xrefs-20261213.tsv`, SHA-256
  `a8c7256fa2b98176e7f32f20752c8698c564ebaae4ac5763929691961e0cba1b`;
  Ghidra reports a CFI jump thunk at `0xffffff800925a424` and one data ref.
  The thunk's inspected instruction branches to this body. The migration
  caller's walk-control callback pointer is set to that thunk.
- KALLSYMS decode/nearest-symbol record:
  `remove-migration-pte-kallsyms-lookup-20261213.txt`, SHA-256
  `6372dc3742376c2c4adbb9fc3805f82a027d12c0f1963f83cf8c6e5afd9f6467`.
- Exact helper-symbol lookups:
  `remove-migration-pte-helper-kallsyms-lookups-20261213.txt`, SHA-256
  `d986e2802c46b65707a40fe46adf2445ed8bd0a4319e57f5a375e504626cdf08`.

## Caller and checked source path

The preceding inline `remove_migration_ptes(old, new, false)` setup chooses
`new` as the page traversed after successful migration and `old` on failure;
it sets `rmap_walk_control.arg = old`, installs the `remove_migration_pte`
callback thunk, and calls the exact factory `rmap_walk()` at
`0xffffff80083dca64`. The bounded caller and walker dispatch are recorded in
`migration-unmap-and-pte-restore-caller-image-source-review-20261213.md` and
`rmap-walk-dispatch-image-source-review-20261212.md`.

The callback's factory parameters map to the active signature
`remove_migration_pte(page, vma, addr, old)` in
`sources/linux-4.19.191-stock-reconstruction/mm/migrate.c:203–287`:

1. It initializes `page_vma_mapped_walk` with the old page, current VMA and
   address, and flags `3` (`PVMW_SYNC | PVMW_MIGRATION`), then loops while
   `page_vma_mapped_walk()` finds a matching migration entry. Factory
   KALLSYMS resolves that helper to `0xffffff80083db348`; its ordinary
   4-KiB path is separately checked in
   `page-vma-mapped-walk-image-source-review-20261212.md`.
2. With the captured `CONFIG_KSM=n`, the source's PageKsm special case is
   disabled. Factory computes the replacement PFN as destination page PFN
   plus the old page index's offset within the VMA, matching
   `page - old->index + linear_page_index(vma, addr)` for the ordinary page
   path.
3. It increments the replacement page reference, constructs a PTE using the
   VMA protection, clears young/accessed state, preserves the migration entry's
   soft-dirty state, and restores write permission for a write migration
   entry when the VMA permits it. The source operations are
   `get_page()`, `pte_mkold(mk_pte(...))`, `pte_swp_soft_dirty()` /
   `pte_mksoft_dirty()`, `is_write_migration_entry()` and `maybe_mkwrite()`.
4. It installs the PTE, selects anon versus file rmap accounting, handles the
   locked-VMA mlock transition, applies the page mlock correction and finishes
   the PTE update path. Factory KALLSYMS resolves the rmap/lock helpers to
   `do_page_add_anon_rmap`, `page_add_file_rmap`, `mlock_vma_page`,
   `clear_page_mlock`, and `__sync_icache_dcache`. On arm64,
   `set_pte_at()` performs the required executable-page cache sync; the
   ordinary `update_mmu_cache()` body is empty.
5. The callback returns true after the walk, matching the source return.

The checked ordinary-page callback behavior matches active source at bounded
control-flow/operation scope. No source discrepancy or patch was indicated.

## Limits

This review covers the callback and its ordinary 4-KiB migration-PTE path; it
does not establish any runtime PTE, migration success or page/VMA state. The
captured config has `CONFIG_KSM=n`, `CONFIG_TRANSPARENT_HUGEPAGE=n` and
`CONFIG_DEBUG_VM=n`; conclusions do not claim KSM, huge-PMD, debug-VM,
hugetlb or device-private/public branches. The subordinate callback helpers
are symbol-resolved and some have separate reviews, but their full bodies,
page-table locking details, TLB execution and all architecture alternatives
are not closed here. No compiled-object parity, build, generated config, test
or device operation is claimed.
