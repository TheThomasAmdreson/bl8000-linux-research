# `of_dma_configure` stock Image review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
KALLSYMS: `of_dma_configure` `0xffffff8008e7210c..0xffffff8008e72398`.
Raw instructions: `of-dma-configure-stock-disassembly-20261202.s`.

## ABI and Image call graph

Arguments are `x0=struct device *dev`, `x1=struct device_node *np`,
`w2=force_dma`. The Image calls:

| Helper | Image VA | Observed role |
| --- | --- | --- |
| `of_dma_get_range` | `0xffffff8008e77cdc` | read DMA address, physical address, size, and node-derived range state |
| `of_dma_is_coherent` | `0xffffff8008e77f5c` | determine coherency |
| `of_iommu_configure` | `0xffffff8008735448` | configure IOMMU and detect deferred probe |
| `arch_setup_dma_ops` | `0xffffff8008220054` | install architecture DMA operations |

The diagnostic calls resolve to `_dev_err` (`0xffffff8008882708`) and
`_dev_warn` (`0xffffff80088827e8`).

## Reconstructed behavior

The function initializes `size=0`, requests the range, and preserves
`of_dma_get_range`'s status. On a negative result, `force_dma=false` returns
zero for `-ENODEV` and otherwise propagates the error. If forced, it uses zero
DMA address and offset. On a successful range it computes page offset from
`paddr-dma_addr`; an odd size is diagnosed and incremented, while a resulting
zero size returns `-EINVAL`.

If `dev->dma_mask` is null, it warns and points it at `coherent_dma_mask`. With
no range size it derives a fallback from the coherent mask, or uses 4 GiB when
the mask is zero. It writes `dma_pfn_offset`, derives the representable DMA
mask from `dma_addr + size`, intersects the coherent and streaming masks, and
sets `bus_dma_mask` only when a range was successfully returned. It then
checks coherency, calls `of_iommu_configure`, propagates only
`-EPROBE_DEFER`, installs the DMA ops, and returns zero.

The active `drivers/of/device.c` implementation matches this control flow and
ordering; no source change was required. Exact #103 `dma-ranges`, mask values,
IOMMU provider and the actual `force_dma` caller value are still not established
by this function slice. This static review does not prove that DMA setup
succeeded on the phone. No build/test/device/flash.
