# MTU3 initial `USB_ROLE_NONE`: return path into probe

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Factory symbol: `ssusb_role_sw_set`, VA `0xffffff8008cad678`, ending at
`0xffffff8008cada20`  
Raw listing: `ssusb-role-sw-set-image-disassembly-20261211.s`, SHA-256
`da34154bd47ab580758940b4e7551ee70435221495bc9cdb6b7e6c1c2f5ac6cb`.

## Checked return chain

The authenticated factory FDT selects `dr_mode="otg"` and
`usb-role-switch`. After a successful `usb_role_switch_register()`,
`ssusb_role_switch_register()` invokes `ssusb_role_switch_set(dev,
USB_ROLE_NONE)` and returns that callback's integer result unchanged. The
factory setter's `op_mode != NORMAL` early return is zero; every transition
path joins the common epilogue, which explicitly sets `w0=0` at
`0xffffff8008cada18` before `ret` at `0xffffff8008cada20`. The active
`drivers/usb/mtu3/mtu3_dr.c` has the same two zero-return paths and its
registration helper returns the initial setter result (lines 536–560,
706–727).

For this FDT, initial NONE reconciles the seeded HOST state through the
HOST-exit path, as documented in
`mtu3-stock-otg-initial-none-active-tree-revalidation-20261215.md`. The
hardware and OF operations in that role callback do not supply a nonzero
return: their results are ignored or the called operations are void. Thus,
once role-switch registration has returned a valid handle, the initial NONE
callback cannot make `ssusb_otg_switch_register()` fail through its return
value. In this selected path, the probe's `failed to initialize switch`
branch can be fed by the role-switch registration error pointer; it is not
fed by the callback's return. The earlier sysfs-group creation error is also
logged and ignored.

## Limits

This is a static return-flow statement, not evidence that registration,
callback execution, depopulation, or any hardware operation succeeded at
runtime. A zero callback return does not certify the HOST-exit side effects.
It also does not determine why `usb_role_switch_register()` could fail for a
particular run. No source discrepancy or patch was found. No build, test,
config generation, device access, boot, or flash was performed.
