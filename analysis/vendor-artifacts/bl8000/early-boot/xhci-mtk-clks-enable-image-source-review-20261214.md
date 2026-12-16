# BL8000 xHCI clock-enable helper — Image/source/FDT review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active `drivers/usb/host/xhci-mtk.c` SHA-256:
`1b3b96d25c9d3a17dfe166c38210e1516a365dfc2ca380aac58bfd086b2d8fdf`  
Active `drivers/clk/clk.c` SHA-256:
`984476566ec133fb7aac3ace37609a4a9bcb1530d1763fd9fc687d0703c1d5bb`.

## Evidence

Factory KALLSYMS identifies `xhci_mtk_clks_enable` at
`0xffffff80081182f8` and the next function `xhci_mtk_host_enable` at
`0xffffff8008118458`; the bounded body is `0xffffff80081182f8..0xffffff8008118457`.
See `xhci-mtk-clks-enable-kallsyms-range-20261214.txt`. The focused Ghidra 12.2
DEV export contains 88 instructions, pseudocode and direct outgoing references:
`xhci-mtk-clks-enable-stock-disassembly-20261214.s`,
`xhci-mtk-clks-enable-ghidra-pseudocode-20261214.c`, and
`xhci-mtk-clks-enable-ghidra-references-20261214.txt`. It used the verified
Image base `0xffffff8008080000`, raw Image SHA above, and a disposable project
with whole-Image auto-analysis disabled. The saved project/archive was not
modified. The single incoming edge returned is the probe call at
`0xffffff80081179e8`; this is not an exhaustive whole-Image caller inventory.
No data table is used. Export script:
`xhci-mtk-clks-enable-targeted-export-script-20261214.java`.

## Factory behavior and source comparison

Image calls `clk_prepare()` then `clk_enable()` for each handle in this order:
`ref_clk`, `sys_clk`, `mcu_clk`, `dma_clk`. These target identities are
confirmed by factory KALLSYMS and the retained CCF review
`clk-consumer-prepare-enable-image-source-review-20261211.md`. The active
`xhci_mtk_clks_enable()` at `xhci-mtk.c:244-281` uses the same order and the
same failure logs and unwind labels.

On prepare failure for a clock, the Image logs that clock and returns the
error. If enable fails after prepare, the Image first unprepares that same
clock, logs, then unwinds only the earlier successfully enabled clocks in
reverse order. Thus sys failure unprepares sys and disables/unprepares ref;
mcu failure unprepares mcu then unwinds sys and ref; dma failure unprepares
dma then unwinds mcu, sys and ref. The original error is returned. The four
Image strings decode to `failed to enable ref_clk`, `failed to enable
sys_clk`, `failed to enable mcu_clk`, and `failed to enable dma_clk`. No
source discrepancy was found; no source patch was made.

The saved bounded CCF review confirms factory `clk_prepare()` and
`clk_enable()` return zero for a NULL handle and `clk_disable()` /
`clk_unprepare()` ignore NULL/error handles; active `clk.c` matches those
branches. Therefore the source's custom `optional_clk_get()` result of NULL
for absent optional clocks makes these enable/cleanup calls no-ops, matching
the Image.

## Factory FDT and defer boundary

The enabled child `/usb0@11201000/xhci0@11200000` declares only one clock,
`sys_ck = <0x45 0x33>`, which maps to provider ID 51 `ifrao_ssusb_xhci` in the
authenticated clock tables. `ref_ck`, `mcu_ck`, and `dma_ck` have no named
clock entries on this child FDT. The active source's custom
`optional_clk_get()` ignores lookup errors other than `-EPROBE_DEFER`, so a
missing optional entry can become NULL while an unresolved named provider can
still defer; the generic `devm_clk_get_optional()`/OF lookup behavior is
bounded in `clock-consumer-provider-lookup-image-source-review-20261211.md`.

This closes the clock-enable/unwind branch and shows that absent optional
clock handles do not themselves make `xhci_mtk_clks_enable()` fail. It does
not determine the first possible child-probe defer: `xhci_mtk_probe` requests
regulators `vbus` and `vusb33` before clock lookup, and their lookup outcomes
remain dependent on generic regulator map/dummy/provider state. If those
requests succeed, the explicit required `sys_ck` phandle is the next
clock-supplier edge that can defer the child. Factory driver-core deferred
probe/retry is not evidence that a retry occurred on a device.

This is static source/control-flow closure for one helper only. It does not
establish that the factory xHCI child was created or bound, that ID 51 was
registered when requested, or that any clock enable succeeded at runtime.
The previously reviewed OF population wrapper still ignores child errors for
the MTU3 host-init return. No #103 runtime attribution, build, test, config
generation, device access, boot, or flash was used.
