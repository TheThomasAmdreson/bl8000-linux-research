# Factory `__zone_watermark_ok()` Image/source review — 2026-12-12

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

Factory KALLSYMS resolves `__zone_watermark_ok` to
`0xffffff8008397d58` (Image offset `0x317d58`, under saved VA base
`0xffffff8008080000`). The saved Ghidra function body is
`0xffffff8008397d58..0xffffff8008397e6f`. The saved Ghidra project
`bl8000-vendor-4.19-corrected` was queried with `-readOnly -noanalysis`; no
Image import or project write occurred.

* `zone-watermark-ok-stock-export-20261212.txt` — pseudocode and complete
  instruction listing; SHA-256
  `4ec35f1c0c16f391465004114624cda46ddba578d9e75ca872ca8764c3e36a33`.
* `zone-watermark-ok-stock-xrefs-20261212.tsv` — six incoming references (five
  code calls and one data reference); SHA-256
  `f3f56ba7d91439ae9c5004994d9dee4fb14f778edd81fab8791e3692e4b1257a`.
* KALLSYMS maps the caller entries to `__alloc_pages_nodemask`
  (`0xffffff800839815c`), `get_page_from_freelist`
  (`0xffffff8008399164`), `compaction_suitable`
  (`0xffffff80083c67a4`), and `compaction_zonelist_suitable`
  (`0xffffff80083c696c`). Another incoming call is from the wrapper at
  `0xffffff8008397d38`; the data reference at `0xffffff8009294828` is not
  assigned to a containing function by this export.

## Factory arguments and checked branches

Factory register/dataflow and the Image call sites correspond to
`(struct zone *z, order, mark, classzone_idx, alloc_flags, free_pages)`, the
active signature in `mm/page_alloc.c:3140–3217`.

The saved instructions and pseudocode confirm this order:

1. Subtract `(1 << order) - 1` from `free_pages`.
2. `ALLOC_HIGH` reduces the watermark by half.
3. If neither `ALLOC_HARDER` nor `ALLOC_OOM` is set, subtract the zone's
   high-atomic reserve. Otherwise reduce the watermark by one quarter for
   ordinary `ALLOC_HARDER`, or one half for `ALLOC_OOM`.
4. If `ALLOC_CMA` is absent, exclude nonnegative free-CMA pages from the free
   count. The Image explicitly clamps a negative counter to zero before
   subtraction; this is consistent with the `CONFIG_SMP` clamp in the active
   `zone_page_state()` accessor. This instruction-level observation does not
   establish the provenance of any archived config.
5. Compare against `min + lowmem_reserve[classzone_idx]`; equality fails.
   An order-0 request passing this check succeeds immediately.
6. For a higher-order request, scan free areas from the requested order to
   `MAX_ORDER`, requiring a nonempty area and then a nonempty eligible list:
   PCP migratetypes, CMA when `ALLOC_CMA` is set, or HIGHATOMIC when the
   allocation is harder.

These branches match the active helper at bounded source-semantic scope,
including the compiled CMA-accounting path and signed-counter clamp. No
confirmed source discrepancy was found; no source patch was made.

## Limits and next edge

This closes only the watermark predicate. It does not establish which branch
was taken at runtime, the allocator's final result, compiled-object parity, or
the Image's full config provenance. The surrounding
`get_page_from_freelist()` path still enters unresolved allocator refill and
page-preparation logic.

The next direct edge from the saved freelist export is
`get_populated_pcp_list()` at `0xffffff800839d168`; two callsites are
`0xffffff800839932c` and `0xffffff8008399340`. Its retained export shows a
large factory body with PCP refill, free-area/fallback, pageblock, buddy-split,
counter and validation paths. The same-named Xiaomi and old BL8000 comparison
sources have a small wrapper, while the active reconstruction source splits
related behavior across `__rmqueue_pcplist()`, `rmqueue_bulk()`, `__rmqueue()`
and `__rmqueue_fallback()`. These are candidate source correspondences, not
proof of parity or grounds to transplant the Xiaomi body. That composition
must be compared against the factory instructions before editing.

No build, test, config generation, device access, boot, or flash was performed.
