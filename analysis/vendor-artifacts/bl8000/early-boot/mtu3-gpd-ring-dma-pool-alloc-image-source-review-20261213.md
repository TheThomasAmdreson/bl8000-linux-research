# MTU3 GPD ring → DMA-pool allocation — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Captured factory config SHA-256: `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`

## Exported functions and linkage

The saved Ghidra project was opened read-only with analysis disabled. A single
batch filled missing evidence for both chain nodes:

| Function | VA | Instructions | Recorded incoming refs |
|---|---:|---:|---:|
| `mtu3_gpd_ring_alloc` (KALLSYMS identity) | `0xffffff8008cab200` | 21 | 2 |
| `dma_pool_alloc` (factory body source-mapped) | `0xffffff80083ec430` | 171 | 16 |

Batch JSON `mtu3-gpd-ring-dma-pool-alloc-ghidra-evidence-20261213.json`, SHA-256
`1e0a34aa0ae2593d90c9b69c202528c3cb7ba1ec91f43b4305fc58ffcdcebbb4`. Split
`.s`, `.c`, and xref TSV files are saved alongside it.

Factory `mtu3_gpd_ring_alloc()` calls `dma_pool_alloc()` at
`0xffffff8008cab224` with pool pointer from `mtu+0x90`, flags `0x00488020`,
and the DMA-handle address `ring+0x98`. Under the captured factory config the
flags decode to `GFP_ATOMIC | __GFP_ZERO`. A NULL result returns `-ENOMEM`; on
success the Image sets ring start/enqueue/dequeue to the returned block and
end to block `+0x8f0`. This matches active
`drivers/usb/mtu3/mtu3_qmu.c:132–145` and the corrected 144-entry ring length
(`0x900 / 16`).

## New-pool branch

The prior factory `mtu3_qmu_init()` creates a fresh `QMU_GPD` pool with
element size `0x900`, alignment `0x10`, boundary zero. `dma_pool_create()`
initializes its page list empty. The captured config has
`CONFIG_ARM64_4K_PAGES=y`; active `dma_pool_create()` therefore sets
`pool->allocation = max(0x900, 0x1000) = 0x1000`, and boundary zero becomes
`0x1000`. In the MTU3 initialization sequence, the first ring allocation
enters the empty-page-list branch.

The factory body matches active `mm/dmapool.c:222–243,320–385` at bounded
control-flow scope:

1. Drop the pool lock after finding no available block.
2. Allocate `struct dma_page`; on failure, return NULL.
3. Allocate coherent DMA backing of `pool->allocation` (`0x1000`) for the pool
   device. On failure, free the page metadata and return NULL.
4. Initialize the per-page free-block chain and add the page to the pool list.
5. Take the first block at offset zero, advance the stored next offset, mark
   it in use, and return its virtual address while writing the DMA handle.
6. The caller set `__GFP_ZERO`; `want_init_on_alloc()` therefore zeros the
   `pool->size` bytes (`0x900`) before return. The ring allocator establishes
   its fields and returns zero.

For `element size=0x900` and `boundary=pool->allocation=0x1000`, page
initialization stores next offset `0x1000` after the first `0x900`-byte block.
The first 4-KiB pool allocation therefore serves one such ring block. This
explains the factory call's size/handle path statically; other
`dma_pool_alloc()` callsites exist and are not attributed to this QMU pool.
Metadata allocation, coherent-DMA allocation, or ring allocation can still
fail and propagate `-ENOMEM`; runtime success and the actual DMA address are
unknown.

Active source SHA-256 values: `mm/dmapool.c`
`5b34c5307b4b6f699c09428c553214da9b6baf4faf09a1520f4db543e205a9ef`;
`drivers/usb/mtu3/mtu3_qmu.c`
`18c08f0fee1779161dcf961f4b5d3d3e27d3bb2c8f6a89f933817fce75179eb5`;
`include/linux/mm.h` (GFP zero helper) was inspected in this comparison. No
source discrepancy or patch was found. Lower `dma_alloc_coherent()` backend
branches and all descriptor operations are not closed by this report. Static
only; no build, test, config generation, device operation, boot, or flash.
