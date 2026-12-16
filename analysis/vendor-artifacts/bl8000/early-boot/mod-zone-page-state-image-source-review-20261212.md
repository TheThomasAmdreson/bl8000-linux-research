# Factory `__mod_zone_page_state()` — Image/source review — 2026-12-12

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `__mod_zone_page_state()` to
`0xffffff80083b816c`; body ends `0xffffff80083b81eb` (32 instructions).
One Ghidra 12.2 pass against the saved project used
`-readOnly -noanalysis`; no analysis or program changes were requested. The
JSON, raw instruction, pseudocode and 45 incoming references are saved in
`mod-zone-page-state-ghidra-export-20261212.{json,s,c}` and
`mod-zone-page-state-ghidra-export-20261212-xrefs.tsv`. The function references
no function-specific data table. Helper identity is in
`mod-zone-page-state-kallsyms-lookup-20261212.txt`.

Captured factory config:
`diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
Relevant values: `SMP=y`, `CMA=y`, `ZSMALLOC=y`, `ZRAM=y`, and
`MEMORY_ISOLATION=y`. With `ZSMALLOC=y`, the active enum layout assigns
`NR_FREE_PAGES=0` and `NR_FREE_CMA_PAGES=12`.

Active source hashes at review:

- `mm/vmstat.c`: `189507e18062b34660894d30f1653ba83f3f0b7bbda2a146fbeabf585c89af48`
- `include/linux/vmstat.h`: `0b942952f933e4d052b0085276cea22a9a4e1417b0573d7c52fb1fa93cc7381a`
- `include/linux/mmzone.h`: `e9ab664372d7c48f16b5b9d92621663cde3b37bbbd4d0cc571eae1a88fd1e6ee`

## Checked branch

The selected factory callers in `free_one_page()` pass `NR_FREE_PAGES` and a
page delta of `1 << order`; the CMA branch additionally passes
`NR_FREE_CMA_PAGES`. The Image has call arguments `item=0`, optional
`item=0x0c`, and `delta=1 << order`. This corresponds to the active
`__mod_zone_freepage_state()` wrapper at `mm/page_alloc.c:863` and
`include/linux/vmstat.h:379–384`.

Factory `__mod_zone_page_state(zone, item, delta)` implements the active SMP
path at `mm/vmstat.c:315–329`:

1. Select the current CPU's signed per-zone differential for `item`, and add
   `delta` to its existing value.
2. Read the current CPU's `stat_threshold`. If the new differential is above
   the threshold or below its negative, atomically fold it into both
   `zone->vm_stat[item]` and the global `vm_zone_stat[item]`, then reset the
   local differential to zero.
3. Store the resulting differential back to the current CPU's per-zone slot.

The factory body has the matching per-CPU address calculation, signed
threshold comparison, two calls to exact KALLSYMS target
`__ll_sc_atomic64_add()` at `0xffffff800864e4a8`, zero-on-fold branch and final
per-CPU byte write. This matches the `__this_cpu_read/write` and inline
`zone_page_state_add()` composition in active `mm/vmstat.c` and
`include/linux/vmstat.h` at bounded control/data-flow scope.

## Confirmed defconfig correction

The captured factory config enables `ZSMALLOC` and `ZRAM`. The active
`bl8000_initramfs_defconfig` had neither option; active `mm/Kconfig` declares
`ZSMALLOC` with `default n` and no `select ZSMALLOC` exists, while
`drivers/block/zram/Kconfig` declares `ZRAM` with `default n` and a dependency
on `ZSMALLOC`. Leaving those options out would place `NR_FREE_CMA_PAGES` at
index 11 in the active enum instead of the factory index 12 and would omit
factory ZRAM support. Added only `CONFIG_ZSMALLOC=y` and `CONFIG_ZRAM=y` next
to `CONFIG_BLOCK=y` in `arch/arm64/configs/bl8000_initramfs_defconfig`.
No generated `.config`, build or test was run.

## Limits

No discrepancy was found in the function body itself. This review does not
close the internals of the atomic primitive, runtime CPU threshold/differential
values, counter consumers, or all other callers of `__mod_zone_page_state()`.
It does not establish compiled-object parity. Broader allocator and
boot-loading closure remain open. No device operation, boot or flash was
performed; attempt #103 runtime details are not a closure criterion.
