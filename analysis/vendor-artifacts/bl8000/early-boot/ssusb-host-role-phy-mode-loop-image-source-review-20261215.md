# SSUSB HOST-entry PHY mode loop — factory Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- Caller: KALLSYMS `ssusb_role_sw_set`, VA `0xffffff8008cad678`.
- HOST-mode call site: VA `0xffffff8008cad8c0` (Image offset `0x00c2d8c0`); surrounding loop is `0xffffff8008cad890..0xffffff8008cad8d8`.
- Retained raw listing: `ssusb-role-sw-set-image-disassembly-20261211.s`, SHA-256 `da34154bd47ab580758940b4e7551ee70435221495bc9cdb6b7e6c1c2f5ac6cb`.
- Active sources: `drivers/usb/mtu3/mtu3_dr.c` SHA-256 `d566b31bc59961505252365abbe10b005f93763b181d3c24d4766babb8e7f586`; `drivers/phy/phy-core.c` SHA-256 `96f9843155d48f1a6d05855db2ab350586f61738d2bd084d51d1be04982ba649`; `drivers/phy/mediatek/phy-mtk-tphy.c` SHA-256 `cff7159b8a22d3ec71f22131c2ecd71bbb794b1bd5890c6a7edb063cc6256a1d`.
- Authenticated merged factory FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.

## Checked HOST branch

After the optional `clk_mgr` clock-enable call, the Image compares
`num_phys` at `ssusb+0x28` against 1. The loop indexes the PHY pointer array
at `ssusb+0x20` using an 8-byte stride. At the call site it passes
`x0 = phys[i]`, `w1 = 1` (`PHY_MODE_USB_HOST`), and `w2 = 0` to
`phy_set_mode_ext()` at VA `0xffffff8008684678`. A zero return advances the
loop. A nonzero return logs `in %s, phy_set_mode_ext fail`, then advances to
the same next-index block. It never aborts HOST entry on this error. After the
loop, it proceeds to `ssusb_phy_power_on()` and the remaining HOST-entry
operations.

Active `ssusb_phy_set_mode(ssusb, PHY_MODE_USB_HOST)` in `mtu3_dr.c:445–455`
uses the same ascending `i < num_phys` walk, calls
`phy_set_mode_ext(phys[i], mode, 0)`, logs a nonzero result, and continues.
It matches the Image's arguments, error branch, and loop continuation.

## Factory FDT indices and provider callback behavior

Factory `/usb0@11201000` declares `phys = <0xcb 3 0xd0 4>`. The already
audited MTU3 indexed lookup stores index 0 as the enabled USB2 direct child
phandle `0xcb` and index 1 as the enabled USB3 direct child phandle `0xd0`.
Thus a HOST-mode callback traverses USB2 first and USB3 second for the stock
FDT graph. This is a static argument mapping; it does not prove that the role
callback ran.

The generic `phy_set_mode_ext()` wrapper has ABI `(phy, mode, submode)` and
dispatches through `phy->ops->set_mode` under the PHY core's checked gates;
its wrapper behavior and factory callback ABI are documented in
`generic-phy-core-callback-review-20261201.md`. Factory `mtk_phy_set_mode`
at VA `0xffffff8008687410` only performs mode-specific T-PHY operations for
instance type 3 (USB2). For mode HOST and submode 0, the USB2 callback reads
the host tuning properties, applies the U2 property helper, then clears
DTM1 `P2C_RG_IDDIG` and sets `P2C_FORCE_IDDIG` (bit 9). For the USB3 type,
the callback returns zero without USB2 mode writes. These bounded callback
branches match the active T-PHY source in
`mtk-tphy-set-mode-source-review-20261205.md`.

The factory USB2 child has no `mediatek,host-eye-src`, while it has the other
shown HOST tuning properties. The active T-PHY instance is allocated with
`devm_kzalloc()`; its ignored property-read return therefore leaves
`eye_src` at its initialized value unless another source assignment occurs.
The source has no other assignment to `eye_src` beyond the generic/host
property reads. This is a source/FDT implication, not a measured PHY register
value.

## Facet inventory and limits

For `ssusb_role_sw_set`, complete raw instructions and FDT inputs are retained;
standalone Ghidra pseudocode and entry xrefs are absent because the saved
project has no Function object at this KALLSYMS entry. They are unnecessary
for this loop: the raw instructions directly show argument setup, callback,
error test, log call, and loop back-edge. The generic-PHY and T-PHY callback
facets are covered by their existing focused reports/listings. No new Ghidra
request was needed.

No Image/source discrepancy was found in the HOST-mode loop or the checked
callback branches; no source patch. The static path does not prove PHY power
success, HOST-role invocation, xHCI bind, or USB operation. Final LK FDT and
attempt #103 runtime attribution are separate and are not source-parity gates.
No build, test, config generation, device access, boot, or flash was done.
