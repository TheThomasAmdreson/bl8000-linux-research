# Factory allocator retry-loop kswapd wake dispatch

Date: 2026-12-16. Static audit only.

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Exact factory caller is `__alloc_pages_nodemask` at VA
`0xffffff800839815c`, Image offset `0x31715c`. The checked retry-loop slice is
`0xffffff800839875c–0xffffff80083987f8`. Exact raw evidence is the retained
`page-alloc-nodemask-stock-disassembly-20261212.s`; full Ghidra-owned caller
export is `page-alloc-nodemask-image-export-20261212.json` (SHA-256
`f17b5934ce24bdb2c60652ba9c7cbd0593ee65e07d5b0f8acbbb5aa1052efe78`). No new
Ghidra export was needed.

## Checked factory branch

The saved AArch64 listing implements the `retry:` prefix:

1. At `0x839875c`, `tbz w26, #22, 0x83987f4` skips the wake walk unless
   `__GFP_KSWAPD_RECLAIM` is set. This is the retry-label gate at
   `mm/page_alloc.c:4250–4253`.
2. With the bit set, the inline loop walks the eligible zonelist. The
   NULL-nodemask route advances through zonerefs directly; the non-NULL route
   calls factory `__next_zones_zonelist` at `0xffffff80083b7bf8` to apply the
   zone/nodemask bounds. It skips zones whose `zone_pgdat` equals the previous
   zone's pgdat, so each node is dispatched once.
3. For each first zone on a node, the call at `0x83987a0` passes the zone,
   original GFP mask, allocation order and high-zone index to exact factory
   `wakeup_kswapd` at `0xffffff80083ad9e4`. The loop then records that
   `zone_pgdat` and advances. Empty/exhausted traversal reaches `0x83987f4`.
4. At `0x83987f4`, execution resumes with
   `__gfp_pfmemalloc_flags(gfp_mask)`, the next retry-stage operation.

The direct caller/helper behavior is cross-referenced by
`wakeup-kswapd-image-source-review-20261214.md`, which records the same two
factory call sites and checks the callee. The exact helper
`__next_zones_zonelist()` has its own source comparison in
`next-zones-zonelist-image-source-review-20261212.md`.

## Active-source comparison

Active `mm/page_alloc.c` defines `wake_all_kswapds()` at lines 3914–3927 with
the same zone-zonelist iteration, `last_pgdat` duplicate suppression and
`wakeup_kswapd(zone, gfp_mask, order, high_zoneidx)` call. At the retry label
the source calls it only when `gfp_mask & __GFP_KSWAPD_RECLAIM` is nonzero,
before reserve-flag selection and the retry freelist attempt. The caller's
inlined machine loop and the active helper/call site agree at this bounded
control-flow and argument scope. No source discrepancy or patch was found.

## Limits

This verifies the retry-loop dispatch logic only. It does not show that the
allocator reaches this retry, that the GFP bit is set at runtime, that any
zone is eligible, that kswapd is asleep or wakes, or that reclaim produces a
page. It does not close the remaining instruction-by-instruction gaps in the
full 1,021-instruction caller, object/layout parity, or the allocator/GIC
runtime outcome. No build, test, config generation, device access, boot, or
flash was performed.
