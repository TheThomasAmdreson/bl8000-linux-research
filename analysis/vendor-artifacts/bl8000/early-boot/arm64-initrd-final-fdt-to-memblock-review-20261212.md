# Factory LK-final initrd → ARM64 memblock handoff

Date: 2026-12-12

## Artifact identity and evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory config SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`;
  `CONFIG_BLK_DEV_INITRD=y`.
- Same-run post-LK FDT:
  `diagnostics/alpine-stock-20261125/live.dtb`, SHA-256
  `335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`.
- Raw Image listing:
  `arm64-memblock-init-stock-disassembly-20261202.s`, SHA-256
  `c1aedf0cef75cdce3ef2be1f6005ca1402c6d90c1982ef6364fc74f3d4a2503a`.
- Existing helper reviews:
  `early-init-dt-initrd-check-review-20261202.md` and
  `arm64-memory-handoff-review-20261201.md`.

## FDT inputs and checked branch

Direct `fdtget` reads from the same-run post-LK FDT return:

- `/memory/reg = <0 0x40000000 3 0>`: base `0x40000000`, size `0x300000000`.
- `/chosen/linux,initrd-start = 0x51100000`.
- `/chosen/linux,initrd-end = 0x5156a30c` (exclusive).

Factory `early_init_dt_scan_nodes()` calls the chosen callback before root and
memory callbacks. The callback path reaches
`early_init_dt_check_for_initrd()` at Image VA `0xffffff8009c82aec`; its
reviewed body reads both properties as big-endian cells and writes the
physical values to `initrd_start`/`initrd_end` at
`0xffffff800a0e1218`/`0xffffff800a0e1220`. Missing either property leaves the
globals unchanged. Active `drivers/of/fdt.c` follows that arm64 physical
address flow, as recorded in the helper review.

The next relevant factory function is `arm64_memblock_init()` at Image VA
`0xffffff8009c2fce4` (offset `0x1bafce4`). Its bounded listing and existing
source comparison show the CONFIG_BLK_DEV_INITRD + nonzero-start branch:
page-align the range; reject and clear `initrd_start` if the range falls
outside the linear map; otherwise `memblock_remove(base,size)`,
`memblock_add(base,size)`, and `memblock_reserve(base,size)`. It later
reserves the initrd range and converts both globals from physical to kernel
virtual addresses before calling `early_init_fdt_scan_reserved_mem()`.

For the captured values, `base = 0x51100000` and
`PAGE_ALIGN(end) = 0x5156b000`, so the covered extent is `0x56b000` bytes.
It lies above the captured DRAM base `0x40000000` and well inside the
factory Image's 256-GiB linear-map window. Thus the Image's nonfatal
accessibility guard selects the retain/re-add/reserve branch for these
captured static inputs. This is branch evaluation from the saved FDT and
Image, not a claim that a particular CPU execution was observed.

The checked active-source locations are
`drivers/of/fdt.c::early_init_dt_check_for_initrd()` and
`arch/arm64/mm/init.c::arm64_memblock_init()` (active init source SHA-256
`2b967b498f096e7136a880c2aeb8959647f58dce7a429673e4471a2b66f32071`). The
property decode, accessibility guard, remove/add/reserve order, final reserve
and physical-to-virtual conversion agree at the bounded reviewed scope. No
source patch was indicated.

## Limits

This closes only the post-LK initrd-input-to-memblock branch for the
2026-11-25 factory-kernel capture. It does not identify the exact LK Thumb
writer of the `/memory` expansion or initrd properties, prove the same values
for attempt #103, close other reserved-memory nodes or allocator callbacks,
or establish compiler/object parity. No build, test, generated config,
device operation, boot, reboot, or flash was performed.
