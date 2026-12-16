# Factory `free_unref_page_list()` batched handoff — Image/source review

## Binary and saved evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS identity: `free_unref_page_list` at
  `0xffffff8008397858` (Image offset `0x317858`), body through
  `0xffffff8008397a33`. The exact symbol is retained in
  `shrink-page-list-stock-kallsyms-targets-20261212.txt` and the symbol
  neighbor index.
- Read-only Ghidra export:
  `free-unref-page-list-ghidra-evidence-20261213.json`, SHA-256
  `a988327756b89c23b2e3bf8d9ba7d7e6ae8232ef63cc5fc87b0234c96e9732a2`.
  It contains 119 instructions, pseudocode and five incoming references;
  computed/unrecorded refs are not excluded.
- Active `mm/page_alloc.c` SHA-256:
  `e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`.
  Factory Image config SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.

## Checked batch path

Factory `FUN_ffffff80083a66f0`, mapped by arguments/body to `release_pages()`,
passes its staged zero-ref free list to `free_unref_page_list()` at
`0xffffff80083a6a2c`. The target body matches active
`mm/page_alloc.c:2879–2913`:

1. Walk the intrusive page list safely, derive each PFN, call factory
   `free_unref_page_prepare()` at `0xffffff800839753c`, unlink pages for which
   prepare declines, and store the PFN in the page-private slot for the
   commit pass.
2. Save DAIF and mask IRQs. In a second safe list walk, retrieve and clear the
   saved private PFN, emit `trace_mm_page_free_batched(page)`, then call
   factory `free_unref_page_commit()` at `0xffffff800839775c`.
3. After each `SWAP_CLUSTER_MAX` (32) pages, restore the saved interrupt state
   and mask IRQs again; restore the final state on exit, including the empty
   list path.

The prepare helper's selected order-zero path and the commit helper's PCP
enqueue/free behavior were already compared in
`free-unref-page-order0-image-source-review-20261212.md`. This wrapper's
list removal, PFN staging, trace-before-commit order, 32-page IRQ batching and
final restore match the active source at bounded scope. No source discrepancy
or patch was found.

## Limits

This closes the list wrapper and its handoff through previously checked
prepare/commit helpers. It does not close all tracepoint registrations,
`free_unref_page_commit()`'s lower PCP bulk/buddy helpers beyond their separate
bounded reports, compound/device-page release alternatives, or allocator and
reclaim as a whole. No runtime page-list content or free result is inferred.
No build, test, config generation, device action, boot, or flash was performed.
