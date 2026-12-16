# Factory xHCI child unregister → platform-driver remove dispatch

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Authenticated merged base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.

## Evidence used

All new Ghidra exports below query the saved project with `-readOnly -noanalysis`;
no Image import, reanalysis, or project mutation occurred.

- `xhci_mtk_init`, VA `0xffffff8009c26c44`: raw instructions/pseudocode and
  incoming refs in `xhci-mtk-init-ghidra-evidence-20261215.txt` and
  `xhci-mtk-init-xrefs-20261215.txt`. It passes the address of
  `mtk_xhci_driver` (`0xffffff8009da07a0`) and a NULL owner to
  `__platform_driver_register` (`0xffffff8008889768`). Exact KALLSYMS maps
  are in `xhci-mtk-registration-target-kallsyms-lookup-20261215.txt`.
- `__platform_driver_register`, VA `0xffffff8008889768`: saved raw,
  pseudocode and direct refs in `platform-driver-register-ghidra-evidence-20261215.txt`
  and `platform-driver-register-xrefs-20261215.txt`. Its CFI stores install
  `platform_drv_probe`, `platform_drv_remove`, and `platform_drv_shutdown`
  at outer `platform_driver` offsets `+0x60`, `+0x70`, `+0x78`, sets bus and
  owner, then calls `driver_register()` with the embedded `device_driver` at
  `+0x28`. Active `drivers/base/platform.c:635–649` agrees.
- `mtk_xhci_driver`, VA `0xffffff8009da07a0`: exact factory KALLSYMS identity
  and VA are in `platform-remove-dispatch-kallsyms-expanded-20261215.txt`.
  Saved-project bytes and references are in
  `xhci-platform-driver-data-bytes-20261215.txt`: the first two words are
  CFI entries `0xffffff800926f234` and `0xffffff800926f238`, corresponding to
  the platform driver's first two slots (`probe`, `remove`). The second CFI
  entry branches to `xhci_mtk_remove` at `0xffffff8008117e04`, as shown by
  `xhci-mtk-remove-cfi-entry-image-disassembly-20261215.s`. Active
  `drivers/usb/host/xhci-mtk.c:673–681` initializes the same `.probe` and
  `.remove` fields.
- Factory `device_release_driver_internal` (`0xffffff8008886b6c`),
  `device_release_driver` (`0xffffff8008886e44`), and `platform_drv_remove`
  (`0xffffff8008889898`) raw instructions/pseudocode are batched in
  `platform-remove-dispatch-ghidra-evidence-20261215.txt`. Their incoming
  refs are in `device-release-driver-internal-xrefs-20261215.txt`,
  `device-release-driver-xrefs-20261215.txt`, and
  `platform-drv-remove-xrefs-20261215.txt`. The generic remove callback CFI
  entry `0xffffff80092727b0` branches to `platform_drv_remove` at
  `0xffffff8008889898`; retained in
  `platform-drv-remove-cfi-entry-image-disassembly-20261215.s`.
- Exact factory symbol/data addresses are in
  `platform-remove-dispatch-kallsyms-expanded-20261215.txt`, including
  `device_release_driver_internal`, `device_release_driver`,
  `platform_drv_remove.cfi_jt`, `platform_drv_remove`, `mtk_xhci_driver`, and
  the CFI entry for `xhci_mtk_remove`. The exact `platform_bus_type` symbol
  lookup is in `platform-remove-dispatch-bus-type-kallsyms-20261215.txt`.
- Active-source hashes: `drivers/base/core.c`
  `6d6d986d5c6cc92e1cbdc39d9a7e53bd28e85680a9633753802c5e3d7d24c21a`;
  `drivers/base/bus.c`
  `69027f3878a9b8e382bd00d8df95fcfd4ff5b30eee18de90254cdfe2eaad4add`;
  `drivers/base/dd.c`
  `8947ab9fbc3c84e9816ef4c64cd6b827ba1873f949210be30320c5ff8f671134`;
  `drivers/base/platform.c`
  `a93d022205066fb569b9cb2fad095179238a0722f7f3ba1aa902edcac165cc9a`;
  `drivers/usb/host/xhci-mtk.c`
  `46a7714e938b06022327b4aaec8f2fa1c2f26ad7f9209986c5ad616740b97fb0`.

The upstream caller chain reuses the already retained exact-Image reports for
`of_platform_device_destroy()` → `platform_device_unregister()` in
`mtu3-otg-host-exit-depopulate-image-source-review-20261215.md`,
`device_del()` in `device-del-main-cfg-image-source-review-20261214.md`, and
`bus_remove_device()` in `bus-remove-device-image-source-review-20261214.md`.
Those reports establish that platform unregister reaches `device_del()`,
whose bus-removal path calls `device_release_driver()`.

## Selected Image branch and source comparison

The exact factory `device_release_driver()` wrapper calls
`device_release_driver_internal(dev, NULL, NULL)`. In the retained internal
body, once a bound driver's removal is underway, it loads `dev->bus->remove`
from bus offset `+0x50`. If non-NULL it calls that function; otherwise it
loads `dev->driver->remove` and calls it when present. This matches active
`drivers/base/dd.c::__device_release_driver()` and
`device_release_driver_internal()` (around lines 932–1045).

The exact factory `platform_bus_type` is at `0xffffff8009e28e40` according to
KALLSYMS. The `bus_type.remove` field is offset `+0x50` in the active
`include/linux/device.h` layout; Ghidra read-only bytes at the exact field VA
`0xffffff8009e28e90` are zero. The active platform-bus initializer at
`drivers/base/platform.c:1170–1177` also has no `.remove` member. Therefore
the platform-bus path selects the factory fallback to `dev->driver->remove`.

For `mtk_xhci_driver`, `xhci_mtk_init()` passes outer object
`0xffffff8009da07a0` to the factory `__platform_driver_register()` wrapper.
That wrapper writes the generic `platform_drv_remove` CFI entry at outer
object `+0x70`, which is the embedded `device_driver.remove` field at
`device_driver` offset `+0x48` because the embedded structure begins at
outer `+0x28`. When called, `platform_drv_remove()` subtracts `0x20` from the
embedded driver pointer to recover the outer `platform_driver`, loads its
`.remove` field at outer `+0x8`, and calls it with the platform device.
The factory object's `+0x8` CFI entry branches to the factory
`xhci_mtk_remove()` body. This matches active
`drivers/base/platform.c:612–649`,
`include/linux/platform_device.h:180–191`, and
`drivers/usb/host/xhci-mtk.c:592–613,673–681`.

**Bounded result:** if a created xHCI child is bound to this platform driver
when OF depopulation unregisters it, factory control flow reaches
`xhci_mtk_remove()`. Its HCD, scheduler, clock, regulator, and runtime-PM
cleanup body matches active source as recorded in
`mtu3-otg-host-exit-depopulate-image-source-review-20261215.md`.

## Limits

This closes the static dispatch path, not a runtime event. It does not prove
the child was created, the xHCI driver bound, `of_platform_depopulate()` ran,
or the remove callback executed. If no driver is bound, the driver-core
release path does not call `platform_drv_remove()`. The earlier
`failed to initialize host` branch remains unrelated: individual child
population errors are ignored by the reviewed factory
`of_platform_populate()` path. No Image/source mismatch or source patch was
found. No build, test, config generation, device access, boot, flash, or
runtime/pstore attribution was performed.
