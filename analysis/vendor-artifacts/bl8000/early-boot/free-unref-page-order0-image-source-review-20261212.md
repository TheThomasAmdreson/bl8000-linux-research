# Factory order-zero page release into PCP — Image/source review — 2026-12-12

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `free_unref_page_prepare()` to
`0xffffff800839753c` and `free_unref_page_commit()` to
`0xffffff800839775c`. The full prepare body is in
`init-on-free-page-path-stock-export-20261212.txt`; commit was exported in one
Ghidra 12.2 read-only/no-analysis pass to
`free-unref-page-commit-ghidra-export-20261212.{json,s,c}` with 13 incoming
refs in `free-unref-page-commit-ghidra-xrefs-20261212.tsv`. The selected
order-zero cleanup reaches these helpers through `__free_pages()` →
`free_the_page()` → `free_unref_page()`. The retained wrapper export at
`free-unref-page-image-export-20261211.txt` calls prepare at
`0xffffff8008397510`, disables local IRQs, calls commit at
`0xffffff8008397524`, then restores the saved DAIF value. This matches the
active `free_unref_page()` IRQ-save/restore sequence.

Captured factory config SHA-256:
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`;
relevant settings are `MEMCG=y`, `MEMCG_KMEM=y`, `TRACEPOINTS=y`,
`DEBUG_VM=n`, `PAGE_OWNER=n`, `PAGE_POISONING=n`, `DEBUG_PAGEALLOC=n`, and
`KASAN=n`. Active source hashes: `mm/page_alloc.c`
`e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`;
`include/trace/events/kmem.h`
`13829b0d4fb7d39c40052cd9dec889ea76a3aea1e970cda126266f30c9e64001`.

## Checked prepare branch

The saved Image body matches the selected zero-order `free_pages_prepare()` /
`free_pcp_prepare()` composition at bounded scope:

- The `mm_page_free(page, 0)` tracepoint is dispatched only behind its trace
  state; the active event prototype and argument order are in
  `include/trace/events/kmem.h:151–171`.
- The mapping flag bits are cleared when present, then the memcg kmem key and
  page flag gate `memcg_kmem_uncharge(page, 0)`, matching
  `mm/page_alloc.c:1073–1117` and the selected `free_pages_prepare()` path.
- The factory `init_on_free` key selects the page clear; the surrounding
  factory-config-disabled owner/debug/poison/KASAN helpers do not add active
  calls for this captured configuration. The selected pageblock migratetype
  is stored for the PCP path, matching `free_unref_page_prepare()` at
  `mm/page_alloc.c:2815–2824`.

## Checked commit branch

Factory `free_unref_page_commit()` at `0xffffff800839775c` increments the
`PGFREE` event, sends `MIGRATE_ISOLATE` pages directly to `free_one_page()`
with order 0, maps other non-PCP migratetypes (including HIGHATOMIC) to
`MIGRATE_MOVABLE`, links the page onto the selected per-CPU PCP list, increments
`pcp->count`, and calls `free_pcppages_bulk()` with `pcp->batch` once the
high-water threshold is reached. This matches active
`mm/page_alloc.c:2827–2856` at bounded control-flow/data-flow scope. The helper
targets `free_one_page()` and `free_pcppages_bulk()` are KALLSYMS-confirmed at
`0xffffff800839c3d4` and `0xffffff800839c87c`; their bodies are separate
audit items.

No confirmed source discrepancy was found; no source patch was made.

## Limits and next edge

This closes the order-zero prepare and PCP enqueue choice used by the
allocator's page-release tail. `free_pcppages_bulk()`'s batch extraction and
buddy release are compared in
`free-pcppages-bulk-image-source-review-20261212.md`. The higher-order
`__free_pages_ok()` path for this failed-charge cleanup is subsequently
compared in `free-pages-ok-higher-order-image-source-review-20261212.md`.
Runtime per-CPU counts, `put_page_testzero()` outcome, trace callback
registration, and wider allocator behavior remain open. Allocator and overall
boot audit remain open. No build, test, generated config, device operation,
boot or flash was performed.
