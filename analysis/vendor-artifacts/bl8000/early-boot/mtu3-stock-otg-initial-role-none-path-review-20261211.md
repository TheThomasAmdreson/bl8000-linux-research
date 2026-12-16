# Factory MTU3 OTG startup: initial `USB_ROLE_NONE` transition

Date: 2026-12-11  
Authority: factory Image `analysis/vendor-artifacts/bl8000/vendor-4.19.Image` (SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`) and bounded review of the active reconstruction source.  
Status: static call-flow closure for this transition only; the boot/loading audit remains open.

## Finding

In the OTG role-switch path, factory `ssusb_otg_switch_init` registers the role switch and immediately calls `ssusb_role_sw_set(dev, USB_ROLE_NONE)`. The exact call is at Image offsets `0x00c2d378..0x00c2d380`; the role-switch review is `ssusb-otg-switch-init-analysis-20261201.md`. For `dr_mode=otg`, probe first sets `ssusb->is_host = true` (unless configured peripheral), initializes the gadget and host sides, then calls `ssusb_otg_switch_init`; see `mtu3_probe` and the bounded probe review.

`ssusb_otg_switch_init` seeds `sw_state` from `is_host`, so this startup begins with `MTU3_SW_ID_GROUND` and without `MTU3_SW_VBUS_VALID`. With `role=NONE`, the DEVICE-state test is false and does nothing. The HOST-state test sees that the requested host state differs from the seeded ID-ground bit and runs the HOST-exit branch. This is a static composition of the Image-backed role-switch/init/probe findings, not a measured #103 runtime trace.

The HOST-exit branch, in source order, sets IPPC U2_CTRL0 bits 12:11; conditionally depopulates child devices under `clk_mgr`; sends `MTU3_ID_FLOAT`; sleeps the IP block; powers off generic PHYs; disables clocks; and, if `spm_mgr`, calls `ssusb_set_power_resource(ssusb, 0)`. The mailbox's ID_FLOAT case marks `is_host=false`, requests VBUS off, switches ports to device, and clears `MTU3_SW_ID_GROUND`. `ssusb_set_vbus` is a no-op if no VBUS regulator was acquired; if present, it calls `regulator_disable`. The role-switch callback then returns zero. The active source's corresponding functions are in `drivers/usb/mtu3/mtu3_dr.c`.

`ssusb_role_sw_set`'s complete Image span at `0x00c2d678` (length `0x3c4`) was decoded and compared separately; see `ssusb-role-sw-set-image-source-review-20261211.md`. That review found semantic agreement for the state gates and call order. The guard's semantic role is supported as the one-time HOST-exit delay flag by `ssusb-host-exit-delay-guard-reference-census-20261211.md`; its original source identifier and compiler-byte parity remain unresolved. The role-switch initializer's direct initial NONE call is separately recorded in `ssusb-otg-switch-init-analysis-20261201.md`.

## Interpretation limits

This establishes a potentially important startup sequence: the driver prepares the host path, then its role-switch registration callback reconciles the initial role to NONE, which exits HOST and may turn off VBUS and clocks/PHY resources. It does not establish that all optional flags/regulators are present in attempt #103, that the reconstructed #103 image followed this path at runtime, or that it caused the earlier USB/ACM/watchdog behavior. The exact #103 final FDT/LK handoff is still missing. A saved live Android DT can corroborate branch selection for that capture only and must not be substituted for #103's final DT.

`ssusb_set_power_resource(ssusb, 0)` is the literal source call here; its reviewed helper accepts only request modes 2 and 3, so mode 0 does not issue the resource SMC. See the role-switch raw Image/source review for the helper finding. Optional `clk_mgr`, `spm_mgr`, and VBUS effects remain conditional on exact DT/resource acquisition.

## Evidence and next work

- Raw `ssusb_role_sw_set` listing and hashes: `ssusb-role-sw-set-image-disassembly-20261211.s` and `ssusb-role-sw-set-image-source-review-20261211.md`.
- Init path and property gating: `ssusb-otg-switch-init-analysis-20261201.md`.
- Probe host-init unwind: `mtu3-probe-host-init-error-unwind-review-20261211.md`.
- Continue with exact supplier/config/DT/defer closure, then reconcile the exact #103 final FDT/LK state. Keep ACM enumeration and LK watchdog reset/service attribution open until primary evidence closes them.

No source was changed. No build, test, config generation, phone operation, or flash was performed.
