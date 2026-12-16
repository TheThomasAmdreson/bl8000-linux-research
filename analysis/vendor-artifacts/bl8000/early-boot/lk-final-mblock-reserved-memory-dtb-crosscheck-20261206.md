# LK final mblock reservations vs final Linux DT — 2026-12-06

## Capture identity

This is one same-run comparison for the 2026-11-25 boot. The capture README
identifies image `build/usb-probe-powerkey/bl8000-usb-probe.img` (SHA-256
`3d97c3a2df2c73372937d7450826c026dc87fc8d852148991f785abc594cf8fd`) as the
factory Linux 4.19.191+ kernel and factory DTB with an external Alpine
initramfs. The compared final DTB is
`diagnostics/alpine-stock-20261125/live.dtb`, SHA-256
`335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`; the LK
log and DTB were captured in that same boot.

## DRAM range decoded from the final DT

Root and `/reserved-memory` use two address cells and two size cells. Thus the
live `/memory/reg` cells `<0x00 0x40000000 0x03 0x00>` mean base
`0x40000000`, size `0x300000000` = **12 GiB**, ending at `0x340000000`. The
base+overlay candidate has `<0x00 0x40000000 0x00 0x3e605000>` instead: about
998 MiB. This is a material LK-time fixup; the candidate DT is not the final
memory input to Linux.

The final LK memory report lists mblocks through index 26, with the highest
range at `0x1c0000000` of size `0x17fffe000`, ending at `0x33fffe000`; the
reserved final 8 KiB at `0x33fffe000..0x33ffffff` are the second DRAM-rank
control reservation below the 12-GiB limit. This agrees with the live RAM
extent and its two high-address DRAM-controller reserved ranges. It does not
mean every byte in `/memory/reg` is available to the page allocator: the
mblock holes and fixed reservations are accounted for separately.

## Exact fixed-reservation join

The final `/reserved-memory` node has 44 children: 32 with `reg`, 11 with
size-based `size`, and one empty `zone-movable-cma-memory` placeholder. The
final LK log contains 32 indexed records `mblock_reserve-R[0]` through
`mblock_reserve-R[31]`. A full parsed comparison found **32/32 exact matches**
on `(base,size)` between those LK records and the final DT's `reg` children;
there are no LK-only or DT-only fixed ranges.

| LK index | LK name | Final DT child | Base | Size |
|---:|---|---|---:|---:|
| 0 | `dramc-rk0` | `mblock-1-dramc-rk0` | `0x1bfffe000` | `0x2000` |
| 1 | `dramc-rk1` | `mblock-2-dramc-rk1` | `0x33fffe000` | `0x2000` |
| 2 | `emi_mbist_buf` | `mblock-3-emi_mbist_buf` | `0x7ffff000` | `0x1000` |
| 3 | `gz` | `mblock-4-gz` | `0x7f600000` | `0x800000` |
| 4 | `gz-log` | `mblock-5-gz-log` | `0x7f400000` | `0x41000` |
| 5 | `log_store` | `mblock-6-log_store` | `0x7ffbf000` | `0x40000` |
| 6 | `atf-reserved` | `mblock-7-atf-reserved` | `0x48c00000` | `0x200000` |
| 7 | `atf-ramdump-reserved` | `mblock-8-atf-ramdump-reserved` | `0xbff80000` | `0x80000` |
| 8 | `atf-log-reserved` | `mblock-9-atf-log-reserved` | `0xbfe00000` | `0x40000` |
| 9 | `tee-secmem` | `mblock-10-tee-secmem` | `0x7f000000` | `0x400000` |
| 10 | `SSPM-reserved` | `mblock-11-SSPM-reserved` | `0x7feb0000` | `0x100000` |
| 11 | `tee-reserved` | `mblock-12-tee-reserved` | `0xfc000000` | `0x4000000` |
| 12 | `MCUPM-reserved` | `mblock-13-MCUPM-reserved` | `0x7f500000` | `0x100000` |
| 13 | `PICACHU` | `mblock-14-PICACHU` | `0xbfd00000` | `0x80000` |
| 14 | `aee_debug_kinfo` | `mblock-15-aee_debug_kinfo` | `0x48080000` | `0x10000` |
| 15 | `pstore` | `mblock-16-pstore` | `0x48090000` | `0xe0000` |
| 16 | `minirdump` | `mblock-17-minirdump` | `0x48170000` | `0x10000` |
| 17 | `framebuffer` | `mblock-18-framebuffer` | `0x7d150000` | `0x1eb0000` |
| 18 | `vpu_binary` | `mblock-19-vpu_binary` | `0xb88d0000` | `0x1030000` |
| 19 | `SPM-reserved` | `mblock-20-SPM-reserved` | `0x77ff0000` | `0x10000` |
| 20 | `SCP-reserved` | `mblock-21-SCP-reserved` | `0xb8400000` | `0x400000` |
| 21 | `ccci_tag_mem` | `mblock-22-ccci_tag_mem` | `0xbff70000` | `0x10000` |
| 22 | `md_mem_usage` | `mblock-23-md_mem_usage` | `0xdc000000` | `0x2010000` |
| 23 | `md_mem_usage` | `mblock-24-md_mem_usage` | `0xde0f0000` | `0x10000` |
| 24 | `md_mem_usage` | `mblock-25-md_mem_usage` | `0xdf000000` | `0xf0000` |
| 25 | `md_mem_usage` | `mblock-26-md_mem_usage` | `0xe0000000` | `0x79b0000` |
| 26 | `md_mem_usage` | `mblock-27-md_mem_usage` | `0xf7180000` | `0x2180000` |
| 27 | `drdi_memory` | `mblock-28-drdi_memory` | `0xde010000` | `0xe0000` |
| 28 | `ap_md_nc_smem` | `mblock-29-ap_md_nc_smem` | `0x8e000000` | `0x1d0000` |
| 29 | `ap_md_c_smem` | `mblock-30-ap_md_c_smem` | `0x8a000000` | `0x2960000` |
| 30 | `mediatek,reserve-memory-adsp` | `mblock-31-mediatek,reserve-memory-adsp` | `0x7a000000` | `0xa20000` |
| 31 | `DPM-reserved` | `mblock-32-DPM-reserved` | `0xfbe70000` | `0x190000` |

The pstore-related entries also match LK's same-run `RAM_CONSOLE` line:
`aee_debug_kinfo = 0x48080000/0x10000`, `pstore = 0x48090000/0xe0000`, and
`minirdump = 0x48170000/0x10000`. LK's finalized mblock-reserve list repeats
those same three values at indices 14–16.

## Remaining size-based nodes and handoff limits

The eleven `size`-based children ask Linux's reserved-memory allocator for
regions rather than giving LK-fixed addresses: DRAM-rank dummy-read regions
(`0x1000` each), `ssmr-reserved-cma_memory` (`0xc000000`),
`reserve-memory-mcupm_share` (`0x610000`), `ion-carveout-heap` (`0xc000`),
`consys-reserve-memory` (`0x780000`), SCP share (`0x320000`), SSPM share
(`0x510000`), ADSP share (`0x880000`), Wi-Fi (`0xf20000`), and GPS
(`0x100000`). Their final allocation addresses are not encoded in these
size-only nodes; consumers or kernel allocation logs are needed to identify
the chosen bases. The empty zone-movable-CMA child is not one of these
size-based reservations.

This closes same-run provenance for the live 12-GiB memory extent, the 32
LK-fixed `/reserved-memory/reg` ranges, and the pstore areas in the 2026-11-25
factory-kernel test boot. It does not prove that the exact same boot image,
memory population, or final FDT was used in attempt #103; it does not recover
the base addresses chosen for the eleven size allocations; and it is not a
complete numeric memblock/page-allocator map. The separate 2026-11-30 Android
`/proc/iomem` capture remains corroboration only, not part of this same-run
join. No build, test, reboot, or flash was performed.
