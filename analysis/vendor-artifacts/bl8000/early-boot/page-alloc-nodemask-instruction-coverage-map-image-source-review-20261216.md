# Factory `__alloc_pages_nodemask()` instruction coverage map

Date: 2026-12-16  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Factory symbol: `__alloc_pages_nodemask`, VA `0xffffff800839815c`, Image offset `0x31715c`  
Active source: `mm/page_alloc.c:4445–4502`, plus the focused source locations cited below.

## Inventory and method

Started from the retained Ghidra 12.2 export rather than reopening/reanalyzing
the Image. The export JSON SHA-256 is
`f17b5934ce24bdb2c60652ba9c7cbd0593ee65e07d5b0f8acbbb5aa1052efe78`; it has
1,021 decoded instructions, 99 incoming function references, raw listing and
pseudocode. Its five Ghidra body ranges are:

| Ghidra body range (inclusive) | Exported instructions | Coverage note |
|---|---:|---|
| `0xffffff800839815c–0xffffff80083983cf` | 157 | Entry validation/context, first freelist attempt, success/trace return and part of the warning edge. Reviewed in the entry, zonelist and success-tail reports. |
| `0xffffff80083983d4–0xffffff800839906b` | 806 | Inlined slowpath, compaction/reclaim/retry/OOM policy. Numerous focused windows below are compared; not every instruction has yet been mapped one-by-one to source. |
| `0xffffff8008399074–0xffffff8008399077` | 1 | `BRK #0x800` warning site in the NOFAIL costly-order path. |
| `0xffffff800839907c–0xffffff8008399147` | 51 | Shared page-return, final no-page/warning and retry logic. Focused reports cover the success and final OOM/NOFAIL slices. |
| `0xffffff800839914c–0xffffff8008399163` | 6 | Epilogue inputs and return; the preceding branch is decoded separately below. |

Exact instruction-count check: 157 + 806 + 1 + 51 + 6 = 1,021. There are
five gaps in those Function body ranges. All five are now decoded from bytes
of the same hashed factory Image and retained in
`page-alloc-nodemask-unowned-instruction-gaps-20261216.s`. LLVM MC 23.1.7 was
used only as an AArch64 decoder; no Ghidra session or target analysis was
started. This supplies raw instruction evidence, not Ghidra-owned body/xref
evidence for the gaps.

## Previously reviewed source windows

This is a map of focused comparisons, not a claim that their union covers
every instruction in the 1,021-instruction body.

| Image slice / edge | Active-source comparison and evidence |
|---|---|
| `0x8398188–0x8398268`, first miss at `0x8398270`, adjusted freelist attempt `0x8398618`, compaction gate/call through `0x839867c` | Entry validation, allocation context, first retry and direct-compaction call shape: `page-alloc-nodemask-entry-image-source-review-20261212.md`; active `mm/page_alloc.c:4445–4490`. |
| Initial zoneref path `0x8398244–0x83983c0` | NULL/non-NULL nodemask wrapper and `__next_zones_zonelist()` branch: addendum in the entry report; active inline helpers in `include/linux/mmzone.h:986–1029`. |
| Shared successful return beginning at `0x8398274` | Memory-cgroup charge/free and allocation trace tail: `page-alloc-success-tail-image-source-review-20261212.md`, `memcg-kmem-charge-image-source-review-20261213.md`, and `mm-page-alloc-tracepoint-image-source-review-20261213.md`. |
| Slowpath invalid atomic/reclaim combination `0x8398400–0x8398418` | Warning trap and continuation into atomic-bit clearing: `page-alloc-slowpath-atomic-direct-reclaim-image-source-review-20261213.md`; active `mm/page_alloc.c:4160–4166`. |
| Local slowpath predicates/flags `0x8398410–0x83984c8`, with selected later uses through `0x8398964` | Costly-order, compaction-retry ceiling, costly+NORETRY special case, combined no-retry exit gate, initial `alloc_flags`, and saved GFP-derived inputs match active `mm/page_alloc.c:3638,3698–3740,3930–3965,4149,4160–4166,4222–4244,4294–4302`; see `page-alloc-slowpath-local-predicates-image-source-review-20261216.md`. |
| Initial retry-state setup `0x83986e0–0x839875c` | `compaction_retries=0`, `no_progress_loops=0`, default priority or async priority after the costly+NORETRY branch, then the `__GFP_KSWAPD_RECLAIM` retry-loop gate match active `mm/page_alloc.c:3914–3926,4168–4171,4222–4244`; see `page-alloc-slowpath-retry-state-init-image-source-review-20261216.md`. The subsequent wake helper and reserve path are already separately covered. |
| Retry-cookie / initial alloc flags / first zoneref / first slowpath freelist attempt `0x83984cc–0x839861c` (with the RT/in-interrupt arm at `0x8398714–0x8398728`) | `page-alloc-slowpath-initial-retry-setup-image-source-review-20261216.md`; active `read_mems_allowed_begin()`, `gfp_to_alloc_flags()`, `first_zones_zonelist()`, and the first `retry_cpuset` freelist attempt. The adjacent kswapd helper body is separately reviewed. |
| Direct reclaim/retry around `0x83988c8–0x8398958` and reclaim call/return | PSI/task-state bracketing and post-reclaim freelist/high-atomic/drain/compaction retry: `page-alloc-direct-reclaim-psi-image-source-review-20261212.md`, `page-alloc-direct-reclaim-progress-retry-image-source-review-20261212.md`, and `allocator-reclaim-retry-to-oom-sequence-image-source-review-20261213.md`. |
| Post-reclaim direct-compaction and reclaim retry `0x8398958–0x8398dac` | The progress counter/high-atomic threshold, per-zone watermark/congestion scan, and `should_compact_retry()` are covered by `page-alloc-direct-reclaim-progress-retry-image-source-review-20261212.md`, `page-alloc-reclaim-watermark-retry-image-source-review-20261212.md`, and `compaction-zonelist-suitable-image-source-review-20261212.md`; connected ordering is in `allocator-reclaim-retry-to-oom-sequence-image-source-review-20261213.md`. |
| Watermark/congestion retry and OOM-control entry | `page-alloc-reclaim-watermark-retry-image-source-review-20261212.md` and `page-alloc-oom-entry-retry-image-source-review-20261212.md`; active slowpath/reclaim source. |
| Retry reserve flags/nodemask reset/freelist/direct-reclaim gate `0x83987f4–0x8398888` | `page-alloc-retry-reserve-flags-and-direct-reclaim-gate-image-source-review-20261216.md`; active `__gfp_pfmemalloc_flags()` and `retry:` source. The adjacent kswapd wake loop is separately reviewed. |
| Retry-label kswapd gate and inline per-node dispatch loop `0x839875c–0x83987f8` | `page-alloc-retry-wake-all-kswapds-image-source-review-20261216.md`; `__GFP_KSWAPD_RECLAIM` gate, nodemask-aware zone walk, duplicate-`zone_pgdat` suppression, and call arguments to `wakeup_kswapd()` match active `wake_all_kswapds()` plus the retry label. Callee behavior is covered in `wakeup-kswapd-image-source-review-20261214.md`. |
| Optional cpuset pressure gate before reclaim `0x839888c–0x8398898` | `page-alloc-cpuset-memory-pressure-gate-image-source-review-20261216.md`; raw ADRP/LDR bytes resolve to KALLSYMS `cpuset_memory_pressure_enabled`, followed by the matching active-header conditional helper macro. |
| OOM through common final no-page path `0x8398ea0–0x8399160` | OOM result, cpuset recheck, NOFAIL retry/fallback, warnings and return: `page-alloc-oom-victim-retry-and-nofail-image-source-review-20261212.md`, with gates in `page-alloc-oom-guards-image-source-review-20261212.md` and `page-alloc-cpuset-retry-image-source-review-20261212.md`. |
| Costly-order `NORETRY` result | `page-alloc-noretry-compaction-result-image-source-review-20261212.md`; Image direct-compaction result and retry/no-page decision compared with the active slowpath. |

Other focused reports cover freelist/PCP, page preparation, compaction and
migration helpers called from or composed into this allocation path. Those
callee reports do not by themselves establish instruction-by-instruction
coverage of this caller.

## Decoded Ghidra body gaps and pseudocode placeholders

The saved pseudocode renders four of these addresses as
`SoftwareBreakpoint(0x800, address)` placeholders. The bytes show that these
are continuation instructions after actual `BRK` sites, not the `BRK`
instructions themselves. The fifth gap (`0x8399070`) is the conditional
branch between the comparison and the costly-order `BRK`.

| VA / Image offset | Bytes and decoded instruction | Control-flow interpretation | Source relation / limit |
|---|---|---|---|
| `0xffffff80083983d0` / `0x3183d0` | `eb ff ff 17`: `b 0xffffff800839837c` | Continuation after the `BRK` at `0x83983cc`; if execution resumes after that trap, it rejoins the common NULL return/stack-check path. | Implements the out-of-range order warning continuation at `mm/page_alloc.c:4453–4460`; the branch itself is not a second warning. Runtime trap/resume behavior is unknown. |
| `0xffffff800839906c` / `0x31906c` | `7f 12 00 71`: `cmp w19, #4` | Continuation after `BRK` at `0x8399068`; compares order against `PAGE_ALLOC_COSTLY_ORDER + 1`. | Corresponds to the `order > PAGE_ALLOC_COSTLY_ORDER` warning at `mm/page_alloc.c:4367–4372`; no runtime warning is inferred. |
| `0xffffff8008399070` / `0x319070` | `83 fc ff 54`: `b.lo 0xffffff8008399000` | If order is below 4, skips the costly-order warning trap and continues to the NOFAIL fallback attempt. | Same source gate as above; branch semantics are checked against active threshold 3. |
| `0xffffff8008399078` / `0x319078` | `e2 ff ff 17`: `b 0xffffff8008399000` | Continuation after costly-order `BRK` at `0x8399074`; joins the NOFAIL fallback attempt. | `__alloc_pages_cpuset_fallback(..., ALLOC_HARDER, ...)` begins in this compiled path; active source `mm/page_alloc.c:4374–4385`. |
| `0xffffff8008399148` / `0x319148` | `b2 fc ff 17`: `b 0xffffff8008398410` | Continuation after atomic/direct-reclaim `BRK` at `0x8399144`; rejoins the code that clears `__GFP_ATOMIC`. | Already decoded and compared in `page-alloc-slowpath-atomic-direct-reclaim-image-source-review-20261213.md`; this report reuses that evidence rather than reopening it. |

The direct incoming branches visible in the retained raw listing are:
`0x8398ff4 → 0x8399068` for the `PF_MEMALLOC` warning site,
`0x8398ffc → 0x8399074` for costly order, and fall-through into
`0x8399000` when the unsigned order comparison is below 4. Branches after
the two `BRK`s are conditional continuations; they do not prove the warning
trap returns on hardware.

## Evidence status and remaining coverage

- **Raw instructions:** complete for all 1,021 Ghidra-owned instructions;
  the five excluded continuation/gap instructions now have Image-byte
  decodes. The exact byte evidence and decoder output are in the adjacent
  `.s` file.
- **Pseudocode:** retained for the Ghidra function, but warning-site
  placeholders are decompiler artifacts; exact continuation control flow is
  now supplied by the raw-byte supplement.
- **Xrefs:** the function export has 99 incoming references. It does not
  provide a separately queried xref inventory for each gap address; such
  per-address xrefs were not required to resolve these straight-line
  continuation branches. No claim is made that arbitrary computed references
  are absent.
- **Tables:** no new table is required for these gaps. The order threshold is
  corroborated by active `PAGE_ALLOC_COSTLY_ORDER=3`; other allocation flag
  values are documented in the focused reports.
- **Source parity:** the gap instructions are consistent with the active
  entry guard and NOFAIL warning/fallback source. No confirmed mismatch was
  found, so no kernel source edit is justified.
- **Not closed:** complete per-instruction source mapping across all five body
  ranges; all inline helper/data-layout provenance; source/config/compiler
  object parity; allocator/GIC runtime outcome. The allocator/GIC checklist
  row remains Partial.

The earlier RESUME proposals to revisit `0x839887c–0x8398c04`,
`0x8398418–0x83984c8`, and retry-loop setup/state around
`0x8398744–0x83987f4` are superseded by the focused reports cited above,
including the retry-label kswapd dispatch report. These bounded updates do
not claim every instruction in the full function is mapped. The next coverage
pass must compare the remaining unreviewed slowpath windows against active
`mm/page_alloc.c`, using the full retained Image export and the current
coverage map; request a missing Ghidra facet only when a specific branch
cannot be resolved from saved evidence. Static audit only; no build, test,
generated config, device access, boot, or flash.
