# Factory allocator slowpath atomic/direct-reclaim sanity gate

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `__alloc_pages_nodemask`, VA `0xffffff800839815c`; the
slowpath is inlined.  
Checked Image branch: `0xffffff8008398400..0xffffff8008398418`, diagnostic
target `0xffffff8008399144`, continuation at `0xffffff8008399148`.

## Factory behavior

After the first `get_page_from_freelist()` miss and
`current_gfp_context()` processing, the Image masks the slowpath GFP value
with `0x280000` and compares for equality. In the active flag definitions this
is `__GFP_ATOMIC | __GFP_DIRECT_RECLAIM`. If both are set, it branches to
`brk #0x800` at `0xffffff8008399144`; the following Image word at
`0xffffff8008399148` is `0x17fffcb2`, decoded as an AArch64 branch to
`0xffffff8008398410`. That continuation clears GFP bit `0x80000`
(`__GFP_ATOMIC`) from the slowpath mask before continuing.

The saved Ghidra function export's body ranges omit the single instruction at
`0xffffff8008399148`, so that branch was decoded from the hashed Image bytes
and retained in `page-alloc-slowpath-atomic-direct-reclaim-warning-gap-20261213.s`.
The rest of the surrounding instructions already exist in
`page-alloc-nodemask-stock-disassembly-20261212.s`.

## Active-source comparison

This matches active `__alloc_pages_slowpath()` at
`mm/page_alloc.c:4160–4166`: `WARN_ON_ONCE((gfp_mask & (__GFP_ATOMIC |
__GFP_DIRECT_RECLAIM)) == (__GFP_ATOMIC | __GFP_DIRECT_RECLAIM))`, followed by
`gfp_mask &= ~__GFP_ATOMIC`. The factory diagnostic trap branch rejoins the
mask-clear continuation, preserving the source order. The BL8000 GIC root
radix allocation uses `GFP_KERNEL`; this review establishes static handling of
the invalid combined-flags case but does not claim that it occurs for that
allocation or on any boot.

No source discrepancy was found and no source patch was made. This closes only
the allocator sanity-warning gate; slowpath/reclaim and allocation runtime
outcomes remain outside this branch review. Static only; no build, test,
generated config, device action, boot or flash.
