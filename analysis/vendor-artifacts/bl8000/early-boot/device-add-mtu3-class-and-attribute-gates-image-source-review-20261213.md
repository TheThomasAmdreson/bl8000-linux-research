# Factory MTU3 OF device class/type/group gates in `device_add()`

## Artifact identity and evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory `device_add()` VA `0xffffff800887fad0`; exact function export is `device-add-image-evidence-20261213.json`.
- Factory `platform_device_alloc()` VA `0xffffff8008889180` and `device_initialize()` VA `0xffffff800887f944`; both were exported together from saved Ghidra project `bl8000-vendor-4.19-corrected` with `-readOnly -noanalysis`. Evidence: `mtu3-device-add-attrs-allocation-image-evidence-20261213.json`, SHA-256 `29df3d4af30ec957eae16368432343409bfa9cef24e4d533aa8a3d9e2b535046` (30 and 53 instructions; 10 and 77 exact-entry refs; both decompiles succeeded).
- Exact KALLSYMS names for `__kmalloc` and `arch_setup_pdev_archdata` are resolved in `mtu3-device-add-attrs-allocation-kallsyms-lookup-20261213.txt`.
- Factory `platform_bus_type` KALLSYMS VA `0xffffff8009e28e40`; complete 0x100-byte raw object dump is `platform-bus-type-image-bytes-full-20261213.txt`, SHA-256 `ab877df15379384c2a829fab5f67f2a5fb41e8141566e8da67ee00eda93820b7`.
- Corrected candidate layout evidence: `ufs-hba-layout-clang11-after-kobject-kabi-ufs-gap-20261205.txt`; fields used here are also checked against factory `device_add()` accesses. Layout dump is supporting offset-name evidence, not compiled-object parity.

## MTU3 device construction

Factory `platform_device_alloc()` calls `__kmalloc` at `0xffffff80083ee900` with the combined object/name allocation and flags `0x6080c0`. Active `include/linux/gfp.h` defines `___GFP_ZERO` as `0x8000`, which is present in that mask. The factory body then writes the platform name and ID, calls exact `device_initialize()`, sets the platform release callback, and invokes `arch_setup_pdev_archdata()`.

The factory `device_initialize()` body writes the kobject, device mutex, PM, devres, MSI and device-link initialization fields and calls the corresponding helpers. Its body contains no stores to the `struct device` fields `type` (`+0x78`), `class` (`+0x348`) or `groups` (`+0x350`). Active `device_initialize()` at `drivers/base/core.c:2117–2137` likewise does not assign those fields. They therefore remain zero from the factory zeroing allocation through this initializer.

The already reviewed factory `of_device_alloc()` path calls this allocator, then assigns OF node/fwnode, parent and name; `of_platform_device_create_pdata()` adds DMA masks, the platform bus and platform data before calling `of_device_add()`. The corresponding active source is `drivers/of/platform.c:114–161,173–204`. These setters do not assign `class`, `type` or `groups`. The `arch_setup_pdev_archdata()` active ARM64 weak implementation is empty. This is the static MTU3 OF creation path; no runtime allocation or registration success is asserted.

## Factory gates and selected bus callbacks

In `device_add()` the factory Image reads `dev->class` at `dev+0x348`, `dev->type` at `dev+0x78`, and `dev->groups` at `dev+0x350`, matching the corrected layout and active `drivers/base/core.c:1886–1908,2344–2380,2581–2585`. Given the zeroed MTU3 OF fields above, the class symlink and class/type/device attribute-group paths are skipped.

The inline `device_supports_offline()` gate checks the bus's `offline` and `online` callback pointers. In factory `platform_bus_type`, the corresponding slots at `+0x68` and `+0x60` are both zero in the full 0x100-byte data dump. This agrees with active `include/linux/device.h:1289–1292` and `drivers/base/platform.c:1170–1177`, whose initializer leaves both callbacks unset. The MTU3 path therefore skips the `online` sysfs attribute block too.

After the already reviewed initial `uevent` file and OF-node link, these gates take the no-class/no-type/no-device-groups/no-offline-attribute branch and continue to `bus_add_device()`. Existing `bus_add_device()` and platform-bus group reports cover the later selected bus attributes and their unwind.

## Result and limits

The factory allocation/initializer, active OF construction path, factory field tests, and exact platform-bus callback slots support the same no-class/no-extra-device-group path for an OF-created MTU3 platform device. No discrepancy or source patch is indicated. The reviewed `platform_notify` scan found only its read before these gates; its bounded evidence and the residual computed-alias limit are recorded in `device-add-platform-notify-and-uevent-image-source-review-20261213.md`.

This does not claim successful allocation, sysfs creation or MTU3 registration at runtime. It does not claim full compiled-object parity from the candidate layout dump, nor does it close other device types' class/type/group paths. Static only; no build, test, generated config, device action, boot or flash.
