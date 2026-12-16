# `of_address_to_resource()` exact Image/source review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence identity

- Image KALLSYMS: `of_address_to_resource` at VA `0xffffff8008e77930` (Image offset `0xdf7930`).
- Saved read-only Ghidra export: `of-address-to-resource-image-export-20261211.txt`, SHA-256 `431a6aa76c490ffc77372cbd611a8d658b5570de808c7416f45af948f2dfba2d`.
- Active implementation: `sources/linux-4.19.191-stock-reconstruction/drivers/of/address.c`, `of_get_address()` and `__of_address_to_resource()` / `of_address_to_resource()`; PCI stub in `include/linux/pci.h`; captured config `stock-config-olddefconfig-20261205.config`.
- Supporting Image callees resolved through the retained KALLSYMS mapping: `of_get_address` `0xffffff8008e7773c`, `of_property_read_string_helper` `0xffffff8008e73ca0`, `__of_translate_address` `0xffffff8008e770b8`, `logic_pio_trans_hwaddr` `0xffffff8008661d08`.

## Bounded behavior comparison

The Image wrapper calls `of_get_address(np, index, &size, &flags)`, reads optional `reg-names[index]`, then branches on resource flags. For MEM it calls `__of_translate_address(..., "ranges", &host)` and rejects a returned host. For IO it translates the address; if a host is returned, it translates the hardware address with `logic_pio_trans_hwaddr(host->fwnode, taddr, size)`. A missing host takes the `-1`/bad-address path. On success it records start, inclusive end (`start + size - 1`), flags and a fallback node name; failed paths return `-EINVAL`. This control flow is consistent with the active source's `of_translate_address()` / `of_translate_ioport()` and resource population.

The exact captured config has `# CONFIG_PCI is not set`. The active header therefore supplies `static inline unsigned long pci_address_to_pio(phys_addr_t addr) { return -1; }`. That explains the Image's hostless IO failure and reconciles this apparent source-vs-pseudocode difference for the selected factory config. It does not prove behavior for a different config.

## Confirmed resource layout / write-footprint mismatch

The Image explicitly clears destination offsets `0x10` and `0x20` through `0x5f`, then writes start/end at `0x00/0x08`, flags at `0x18`, and name at `0x10`. Its observed initialization footprint is `0x60` bytes. Two independent exact-Image callers confirm that this is the allocated resource object extent, not incidental extra stack capacity:

- `of_iomap()` at `0xffffff8008e77b14` passes `sp+8` as the resource pointer. Its frame is `0x90` bytes, with the stack canary at `sp+0x68`; the interval `[sp+8, sp+0x67]` is exactly `0x60` bytes.
- `syscon_node_to_regmap()` at `0xffffff8008c04a10` also passes `sp+8`; a separate local buffer begins at `sp+0x68`, again leaving exactly `0x60` bytes for the resource object.

Before correction, active ARM64 `struct resource` in `include/linux/ioport.h` had the standard fields `start`, `end`, `name`, `flags`, `desc`, `parent`, `sibling`, and `child`, totaling `0x40` bytes. The exact Image establishes a `0x60`-byte factory ABI. Further read-only Image slices show `request_region` allocates `0x60` bytes and zeros all 12 8-byte slots, while `allocate_resource` copies and restores slots 8-11 (`+0x40..+0x5f`) when relocating a resource. Thus those slots are deliberately reserved/preserved storage, not merely an oversized clear. The reference `bl8000-linux-4.19` and Xiaomi tree each define four trailing `ANDROID_KABI_RESERVE(1..4)` slots in this exact struct; these are corroboration only, while size/offset/preservation facts come from the factory Image. The active reconstruction now has the same four reserve macros, using its existing `include/linux/android_kabi.h`; field offsets become `+0x40`, `+0x48`, `+0x50`, and `+0x58`, and total size `0x60` by static layout arithmetic. No compile/build has been run. Semantic use of the reserves in this Image remains unknown; observed generic resource code initializes them and preserves them across relocation.

## Closure limit

The address/name/flag control flow, PCI-disabled hostless-IO behavior, and
0x60-byte resource layout match the reconstructed source at bounded scope.
Generic Image resource code confirms allocation, zeroing, and relocation
preservation for the four reserved slots. The `of_get_address()` internals,
OF bus/address translation (`__of_translate_address()`), logical-PIO
translation, and generic OF property helpers are now also closed at bounded
static scope in the linked reports. The source layout correction has not been
compiled. Exact #103 final-FDT attribution, runtime resource validity and
downstream `of_iomap()`/`__ioremap` success remain open. No build, test, config
generation, phone operation, or flash was performed.
