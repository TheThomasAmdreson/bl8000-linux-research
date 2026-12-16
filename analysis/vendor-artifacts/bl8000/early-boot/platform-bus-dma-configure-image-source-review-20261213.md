# Platform bus DMA configuration: factory Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Authenticated merged base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`

## Factory evidence

The saved Ghidra project was read-only and opened without reanalysis. The
five-function batch export is
`platform-dma-configure-chain-complete-ghidra-evidence-20261213.json` (SHA-256
`8ec490a9bef06f7280bb85c6e10dca75f5008d76d84148a0a898ee8eacb82a27`). It
contains raw instructions, decompiler output and recorded entry references:

| Factory function | VA | Instructions | Recorded incoming refs |
|---|---:|---:|---:|
| `platform_dma_configure` (Ghidra auto-name) | `0xffffff8008889f70` | 11 | 2 |
| `of_dma_configure` | `0xffffff8008e7210c` | 163 | 5 |
| `of_iommu_configure` | `0xffffff8008735448` | 149 | 2 |
| `of_dma_get_range` | `0xffffff8008e77cdc` | 160 | 3 |
| `of_dma_is_coherent` | `0xffffff8008e77f5c` | 21 | 4 |

The factory `platform_bus_type` bytes are retained in
`platform-bus-type-image-bytes-full-20261213.txt` at VA
`0xffffff8009e28e40`. Its `dma_configure` slot at `+0x88` points to CFI thunk
`0xffffff80092728b4`, which calls the `platform_dma_configure` body at
`0xffffff8008889f70`. The function checks `dev->of_node`; when present, it
passes that node and `force_dma=true` to `of_dma_configure()` and returns the
result. The call lies on the driver-core device-probe setup path before the
MTU3 driver callback, as covered by the existing `really_probe` evidence.

The exact authenticated FDT node `/usb0@11201000` is a root child. `fdtget`
reports `FDT_ERR_NOTFOUND` for `dma-ranges`, `iommus`, and `memory-region`.
Because it has no ancestors below the root, the factory
`of_dma_get_range()` walk cannot find a parent `dma-ranges` either. In the
checked factory `of_dma_configure()` path:

1. `of_dma_get_range()` returns `-ENODEV` for no range.
2. `platform_dma_configure()` supplied `force_dma=true`, so `of_dma_configure()`
   takes its fallback branch, setting DMA address/offset to zero instead of
   returning the `-ENODEV`.
3. Factory `of_dma_is_coherent()` checks the node and each ancestor for
   `dma-coherent`. The USB node property list and root property list contain no
   such property; it is a direct root child. Captured factory config
   `diagnostics/android-stock-boot-20261130/kernel-config.txt`
   (SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`)
   does not select `CONFIG_OF_DMA_DEFAULT_COHERENT`, so the factory path's
   coherent argument is false.
4. Missing `iommus` means the non-PCI phandle loop in `of_iommu_configure()`
   finds no specifier; it does not call an IOMMU provider xlate callback. The
   no-IOMMU result is not `-EPROBE_DEFER`.
5. `of_dma_configure()` propagates only an IOMMU `-EPROBE_DEFER`; otherwise it
   calls `arch_setup_dma_ops()` and returns zero on this path.

Therefore this factory FDT input and factory Image branch do **not** add a
pre-MTU3-callback DMA-configuration defer. This is a bounded static conclusion
for the authenticated merged FDT; it does not establish a different LK-final
FDT, actual runtime callback execution, DMA mask values after other setup, or
why an individual boot deferred.

## Active source comparison

The checked source tree is `sources/linux-4.19.191-stock-reconstruction`:

| Source | Relevant lines | SHA-256 |
|---|---:|---|
| `drivers/base/platform.c` | 1148–1160, 1175 | `a93d022205066fb569b9cb2fad095179238a0722f7f3ba1aa902edcac165cc9a` |
| `drivers/of/device.c` | 89–173 | `3ccc1cc0540776540bec672be0e6d8f3c91f2d807204871333ea33ba3264e5b7` |
| `drivers/iommu/of_iommu.c` | 146–215 | `4c24886e6e04a71f9e0f7db18d623da308705834215ffcae54db877183c3a846` |
| `drivers/of/address.c` | 899–995 | `b6cd38fee979d6d35603470643a8a0567e901e93b3818e23ed39e1ad495779ac` |

The platform callback, forced no-range fallback, coherence lookup, IOMMU
defer-only propagation, and final DMA setup match the active source at the
checked control-flow scope. No confirmed source discrepancy was found and no
source change was made.

## Evidence limits and next edge

The batch's Ghidra entry references are recorded references, not proof that
all computed references are enumerated. The factory table slot and callback
thunk establish this selected dispatch edge. The authenticated FDT is not
claimed to be the exact final FDT of attempt #103. `memory-region` absence is
also not used as a claim about runtime reserved-memory registration; the
separate reserved-memory initializer is covered in its own report.

Next continue the MTU3 pre-callback gates and remaining OF-population/resource
edges using the existing partial rows 58–59. In particular, keep the
`device_links_check_suppliers()` pre-driver deferral distinct from resources
requested after `mtu3_probe()` begins. Static audit only; no config generation,
build, test, device operation, boot, or flash.
