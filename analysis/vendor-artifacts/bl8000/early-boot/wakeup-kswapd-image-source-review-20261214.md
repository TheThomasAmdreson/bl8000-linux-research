# Factory `wakeup_kswapd()` bounded Image/source review — 2026-12-14

## Scope and evidence

This is a static comparison of the factory BL8000 Image and the active
`sources/linux-4.19.191-stock-reconstruction` tree. It does not use attempt
#103 as a source-parity gate and does not establish runtime allocation state.

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact factory KALLSYMS symbol: `wakeup_kswapd`, VA
  `0xffffff80083ad9e4`, Image offset `0x00bad9e4`.
- Ghidra body range: `0xffffff80083ad9e4..0xffffff80083adc17`; 141
  instructions, three incoming references. The retained read-only/no-analysis
  export is split into raw listing, pseudocode, and xrefs below.
- Caller: exact factory `__alloc_pages_nodemask` at
  `0xffffff800839815c`; its retained full raw/pseudocode/xref export is from
  the same Image. The two calls into this helper are at
  `0xffffff8008398580` and `0xffffff80083987a0`.
- KALLSYMS lookups also identify `__cpuset_node_allowed` at
  `0xffffff80083094e0`, `zone_watermark_ok_safe` at
  `0xffffff8008397e70`, `wakeup_kcompactd` at `0xffffff80083c6ed0`, and
  `__wake_up_common_lock.llvm.12675618627796287255` at
  `0xffffff800828bc68`.

## Checked factory branch

The caller's two sites are in the allocation slowpath/retry flow. The
`wake_all_kswapds()` helper is gated by `___GFP_KSWAPD_RECLAIM` (bit 22,
`0x400000`), walks the selected zonelist, and calls the helper once when the
walk reaches a different `zone_pgdat`, passing `(zone, gfp_mask, order,
high_zoneidx)`. In `wakeup_kswapd`, the checked body:

1. Returns for an unmanaged zone or a disallowed cpuset zone.
2. Loads `zone->zone_pgdat`, raises `kswapd_classzone_idx` when unset/lower
   than the request, and raises `kswapd_order` when it is below `order`.
3. Returns if the kswapd wait queue is empty.
4. If the classzone is valid and `kswapd_failures < MAX_RECLAIM_RETRIES`
   (`16` in the observed body), scans zones through that classzone, skips
   unmanaged zones, and checks `zone_watermark_ok_safe(zone, order, mark,
   classzone_idx)`. A balanced node, or exhausted retries, takes the
   balanced/hopeless branch.
5. On that branch, calls `wakeup_kcompactd()` only when
   `__GFP_DIRECT_RECLAIM` is clear, then returns. Otherwise it dispatches the
   `mm_vmscan_wakeup_kswapd` trace callbacks and wakes the wait queue through
   `__wake_up_common_lock` with the interruptible wake arguments shown in the
   pseudocode.

## Active source comparison

The caller and helper correspond to `wake_all_kswapds()` and
`wakeup_kswapd()` in `mm/page_alloc.c:3914–3926` and `mm/vmscan.c:3825–3867`.
The source has the same managed-zone/cpuset gates, pgdat state updates,
waitqueue check, retry/balance decision, conditional kcompactd wake, trace
dispatch, and waitqueue wake. The captured source definitions in
`include/linux/gfp.h:40–41,195–197` identify the two masks as
`___GFP_DIRECT_RECLAIM=0x200000` and `___GFP_KSWAPD_RECLAIM=0x400000`.
The selected `zone_watermark_ok_safe()` implementation has a separate bounded
comparison in `zone-watermark-ok-image-source-review-20261212.md`.

No confirmed discrepancy was found in this slice; no source patch was made.

## Hashes

Factory evidence:

- `wakeup-kswapd-image-evidence-20261214.json`:
  `7b9f5e3d8788cadde7ef3f2bb192690db419fb8e4f6573436293aa06c0d5a489`
- `wakeup-kswapd-image-evidence-20261214.s`:
  `7ceeee212712f4794cd74229fc8a1dac5277785634f8982089069b17803d032e`
- `wakeup-kswapd-image-evidence-20261214.c`:
  `df84ed8580930b119f340eb1801bb1e66cb261279b94be4dfcb7d9285794ed4f`
- `wakeup-kswapd-image-evidence-20261214-xrefs.tsv`:
  `5caf17b8f229441c25c4e438e4b99bb580ee4d64032f221fe4a1d457e8a4392d`
- `wakeup-kswapd-kallsyms-lookup-20261214.txt`:
  `52262e297f67bf1d67b61be549a12e385bd4070c3b903add8e5d9f42b8dcc088`
- Caller `page-alloc-nodemask-stock-disassembly-20261212.s`:
  `f2e14a75835be8b0e763b57f7c31975dbc84ebd2cd738211b3ce7c425f1af70b`
- Caller `page-alloc-nodemask-stock-pseudocode-20261212.c`:
  `aa3264c657c9c208c70c5a8ca64e8ca648db03be6edeeb1b10997d01773aff61`
- Caller `page-alloc-nodemask-stock-xrefs-20261212.tsv`:
  `11d978044d921ae9893011211155cb46503cc04540cbdfc2d1edcdd3b7f95683`

Active-source files:

- `mm/page_alloc.c`: `e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`
- `mm/vmscan.c`: `00f1dbde5a98fbcb40c567f611ce40b28e678306af8872f9d892a06a20d4bb13`
- `include/linux/gfp.h`:
  `2ecd03d575e90a89a5c9781fd250be7a38b2a98c63cbd343b0cf46a9df4c2108`

## Limits

This closes only the compared source/control-flow slice. It does not prove
that either callsite executes on a particular boot, that a kswapd waitqueue is
active, which branch the device takes, whether reclaim frees memory, or whether
the Image and reconstructed source produce identical machine code/layout.
Allocator/reclaim closure and the broader IRQ/GIC allocation route remain
Partial in checklist row 845. No build, test, config generation, device access,
boot, or flash was performed.
