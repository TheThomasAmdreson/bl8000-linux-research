# Factory `compaction_zonelist_suitable()` Image/source review — 2026-12-12

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `compaction_zonelist_suitable` to
`0xffffff80083c696c`; its body ends at `0xffffff80083c6b13`. The saved
Ghidra 12.2 project was queried read-only/no-analysis. Retained artifacts:

- `compaction-zonelist-suitable-ghidra-export-20261212.{json,s,c}`
- `compaction-zonelist-suitable-ghidra-xrefs-20261212.tsv` (two refs: the
  allocator call at `0xffffff8008398c4c` and a data ref)
- `compaction-zonelist-suitable-helper-kallsyms-lookup-20261212.txt`
- `page-alloc-nodemask-stock-disassembly-20261212.s`, covering the inlined
  `should_compact_retry()` decision and retry back edge

The saved factory config enables `CONFIG_COMPACTION`, `CONFIG_SMP`, and
`CONFIG_TRACEPOINTS`; it does not define `CONFIG_NUMA`. The Image also has
`zone_reclaimable_pages()` at `0xffffff80083aa01c` and
`__next_zones_zonelist()` at `0xffffff80083b7bf8`.

## Checked factory branch

In `__alloc_pages_nodemask()` the caller reaches this helper only for a
nonzero order and after direct compaction has made no progress/reclaim has
returned progress. The inlined `should_compact_retry()` branch at
`0xffffff8008398c14..0xffffff8008398dac` checks the compact result. For
withdrawn results (SKIPPED, DEFERRED, PARTIAL_SKIPPED, CONTENDED), it calls
this helper; COMPACT_COMPLETE moves to priority fallback. COMPACT_SUCCESS
increments the retry count. The loop retries on a true result. The branch
shape, `MAX_COMPACT_RETRIES` limit, costly-order reduction, priority fallback
and retry decision agree with active `mm/page_alloc.c:3692–3759` and
`include/linux/compaction.h:110–150`.

At `0xffffff80083c696c`, the factory helper walks the selected zonelist (and
uses `__next_zones_zonelist` when the nodemask/high-zone bound requires it).
For each zone it computes:

`zone_reclaimable_pages(zone) / order + zone_page_state_snapshot(zone, NR_FREE_PAGES)`.

It then calls `zone_watermark_ok()` and `__zone_watermark_ok()` through
`__compaction_suitable()`-equivalent checks. Any zone whose result is not
`COMPACT_SKIPPED` makes the helper return true; exhaustion returns false.
The CPU-delta loop in the Image matches the active SMP implementation of
`zone_page_state_snapshot()` in `include/linux/vmstat.h:208–228`; the
reclaimable-page helper maps to `mm/vmscan.c:322–333`. The suitability and
watermark branches correspond to `mm/compaction.c:1423–1463,1504–1534` and
the previously reviewed `__zone_watermark_ok()` report
`zone-watermark-ok-image-source-review-20261212.md`.

No confirmed source discrepancy was found; no source patch was made.

## Limits and next edge

This closes the Image/source semantics of the zonelist-suitability retry
helper and its visible inlined caller decision at bounded scope. It does not
prove runtime zone counters, allocation success, all slowpath/reclaim helper
parity, compiler object parity, or full allocator closure. The allocator row
remains partial; continue with remaining reclaim/accounting/trace callbacks
then resume the other boot-critical partial rows. No build, test, generated
config, device operation, boot, or flash was performed.
