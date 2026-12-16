# MTU3 role-switch source migrated into primary reconstruction

## Binary-backed gap

The exact Image evidence is in `ssusb-otg-switch-init-analysis-20261201.md`
and `ssusb-role-switch-state-machine-20261201.md`. The factory DT snapshot
selects OTG and has `usb-role-switch` while omitting `enable-manual-drd`.
Probe stores those properties at the offsets consumed by
`ssusb_otg_switch_init`. The Image registers a role switch and calls
`ssusb_role_sw_set(dev, USB_ROLE_NONE)` before successful probe return.

The primary `sources/linux-4.19.191-kernel6` tree lacked the `role_sw_used`
field, role-switch callback/registration, initial state initialization, and
the associated source helpers. Its old init path fell through to optional
extcon setup, which is not the captured factory DT route. That was a source
reconstruction gap, not evidence about a runtime failure during attempt #103.

The first migration also compared `op_mode` against `USB_DR_MODE_OTG` (3),
although the Image writes and tests value 1. Corrected this to the separate
`MTU3_DR_OPERATION_NORMAL` enum value 1. This prevents the callback's normal
path from being skipped on every role request.

## Migrated source slice

The audited MTU3 implementation from the temporary stock-reconstruction copy
was moved into the primary kernel6 source tree. The migration includes:

- `drivers/usb/mtu3/mtu3_dr.c`: role-switch set/get/register, initial NONE
  call, Image-derived state machine, helper ordering, and init/unwind.
- `drivers/usb/mtu3/mtu3.h`: measured OTG gaps and role state, SSUSB property
  fields, and helper declarations.
- `drivers/usb/mtu3/mtu3_plat.c`: Image-reviewed role helpers, wakeup and
  resources, force-VBUS, DP-pullup work, and probe property stores.
- `drivers/usb/mtu3/mtu3_core.c`, `mtu3_gadget.c`, and `mtu3_host.c`: the
  corresponding device enable/start, VBUS-off request drain, and wakeup
  implementation dependencies.
- `mtu3_trace.c/.h` and Makefile wiring used by restored trace callsites.
- `mtu3_hw_regs.h`: register constants referenced by the restored Image paths;
  the U1/U2 enable offsets are `MAC+0x30/+0x34`, and opaque BL8000 accesses are
  retained as numeric offsets until their hardware names are proven.

The files migrated verbatim from the temporary copy were compared by SHA-256
at migration time. `mtu3_host.c` was subsequently extended with the separately
Image-proven wakeup version 101 branch in
`ssusb-wakeup-set-source-review-20261202.md`.

## Limits

This consolidates the reviewed material into one primary source line; it does
not establish complete MTU3 instruction parity, buildability, exact #103 FDT
values, event timing, or ACM enumeration. Several called helpers still need
independent bounded Image/source reviews, and config/DT/dependency closure is
open. No build, test, device operation, or flash was performed.
