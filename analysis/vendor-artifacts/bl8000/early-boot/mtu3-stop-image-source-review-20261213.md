# Factory `mtu3_stop()` Image/source review

Date: 2026-12-13
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS symbol: `mtu3_stop`, VA `0xffffff8008ca5f40`, Image offset
`0x00c25f40`; bounded function body `0xffffff8008ca5f40..0xffffff8008ca602f`.
Active source: `drivers/usb/mtu3/mtu3_core.c`, SHA-256
`f0abb108ca99f9b661a8fe0972c70dce96a5828d0b47fb3ddb8e51a9053a79f9`; field
declarations in `drivers/usb/mtu3/mtu3.h`, SHA-256
`a9c4796b2c580c3da8de534aebcf713c8b8347c33a78fee958d69c4cc5a6560b`.
Register definitions: `drivers/usb/mtu3/mtu3_hw_regs.h`, SHA-256
`39eee406ee646021bb66e6cab218d6576d61e8f638e51e975b35c2d8c13d479f`.

## Evidence and export

The saved Ghidra 12.2 project was opened with `-readOnly -noanalysis`. One
function was exported; no analysis, symbol editing, or project write was
requested. The export contains 60 raw instructions, decompiler pseudocode,
four database references to the entry, and no decompiler error. Export SHA-256:
`644ae35f7ffc2318548fcc872680e7f340815b172606ae5977f91ef9103bda1c`.
File: `mtu3-stop-ghidra-evidence-20261213.json`.

Recorded incoming references are calls from `0xffffff8008ca6eb4`,
`0xffffff8008cace64`, and `0xffffff8008caa1cc`, plus a data reference at
`0xffffff80092cdee0`. The first call is independently visible in the retained
`ssusb_gadget_init()` body after successful gadget setup on the `dr_mode ==
USB_DR_MODE_OTG` branch. The other caller bodies are not interpreted here.
Ghidra references describe references recorded in that project; indirect or
computed callers can be absent.

## Checked stop sequence

Factory pseudocode/raw instructions show this ordered behavior:

1. Optional debug trace, then write `0xffffffff` to MAC offsets `+0x0c` and
   `+0x8c` to disable level-1 and endpoint interrupts.
2. Write `0xffffffff` to MAC offsets `+0x80`, `+0x241c`, `+0x1540`, and
   `+0x854` to clear endpoint, USB2-common, USB3-LTSSM, and device-link
   interrupt status.
3. Read the packed state word at `mtu + 0x5ac`; when bit 4 is set, call exact
   KALLSYMS `mtu3_dev_on_off(mtu, 0)` at `0xffffff8008ca57e4`.
4. Clear bit 0 of the same state word, then set bit 0 at IPPC `+0x8`
   (`U3D_SSUSB_IP_PW_CTRL2`, `SSUSB_IP_DEV_PDN`).

Active `mtu3_stop()` at `mtu3_core.c:298–310` has the same order:
`mtu3_intr_disable()`, `mtu3_intr_status_clear()`, conditional
`mtu3_dev_on_off(mtu, 0)` for `softconnect`, clear `is_active`, then set
`SSUSB_IP_DEV_PDN`. The helper definitions at `mtu3_core.c:155–178` map the
six MAC writes to the same register offsets and values. The named register
definitions in `mtu3_hw_regs.h` resolve the offsets to
`U3D_LV1IECR`, `U3D_EPIECR`, `U3D_EPISR`, `U3D_COMMON_USB_INTR`,
`U3D_LTSSM_INTR`, and `U3D_DEV_LINK_INTR`. The active `struct mtu3` bitfield
declaration places `is_active` at bit 0 and `softconnect` at bit 4 within the
packed run beginning at the word shown by the factory body; surrounding
factory field-offset evidence is recorded in the existing MTU3 layout and
EP0 reports.

The factory KALLSYMS table independently identifies the conditional callee at
`0xffffff8008ca57e4` as `mtu3_dev_on_off`; its pull-up behavior is reviewed in
`mtu3-dev-on-off-20261201.md`. This review does not infer a runtime softconnect
value or claim that a particular boot executed the OTG branch.

## Result and limits

No Image/source control-flow or register-order discrepancy was found; no
source patch is justified. For the authenticated factory DT value
`dr_mode="otg"`, the caller's static route is to call `mtu3_stop()` only after
gadget setup returns success. This leaves role-switch code responsible for a
later device-mode activation, as recorded in
`mtu3-probe-startup-route-review-20261202.md`.

This closes only `mtu3_stop()` at bounded instruction/source scope. It does
not close the broader MTU3 start/probe, role-switch, supplier-success,
compiled-layout, runtime ACM, or watchdog audit. Static only; no build, test,
config generation, device action, boot, or flash.
