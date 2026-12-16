# MTU3 SWIOTLB `dma_supported` callback — factory Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Authenticated merged base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`

## Selected edge and table mapping

This review follows only the DMA-mask callback edge relevant to MTU3. The
factory `arm64_swiotlb_dma_ops` table is at `0xffffff8009a073b0`; its retained
24-qword dump is `arm64-swiotlb-dma-ops-table-image-20261213.txt`. Entries
are 8 bytes. The table has `mapping_error` at `+0x78` through CFI thunk
`0xffffff800925fb28`, `dma_supported` at `+0x80` through CFI thunk
`0xffffff800925fb30`, and a NULL `set_dma_mask` at `+0x88`. Factory KALLSYMS
maps `0xffffff800925fb30` to
`__swiotlb_dma_supported$a2b8fc672cfd8e9353f20b7e0570ac83.cfi_jt`; the
saved Ghidra incoming-reference export records that thunk calling the body at
`0xffffff8008221044`.

In active `include/linux/dma-mapping.h`, `struct dma_map_ops` places
`mapping_error`, `dma_supported`, and `set_dma_mask` in this same order
(lines 135–137). When `dma_set_mask()` sees a NULL `set_dma_mask`, it returns
`-EIO` if `dev->dma_mask` is NULL or `dma_supported(dev, mask)` is false;
otherwise it writes the requested mask and returns zero (lines 614–627).
`dma_supported()` returns true if the callback is absent, otherwise invokes
`ops->dma_supported` (lines 602–610). This maps the table slot and wrapper
branch. It does not by itself prove which `dma_ops` pointer a specific device
instance has at runtime.

## Factory callback bodies

The saved read-only Ghidra export for
`__swiotlb_dma_supported$a2b8fc672cfd8e9353f20b7e0570ac83` is
`swiotlb-dma-supported-ghidra-evidence-20261214.{s,c,json}` plus
`swiotlb-dma-supported-ghidra-evidence-20261214-xrefs.tsv`. Its entry is
`0xffffff8008221044`, body ends at `0xffffff8008221073`, and it has 12
instructions. At `0xffffff8008221050` it reads a byte global; if the value is
1, the branch at `0xffffff8008221058` calls `swiotlb_dma_supported()` at
`0xffffff80082c6b60`, returning that result. Otherwise it returns 1. Active
`arch/arm64/mm/dma-mapping.c:394–399` has the same `if (swiotlb) call;
return 1` shape.

The callee export is
`swiotlb-dma-supported-body-ghidra-evidence-20261214.{s,c,json}` plus
`swiotlb-dma-supported-body-ghidra-evidence-20261214-xrefs.tsv`. Its entry is
`0xffffff80082c6b60`, body ends at `0xffffff80082c6b83`, with 9 instructions.
The return condition in Ghidra pseudocode is
`io_tlb_end - (device-field-at +0x2a8 << 12) - 1 <= mask` (modulo 64-bit
arithmetic), which follows the active source expression
`__phys_to_dma(hwdev, io_tlb_end - 1) <= mask` in
`kernel/dma/swiotlb.c:1011–1014` together with the active generic conversion
in `include/linux/dma-direct.h:11–16`. The exact field identity is
independently corroborated by the existing factory `arm64_dma_remap` review:
its Image body reads the same `dev + 0x2a8` field as
`dev->dma_pfn_offset` while converting a DMA address to a physical page.
That cross-function mapping is documented in
`arm64-dma-iommu-source-gap-review-20261203.md` (follow-up, “remap callback
and layout comparison”). Thus the field and range comparison map to the
active `dma_pfn_offset` / `__phys_to_dma()` path; whole-structure layout or
compiled-object parity is not claimed.

## MTU3 path relationship and limits

`mtu3_probe()` sets the initial 32-bit mask before requesting its regulator,
clocks, PHYs, or MMIO resources; its exact gate and error normalization are
already reviewed in `mtu3-dma-mask-image-source-review-20261213.md`. Later,
`ssusb_gadget_init()` may attempt a 36-bit mask and fall back to 32-bit based
on `U3D_MISC_CTRL` bit 31; this is covered in
`ssusb-gadget-init-source-review-20261202.md`. For both helpers, the NULL
factory `set_dma_mask` slot means the `dma_supported` fallback branch is the
relevant source path **if** this device uses the factory SWIOTLB ops table.

For the authenticated merged factory FDT, the static selection inputs narrow
that condition further:

1. Factory `platform_device_alloc()` (`0xffffff8008889180`) passes flags
   `0x6080c0`, including factory `__GFP_ZERO=0x8000`; the retained
   `mtu3-device-add-attrs-allocation-image-evidence-20261213.json` records its
   30-instruction body. `device_initialize()` has no store to `dma_ops` or
   `removed_mem`. OF creation adds a non-NULL 32-bit `dma_mask`, but does not
   set `dma_ops`.
2. Factory `of_platform_device_create_pdata()` calls
   `of_reserved_mem_device_init_by_idx(dev, node, 0)`. For the authenticated
   `/usb0@11201000`, that helper sees no `memory-region` and returns
   `-ENODEV` before a reserved-memory `device_init` callback; its caller
   ignores the result. Thus this edge does not set `removed_mem` or DMA ops.
3. The same FDT has no `iommus`. The bounded `of_iommu_configure()` review
   shows no provider xlate/fwspec setup for this input. The factory MTK v2
   `add_device` callback (`0xffffff800873bee4`, reached through CFI thunk
   `0xffffff800927296c`) rejects NULL or foreign `iommu_fwspec` with
   `-ENODEV` before `iommu_group_get_for_dev()`. If platform-bus IOMMU ops
   are installed, that callback therefore does not assign an IOMMU group to
   this client; if they are not installed, there is no group from that path
   either. The exact callback and provider ops binding are retained in
   `mtk-iommu-add-remove-device-stock-disassembly-20261203.s` and
   `arm64-dma-iommu-source-gap-review-20261203.md`.
4. Factory `arch_setup_dma_ops()` (`0xffffff8008220054`) initializes a NULL
   `dev->dma_ops` to `removed_dma_ops` only when `removed_mem` is non-NULL,
   otherwise to `arm64_swiotlb_dma_ops`; it enters vendor IOMMU setup only
   when `dev->iommu_group` is non-NULL. Factory config has `CONFIG_XEN` unset,
   so the later Xen override is not selected.

Together these Image-backed constructor, FDT and provider branches resolve
the expected static ops object for this authenticated node to
`arm64_swiotlb_dma_ops`, assuming ordinary factory population/probe ordering.
This establishes the selected callback table, not a runtime mask result or
that the same post-LK FDT was used on every boot.

The authenticated factory FDT node `/usb0@11201000` has no `dma-ranges`,
`iommus`, or `memory-region`; the bounded platform-DMA report shows the
no-range fallback and no OF IOMMU specifier for that input. The Image's
`arch_setup_dma_ops` evidence selects `arm64_swiotlb_dma_ops` only when
`dev->dma_ops` is unset, `dev->removed_mem` does not select removed-memory
ops, and later IOMMU/Xen paths do not replace the selection. This report does
not establish the global SWIOTLB byte/state, `io_tlb_end`, DMA offset at
runtime, whether any particular 32- or 36-bit mask passed, or attribute a
result to attempt #103. The authenticated merged FDT is not claimed as the
final LK FDT for that attempt.

No source discrepancy was found in the selected callback bodies, field
mapping, or wrappers;
no patch was indicated. This closes only the Image/source callback
sub-branch, not the full MTU3 probe, USB provider/defer chain, or boot audit.
No build, test, config generation, device access, boot, or flash was done.

## Evidence identity

The two function exports were emitted from the saved project
`ghidra-project/bl8000-vendor-4.19-corrected.gpr` in read-only/no-analysis
mode. Export hashes:

| Artifact | SHA-256 |
|---|---|
| `swiotlb-dma-supported-ghidra-evidence-20261214.s` | `a78771fc24d4f9fd6edad6949bfed6b64ae35bed0bedff98c25deeb9d0d24a20` |
| `swiotlb-dma-supported-ghidra-evidence-20261214.c` | `31b28e28806a9903455e9d4eee075eba8ebf04fed4d364920e31b4604a547bbb` |
| `swiotlb-dma-supported-ghidra-evidence-20261214-xrefs.tsv` | `124211c5967d40d4d1da1b16564a6f1fea03bbbf373d9f4dc78bc341f976ea2d` |
| `swiotlb-dma-supported-body-ghidra-evidence-20261214.s` | `fddf8af035cd1f51b4f664b9168b1f3ff37ee5ae8cb670cf15f771612802d071` |
| `swiotlb-dma-supported-body-ghidra-evidence-20261214.c` | `00b5b18e8285831ca4c3273ab78ef8f87142aef85fe464f5cb30644018a90051` |
| `swiotlb-dma-supported-body-ghidra-evidence-20261214-xrefs.tsv` | `580d6f5629fc8847b97a9d24f19924614833d2f3fdd30d359ff74e46f6aaf2f1` |

Active-source hashes at review time: `include/linux/dma-mapping.h`
`8bb5a7826e921f5fb29d4c09c79dd521e9361c4b29a50fde8993d30def9218ee`;
`include/linux/dma-direct.h`
`58df7183dc122563122d72aa81be0ef53444ffdad082eb2cabc64fba6439ad04`;
`arch/arm64/mm/dma-mapping.c`
`27d0501c972de8612806bf550f8ee0ce8806197f1dd107df58ee08d7943bb2ba`;
`kernel/dma/swiotlb.c`
`14cc5c5ee4b6dfc2c11d6c66d3554fe1c2cceb67e54fde2e193c344bbd7804c3`.
Additional source hashes for the selected-device conditions:
`drivers/base/platform.c`
`a93d022205066fb569b9cb2fad095179238a0722f7f3ba1aa902edcac165cc9a`;
`drivers/of/platform.c`
`78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`;
`drivers/of/of_reserved_mem.c`
`5806645187142b3f716395dc46b55d8a0892e03ae4ffdfd028b275ee662c7a68`;
`drivers/iommu/mtk_iommu_v2.c`
`a128a4d8df86d70b9566cd1c550f5e776387ef2229094701b2fbf65417d7fbec`;
`drivers/of/device.c`
`3ccc1cc0540776540bec672be0e6d8f3c91f2d807204871333ea33ba3264e5b7`;
`drivers/iommu/of_iommu.c`
`4c24886e6e04a71f9e0f7db18d623da308705834215ffcae54db877183c3a846`.
