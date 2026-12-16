# Factory allocator OOM guards and no-fail reserve fallback

## Artifact identity and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory function: inlined slowpath in `__alloc_pages_nodemask`,
`0xffffff800839815c`. The checked instructions and pseudocode are retained in
`page-alloc-nodemask-stock-disassembly-20261212.s` and
`page-alloc-nodemask-stock-pseudocode-20261212.c`. KALLSYMS lookups:
`page-alloc-oom-guard-targets-stock-20261212.txt` identifies
`gfp_allowed_mask` at `0xffffff8009d73870` and `out_of_memory()` at
`0xffffff8008393f68`.

Factory config SHA-256:
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`;
`CONFIG_ZONE_DMA32=y`, `CONFIG_ZONE_DMA` unset. Thus `ZONE_DMA32` is index 0
and `ZONE_NORMAL` index 1 in the active enum.

## Guard sequence and call arguments

After the high-watermark freelist retry, the Image skips OOM if any of these
conditions holds: the task has `PF_DUMPCORE` (`0x200`); order is greater than
3; `__GFP_RETRY_MAYFAIL` (`0x400`) is set; the effective high-zone index is
below `ZONE_NORMAL`; storage is suspended (the factory checks that both
`__GFP_IO` and `__GFP_FS` remain enabled in `gfp_allowed_mask`); or
`__GFP_THISNODE` (`0x40000`) is set. With the captured zone configuration,
the Image's high-zone check for index 0 is equivalent to
`ac->high_zoneidx < ZONE_NORMAL`.

The eligible branch calls `out_of_memory(&oc)` at
`0xffffff8008398ea4`. If OOM reports progress, the Image records progress and
enters the follow-up retry path. If it reports no progress but
`__GFP_NOFAIL` (`0x800`) is set, the Image emits the `brk #0x800` warning site
at `0xffffff8008398ef8`, then applies the no-fail reserve fallback. The
fallback tries `get_page_from_freelist()` with flags `0x44` first (no
watermarks plus cpuset) and `0x4` second (no watermarks without cpuset), at
`0xffffff8008398f0c` and `0xffffff8008398f90` respectively.

## Active-source comparison

These gates map to active `__alloc_pages_may_oom()` at
`mm/page_alloc.c:3584–3627`: coredump, costly order, retry-may-fail, low
zone, `pm_suspended_storage()`, and this-node checks precede
`out_of_memory()`. The suspended-storage test is equivalent to the Image's
`gfp_allowed_mask & (__GFP_IO | __GFP_FS)` test. The no-fail warning plus
reserve fallback maps to `WARN_ON_ONCE(gfp_mask & __GFP_NOFAIL)` and
`__alloc_pages_cpuset_fallback()`; its two freelist attempts match flags
`ALLOC_NO_WATERMARKS | ALLOC_CPUSET` (`0x44`) followed by
`ALLOC_NO_WATERMARKS` (`0x4`). No source correction was indicated.

## Limits and next step

This closes the listed OOM guard order, call gate, progress/no-fail decision,
and reserve fallback arguments at bounded source-semantic scope. The body of
`out_of_memory()`, its memcg/global selection and kill/result behavior,
post-contention memcg handling, OOM-victim retry, final failure and the rest of
`__alloc_pages_nodemask()` remain open. No runtime OOM result is inferred; no
build, test, config generation, device access, boot, flash, or #103 attribution
was used.

Next follow the factory `out_of_memory()` call into its bounded selection and
return path, then return to the allocator's final no-page/no-fail branches.
