# MTU3 OTG role-switch registration failure unwind — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Evidence and coverage

- `ssusb_otg_switch_init` VA `0xffffff8008cad190`; saved raw instructions
  `ssusb-otg-switch-init.s`, SHA-256
  `a00f712a3d20f80b1d597ca0b4634e573bfdf4d2a33b85261c6e189a5b23215d`.
- Saved decompiler output and instruction export:
  `ssusb-otg-switch-init-image-export-20261211.txt`, SHA-256
  `be61175db0ead6388805e4d832a5d100b9cdb8f73feab1d6c55ed8769f5ce6fc`.
- Caller `mtu3_probe` VA `0xffffff8008ca2b8c`; raw listing `mtu3-probe.s`,
  SHA-256
  `f993ea37dc75de5623361ac4fb948022a6acc7f039c2eea7e15b1dc6b43df07d`;
  selected-function pseudocode/xrefs are retained in the 2026-12-13 export.
- Active source: `drivers/usb/mtu3/mtu3_dr.c` and
  `drivers/usb/mtu3/mtu3_plat.c`; the USB role-switch core comparison is
  bounded in `usb-role-switch-core-source-closure-20261204.md`.

Evidence-facet check: raw instructions and pseudocode are present for
`ssusb_otg_switch_init`; the direct caller edge is present in `mtu3_probe` raw
instructions and pseudocode. No table is involved. A complete incoming Ghidra
xref inventory for `ssusb_otg_switch_init` is not present and is not needed to
prove this selected direct call/error branch; no new Ghidra query was made.

## Factory branch

At Image offset `0xc2d218`, `ssusb_otg_switch_init` calls the sysfs-group
creation helper after initializing the ID/VBUS work items and role state. A
nonzero result is logged but does not stop initialization. With
`manual_drd_enabled == 0` and `role_sw_used != 0`, the function reaches the
role-switch registration branch at `0xc2d234..0xc2d284`: it calls
`usb_role_switch_register` at VA `0xffffff8008cff088`, stores the result at
`ssusb+0x110`, and tests for an error pointer. An error pointer is returned
from `ssusb_otg_switch_init` unchanged. The initial `USB_ROLE_NONE` callback
at `0xc2d378` is reached only after registration succeeds.

The authenticated factory MTU3 node selects this role-switch branch: the
probe stores the `usb-role-switch` property into `role_sw_used`, and the saved
factory FDT has that property while omitting `enable-manual-drd`. This report
does not infer that registration failed at runtime.

The caller invokes `ssusb_otg_switch_init` at VA `0xffffff8008ca32c8`. For a
nonzero result, the Image logs `failed to initialize switch`, then calls
`ssusb_host_exit`, `ssusb_gadget_exit`, shared-resource cleanup and the runtime
PM tail. It does not call `ssusb_otg_switch_exit` on this probe-error edge.
That exit helper is a separate successful-remove path; its saved body cancels
both work items, unregisters the role switch and removes the sysfs group.

## Active-source comparison and bounded consequence

The active `ssusb_otg_switch_init()` creates the sysfs group and logs but
ignores its return, checks `manual_drd_enabled` before `role_sw_used`, and
returns `ssusb_role_switch_register()` on the role-switch path. That helper
stores `usb_role_switch_register()`'s handle, returns `PTR_ERR()` for an
error pointer, and calls the initial `USB_ROLE_NONE` setter only on success.
This matches the factory branch order and return semantics. Active
`mtu3_probe()` has the same host/gadget/resource unwind and does not invoke
`ssusb_otg_switch_exit` on this error edge. No source discrepancy or patch is
indicated.

Conditional static consequence: if the earlier sysfs-group creation
succeeded and role-switch registration then failed, this selected probe-error
path contains no explicit `sysfs_remove_group()` before returning the error.
The generic USB role-switch registration helper itself unwinds its failed
`device_register()` with `put_device()`; the observation here concerns the
separate MTU3 sysfs group. Whether any later device-core action removes that
group is outside this bounded branch review. This is a factory control-flow
observation, not a claim that the error happened on a particular boot.

## Limits

This closes the Image/source comparison for the role-switch registration
error edge and its immediate MTU3 caller unwind only. It does not establish a
runtime registration failure, a #103 cause, later sysfs lifetime, compiled
object parity, USB enumeration, or overall MTU3 probe closure. Static only;
no build, test, config generation, device access, boot, or flash was
performed.
