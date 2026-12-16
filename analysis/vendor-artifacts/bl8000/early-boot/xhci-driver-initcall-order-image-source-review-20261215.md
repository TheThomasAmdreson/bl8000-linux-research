# Factory MTU3/xHCI driver initcall order and first-match boundary

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Embedded config SHA-256: `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`  
Authenticated merged base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.

## Factory ordering evidence

The saved factory initcall inventory decodes 1,030 descriptors from the exact
Image. The relevant entries are in `initcall-descriptor-callbacks-20261201.md`:

| Image offset | Level | Callback | Source mapping |
|---|---:|---|---|
| `0x01cb8388` | `3s` | `of_platform_default_populate_init` | Default OF device population |
| `0x01cb93e0` | `6` | `mtu3_driver_init` | `module_platform_driver(mtu3_driver)` |
| `0x01cb93e8` | `6` | `xhci_hcd_init` | Generic xHCI core initialization |
| `0x01cb93f0` | `6` | `xhci_mtk_init` | MTK platform driver registration |
| `0x01cb9d60` | `7` | `deferred_probe_initcall` | Enable/flush deferred probes |

`xhci_mtk_init()` is factory KALLSYMS VA `0xffffff8009c26c44`; its retained
Ghidra entry refs include the CFI entry at `0xffffff80092714a0`, which calls
the function. The exact wrapper registers `mtk_xhci_driver` through
`__platform_driver_register()`. The CFI entry is not source-named from the
adjacent `usb_disabled.cfi_jt` label; identity comes from the initcall
descriptor, the function reference, and KALLSYMS.

The Image's level-6 descriptor order therefore puts the MTU3 driver
registration before MTK xHCI driver registration. Exact embedded config has
`CONFIG_USB_MTU3=y`, `CONFIG_USB_MTU3_DUAL_ROLE=y`, and
`CONFIG_USB_XHCI_MTK=y`. Active `mtu3_plat.c` uses
`module_platform_driver(mtu3_driver)`; active `xhci-mtk.c` uses
`module_init(xhci_mtk_init)`. Both macros resolve to level-6 initcalls for
built-in drivers. Existing factory `driver_register()` evidence shows that
ordinary built-in platform-driver registration takes synchronous attach when
the driver's `probe_type` is default and owner is NULL; the exact xHCI init
wrapper passes NULL owner, and its object bytes show default `probe_type`.
`driver_attach()` scans existing devices. If the child is added later,
`device_add()` reaches `bus_probe_device()` instead.

## Composed OTG branch and limits

The factory MTU3 probe route and authenticated FDT are separately documented
in `mtu3-host-of-platform-xhci-child-create-image-source-review-20261214.md`:
OTG probe attempts `ssusb_host_init()` before role-switch initialization, and
host init populates the direct xHCI child. The initial role-switch `NONE`
branch is documented in
`mtu3-stock-otg-initial-none-active-tree-revalidation-20261215.md`; with the
captured OTG properties it attempts `of_platform_depopulate()` during HOST
exit. Under this successful initial-probe branch, the child can be created
and depopulated while the MTK xHCI driver has not yet reached its later level-6
registration. That transient child cannot probe against this not-yet-
registered driver.

The child may instead be absent at that point if MTU3 probe failed or deferred
before host init; a successful driver-bound trigger can retry it before
level 7, while `deferred_probe_initcall` provides a later level-7 sweep. The
factory xHCI registration is still a separate later level-6 callback. If an
xHCI child exists when that driver registers, synchronous `driver_attach()`
can match it; if created later, normal device-add probing can match it. Static
compatible eligibility is confirmed in
`xhci-mtk-of-match-image-source-review-20261215.md`.

This composes source branches and exact factory descriptor order. It does not
prove any initcall ran, that MTU3 probe reached host init, that a child
survived until xHCI registration, which driver attach path ran, or that a
particular xHCI probe deferred/retried. Other initcall-triggered work can
change device presence between the listed callbacks. No source discrepancy or
patch was found. No build, test, config generation, device access, boot, flash,
or #103 runtime attribution was performed.
