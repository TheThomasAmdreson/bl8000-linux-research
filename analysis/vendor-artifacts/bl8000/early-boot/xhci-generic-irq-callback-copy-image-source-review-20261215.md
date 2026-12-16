# Factory xHCI IRQ callback propagation into MediaTek HCD table

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.

## Evidence and identities

The saved `xhci-callback-chain-ghidra-evidence-20261214.json` contains
`xhci_init_driver()` at `0xffffff8008cb0e6c` with pseudocode and raw
instructions. `xhci-mtk-hc-driver-callback-table-image-bytes-20261214.txt`
records the generic table and override objects. Factory KALLSYMS resolves
`usb_hcd_irq` to `0xffffff8008c8a690`, `xhci_irq` to
`0xffffff8008cbe1d4`, and `xhci_irq.cfi_jt` to `0xffffff8009253264`.
The byte-derived `usb_hcd_irq` range is retained in
`usb-hcd-irq-raw-range-20261214.json`.

## Table field proof

The generic table starts at `0xffffff8009b149b0` (Image offset
`0x01a949b0`). Active `include/linux/usb/hcd.h` declares `hc_driver.irq`
after `description`, `product_desc`, and `hcd_priv_size`. On the 64-bit
factory layout those occupy offsets `0x00`, `0x08`, and `0x10`, placing
`irq` at `+0x18`. Reading the exact Image bytes at that address yields
`0xffffff8009253264`, which KALLSYMS identifies as `xhci_irq.cfi_jt`.
The adjacent field at `+0x20` is flags (`0x45`), which independently fits
the declared structure order. The CFI thunk branches to `xhci_irq` body at
`0xffffff8008cbe1d4`.

`xhci_init_driver()` copies `0x1b8` bytes from the generic table into the
MediaTek destination. Its body then adjusts `hcd_priv_size` at destination
`+0x10`. It replaces only `reset` at `+0x28` and `start` at `+0x30` when the
corresponding override pointers are non-NULL. There is no write to `irq` at
`+0x18`, so the generic `xhci_irq` callback is retained in the MediaTek HCD
table. `xhci_mtk_init()` passes the exact table destination and override
object to this function. `xhci_mtk_probe()` later passes the resulting table
to primary and shared HCD creation. `usb_add_hcd()` registers
`usb_hcd_irq()` through `request_threaded_irq()`, and that wrapper dispatches
through `hcd->driver->irq`.

## Conclusion and limits

The static factory table path is established as
`xhci_mtk_probe()` → copied MediaTek `hc_driver` → `usb_hcd_irq()` →
`xhci_irq()`. This proves callback configuration in the Image and its
preservation by the copy/override routine. It does not prove that the
MediaTek initcall ran, HCD creation succeeded, an IRQ was delivered, or the
handler ran at runtime. Active-source field order and the bounded factory
Image data agree; no source patch was required. Static audit only.
