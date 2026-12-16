# Earliest source-supported xHCI supplier defer candidate

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Authenticated merged base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`  
Scope: static composition of retained Image exports, FDT inventory and active source; no new Ghidra export.

Factory KALLSYMS identifies `xhci_mtk_probe` at `0xffffff80081176e0`.
Retained bounded raw listing `xhci-mtk-probe-stock-disassembly-20261214.s`
has SHA-256 `e751f68f9e1a07104177f49cba594bdfe16f7618661904cc05e8aedc6a57ef44`;
its pseudocode and KALLSYMS range are documented in
`xhci-mtk-probe-image-source-review-20261214.md`. The active
`drivers/usb/host/xhci-mtk.c` hash is
`46a7714e938b06022327b4aaec8f2fa1c2f26ad7f9209986c5ad616740b97fb0`.

## Factory probe order

Factory `xhci_mtk_probe` is at `0xffffff80081176e0`. The retained function
listing and pseudocode establish this resource sequence:

1. `devm_regulator_get(dev, "vbus")` at `0xffffff8008117780`;
2. `devm_regulator_get(dev, "vusb33")` at `0xffffff80081177bc`;
3. mandatory `devm_clk_get(dev, "sys_ck")` call at
   `0xffffff80081177f4` (string setup begins at `0xffffff80081177ec`);
4. optional clock lookups for `ref_ck`, `mcu_ck`, and `dma_ck`;
5. after regulator and clock enables, `platform_get_irq(pdev, 0)` at
   `0xffffff80081179fc`.

The authenticated xHCI child has no `vbus-supply` or `vusb33-supply` property.
The retained regulator lookup review finds no static matching consumer map or
regulator-name entry in this FDT; under the captured full-constraints path,
an exhausted normal regulator lookup can use the dummy regulator. This means
the two requests have no direct missing-OF-phandle defer edge in this FDT.
It does not prove their runtime lookup result or exclude dynamically supplied
aliases/maps.

The first mandatory FDT-backed supplier lookup is therefore `sys_ck`:
`<0x45 0x33>`. Phandle `0x45` identifies the enabled
`mediatek,mt6877-infracfg_ao` provider, and ID `0x33` (51) selects
`ifrao_ssusb_xhci`. The factory CCF lookup begins with `-EPROBE_DEFER` and
leaves it unchanged when no registered OF clock provider matches the phandle.
Thus, if this provider is absent when the consumer lookup runs, the mandatory
`sys_ck` get returns `-EPROBE_DEFER`, and `xhci_mtk_probe` returns it before
IRQ lookup. If the provider exists but its ID-51 gate constructor failed, its
onecell slot remains `ERR_PTR(-ENOENT)` and the lookup returns `-ENOENT`; if
the slot was registered, it can return a clock handle. Provider-list and slot
state at any boot are unknown.

For a successful `sys_ck` get, the optional clocks are queried before enable.
The captured xHCI node has no specifier for `ref_ck`, `mcu_ck`, or `dma_ck`;
an absent optional lookup can become NULL, and CCF's NULL prepare/enable paths
are no-ops. The factory enable helper's order is `ref_clk`, `sys_clk`,
`mcu_clk`, `dma_clk`; it returns a clock callback error with the already
enabled prefix unwound. The Image and active helper match at bounded scope.
Thus a missing optional clock name alone is not an earlier defer than the
required `sys_ck` lookup. This does not establish a successful `sys_ck`
preparation/enable or any runtime callback result.

If the earlier gets and clock enable succeed, the later IRQ lookup provides
another conditional defer edge. The FDT tuple `<0 0x81 4>` selects GIC SPI
INTID 161, and `of_irq_get()` returns `-EPROBE_DEFER` if no matching IRQ
domain exists. This edge is after `sys_ck` in the xHCI probe order.

## What driver core does with a defer

For the exact factory `mtk_xhci_driver` object, `prevent_deferred_probe` is
zero. The platform wrapper therefore preserves a callback return of
`-EPROBE_DEFER`; `really_probe()` can enqueue the registered child for later
deferred probing. A later bind/trigger or deferred-probe work can dispatch
another probe attempt. These are conditional source semantics, not proof that
the xHCI callback ran, returned defer, was queued, retried or succeeded.

Initcall order adds a separate gate: `mtu3_driver_init` precedes
`xhci_mtk_init` at level 6. The initial OTG route can populate then depopulate
the child before the MTK xHCI driver is registered, while other branches can
leave a child for the later driver attach scan. The retained order report
establishes these possible control-flow sequences, not which occurred. A
deferred PHY lookup in the parent MTU3 probe can also prevent child creation
and xHCI probe from being reached at all.

## Bounded conclusion

The earliest directly evidenced DT-provider defer candidate in the xHCI
resource sequence is mandatory `sys_ck` (IFRAO phandle `0x45`, ID 51),
conditional on the provider being absent at that lookup. A missing GIC IRQ
domain is a later candidate. This ranks source branches; it does not identify
the result of any “first attempt” on the phone. The final LK-mutated #103 FDT,
provider-list/slot state, whether the xHCI child existed at driver registration,
and the first probe's errno are not established. No #103 runtime or pstore
claim is made.

Evidence is reused from `xhci-mtk-probe-image-source-review-20261214.md`,
`xhci-regulator-vbus-vusb33-image-source-fdt-review-20261214.md`,
`xhci-sys-ck-provider-defer-image-source-fdt-review-20261214.md`,
`xhci-platform-irq-lookup-image-source-fdt-review-20261215.md`,
`xhci-platform-probe-defer-policy-image-source-review-20261215.md`, and
`xhci-driver-initcall-order-image-source-review-20261215.md`. Active source
hashes for current `xhci-mtk.c`, `platform.c`, and `of/irq.c` are respectively
`46a7714e938b06022327b4aaec8f2fa1c2f26ad7f9209986c5ad616740b97fb0`,
`a93d022205066fb569b9cb2fad095179238a0722f7f3ba1aa902edcac165cc9a`, and
`c999bbf4870a39cf990960662c85acc04b57b92d4c5a650ac876cceaf0a5aebb`.
No source patch. No build, test, config generation, device access, boot or
flash was performed.

## Addendum — earlier regulator fallback boundary

The two regulator gets precede `sys_ck`, so their fallback must be accounted
for before calling `sys_ck` the earliest *supplier-defer candidate*. The
factory initcall table places `regulator_init()` at core-initcall level; its
body calls `regulator_dummy_init()` before OF population and the level-6 USB
drivers. The retained factory instructions for `regulator_dummy_init()` at
`0xffffff8009c5ba5c` show dummy platform-device allocation/add followed by
dummy platform-driver registration. The retained `dummy_regulator_probe`
instructions at `0xffffff80086f7354` assign `regulator_register()`'s return to
`dummy_regulator_rdev` before testing `IS_ERR()` and returning an error. The
active `drivers/regulator/core.c` and `drivers/regulator/dummy.c` retain these
same operations (`regulator_init()` calls the void dummy initializer and
`_regulator_get()` handles a plain `-ENODEV` by selecting the global dummy
pointer under full constraints).

For the captured xHCI FDT, absent `vbus-supply`/`vusb33-supply` alone therefore
does not yield the regulator lookup's provider-defer result: after no map/name
match, the ordinary get takes the dummy path, assuming the dummy provider was
registered successfully. A failure before the dummy probe can leave the
global pointer NULL; a `regulator_register()` failure stores an error pointer.
The factory normal-get fallback then dereferences the global pointer without
an error/null guard. Those are source-supported conditional failure paths,
not evidence of an observed crash or an `-EPROBE_DEFER` on a boot. They mean
that ranking `sys_ck` as the first supplier-defer candidate is conditional on
the earlier regulator requests completing safely. The exact runtime dummy
provider state remains unknown.

Evidence: `mtu3-vusb33-regulator-dummy-image-source-review-20261212.md`,
`regulator-dummy-initialization-ghidra-readonly-export-20261212.txt`, the
factory `xhci_mtk_probe` export above, and the authenticated factory initcall
inventory. Active source hashes: `drivers/regulator/core.c`
`8e8af5930c48de6389c1f9cdaf5645192888b6554f9d6bf31d7fa4ffff4e0c72`,
`drivers/regulator/dummy.c`
`c112ca05821d980fcb29e33ba08fcbe094c650d29ac57e9259b1b8a2fa8221d2`, and
`drivers/usb/host/xhci-mtk.c`
`46a7714e938b06022327b4aaec8f2fa1c2f26ad7f9209986c5ad616740b97fb0`.
No new Ghidra export or source patch was needed.
