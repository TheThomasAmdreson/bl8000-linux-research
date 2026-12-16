# BL8000 xHCI mandatory `sys_ck` lookup — Image/source/FDT review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Authenticated merged base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`  
Active-source hashes: `xhci-mtk.c` `1b3b96d25c9d3a17dfe166c38210e1516a365dfc2ca380aac58bfd086b2d8fdf`; `clk-devres.c` `63d7705c93c2e54144cc9036be5cd402bf4bf37748cd69a76050d79a956fedc1`; `clkdev.c` `cc6fa2bcd46c71ed754f3174882d913f1288024c5f73980d80f5643d007bd556`; `clk.c` `984476566ec133fb7aac3ace37609a4a9bcb1530d1763fd9fc687d0703c1d5bb`; `clk-mt6877.c` `33baf331dbf65439e1900308aa87fa8742fd0db200846e8ac800555270235f98`.

## Factory consumer branch

In `xhci_mtk_probe` at VA `0xffffff80081176e0`, the bounded raw listing at
`0xffffff80081177ec..0xffffff80081177fc` supplies the exact `"sys_ck"`
string (`0xffffff80098439bf`) to factory `devm_clk_get` at
`0xffffff80086ae0dc`. It stores the result in the xHCI state, checks the error
pointer, logs and returns the error on failure. This is after `vbus` and
`vusb33` and before optional `ref_ck`, `mcu_ck`, `dma_ck`. The caller behavior
matches active `xhci-mtk.c::xhci_mtk_clks_get()` at lines 222-241: `sys_clk`
uses mandatory `devm_clk_get`, and an error is returned; the optional clocks
follow only after it succeeds. Image evidence is retained in
`xhci-mtk-probe-stock-disassembly-20261214.s`,
`xhci-mtk-probe-ghidra-pseudocode-20261214.c`, and
`xhci-mtk-probe-kallsyms-range-20261214.txt`.

The saved generic Image/source closure
`clock-consumer-provider-lookup-image-source-review-20261211.md` covers the
same `devm_clk_get` → `clk_get` → OF-provider lookup chain: the devres wrapper
preserves clock errors, `clk_get` returns a valid OF result or
`-EPROBE_DEFER` directly, and `__of_clk_get_from_provider()` starts at
`-EPROBE_DEFER` and leaves it unchanged if no registered provider node
matches. The factory provider source review
`clock-of-provider-image-source-review-20261211.md` covers provider-list
publication, rollback, and the onecell getter. No generic callee export was
needed again.

## Authenticated provider edge and ordering

The enabled factory xHCI node `/usb0@11201000/xhci0@11200000` declares only
`sys_ck = <0x45 0x33>`. FDT phandle `0x45` resolves to
`/syscon@10001000`, compatible `mediatek,mt6877-infracfg_ao`, with one clock
cell. Argument `0x33` is ID 51. Factory clock-table data identifies ID 51 as
`ifrao_ssusb_xhci`, parent `fssusb_xhci_ck`; the extracted selected row is in
`clock-evidence/selected-tables.txt`, and the 163-entry parity audit is
`mt6877-clock-init-and-usb-supplier-audit-20261201.md`. Active
`clk-mt6877.c:2101-2102` contains the corresponding descriptor.

The same MT6877 audit records the factory `clk_mt6877_ifrao_probe` body: it
allocates the onecell table, attempts registration of its gate descriptors,
then adds the OF clock provider. Provider registration errors are returned.
Its initcall inventory places the built-in MT6877 per-block driver registration
at level 3, the root clock init at level 3s, and default OF platform population
at level 3s. The xHCI device is a child populated later under MTU3's level-6
probe. This gives the IFRAO provider an earlier static registration
opportunity. It does not prove that the provider node was created, the probe
completed successfully, or the provider entry existed when the consumer
looked it up.

The earlier “no-error” branch in this report is corrected by
`xhci-sys-ck-onecell-slot-image-source-correction-20261215.md`: factory
`clk_mt6877_ifrao_probe()` allocates 63 entries through
`mtk_alloc_clk_data()` before registering the table. The allocator initializes
every entry to `ERR_PTR(-ENOENT)`. xHCI ID 51 is in range; if its individual
gate constructor fails, `mtk_clk_register_gates()` logs and continues without
overwriting that sentinel, and the IFRAO probe still attempts provider
publication. The onecell getter returns the sentinel, so a present provider
with this failed entry yields `-ENOENT`, not a successful NULL handle. Missing
provider remains the separate `-EPROBE_DEFER` path. The exact provider/slot
state at any boot is still unknown.

## Finding and limits

For the captured factory FDT, the first xHCI clock request is mandatory
`sys_ck` and its supplier identity is established as IFRAO ID 51. If the
provider entry for phandle `0x45` is absent from the OF clock-provider list at
that lookup, the Image/source path can return `-EPROBE_DEFER`, and xHCI
propagates it. Factory initcall/OF-population ordering gives the provider an
earlier registration opportunity but cannot prove successful publication.
If the provider is published and ID 51 registration failed, the initialized
onecell sentinel is `ERR_PTR(-ENOENT)`, not NULL; xHCI's mandatory clock
lookup returns that error. If registration succeeded, the consumer receives
the clock handle. The provider-list membership and whether ID 51 registered
successfully remain runtime unknowns; they are not required to reconstruct
these source branches.

This does not establish a final LK FDT for any boot, provider binding or
deferred retry, enabled clock state, child binding, or USB enumeration. The
optional-clock missing-name branches and xHCI clock enable/unwind are covered
in `xhci-mtk-probe-image-source-review-20261214.md` and
`xhci-mtk-clks-enable-image-source-review-20261214.md`. No source discrepancy
or patch was found. No build, test, config generation, device access, boot,
flash, or pstore evidence was used.
