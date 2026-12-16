# `shared-dma-pool` CMA and DMA callbacks: factory Image to reconstruction

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Listings: `rmem-cma-setup-stock-disassembly-20261202.s`,
`rmem-dma-setup-stock-disassembly-20261202.s`

## Callback table and dispatch

The stock `__reserved_mem_init_node()` table contains two consecutive
`shared-dma-pool` entries: CMA setup first (`rmem_cma_setup`, Image
`0x1bb8614`, CFI thunk `0x11e25b4`), then coherent DMA setup
(`rmem_dma_setup`, Image `0x1bb8770`, CFI thunk `0x11e25cc`). The dispatcher
continues after a nonzero callback return and stops after return 0. This is
important for distinguishing a reusable CMA pool from an ordinary coherent
DMA pool.

Both callbacks take `x0 = struct reserved_mem *`. Image fields confirmed by
loads/stores are `fdt_node +0x08`, `ops +0x18`, `base +0x20`, `size +0x28`,
and CMA `priv +0x30`.

## CMA path

`rmem_cma_setup` reads the `reusable` property at `rmem->fdt_node`; absence
returns `-EINVAL`. It then reads `no-map`; presence also returns `-EINVAL`.
The callback requires both base and size aligned to 4 MiB: Image tests each
against mask `0x3fffff`, matching the source expression
`PAGE_SIZE << max(MAX_ORDER - 1, pageblock_order)` for factory arm64 settings
(`PAGE_SHIFT=12`, `MAX_ORDER=11`). Misalignment logs the stock error and
returns `-EINVAL`.

For an aligned region, the Image calls
`cma_init_reserved_mem(base, size, 0, rmem->name, &cma)`. It logs and returns
the helper error unchanged on failure. On success it calls
`dma_contiguous_early_fixup(base,size)`. **Erratum 2026-12-02:** this is not
the generic arm64 no-op in the factory Image. The exact Image hook records
the successful CMA range in an eight-entry DMA-remap table, later consulted
by the arm64 page-table block-mapping path. The active reconstruction now
restores this arm64 override; see
`dma-cma-arm64-fixup-review-20261202.md`. It checks
`linux,cma-default`, stores the returned CMA pointer as default when present,
then sets `rmem->ops = &rmem_cma_ops`, `rmem->priv = cma`, logs the created
pool and returns 0. The active `kernel/dma/contiguous.c` matches these guards,
arguments and stores.

## Coherent DMA fallback and initcall consequence

`rmem_dma_setup` rejects `reusable` with `-EINVAL`. The stock binary is
arm64: its `CONFIG_ARM`-guarded no-map validation and
`linux,dma-default` assignment are absent, matching this architecture's
preprocessor path in `kernel/dma/coherent.c`. Otherwise it stores
`&rmem_dma_ops` at `rmem+0x18`, logs base/size and returns 0. Therefore a
non-reusable `shared-dma-pool` rejected by the first CMA entry can fall
through to and be accepted by this DMA entry; a reusable pool rejected by
CMA does not fall through successfully.

The factory initcall inventory places `dma_init_reserved_memory` at level 1
(descriptor `0x1cb8060`). In this arm64 source path the sole assignment to
`dma_reserved_default_memory` is inside the excluded `CONFIG_ARM` block. The
Image's two-instruction body at `0x1bb8768` returns `-ENOMEM` when that
pointer is null, exactly as the source initcall does. This does not stop
kernel initialization: it is a nonzero initcall result, and the reserved
regions still retain per-device `rmem_dma_ops` from their setup callback.
This conclusion is static and does not establish which #103 FDT nodes
matched or whether any default DMA pool was selected by another path.

## Result and limits

No callback mismatch was found in the reviewed Image spans. The selection,
alignment, property rejection, ops/priv storage and core-initcall behavior
match the active reconstruction. Exact #103 FDT identity, actual node
matches, CMA allocator success, and transitive module/compiler parity remain
open. No build, boot, flash, test, or device operation was performed.
