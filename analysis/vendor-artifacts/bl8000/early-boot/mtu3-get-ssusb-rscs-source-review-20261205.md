# MTU3 `get_ssusb_rscs()` source review — 2026-12-05

## Evidence boundary

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `mtu3_probe` KALLSYMS start: `0xffffff8008ca2b8c`; this parser is inlined.
- Retained listing: `mtu3-probe.s`, Image offsets `0xc22d40` onward.
- Candidate: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_plat.c`, `get_ssusb_rscs()`.
- Static comparison only; no build, boot, flash, or device operation.

## Recovered sequence

1. The Image obtains `vusb33` first and checks the error pointer. It then obtains mandatory `sys_ck`; errors are logged and returned. It obtains optional `ref_ck`, `mcu_ck`, `dma_ck`, and `host_ck` in that order; each error pointer branches to the common return path. These match the candidate call order and stored `ssusb` offsets.
2. At `0xffffff8008ca2df8`, the Image calls `of_count_phandle_with_args()` (`0xffffff8008e715d8`). KALLSYMS independently resolves that exact target. Arguments are the MTU3 node, `phys`, and `#phy-cells`. A previous working note briefly questioned this target; that was incorrect and is corrected here.
3. The returned count is stored at `ssusb + 0x28`. A signed comparison against 1 sends zero and negative returns to a store of zero, so missing/malformed PHY lists are treated as an empty list in this path rather than as an immediate probe error. Positive values allocate `count * 8` bytes, then acquire each PHY with `devm_of_phy_get_by_index(dev, node, i)`. Each returned pointer is checked for an error pointer before advancing the loop. The active source has the same count normalization and indexed acquisition flow.
4. The allocation call at `0xffffff8008ca2e1c` resolves through KALLSYMS to `devm_kmalloc` (`0xffffff800888beb0`), with requested byte size `count << 3` and flags `0x006080c0`. In the active 4.19 headers, this is `GFP_KERNEL | __GFP_ZERO`; it is equivalent to the candidate's `devm_kcalloc(count, sizeof(*phys), GFP_KERNEL)`, whose inline helper multiplies the dimensions and adds `__GFP_ZERO` before calling `devm_kmalloc`. This closes the apparent allocation-form discrepancy. Every pointer slot is populated before later probe code iterates it.
5. After PHY acquisition, the Image gets the `ippc` memory resource by name and calls `devm_ioremap_resource`; both match the candidate. It then loads the four vendor boolean properties whose non-obvious field mapping is recorded in `mtu3-probe-property-field-mapping-20261201.md`.
6. It reads `dr_mode`, maps UNKNOWN to OTG, and returns immediately for PERIPHERAL before wakeup parsing, `u3p-dis-msk`, VBUS regulator acquisition, and OTG-only property handling. Non-peripheral modes parse wakeup data and `u3p-dis-msk`, then obtain `vbus`; HOST returns before reading `usb3-drd`, `enable-manual-drd`, `usb-role-switch`, or extcon. OTG continues through these role properties and optional extcon lookup. The candidate has the same branch ordering.

## Assessment and remaining closure

This closes the parser’s control-flow comparison and resolves the PHY-count helper and allocation semantics. It does not close exact clock/regulator provider behavior, PHY provider binding, or the exact runtime values seen during attempt #103.

## Factory optional-property input join — 2026-12-13

Direct `fdtget -p` on the authenticated merged factory FDT
`../lk-main-dtb-overlay0-20261130.fdt` (SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`)
shows no `mediatek,u3p-dis-msk` property on `/usb0@11201000`. The factory
Image/source parser path calls the optional `of_property_read_u32()` only for
non-peripheral mode and ignores its return. `mtu3_probe()` allocated
`ssusb_mtk` with zeroing; absent property leaves `u3p_dis_msk` at zero on the
authenticated stock input. This means the source host-port loops do not skip
a USB3 port due to this mask on that FDT. It does not claim that those loops
ran on a particular boot.

