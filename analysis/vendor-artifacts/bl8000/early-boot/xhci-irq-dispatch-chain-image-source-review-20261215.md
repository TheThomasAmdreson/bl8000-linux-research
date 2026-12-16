# Factory xHCI IRQ registration and callback dispatch

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.

The exact generic `xhci_hc_driver` object begins at VA
`0xffffff8009b149b0`. `struct hc_driver.irq` follows three 8-byte fields,
so it is at `+0x18`, VA `0xffffff8009b149c8` (Image offset `0x01a949c8`).
Reading the factory Image yields `0xffffff8009253264`, the KALLSYMS entry
`xhci_irq.cfi_jt`. Its thunk targets `xhci_irq` at
`0xffffff8008cbe1d4`. The adjacent `flags` at `+0x20` contain `0x45`,
consistent with the structure layout.

Factory `xhci_init_driver()` at `0xffffff8008cb0e6c` copies `0x1b8` bytes
from this generic table to the MediaTek HCD table. It then changes private
size at `+0x10`, and conditionally replaces only `reset` and `start` at
`+0x28` and `+0x30`. It does not modify the IRQ callback at `+0x18`.
`xhci_mtk_init()` supplies the MediaTek destination and overrides. The
`xhci_mtk_probe()` export then passes the resulting driver to creation of
primary and shared HCDs.

The factory KALLSYMS table identifies `usb_hcd_irq` at
`0xffffff8008c8a690` and `xhci_irq` at `0xffffff8008cbe1d4`. The saved
`usb-add-hcd-image-source-review-20261214.md` verifies that the primary HCD
with nonzero IRQ registers `usb_hcd_irq()` through `request_threaded_irq()`.
The active `xhci_mtk_probe()` passes the IRQ from `platform_get_irq(pdev,0)`
to `usb_add_hcd()` for both primary and shared HCDs. Thus static evidence
establishes the configured chain from IRQ registration through
`usb_hcd_irq()` and the copied `hc_driver.irq` slot to `xhci_irq()`.

This establishes factory configuration and control flow only. It does not
prove the IRQ resource was positive, HCD registration succeeded, an interrupt
arrived, or the handler executed at runtime. No source patch was needed.
Static audit only.
