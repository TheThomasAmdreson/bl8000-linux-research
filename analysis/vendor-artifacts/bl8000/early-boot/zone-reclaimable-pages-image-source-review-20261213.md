# Factory `zone_reclaimable_pages()` Image/source review

## Identity and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS names `zone_reclaimable_pages` at
`0xffffff80083aa01c`; this is the exact Ghidra body entry. The read-only
Ghidra 12.2 export
`zone-reclaimable-pages-ghidra-evidence-20261213.json` retains the full raw
instruction body (`0xffffff80083aa01c..0xffffff80083aa1c8`), pseudocode and
five incoming references (four calls and one data reference). The computed or
unrecorded-reference caveat still applies. No standalone data table is needed
for this bounded helper comparison.

## Checked factory behavior

The body reads the zone counters at offsets `+0x5d8` and `+0x5e0`, then walks
the populated zone range using the global zone-count bound and sums signed
per-zone deltas at `zone + 0x40 + 0x54/+0x55`. It clamps each aggregate at
zero before adding. It then tests the global swap-page count; only when this
value is positive does it read the counters at `+0x5c8` and `+0x5d0` and sum
the per-zone deltas at `zone + 0x40 + 0x52/+0x53`, again clamping aggregates
at zero. The result is the sum of those file and, conditionally, anon
reclaimable totals.

The preceding saved caller export identifies the state accessor call as
`zone_page_state_snapshot(zone, item)`. Within this function the four counter
indices and zone-structure offsets follow the same `NR_ZONE_INACTIVE_FILE`,
`NR_ZONE_ACTIVE_FILE`, `NR_ZONE_INACTIVE_ANON`, and `NR_ZONE_ACTIVE_ANON`
ordering as the source. The factory body also preserves the source's
file-always / anon-if-swap branch and aggregate nonnegative clamp.

## Active-source comparison and disposition

The behavior maps to active `mm/vmscan.c:319–333` in
`sources/linux-4.19.191-stock-reconstruction`: snapshot inactive+active file
pages; if `get_nr_swap_pages() > 0`, add inactive+active anon pages; return
the sum. The looped per-zone deltas are the compiled form of
`zone_page_state_snapshot()`, and the aggregate clamps implement the source
helper's nonnegative snapshot semantics. This is a bounded semantic match;
no confirmed discrepancy or source patch was found.

This closes only this helper body. `__alloc_pages_nodemask()` reclaim/slowpath
and the overall allocator checklist row remain Partial. The export does not
establish runtime swap availability, reclaim progress, or any attempt-#103
state. No build, test, config generation, device action, boot, or flash was
performed.
