# Factory `__pagevec_lru_add_fn()` callback — Image/source review

## Binary and saved evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS identity from the retained symbol-neighbor index:
  `__pagevec_lru_add_fn$6963ffd0204f453e4f9c8c2ed5d1c959` at
  `0xffffff80083a6ae8` (Image offset `0x3a6ae8`); body ends at
  `0xffffff80083a6e4b`. Symbol mapping is retained in
  `cpu-isolation-xref-function-index-20261206.txt`.
- Read-only Ghidra export:
  `pagevec-lru-move-fn-ghidra-evidence-20261213.json`, SHA-256
  `acb2d95f59063c6d15c9fa2fa8c3d8cc5fbe35edcab1a9d0561707b0856d4663`.
  It contains 217 raw instructions, pseudocode, and two incoming references:
  a CFI jump thunk at `0xffffff800925bbb0` plus one data reference. These are
  ReferenceManager results only; computed/unrecorded refs are not excluded.
- The call chain is `putback_lru_page()` → the per-CPU pagevec helper at
  `0xffffff80083a4fac` → CFI thunk `0xffffff800925bbb0` → this callback.
  The caller passes `(page, lruvec, NULL)`; the third argument is unused by
  this callback.
- Active `mm/swap.c` SHA-256:
  `b6e7ff46e91d8fcd553f22ad4ff95a5da0ab8d7ce8bac215993045312e5e2f85`.

## Checked callback behavior

The factory body first clears and records the page's prior unevictable bit,
sets `PG_lru`, and executes a full memory barrier. The `VM_BUG_ON_PAGE(PageLRU)`
check is absent for captured `CONFIG_DEBUG_VM=n`. It then branches on
`page_evictable(page)`:

- Evictable: derive the active/inactive and anon/file LRU from page state,
  update the matching `lruvec` reclaim counters, and count an unevictable
  rescue if the old bit was set.
- Not evictable: choose `LRU_UNEVICTABLE`, clear active, set unevictable, and
  count an unevictable cull only if the page was not already marked.

Both branches then add the page to the selected LRU list and emit the LRU
insertion trace callback. This is the behavior of active
`mm/swap.c:866–923` (`__pagevec_lru_add_fn`) after the compiler expands the
page-flag, list and trace helpers. The captured config has
`CONFIG_DEBUG_VM` unset; the checked callback contains the source's ordinary
LRU and unevictable selection. No confirmed source discrepancy or patch was
found.

## Limits and next step

This closes the callback's LRU classification/accounting and insertion branch
at bounded scope. The caller's pagevec lock, `release_pages()` ordinary-page
path and reset sequence were subsequently compared in
`migration-lru-pagevec-drain-release-pages-image-source-review-20261213.md`;
that follow-up supersedes those parts of the earlier open boundary. Lower
list/stat/free helpers, tracepoint runtime, and the enclosing allocator/reclaim
row remain open. No runtime page state or migration outcome is inferred. No
build, test, config generation, device action, boot, or flash was performed.
