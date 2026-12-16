# `of_iomap()` exact Image/source review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence identity

- Image KALLSYMS: `of_iomap` at VA `0xffffff8008e77b14` (Image offset `0xdf7b14`); callee `of_address_to_resource` at `0xffffff8008e77930`.
- Saved Ghidra export from existing project in `-readOnly -noanalysis` mode: `of-iomap-image-export-20261211.txt`, SHA-256 `da90389f83fb30d60bfd94055aba4865a20095f26fe0ce9022896907d94a4dc2`.
- Active implementation: `sources/linux-4.19.191-stock-reconstruction/drivers/of/address.c::of_iomap()` and ARM64 `arch/arm64/include/asm/io.h`, `pgtable-prot.h`, `mmu.h`.
- Related exact Image/source parity for `devm_ioremap_resource()` and its protection selection is separately recorded in `devm-ioremap-resource-source-review-20261204.md`.

## Function contract and mapped behavior

The exact Image body is `0xffffff8008e77b14..0xffffff8008e77bc7`; observed input ABI is `(device_node *np, int index)`, returning an I/O mapping or NULL.

1. Calls `of_address_to_resource(np, index, &res)`. Any nonzero status returns NULL.
2. Uses inclusive resource length `res.end - res.start + 1`, equivalent to active `resource_size(&res)` for a valid resource.
3. Selects ARM64 device mapping protection `0x680707` when the `ARM64_UNMAP_KERNEL_AT_EL0` capability is off, or `0x680f07` when on; the difference is `PTE_NG` (`0x800`). Before `arm64_const_caps_ready`, Image consults the raw `cpu_hwcaps` bit; afterward it consults the finalized capability state.
4. Calls `__ioremap_caller(res.start, size, prot, caller)` and returns its result. A stack-canary check is present on the return path.

This matches the active wrapper: failed `of_address_to_resource()` returns NULL, otherwise `of_iomap()` calls `ioremap(res.start, resource_size(&res))`. On ARM64, `ioremap` expands to `__ioremap(..., __pgprot(PROT_DEVICE_nGnRE))`; `PROT_DEVICE_nGnRE` contains `PROT_DEFAULT`, whose `PTE_MAYBE_NG` uses `arm64_kernel_unmapped_at_el0()` and the same capability. `__ioremap()` forwards to `__ioremap_caller()` with its return address. The exact numeric protection constants and capability test agree with the separate resource-helper review.

## Closure limit

This closes bounded wrapper semantics and protection selection. The downstream
`__ioremap_caller()` and page-table mapping path is now reviewed at bounded
static scope in `ioremap-page-table-image-source-review-20261211.md`; allocator
tree/purge internals, lower unmap/cache/TLB helpers, exact #103 FDT attribution,
runtime resource validity and actual map success remain open. No conclusion
about provider/runtime success follows from these static matches.

No kernel source/config changes, build, test, config generation, phone operation, or flash was performed.
