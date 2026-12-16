# BL8000 xHCI optional-clock error handling — Image/source correction

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Previous active `xhci-mtk.c` SHA-256: `1b3b96d25c9d3a17dfe166c38210e1516a365dfc2ca380aac58bfd086b2d8fdf`  
Corrected active `xhci-mtk.c` SHA-256: `46a7714e938b06022327b4aaec8f2fa1c2f26ad7f9209986c5ad616740b97fb0`

## Factory Image branch

The saved `xhci_mtk_probe` body calls factory `devm_clk_get_optional` at
`0xffffff80086ae180` for `ref_ck`, `mcu_ck`, and `dma_ck` (Image callsites
`0xffffff8008117828`, `0xffffff8008117844`, and `0xffffff8008117870`). The
first two returned values are checked for error pointers and cause the probe
to exit with the original error; the third result is likewise checked before
the following setup continues. The bounded probe listing and pseudocode are
`xhci-mtk-probe-stock-disassembly-20261214.s` and
`xhci-mtk-probe-ghidra-pseudocode-20261214.c`.

Factory KALLSYMS and the retained exact wrapper listing
`devm-clk-get-optional-stock-20261201.s` identify the callee and its semantics:
it calls `devm_clk_get()` and converts only `-ENOENT` to NULL. Every other
error is returned unchanged. In particular, devres allocation failure
`-ENOMEM` from `devm_clk_get()` is preserved and reaches the caller's probe
error branch. The wrapper identity and branch are also documented in
`mtu3-optional-clock-api-analysis-20261201.md`.

## Confirmed source discrepancy and correction

Before this correction, active `xhci-mtk.c::optional_clk_get()` used
`devm_clk_get()` but converted every error other than `-EPROBE_DEFER` into
NULL. That does not match the factory API: for example, if optional-clock
devres allocation returns `-ENOMEM`, the Image preserves the error and exits
probe, while the active helper discarded it and continued as if the clock
were absent. The broader distinction is also visible for other non-`ENOENT`,
non-defer errors. This is a static error-path mismatch; no runtime occurrence
is claimed.

Changed the helper to return `devm_clk_get_optional(dev, id)` directly. The
active wrapper in `drivers/clk/clk-devres.c:38-45` already matches the factory
Image branch, so this is the minimal correction at the call path. The current
`xhci_mtk_probe()` still propagates `IS_ERR()` results for each optional clock,
matching the factory probe. No other source edit was made for this finding.

On the authenticated merged FDT, the xHCI child has no `ref_ck`, `mcu_ck`, or
`dma_ck` clock-name entries. For the ordinary missing-name path both
implementations produce an absent optional handle; the discovered divergence
concerns allocation/provider errors other than `-ENOENT`, especially the
provable wrapper `-ENOMEM` branch. Final LK FDT and runtime branch selection
remain unknown.

## Scope and limits

The report uses the factory Image raw/pseudocode, KALLSYMS mapping, saved
`devm_clk_get_optional` instructions and direct active source; no new Ghidra
export was needed. No table is involved. No build, test, config generation,
device operation, boot, flash, or pstore evidence was used. The edit is
uncompiled and not runtime-verified.
