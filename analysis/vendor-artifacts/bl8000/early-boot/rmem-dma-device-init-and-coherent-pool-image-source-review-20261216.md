# Factory per-device reserved DMA pool initialization: Image/source review

Date: 2026-12-16. Static audit only.

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
Exact factory symbols:

- `rmem_dma_device_init$6cccb959f482fa40583b19b482fd37b8` at
  `0xffffff80082c4d64` (Image offset `0x244d64`), body through
  `0xffffff80082c4e33`; 52 instructions, pseudocode, two recorded incoming
  references.
- `dma_init_coherent_memory` at `0xffffff80082c490c` (Image offset
  `0x24490c`), body through `0xffffff80082c49f3`; 58 instructions, pseudocode,
  three recorded incoming references.
- `rmem_dma_ops` at `0xffffff8009a0e460` (Image offset `0x198e460`). Its first
  16 bytes are decoded in `rmem-dma-ops-image-bytes-20261216.hex`.

## Evidence availability and function identity

Before this check, the address index held the `rmem_dma_setup()` callback
review but no body export for the ordinary DMA pool's `device_init` function
or `dma_init_coherent_memory()`. A single-function Ghidra export was made for
each missing body from the existing `bl8000-vendor-4.19-corrected` project
using Ghidra 12.2 DEV `-readOnly -noanalysis`; no import, analysis pass or
project write was requested. Saved exports:

- `rmem-dma-device-init-image-evidence-20261216.json`
- `dma-init-coherent-memory-image-evidence-20261216.json`
- Exact KALLSYMS identity/neighbor lookup:
  `rmem-dma-init-kallsyms-lookup-20261216.txt`

The saved Ghidra `Function` labels are `FUN_<address>`; source identities are
assigned from the independently decoded exact KALLSYMS names. The first slot
of factory `rmem_dma_ops` points to CFI thunk
`0xffffff8009261cd8` (`rmem_dma_device_init$6cccb959f482fa40583b19b482fd37b8.cfi_jt`);
slot `+8` points to release thunk `0xffffff800925ea0c`. The callback-table
object therefore ties the named setup ops to the exported body. The factory
Image callback table and arm64 setup selection are covered by
`reserved-memory-cma-dma-callback-review-20261202.md`.

## `rmem_dma_device_init(rmem, dev)` — factory behavior

The Image uses `x0 = struct reserved_mem *rmem` and `x1 = struct device *dev`.
The field offsets established by the accesses are `rmem->base +0x20`,
`rmem->size +0x28`, `rmem->priv +0x30`, and `dev->dma_mem +0x2c8`.

1. Load `rmem->priv`. If absent, call
   `dma_init_coherent_memory(rmem->base, rmem->base, rmem->size,
   DMA_MEMORY_EXCLUSIVE, &mem)` at `0xffffff80082c4db0`.
2. If pool initialization returns nonzero, log the reserved-region address
   and size and return that error unchanged.
3. On success or when `rmem->priv` already exists, set
   `mem->use_dev_dma_pfn_offset` at `mem+0x2c`, and save `mem` back to
   `rmem->priv`.
4. If `dev` is non-NULL and `dev->dma_mem` is zero, assign `mem` at
   `dev+0x2c8`. If `dev` is NULL or already has a coherent pool, do not
   overwrite that field. Both branches return zero.

The assignment check is inlined in the Image. Active
`dma_assign_coherent_memory()` returns `-ENODEV` for a NULL device or `-EBUSY`
when `dev->dma_mem` is already set, but `rmem_dma_device_init()` ignores that
return and itself returns zero. This matches the Image's NULL/already-set
branches and common zero return; it does not prove that a particular device
arrives with a zero `dma_mem` field.

## `dma_init_coherent_memory()` — pool creation and unwind

The factory body rejects size zero with `-EINVAL`, maps the requested physical
base using `memremap(base, size, MEMREMAP_WC)` and returns `-EINVAL` if mapping
fails. It allocates a zeroed 0x30-byte descriptor, then a zeroed bitmap sized
as `BITS_TO_LONGS(size >> PAGE_SHIFT) * sizeof(long)`. Descriptor or bitmap
allocation failure frees any partial descriptor, unmaps the region when needed,
and returns `-ENOMEM`.

On success it fills the descriptor fields at the offsets matching active
`struct dma_coherent_mem`: `virt_base +0x00`, `device_base +0x08`,
`pfn_base +0x10`, page count `size +0x18`, flags `+0x1c`, bitmap `+0x20`,
then initializes the spinlock at `+0x28` and stores the descriptor through the
out pointer. `rmem_dma_device_init()` subsequently sets the zero-initialized
`use_dev_dma_pfn_offset` flag at `+0x2c`. The active body in
`kernel/dma/coherent.c:12–21,41–87` matches these branches and assignments at
bounded semantic scope.

## FDT and generic caller consequence

For the authenticated Wi-Fi example, the FDT's `wifi@18000000` references
phandle `0x9e` for `wifi-reserve-memory`, a non-reusable `shared-dma-pool`.
Factory CMA-first/DMA-fallback callback selection stores `rmem_dma_ops` for
this node if the generic dynamic allocation succeeds. The exact Image platform
creator then calls `of_reserved_mem_device_init_by_idx(dev, node, 0)` and
ignores its return; the indexed helper finds the record, invokes this
`device_init` callback, and on callback success records the assignment and
calls `of_dma_configure()`. See
`reserved-memory-wifi-shared-dma-pool-image-fdt-review-20261216.md` and
`of-reserved-mem-device-init-by-idx-image-source-review-20261212.md`.

Active-source comparison is against `kernel/dma/coherent.c` SHA-256
`f625d789ae39ca554ee8b15d0bb84657fa9e1f1309cfe1d4aa1282e362f3731a`,
`drivers/of/of_reserved_mem.c` SHA-256
`5806645187142b3f716395dc46b55d8a0892e03ae4ffdfd028b275ee662c7a68`, and
`drivers/of/platform.c` SHA-256
`78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`.
The reviewed Image/source branches agree; no source patch was justified.

## Limits

Ghidra recorded two incoming references for `rmem_dma_device_init` (the CFI
thunk and one DATA reference) and three for `dma_init_coherent_memory` (two
direct calls and one DATA reference); these are saved ReferenceManager results,
not a proof that no computed callsites exist. This closes only the callback and
its coherent-pool constructor at bounded static source scope. Dynamic
allocation, `memremap`/allocation success, the actual device's initial
`dma_mem`, Wi-Fi driver consumption/binding, and runtime hardware use are
unknown. No build, test, generated config, device access, boot, or flash was
performed.
