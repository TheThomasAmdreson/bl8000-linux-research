# SSUSB role-switch callback Image/source review

Factory `vendor-4.19.Image` SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
`ssusb_role_sw_set` spans Image offset `0x00c2d678..0x00c2da3c` (VA
`0xffffff8008cad678`, length `0x3c4`); next KALLSYMS symbol is
`ssusb_ip_sleep`. Raw AArch64 listing from wrapped Image bytes and LLVM
objdump: `ssusb-role-sw-set-image-disassembly-20261211.s`, SHA-256
`da34154bd47ab580758940b4e7551ee70435221495bc9cdb6b7e6c1c2f5ac6cb`.
Active source `drivers/usb/mtu3/mtu3_dr.c` SHA-256:
`ee9bfdd1e5823bc1a23470fb5404141f5aaf242edc4d9919197aecc024bdab51`.

## ABI, fields and callback gates

Entry arguments are `x0=struct device *dev`, `w1=enum usb_role role`.
The Image obtains `ssusb` from `dev->driver_data` (`dev+0xb8`), `u3d` from
`ssusb+8`, and `otg_switch` at `ssusb+0x60` (the mailbox expects that pointer).
It stores `latest_role` at `ssusb+0x120` (`otg_switch+0xc0`) before checking
`op_mode` at `ssusb+0x124` (`otg_switch+0xc4`). If op_mode is not literal 1,
it logs the skip and returns zero.

The callback then evaluates two independent comparisons in strict
DEVICE-before-HOST order:

1. Compare `(role == USB_ROLE_DEVICE)` with state bit 1 (`sw_state` at
   `ssusb+0x11c`). If they differ, run the DEVICE enter/exit branch.
2. Compare `(role == USB_ROLE_HOST)` with state bit 0. If they differ, run the
   HOST enter/exit branch.

This order reconciles DEVICE state before HOST state; it does not always tear
down the old role first. A direct HOST-to-DEVICE request enters DEVICE before
exiting HOST, while DEVICE-to-HOST exits DEVICE before entering HOST. NONE
causes any set state bits to be cleared through the corresponding exit paths.

## DEVICE transitions

On DEVICE entry the exact order is: optional SPM request when byte
`ssusb+0x162` is set; optional `ssusb_clks_enable()` when `+0x161` is set;
walk `phys[]` at `+0x20` for `num_phys` at `+0x28`, calling
`phy_set_mode_ext(phy, PHY_MODE_USB_DEVICE, 0)`; log but ignore each error;
call `ssusb_phy_power_on()`, `ssusb_ip_sw_reset()`, and
`mtu3_device_enable(u3d)`; if `force_vbus` byte `+0x148` is set, call
`ssusb_set_force_vbus(ssusb, true)`; emit the VBUS_VALID info/trace records;
call `pm_stay_awake(dev)` and `mtu3_start(u3d)`; then set state bit 1.

On DEVICE exit the callback sends mailbox VBUS_OFF first; conditionally calls
`mtu3_device_disable(u3d)` when `clk_mgr` (`+0x161`) is set; then calls
`ssusb_ip_sleep`, `ssusb_phy_power_off`, `ssusb_clks_disable`, and optional
SPM request 0, in that order. Helper return values are not tested.

## HOST transitions

On HOST entry the order is: optional SPM request 1; optional clock enable;
ascending PHY-mode loop with `(PHY_MODE_USB_HOST, 0)` and error-only logging;
`ssusb_phy_power_on`; `ssusb_ip_sw_reset`; `ssusb_host_enable`; and
`of_platform_populate(dev->of_node, NULL, NULL, dev)` (both return values are
ignored). It then clears IPPC U2_CTRL0 bits 12:11 and sets bit 11, sends the
ID_GROUND mailbox state, and returns zero.

On HOST exit, an unnamed state byte at runtime VA
`0xffffff800a60c038` controls the delay. The first exit sets it without
waiting; later exits execute 200 iterations of
`__delay((loops_per_jiffy * 0x40001ff0) >> 32)`. The exact original C
identifier remains unknown. A bounded whole-Image ADRP/direct-
access census finds one matching direct byte access in this function; the
active function-local `static bool host_exit_delay_done` is consistent with
its observed semantics. See
`ssusb-host-exit-delay-guard-reference-census-20261211.md`. After that,
the callback sets IPPC U2_CTRL0 bits 12:11, conditionally depopulates children
when `clk_mgr` is set, then sends ID_FLOAT, calls `ssusb_ip_sleep`, powers off
PHYs and clocks, and optionally requests SPM mode 0. It returns zero.

The ordered effects and error policy match the active source at semantic/CFG
scope and agree with the prior pseudocode/state-machine review. No source
change was needed. This is not compiler-byte parity: the original guard
variable identifier, full trace-event family parity, and lower helper call
implementations remain separate. Nor does static correspondence prove that a
particular role callback ran successfully on #103. The saved per-role
limitations and runtime gaps remain in
`ssusb-role-switch-state-machine-20261201.md`. No build, test, config
generation, device action or flash was performed.

## 2026-12-15 active-source revalidation

The source hash above is the snapshot reviewed on 2026-12-11. A later active
edit had moved HOST-entry PHY mode/power, IP reset, `ssusb_host_enable()`, and
`of_platform_populate()` inside the `clk_mgr` conditional. The retained Image
listing gates only `ssusb_clks_enable()`; the subsequent calls are
unconditional. The active source was corrected to restore that Image branch.
Current `drivers/usb/mtu3/mtu3_dr.c` SHA-256 is
`d566b31bc59961505252365abbe10b005f93763b181d3c24d4766babb8e7f586`. The
focused evidence and limits are in
`ssusb-role-switch-host-entry-image-source-correction-20261215.md`.

The same revalidation confirms that `ssusb_host_enable()` and
`of_platform_populate()` returns are ignored by this role-switch callback;
its epilogue returns zero. This does not alter the separate probe-time
`ssusb_host_init()` return test and does not prove child probe or host success.
