# MTU3 clock, role and system-PM source correction

Date: 2026-12-15

## Factory identity and evidence

Factory `vendor-4.19.Image` SHA-256 is
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
Image VA base used by the retained exports is `0xffffff8008080000`.
The focused PM instruction export
`mtu3-pm-image-instructions-20261211.txt` has SHA-256
`d2b19279a735331dcb1ae6fc54c7ed7cb295acb3f64c9fcd30b94c2533ea60f0`.
It covers suspend at `0xffffff8008ca3644` and resume at
`0xffffff8008ca3764`. Saved pseudocode/xrefs for the clock-disable helper
are in `ssusb-clks-disable-ghidra-refs-pseudo-20261214.json`, SHA-256
`2ab43f365d59dc669a75849a8ff6b289a928d359440d134bd717261c59b37d35`.
The USB clock reference batch is
`ssusb-ccf-clock-xrefs-ghidra-readonly-20261214.log`, SHA-256
`8df28df2a59fb88a115267aa446439e793ececfa15a6a35ec69b9d2721f35412`.
The Ghidra export records image base `00000000`; function VAs here are
correlated with factory KALLSYMS and the retained raw Image instructions.

## Confirmed source correction

At resume, Image VA `0xffffff8008ca37f8` calls `ssusb_clks_enable()`.
On a PHY power-on error, the Image reverses power-off only for PHYs already
powered, then calls `ssusb_ip_sleep()` at `0xffffff8008ca389c` and returns
the saved PHY error. It does not call `ssusb_clks_disable()` on this edge.
The active reconstruction had incorrectly routed `phy_err` to
`ssusb_clks_disable()`. Corrected `drivers/usb/mtu3/mtu3_plat.c` to call
`ssusb_ip_sleep()` and preserve the original `ret`. This matches the bounded
Image branch and helper contract. It does not establish a runtime resume or
PHY failure.

The same export confirms suspend calls `ssusb_ip_sleep()` after PHY power-off
and before clock disable. Resume calls the SMC power-resource helper before
wakeup teardown, then enables clocks and powers PHYs in forward order. The
prior focused report `mtu3-system-pm-image-source-review-20261211.md`
records these behaviors and the earlier correction; this report documents
the re-found source regression and its current repair.

## Clock state and role-switch boundaries

Factory `ssusb_clks_enable()` at `0xffffff8008ca2880` checks `clk_on` at
`+0x160`, prepares/enables sys, ref, MCU, DMA and host clocks in that order,
unwinds prior clocks in reverse order, and sets `clk_on` only after all
success. `ssusb_clks_disable()` at `0xffffff8008ca2a60` disables/unprepares
in reverse order and clears `clk_on`. Its retained pseudocode has incoming
calls from probe, remove, PM and role-switch paths. Active source preserves
these bounded behaviors. CCF provider callback errors differ: TOP mux write
errors propagate and roll back the parent, while the IFRAO gate callback
discards the regmap write error. See
`mtu3-ccf-enable-gate-dispatch-image-source-review-20261214.md`.

The role callback at `0xffffff8008cad678` has a raw Image listing and
focused state-machine reports. `ssusb-ccf-clock-xrefs-ghidra-readonly-20261214.log`
contains related clock-helper references, not a complete entry-xref listing
for the role callback. The companion JSON pseudocode is for
`ssusb_clks_disable()`, not the role callback. No compiler-level parity or
runtime role sequence is claimed. Initial `USB_ROLE_NONE`, FDT-selected
`clk_mgr` behavior, and `clk_on` guards are covered in the cited role/OTG
reports. Row 66 remains Partial for broader MTU3/USB boot closure.

## Source identity and limits

After the correction, active `drivers/usb/mtu3/mtu3_plat.c` SHA-256 is
`b91e0a04ad13b4e4a34c59d2acbc172b92cc58f6a014134f9fbecd96419c9f8d`.
The review is static and bounded to the listed Image branches and retained
exports. It does not identify a #103 first-defer errno, prove its final LK
FDT, establish a watchdog event, or prove runtime USB enumeration. No build,
test, config generation, device action, boot or flash was performed.
