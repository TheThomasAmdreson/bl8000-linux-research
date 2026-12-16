# Factory `putback_lru_page()` migration-success edge — Image/source review

## Binary and saved evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Active source hashes: `mm/vmscan.c`
  `00f1dbde5a98fbcb40c567f611ce40b28e678306af8872f9d892a06a20d4bb13`,
  `mm/swap.c`
  `b6e7ff46e91d8fcd553f22ad4ff95a5da0ab8d7ce8bac215993045312e5e2f85`,
  `include/linux/mm.h`
  `909092211f4787b1d8d235f377b5cd8d463f17004b2479ee5f75bc859f11fc1a`.
- Captured factory config SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`;
  `CONFIG_DEBUG_VM` and `CONFIG_ZONE_DEVICE` are unset for the compared
  ordinary-page path.
- Factory KALLSYMS identity: `putback_lru_page` at
  `0xffffff80083aab60`, body `0xffffff80083aab60..0xffffff80083aabaf`.
- Read-only Ghidra 12.2 export:
  `putback-lru-page-ghidra-evidence-20261213.json`, SHA-256
  `82745fce0e43a514c9a7f519179925492df6285e6f2ddea6810cb48abff1b67b`.
  It contains 20 instructions, pseudocode and eight incoming references
  (seven calls and one data reference); computed or unrecorded refs are not
  excluded.
- The first call at `0xffffff80083aab70` reaches Ghidra auto-named
  `FUN_ffffff80083a4fac`, whose 123-instruction body is exported separately
  in `lru-cache-add-helper-ghidra-evidence-20261213.json`. Its per-CPU
  pagevec/refcount/flush behavior maps to source `__lru_cache_add()`; no
  standalone factory KALLSYMS identity is claimed for this helper.
- The inline final decrement calls exact factory KALLSYMS
  `__ll_sc_atomic_sub_return` at `0xffffff800864e0f0`; zero reaches exact
  `__put_page` at `0xffffff80083a425c`.

## Checked branch

The caller `__unmap_and_move()` reaches this helper only on migration success
for an LRU page. The factory body then:

1. Calls the pagevec helper with the page. That helper takes the per-CPU
   `lru_add_pvec`, acquires the extra page reference, appends the page, and
   drains the vector when full or when the page is compound.
2. Selects the compound head using the low tag bit in `page->compound_head`,
   atomically drops the isolated-page reference at page `+0x34`, and calls
   `__put_page(head)` only when the decrement reaches zero.

The active-source correspondence is `mm/vmscan.c:998–1002` for
`putback_lru_page()` (`lru_cache_add(page); put_page(page)`),
`mm/swap.c:399–410,437–442` for the pagevec enqueue, and
`include/linux/mm.h:949–964` for compound-head/refcount release. With the
captured config's `CONFIG_DEBUG_VM=n` and `CONFIG_ZONE_DEVICE` disabled, the
factory wrapper's omitted debug checks and ordinary-page `put_page()` branch
match the selected source configuration. No mismatch or source patch was
found.

## Limits

This verifies the migration-success LRU putback and reference-drop edge. The
captured pagevec drain, callback, lruvec selection and ordinary-page
`release_pages()` path were subsequently compared in
`pagevec-lru-add-callback-image-source-review-20261213.md`,
`mem-cgroup-page-lruvec-image-source-review-20261213.md`, and
`migration-lru-pagevec-drain-release-pages-image-source-review-20261213.md`.
Lower list/stat/free helpers and any runtime migration/refcount result remain
outside scope. The enclosing allocator and reclaim checklist row remains
Partial. No build, test, config generation, device operation, boot, or flash
was performed.
