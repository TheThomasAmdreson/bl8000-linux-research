# Reserved-memory inventory in retained live stock DTB

Date: 2026-12-01  
Input: `diagnostics/hardware/device-tree-live.dtb`; SHA-256 `44f29a20fca188932955bf6db6ec6699462e32cd5aaf40ea0cc809b2f254d854`; FDT totalsize 254206 bytes.  
This is the retained live Android DT snapshot, not the exact #103 final FDT and not the same capture as `android-stock-boot-20261130`. Values below are evidence for this snapshot only. Decoded with pylibfdt using the node’s two address cells and two size cells; fixed `reg` ends are inclusive. Dynamic nodes are intentionally not assigned physical addresses here because allocation depends on runtime memblock state and scan order.

`/reserved-memory` children: 44; with `reg` or `size`: 43; fixed `reg`: 32; dynamic `size`: 11.

| Node | Description | no-map | compatible |
|---|---|---:|---|
| `mblock-32-DPM-reserved` | 0xfbe70000–0xfbffffff (size 0x190000) | yes | `mediatek,DPM-reserved` |
| `mblock-31-mediatek,reserve-memory-adsp` | 0x7a000000–0x7aa1ffff (size 0xa20000) | yes | `mediatek,mediatek,reserve-memory-adsp` |
| `mblock-30-ap_md_c_smem` | 0x8a000000–0x8c95ffff (size 0x2960000) | yes | `mediatek,ap_md_c_smem` |
| `mblock-29-ap_md_nc_smem` | 0x8e000000–0x8e1cffff (size 0x1d0000) | yes | `mediatek,ap_md_nc_smem` |
| `mblock-28-drdi_memory` | 0xde010000–0xde0effff (size 0xe0000) | no | `mediatek,drdi_memory` |
| `mblock-27-md_mem_usage` | 0xf7180000–0xf92fffff (size 0x2180000) | yes | `mediatek,md_mem_usage` |
| `mblock-26-md_mem_usage` | 0xe0000000–0xe79affff (size 0x79b0000) | yes | `mediatek,md_mem_usage` |
| `mblock-25-md_mem_usage` | 0xdf000000–0xdf0effff (size 0xf0000) | yes | `mediatek,md_mem_usage` |
| `mblock-24-md_mem_usage` | 0xde0f0000–0xde0fffff (size 0x10000) | yes | `mediatek,md_mem_usage` |
| `mblock-23-md_mem_usage` | 0xdc000000–0xde00ffff (size 0x2010000) | yes | `mediatek,md_mem_usage` |
| `mblock-22-ccci_tag_mem` | 0xbff70000–0xbff7ffff (size 0x10000) | yes | `mediatek,ccci_tag_mem` |
| `mblock-21-SCP-reserved` | 0xb8400000–0xb87fffff (size 0x400000) | yes | `mediatek,SCP-reserved` |
| `mblock-20-SPM-reserved` | 0x77ff0000–0x77ffffff (size 0x10000) | yes | `mediatek,SPM-reserved` |
| `mblock-19-vpu_binary` | 0xb88d0000–0xb98fffff (size 0x1030000) | yes | `mediatek,vpu_binary` |
| `mblock-18-framebuffer` | 0x7d150000–0x7effffff (size 0x1eb0000) | no | `mediatek,framebuffer` |
| `mblock-17-minirdump` | 0x48170000–0x4817ffff (size 0x10000) | yes | `mediatek,minirdump` |
| `mblock-16-pstore` | 0x48090000–0x4816ffff (size 0xe0000) | yes | `mediatek,pstore` |
| `mblock-15-aee_debug_kinfo` | 0x48080000–0x4808ffff (size 0x10000) | yes | `mediatek,aee_debug_kinfo` |
| `mblock-14-PICACHU` | 0xbfd00000–0xbfd7ffff (size 0x80000) | yes | `mediatek,PICACHU` |
| `mblock-13-MCUPM-reserved` | 0x7f500000–0x7f5fffff (size 0x100000) | yes | `mediatek,MCUPM-reserved` |
| `mblock-12-tee-reserved` | 0xfc000000–0xffffffff (size 0x4000000) | yes | `mediatek,tee-reserved` |
| `mblock-11-SSPM-reserved` | 0x7feb0000–0x7ffaffff (size 0x100000) | yes | `mediatek,SSPM-reserved` |
| `mblock-10-tee-secmem` | 0x7f000000–0x7f3fffff (size 0x400000) | yes | `mediatek,tee-secmem` |
| `mblock-9-atf-log-reserved` | 0xbfe00000–0xbfe3ffff (size 0x40000) | yes | `mediatek,atf-log-reserved` |
| `mblock-8-atf-ramdump-reserved` | 0xbff80000–0xbfffffff (size 0x80000) | yes | `mediatek,atf-ramdump-reserved` |
| `mblock-7-atf-reserved` | 0x48c00000–0x48dfffff (size 0x200000) | yes | `mediatek,atf-reserved` |
| `mblock-6-log_store` | 0x7ffbf000–0x7fffefff (size 0x40000) | no | `mediatek,log_store` |
| `mblock-5-gz-log` | 0x7f400000–0x7f440fff (size 0x41000) | no | `mediatek,gz-log` |
| `mblock-4-gz` | 0x7f600000–0x7fdfffff (size 0x800000) | yes | `mediatek,gz` |
| `mblock-3-emi_mbist_buf` | 0x7ffff000–0x7fffffff (size 0x1000) | yes | `mediatek,emi_mbist_buf` |
| `mblock-2-dramc-rk1` | 0x33fffe000–0x33fffffff (size 0x2000) | yes | `mediatek,dramc-rk1` |
| `mblock-1-dramc-rk0` | 0x1bfffe000–0x1bfffffff (size 0x2000) | yes | `mediatek,dramc-rk0` |
| `zone-movable-cma-memory` | — | no | `` |
| `reserve-memory-dram_r1_dummy_read` | size 0x1000, align 0x1000; alloc-ranges 0x1c0000000+0x17fffe000 | no | `reserve-memory-dram_r1_dummy_read` |
| `reserve-memory-dram_r0_dummy_read` | size 0x1000, align 0x1000; alloc-ranges 0x55100000+0x22ef0000 | no | `reserve-memory-dram_r0_dummy_read` |
| `ssmr-reserved-cma_memory` | size 0xc000000, align 0x1000000 | no | `shared-dma-pool` |
| `reserve-memory-mcupm_share` | size 0x610000, align 0x10000; alloc-ranges 0x40000000+0x60000000 | yes | `mediatek,reserve-memory-mcupm_share` |
| `ion-carveout-heap` | size 0xc000, align 0x1000; alloc-ranges 0x40000000+0x80000000 | yes | `mediatek,ion-carveout-heap` |
| `consys-reserve-memory` | size 0x780000, align 0x100000; alloc-ranges 0x50000000+0x40000000 | yes | `mediatek,consys-reserve-memory` |
| `reserve-memory-scp_share` | size 0x320000, align 0x1000000; alloc-ranges 0x50000000+0x40000000 | yes | `mediatek,reserve-memory-scp_share` |
| `reserve-memory-sspm_share` | size 0x510000, align 0x10000; alloc-ranges 0x40000000+0x60000000 | yes | `mediatek,reserve-memory-sspm_share` |
| `reserve-memory-adsp_share` | size 0x880000, align 0x10000; alloc-ranges 0x40000000+0x40000000 | yes | `mediatek,reserve-memory-adsp_share` |
| `wifi-reserve-memory` | size 0xf20000, align 0x1000000; alloc-ranges 0x40000000+0x80000000 | yes | `shared-dma-pool` |
| `gps-reserve-memory` | size 0x100000, align 0x100000; alloc-ranges 0x40000000+0x80000000 | yes | `mediatek,gps-reserve-memory` |

## Interpretation boundary

- The 32 fixed `mblock-*` entries document `reg` extents; `no-map` presence and compatible strings are included because they affect the reserved-memory callbacks and mapping policy.
- Eleven `size`-based entries have dynamic placement. Their final physical ranges cannot be inferred from this DT alone; `alloc-ranges`, alignment, Linux memblock state, node scan order, and successful device-specific initialization all matter.
- The 43 saveable entries explain the arithmetic behind the 11 overflow messages when compared with a 32-entry candidate table, but the exact #103 final tree remains unproven.
- Do not copy these addresses into the reconstruction DTS as constants. The exact stock Image and #103 handoff FDT are distinct evidence questions.

No source, image, device state, or build output was changed.
