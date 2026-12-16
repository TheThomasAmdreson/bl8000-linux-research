# `of_platform_device_create_pdata` reserved-memory edge — Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS function: `of_platform_device_create_pdata`, VA `0xffffff8008e72bb8` (Image offset `0xdf2bb8`).  
Checked callee: `of_reserved_mem_device_init_by_idx`, VA `0xffffff8008e7a79c` (Image offset `0xdfa79c`).  
Active tree: `sources/linux-4.19.191-stock-reconstruction`; before this correction `drivers/of/platform.c` SHA-256 was `0f4db87ab09daa894b00cddb4e873f3ab747e64071a5c2a2cab41346f6e8eeb6`; after correction it is `78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`.

## Evidence available for this address

Saved Image listing: `of-platform-device-create-pdata-stock-disassembly-20261202.s`, covering function offset `0xdf2bb8..0xdf2ca0`. It supplies raw instructions, but the dedicated saved Ghidra export has no pseudocode or complete reference-manager xrefs. Existing reports identify `of_platform_default_populate_init` and `of_platform_bus_create` as callers; this is partial caller evidence, not a complete xref inventory. No table is consumed on the selected call edge. The exact KALLSYMS callee mapping is retained in `reserved-memory-kallsyms-20261202.txt`.

## Confirmed Image/source discrepancy and minimal correction

At `0xdf2c54`, the Image calls `of_msi_configure`. It then loads the device pointer (`x0 = &dev->dev`, via the previously formed `x22`), loads the device's OF node into `x1`, sets `w2 = 0`, and calls `of_reserved_mem_device_init_by_idx` at `0xdf2c64`. The return value is not tested: the next call at `0xdf2c6c` is `of_device_add`. Thus the checked behavior is exactly `of_msi_configure(&dev->dev, dev->dev.of_node); of_reserved_mem_device_init_by_idx(&dev->dev, dev->dev.of_node, 0); of_device_add(dev);`, with the reserved-memory return ignored.

Before correction, active `drivers/of/platform.c` called MSI configuration and then `of_device_add` directly. This was a real source omission, not just missing proof: the Image call instruction and KALLSYMS identify the intervening helper. The factory configuration artifacts record `CONFIG_OF_RESERVED_MEM=y` (`stock-config-exact-autoconf-20261205.h` and `stock-config-olddefconfig-20261205.config`); the active defconfig's resolved evidence also records it enabled. The API declaration is present in `include/linux/of_reserved_mem.h`, and the active implementation assigns a `memory-region` reservation to the device and configures DMA ops on a successful match. LK's handoff function review independently records LK-generated reserved-memory phandles and device `memory-region` properties (`lk-handoff-function-map-20261130.md`); that is supporting context, not proof that this particular populated node used the property on a given boot.

The active source now includes `<linux/of_reserved_mem.h>` and calls the helper with the exact Image arguments/order immediately after MSI setup. It deliberately does not branch on the helper result, matching Image control flow. This is the minimal correction justified by the factory binary.

## Bounds

This closes only the `of_platform_device_create_pdata` reserved-memory call/ordering edge. It does not show that a particular node received reserved memory at runtime, does not identify which LK-generated `memory-region` nodes were present in #103, and does not close `of_device_alloc`, full `of_platform_bus_create`, or overall population/provider ordering. No pseudocode was exported because the raw listing already exposes the decisive straight-line call and argument setup; the exact entry xrefs remain partial. No build, test, config generation, device action, boot or flash was performed.
