# `devm_ioremap_resource` source and ARM64 protection review

Date: 2026-12-04  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Exact Image entry and callers

`devm_ioremap_resource` is at Image VA `0xffffff80086617f4` (offset
`0x005e17f4`), bounded by `devm_of_iomap` at `0xffffff8008661984`. ABI:
`x0=device *`, `x1=resource *`; return is a mapping or an error pointer.
Exact listing: `devm-ioremap-resource-stock-disassembly-20261204.s`, SHA-256
`00fe25afa5e4c761ebb84ff6fd4e541fd0d2b115d804177763f664fb75cb7af5`.
T-PHY probe reaches this helper for conditional V1 SIF mapping and for each
PHY child resource; the USB2 and USB3 child mappings use it on the normal path.

## Image/source control flow

The Image traps on a NULL device, rejects a NULL/non-memory resource with
`-EINVAL`, computes inclusive resource size, chooses `res->name` or the device
name, and requests the `[start,size]` range under `iomem_resource`. Conflict
logs the resource and returns `-EBUSY`. It then allocates an 8-byte devres
record using GFP_KERNEL. If that fails, it releases the claimed region and
returns `-ENOMEM`. It invokes `__ioremap_caller(start,size,prot,caller)`; on
failure it frees the unregistered devres, logs, releases the region and
returns `-ENOMEM`. On success it stores the mapping in devres, registers it,
and returns the mapping.

The active 4.19 reconstruction's `lib/devres.c::devm_ioremap_resource()` has
the same validation, size/name selection, managed region request, mapping,
release-on-map-failure, and error returns. Its mapping and release helpers are
split into `devm_ioremap()` / `__devm_ioremap()` and
`devm_release_mem_region()` rather than inlined into this function. This is a
source-level control-flow equivalence; it does not assert compiler-byte
identity for the helper callees.

## Runtime page-protection parity

The Image reads the finalized `arm64_const_caps_ready` state and selects the
`ARM64_UNMAP_KERNEL_AT_EL0` capability (cap index 23) from the finalized static
key or the pre-finalization `cpu_hwcaps` bit. When enabled it adds `0x800`
(`PTE_NG`) to the page-protection value passed to `__ioremap_caller`; otherwise
it passes the base value. Exact configuration evidence has
`CONFIG_UNMAP_KERNEL_AT_EL0=y` in both the factory config and active defconfig.

The candidate uses the ARM64 `ioremap()` mapping type, which expands through
`PROT_DEVICE_nGnRE` and `PROT_DEFAULT`; `PROT_DEFAULT` includes
`PTE_MAYBE_NG = arm64_kernel_unmapped_at_el0() ? PTE_NG : 0`. The helper
`arm64_kernel_unmapped_at_el0()` is itself gated by
`CONFIG_UNMAP_KERNEL_AT_EL0` and the same constant capability. Therefore the
Image's conditional PTE_NG mapping behavior is represented in the candidate
source, rather than being lost in the generic resource helper. Exact Image
protection constants are `0x680707` without PTE_NG and `0x680f07` with it.

This closes the bounded resource validation/error/unwind and ARM64 protection
selection comparison for `devm_ioremap_resource`. It does not establish which
capability value was active on attempt #103, whether each runtime resource
claim/map succeeded there, exact #103 FDT identity, or full source/compiler
parity for the lower resource and page-table helpers. No build, test, boot,
flash, or device operation was performed.
