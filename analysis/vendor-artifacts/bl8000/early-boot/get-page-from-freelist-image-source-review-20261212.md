# Factory `get_page_from_freelist()` Image/source review — 2026-12-12

## Identity and saved evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

Factory KALLSYMS resolves `0xffffff8008399164` to
`get_page_from_freelist`; Ghidra names the function
`FUN_ffffff8008399164`. Its body ranges are
`0xffffff8008399164..0xffffff800839a0bf` and
`0xffffff800839a0c4..0xffffff800839a3a3` in the saved read-only project
`bl8000-vendor-4.19-corrected.gpr` (Ghidra 12.2). The query used
`-readOnly -noanalysis`; there was no Image import or project write.

Saved evidence:

* `get-page-from-freelist-stock-export-20261212.txt` — pseudocode and complete
  instruction listing; SHA-256
  `ffa26bb171ea2c01b1c6e46be2c0db9e1554225c8e460ec8b9254b34c154fa83`.
* `get-page-from-freelist-stock-xrefs-20261212.tsv` — 12 incoming references;
  SHA-256
  `8fcc31a49f7dec1145b45bcad756a1d1c3fd6763fd51f3f8a22ca17df28d2010`.
* `get-page-from-freelist-targets-lookup-20261212.txt` — selected exact
  KALLSYMS names for the function's direct call targets.

The incoming references include first and slowpath calls from
`__alloc_pages_nodemask` at `0xffffff8008398268` and `0xffffff8008398618`,
additional calls in that allocator at `0xffffff8008398874`,
`0xffffff800839890c`, `0xffffff8008398938`, `0xffffff8008398e1c`,
`0xffffff8008398f0c`, `0xffffff8008398f90`, `0xffffff8008399010`, and
`0xffffff8008399028`, plus the direct-compaction caller at
`0xffffff800839e140`. One additional xref comes from data at
`0xffffff8009294850` without a containing function.

## Compared source path and branches

Active source: `mm/page_alloc.c:3282–3370`,
`zone_watermark_fast()` at `mm/page_alloc.c:3208–3233`,
`__zone_watermark_ok()` at `mm/page_alloc.c:3117–3178`, and the called
`rmqueue()`/`prep_new_page()` paths elsewhere in `mm/page_alloc.c`.

The factory body has arguments corresponding to GFP mask, order, allocation
flags, and allocation context. At bounded control-flow scope, the saved Image
and active source agree on:

1. Empty zonelist returns null; otherwise scan from the preferred zoneref.
2. The cpuset restriction is conditional on the allocation flag and runtime
   cpuset enable state; the factory direct helper is
   `__cpuset_node_allowed` at `0xffffff80083094e0`.
3. With spread-dirty-pages enabled, repeated nodes are skipped and
   `node_dirty_ok` at `0xffffff800839e9fc` gates the node.
4. The selected watermark is checked first. The factory body reaches
   `__zone_watermark_ok` at `0xffffff8008397d58` for the detailed check.
5. On a watermark miss, the source-matched decision sequence covers deferred
   zone growth, `ALLOC_NO_WATERMARKS`, node-reclaim eligibility and reclaim
   result handling before either skipping or retrying the current zone.
6. The current zone then enters the `rmqueue()` path; a returned page is
   prepared, and high-order `ALLOC_HARDER` allocations take the
   high-atomic-reservation branch. The Image's inlined allocator contains
   additional CMA, PCP, fallback, page validation, statistics and
   initialization details; this review does not close each of those helpers.
7. Zone traversal advances through the KALLSYMS-resolved
   `__next_zones_zonelist` at `0xffffff80083b7bf8`; exhausting the list returns
   null.

The previous `__alloc_pages_nodemask()` report already establishes that its
first call at `0xffffff8008398268` passes the prepared allocation mask, order,
flags and allocation context. This review closes that call's callee at the
outer zone-selection and failure-policy level, not the allocator's runtime
result.

## Disposition and limits

No confirmed discrepancy was found in the checked outer flow, so no source
patch was made. The Image body is heavily optimized/inlined: the full
`rmqueue()` internals, page preparation, page checks, memory tagging/poisoning
and indirect callback paths still require separate bounded comparisons where
they affect boot-critical allocation. The factory config artifact's
provenance limitations also mean this review does not infer a runtime cpuset,
dirty-limit, deferred-page, CMA, or node-reclaim outcome. No compiled-object
parity is claimed.

No build, test, config generation, device access, boot, or flash was performed.
