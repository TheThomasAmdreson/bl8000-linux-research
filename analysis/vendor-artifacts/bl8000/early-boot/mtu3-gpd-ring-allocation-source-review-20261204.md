# MTU3 GPD ring allocation and release review

Date: 2026-12-04  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Exact Image entries and ABI

| Symbol | Image VA / offset | ABI |
|---|---|---|
| `mtu3_gpd_ring_alloc` | `0xffffff8008cab200` / `0x00c2b200` | `x0=mtu3_ep *` |
| `mtu3_gpd_ring_free` | `0xffffff8008cab254` / `0x00c2b254` | `x0=mtu3_ep *` |

The functions are bounded by the next exact KALLSYMS entry at `0xffffff8008cab28c`. Raw listings and hashes:

- `mtu3-gpd-ring-alloc-stock-disassembly-20261204.s` — SHA-256 `53ba0b7b08e369936849a9f50f058a2501bf5f15db7b85b31106944e9e08236f`.
- `mtu3-gpd-ring-free-stock-disassembly-20261204.s` — SHA-256 `3b8787244ad8ee95374c7922dfe547ee73c1d5fe034b924ce407cf8fc8fc5f38`.

## Allocation findings and correction

`mtu3_gpd_ring_alloc` loads the QMU pool at `mtu+0x90`, passes the ring DMA-handle address at `mep+0x98`, and calls the pool allocator with flags `0x00488020`. In this tree that value is `GFP_ATOMIC | __GFP_ZERO`, matching `dma_pool_zalloc(..., GFP_ATOMIC, ...)`. A NULL result returns `-ENOMEM`. On success, the Image initializes the five-word ring record: DMA handle `+0x98`, `start +0xa0`, `end +0xa8`, `enqueue +0xb0`, and `dequeue +0xb8`; enqueue and dequeue start at the ring base, end is base + `0x8f0`, and the function returns zero.

This proves 144 descriptors (`0x900 / 16`) per endpoint ring. The active reconstruction previously declared `MAX_GPD_NUM=64`, while its pool-size macro used that count and the 16-byte descriptor size. That contradicted the Image's `mtu3_qmu_init` allocation size `0x900`, ring end offset `0x8f0`, and the maximum count used by ring bounds. Corrected `drivers/usb/mtu3/mtu3_qmu.h` to `MAX_GPD_NUM=144`, making the pool size and all shared ring-index bounds agree with the Image. This also corrects the earlier `mtu3-qmu-init-source-review-20261202.md` statement that the then-current candidate pool-size expression already matched the Image; it did not before this correction.

## Release findings

`mtu3_gpd_ring_free` loads the pool, ring DMA handle, and start pointer, then calls the matching pool-free path. It clears all five ring fields, including the DMA handle. This matches `dma_pool_free()` followed by `memset(ring, 0, sizeof(*ring))` in the active source.

The allocation and release behavior now agrees at the observed field/size/control-flow level. Other GPD helpers, CFI/register-helper instruction parity, full MTU3 subsystem parity, and exact #103 runtime attribution remain open. No build, test, boot, flash, or device operation was performed.

## Inlined address-conversion cross-check

The separately bounded `mtu3_qmu_isr` listing confirms the completion path's inlined `gpd_dma_to_virt()` bound: at `0xffffff8008cabe14..0x8cabe48`, it subtracts the ring DMA base (`mep+0x98`), shifts by four (16-byte descriptor stride), compares against `0x8f`, and yields NULL when the index is greater than 143. The inlined `mtu3_insert_gpd()` path independently compares the enqueue pointer offset against `0x8f` before forming the next GPD DMA address (`0xffffff8008cab40c..0x8cab434`, RX equivalent `0xffffff8008cab4ac..0x8cab4d4`). Those inclusive bounds agree with source `offset >= MAX_GPD_NUM` after the correction to 144. The completion conversion discards any low four address bits as the source's integer division by `sizeof(struct qmu_gpd)` does; normal ring pointers and hardware GPD addresses are expected to be 16-byte aligned. This closes the normal aligned-address conversion bound, not malformed hardware-address behavior or all compiler-level helper parity.
