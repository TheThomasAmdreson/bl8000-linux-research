# BL8000 xHCI `platform_get_irq(0)` and GIC mapping branch

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Authenticated merged base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.

## Factory consumer branch

Factory `xhci_mtk_probe()` is KALLSYMS VA `0xffffff80081176e0`. Its retained
raw listing calls `platform_get_irq(pdev, 0)` at
`0xffffff80081179fc`, after the two regulator gets, clock lookup/enable, and
before DMA-mask setup. The return is stored at `0xffffff8008117a00`; a
negative value branches to probe cleanup and is returned. The source mapping
and bounded probe flow are in `xhci-mtk-probe-image-source-review-20261214.md`.

The authenticated xHCI child `/usb0@11201000/xhci0@11200000` declares
`interrupts = <0 0x81 4>` and inherits root `interrupt-parent = <1>`; phandle
1 identifies the three-cell GICv3 node. This input is in
`factory-stock-merged-fdt-dtc-20261213.dts` and matches the FDT hash above.

## Image/source mapping chain

No new Ghidra export was needed. Reused the retained factory
`platform_get_irq()` and `of_irq_get()` raw, pseudocode and xref batch in
`mtu3-platform-get-irq-chain-image-source-review-20261213.md`, plus the
factory IRQ-domain exports and reviews referenced below.

- `platform_get_irq(pdev, 0)` first calls `of_irq_get(of_node, 0)`. A positive
  mapping returns immediately; `-EPROBE_DEFER` returns immediately; other
  nonpositive OF results fall back to the platform resource array. The active
  `drivers/base/platform.c` SHA-256 is
  `a93d022205066fb569b9cb2fad095179238a0722f7f3ba1aa902edcac165cc9a`.
- Factory `of_irq_get()` parses one specifier, looks for a wired domain then
  any matching domain, returns `-EPROBE_DEFER` if none exists, and otherwise
  calls `irq_create_of_mapping()`. Active `drivers/of/irq.c` SHA-256 is
  `c999bbf4870a39cf990960662c85acc04b57b92d4c5a650ac876cceaf0a5aebb`.
- The factory fwspec mapping and GIC selector path is bounded in
  `mtu3-fwspec-mapping-image-source-review-20261212.md` and
  `mtu3-of-irq-domain-selection-image-source-review-20261212.md`. For this
  xHCI tuple, interrupt type 0 selects a GIC SPI; hardware INTID is
  `0x81 + 32 = 161`; flags 4 mean level-high under active GICv3 translation.
  The root GIC domain is selected for this three-cell SPI specifier. Active
  `kernel/irq/irqdomain.c` SHA-256 is
  `4bad585d8755de0649a91ee01661a0720b7ae4821db27f631b3ff3de3ccbfb7b`; active
  `drivers/irqchip/irq-gic-v3.c` SHA-256 is
  `77e2ebd3ba9a3966f9adfbc6b553f8d88aba30b94569beb1a80ca5de4982eb4d`.

If OF mapping returns `-EPROBE_DEFER`, xHCI returns it from probe before
`usb_add_hcd()`. The exact factory `mtk_xhci_driver.prevent_deferred_probe`
field is zero, so the platform wrapper preserves that result; the
`really_probe()` deferred-list and retry path is documented in
`xhci-platform-probe-defer-policy-image-source-review-20261215.md`.

## Bounded conclusion and limits

This closes the static xHCI IRQ request and possible defer branch for the
authenticated factory FDT. It does not prove that the GIC domain was
registered, mapping succeeded, a Linux virq was allocated, resource fallback
was reached, or the xHCI probe executed. A runtime `irq_domain` state or
interrupt delivery is not inferred. No Image/source discrepancy or source
patch was found. No build, test, config generation, device access, boot, flash,
or #103 runtime attribution was performed.
