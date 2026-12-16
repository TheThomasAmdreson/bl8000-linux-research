# `of_reserved_mem_device_init_by_idx()` Image/source and USB-FDT review

## Artifact and function identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS symbol `of_reserved_mem_device_init_by_idx`, VA
  `0xffffff8008e7a79c` (Image offset `0xdfa79c`); bounded body ends at
  `0xffffff8008e7a953`.
- Active source:
  `sources/linux-4.19.191-stock-reconstruction/drivers/of/of_reserved_mem.c`,
  SHA-256 `26f92db67523f00c6e7561c922491f5da013bdb551f41c123887a36da80e2c4e`.
- Ghidra 12.2 DEV read-only existing-project pass, `-noanalysis`, on
  `vendor-4.19.Image`; no whole-Image import or reanalysis.
- Retained raw instructions and pseudocode:
  `of-reserved-mem-device-init-by-idx-ghidra-export-20261212.txt`.
  Incoming references:
  `of-reserved-mem-device-init-by-idx-xrefs-20261212.txt`.

## Image behavior and source comparison

ABI is `(struct device *dev, struct device_node *np, int idx)` in
`x0`, `x1`, `w2`. The Image applies these branches:

1. Null `dev` or `np` returns `-EINVAL`.
2. `of_parse_phandle(np, "memory-region", idx)` returning NULL returns
   `-ENODEV`.
3. It resolves the target phandle in the reserved-memory array. Missing
   record, missing ops, or missing `device_init` returns `-EINVAL`.
4. It allocates a 32-byte assigned-device record with `GFP_KERNEL`; failure
   returns `-ENOMEM`.
5. It calls the region's `device_init`. A nonzero callback result frees the
   record and propagates the error. On success it records device/region,
   inserts the assignment under the mutex, calls
   `of_dma_configure(dev, np, true)`, logs the assigned node, and returns 0.

The active implementation in
`sources/linux-4.19.191-stock-reconstruction/drivers/of/of_reserved_mem.c`
lines 329–374 matches these branches and order at bounded semantic scope.
`of_node_put()`
has no emitted call in this Image configuration because `CONFIG_OF_DYNAMIC`
is unset in the retained factory config (`stock-config-olddefconfig-
20261205.config` has `CONFIG_OF=y` and no `CONFIG_OF_DYNAMIC`; the active
header compiles it as an empty stub). No source discrepancy or patch was
found.

Ghidra reports five incoming references: three call sites, the CFI thunk at
`0xffffff8009254cd0`, and one data reference. One call site is the previously
reviewed `of_platform_device_create_pdata()` at VA `0xffffff8008e72c64`;
that caller passes `(&dev->dev, dev->dev.of_node, 0)` and ignores the result
before continuing to `of_device_add()`.

## Factory USB node result

Both the authenticated merged factory FDT
`analysis/vendor-artifacts/bl8000/lk-main-dtb-overlay0-20261130.fdt` (SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`) and
the same-run post-LK FDT
`diagnostics/alpine-stock-20261125/live.dtb` (SHA-256
`335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`) show no
`memory-region` on `/usb0@11201000` or `/usb-phy0@11e40000`. On those trees,
the helper's property-lookup branch returns `-ENODEV`; the platform-device
creation caller ignores it and continues. Thus the restored call is present
for source parity but does not attach a reserved-memory region to these USB
devices in the captured FDT.

## Limits

This closes the helper's bounded Image/source control flow and the
`memory-region` absence branch for these USB nodes in the two named FDTs. It
does not prove LK never adds the property on another boot, nor does it close
all reserved-memory device consumers or whole-module parity. It does not
attribute attempt #103. No build, test, config generation, device action,
boot, or flash was performed.
