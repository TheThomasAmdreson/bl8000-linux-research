# Factory `try_to_compact_pages()` Image/source review — 2026-12-12

## Identity and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `try_to_compact_pages()` to VA `0xffffff80083c6b14`
(Image offset `0x346b14`); its saved Ghidra body ends at `0xffffff80083c6dd7`.
The saved Ghidra 12.2 project was queried once using `-readOnly -noanalysis`;
no Image import or project analysis was performed. The export has the complete
raw listing and pseudocode in `try-to-compact-pages-stock-export-20261212.txt`
(SHA-256 `6d545386d36ab095795758fbd7f0affec1aa910b5aa71baf248eda97d51912bd`).
The Ghidra incoming-reference export is
`try-to-compact-pages-stock-xrefs-20261212.tsv` (SHA-256
`d68892d9f4d53b842471ad3b2e6177f95acfbab254dd06f5ba1bb877f94b3cd3`): one
direct call from `__alloc_pages_direct_compact()` at `0xffffff800839e084` and
one data reference with no containing function.

## Checked branch and active-source correspondence

Factory `__alloc_pages_direct_compact()` passes
`(gfp_mask, order, alloc_flags, &ac, 2, &compact_result)` on the selected call
edge. In the active enum, priority value 2 is `COMPACT_PRIO_ASYNC`. The body
implements the active `mm/compaction.c:1750–1816` path:

* If `__GFP_IO` is absent, return `COMPACT_SKIPPED`; otherwise dispatch the
  `mm_compaction_try_to_compact_pages` trace event.
* Walk the allocation context's zonelist from its first usable zone, using
  `__next_zones_zonelist()` where the zone bound requires it. This agrees with
  the separately reviewed helper and factory `CONFIG_NUMA=n` branch.
* For priorities greater than `MIN_COMPACT_PRIORITY`, skip zones whose
  compaction is deferred and retain the maximum result. Otherwise prepare the
  `compact_control` arguments and invoke `compact_zone_order()`.
* Update the aggregate result. On `COMPACT_SUCCESS`, call
  `compaction_defer_reset(zone, order, false)` and stop. For non-async
  priorities, defer after `COMPACT_COMPLETE` or `COMPACT_PARTIAL_SKIPPED`.
  Async compaction stops on `need_resched()`; any priority stops on a fatal
  signal. The enum values and source conditions agree with
  `include/linux/compaction.h` and the loop at `mm/compaction.c:1771–1812`.

The Image's direct-callee body `compact_zone_order()` and its compaction
internals are not included in this function-level closure. The async priority
argument is a static call-site fact, not proof that the call executes or that
the Image reaches any particular zone/status at runtime.

## Result and limits

The reviewed function's input gate, event edge, zonelist loop, deferred-zone
skip, control construction/call, result aggregation, defer/reset and stop
conditions match the active source at bounded semantic scope. No source
discrepancy or patch was indicated. The raw Image uses CFI/trace callback
dispatch; callback registration and execution are not claimed. Full compaction
callee parity, allocator outcome, object-byte parity and Linux virq remain
open. No build, test, generated config, device operation, boot or flash was
performed.
