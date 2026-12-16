# Factory `struct resource` Android KABI reserve layout review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Factory Image evidence

Read-only inspection used the persistent Ghidra 12.2 project at
`analysis/vendor-artifacts/bl8000/ghidra-project/bl8000-vendor-4.19-corrected.gpr`
with `-readOnly -noanalysis`; no import/reanalysis/project mutation was done.

- `of_address_to_resource()` at `0xffffff8008e77930` clears resource bytes at
  offsets `+0x10`, `+0x20..+0x5f`; then stores start/end at `+0/+8`, name at
  `+0x10`, flags at `+0x18`.
- `of_iomap()` at `0xffffff8008e77b14` passes its local resource at `sp+8` in
  a `0x90` frame. The canary is at `sp+0x68`, leaving exactly 0x60 bytes for
  the object.
- `syscon_node_to_regmap()` at `0xffffff8008c04a10` also passes `sp+8`; its
  next local buffer begins at `sp+0x68`, independently confirming a 0x60-byte
  object extent.
- Resource-core functions resolve from KALLSYMS to `request_resource`
  `0xffffff8008234fb4`, `allocate_resource` `0xffffff80082358d8`, and the
  `__request_region` implementation `0xffffff80082360d0`.
- `__request_region` requests a `0x60`-byte allocation and zeros slots
  0 through 11 (offsets `+0x00..+0x5f`) before populating the standard fields.
- `allocate_resource` copies `param_2[8]..param_2[11]` (offsets `+0x40..+0x5f`)
  into locals and restores them after its range/resource-tree update. The
  added four slots are preserved as opaque data.

Saved exact exports and hashes:

- `of-address-to-resource-image-export-20261211.txt` —
  `431a6aa76c490ffc77372cbd611a8d658b5570de808c7416f45af948f2dfba2d`
- `resource-core-request-resource-image-export-20261211.txt` —
  `af5b3837ca79f3584aaae0f4b160e6e9db0dad180ba81dfc4ae04d2013085062`
- `resource-core-allocate-resource-image-export-20261211.txt` —
  `d9aed7bd35352de55b57ff9cf520d0e77180706419aa7bc3e8078917dcb4d4b0`
- `resource-core-request-region-image-export-20261211.txt` —
  `ffed22b1f03f130d1bc209d6654551199eed07d2fe2301dd17ad0fda3f3109d5`

## Reconstructed source update

Updated active `sources/linux-4.19.191-stock-reconstruction/include/linux/ioport.h`
to include `<linux/android_kabi.h>` and append
`ANDROID_KABI_RESERVE(1..4)` after `child`. The existing active macro expands
each slot to `u64 android_kabi_reservedN`. On ARM64, standard resource fields
occupy 0x40 bytes and four 8-byte reserves yield the factory 0x60-byte extent
and offsets. No build or test was run.

The saved `sources/bl8000-linux-4.19/include/linux/ioport.h` and
`sources/xiaomi-kernel-ruby/include/linux/ioport.h` contain the same four
reserve declarations. This independently corroborates the generic Android
vendor-kernel convention; it is not evidence that the Blackview device shares
the Xiaomi device's SoC configuration. Exact factory Image sizes, offsets,
allocation, and preservation behavior are the controlling evidence.

## Closure and limits

This closes the 0x60-byte `struct resource` layout gap for the active source at
static source level, including the reserved tail extent. The binary evidence
shows the tail is initialized and preserved but does not show semantic use of
the reserved values. OF parsing/address translation callees, lower MMIO
mapping, runtime success, and exact #103 FDT attribution remain open. No
generated config, build, test, boot, or flash occurred.
