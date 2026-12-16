# Factory `compaction_suitable()` Image/source review — 2026-12-12

## Identity and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `compaction_suitable()` to VA
`0xffffff80083c67a4` (Image offset `0x3467a4`), with body ending at
`0xffffff80083c696b`. The saved Ghidra 12.2 project was queried once using
`-readOnly -noanalysis`; no Image import or project analysis was run. Raw
instructions and pseudocode are in `compaction-suitable-stock-export-20261212.txt`
(SHA-256 `735bb0b392d29adbff1884c7fb111d8040f05af7cfdec05d1eba3e35dc1138a5`);
incoming references are in `compaction-suitable-stock-xrefs-20261212.tsv`
(SHA-256 `49fe95ea54e8a5fe11d3236be23972352bb9cbaa6277c58fd763de8f6c4e545a`).
There are five direct call references from `do_try_to_free_pages`,
`shrink_node`, `wakeup_kcompactd`, `compact_zone`, and `kcompactd`, plus one
data reference without a containing function.

## Checked branch and source correspondence

Factory `compact_zone()` calls this helper at `0xffffff80083c7b3c` before
scanner setup. The helper's result then selects the Image return behavior:
`COMPACT_SKIPPED`/`COMPACT_SUCCESS` return directly; otherwise compaction may
continue. The saved body implements active `mm/compaction.c:1466–1501`:

* Call the inlined `__compaction_suitable()` logic with current free pages.
  The Image directly calls factory `zone_watermark_ok()` at
  `0xffffff8008397d38` and `__zone_watermark_ok()` at
  `0xffffff8008397d58`; these are KALLSYMS-confirmed. The watermark selection,
  alloc flags, classzone reserve and `ALLOC_CMA` order-0 check agree with the
  active helper at `mm/compaction.c:1423–1464`; the detailed low-level
  watermark predicate is separately reviewed in
  `zone-watermark-ok-image-source-review-20261212.md`.
* Only for `COMPACT_CONTINUE` and order above `PAGE_ALLOC_COSTLY_ORDER`, call
  `fragmentation_index()` (`0xffffff80083b9588`) and compare a nonnegative
  result against factory global `sysctl_extfrag_threshold`
  (`0xffffff8009dda348`). The active source maps this to
  `mm/compaction.c:1491–1495`; below-threshold fragmentation becomes
  `COMPACT_NOT_SUITABLE_ZONE`.
* Emit `trace_mm_compaction_suitable(zone, order, ret)`, then normalize
  `COMPACT_NOT_SUITABLE_ZONE` to `COMPACT_SKIPPED`, matching lines 1497–1501.

No source discrepancy was found and no patch was indicated. The Image/source
match is bounded to this helper and the stated direct-callee semantics; it
does not prove runtime watermark/free-page values, fragmentation index,
sysctl value, trace callback registration, or which branch was taken by an
allocation. It does not close `compact_zone()`'s scanner/migration body,
allocator runtime success, compiled-object parity, or Linux virq. Static only;
no build, test, generated config, device operation, boot, or flash.
