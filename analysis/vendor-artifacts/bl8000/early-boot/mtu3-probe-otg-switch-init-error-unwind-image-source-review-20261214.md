# MTU3 probe OTG-switch-init error branch — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS caller: `mtu3_probe`, VA `0xffffff8008ca2b8c`; called helper
`ssusb_otg_switch_init` at `0xffffff8008cad190`.  
Saved full raw caller: `mtu3-probe.s`, SHA-256
`f993ea37dc75de5623361ac4fb948022a6acc7f039c2eea7e15b1dc6b43df07d`; the
same function is in `mtu3-probe-stock-disassembly-20261202.s`, SHA-256
`4b3a672eea3525963d7cd7e84e202e574dcee0af70dcc7b248dbad3c9f6cf1a9`.  
KALLSYMS map: `vendor-kallsyms-usb-20261130.txt`, SHA-256
`176436b5b26632432e9a8c5c1be0a795a8bbbaa45820bb6ca22b121b4e803ab8`.  
Active source after the correction:
`sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_plat.c`,
SHA-256 `dc10f5918fffe63d9b73f45a9cbbf17b7982d5e82e0526601b1c87d01b04c35a`.

## Factory branch

On the OTG route, the Image calls `ssusb_otg_switch_init(ssusb)` at
`0xffffff8008ca32c8`. A zero result branches to the common success block at
`0xffffff8008ca3358`, where it initializes `dp_work`. A nonzero result is
saved in `w23`, logged at `0xffffff8008ca32e0` with the exact string
`failed to initialize switch\n` (VA `0xffffff800997047b`, file offset
`0x18f047b`; raw bytes are in
`mtu3-probe-otg-switch-error-string-image-bytes-20261214.txt`), then follows
these cleanup calls in order:

1. `ssusb_host_exit(ssusb)` at `0xffffff8008ca32e8`;
2. `ssusb_gadget_exit(ssusb)` at `0xffffff8008ca32f0`;
3. common resource cleanup: `ssusb_clks_disable`, `regulator_disable(vusb33)`,
   forward `phy_power_off` and `phy_exit` loops;
4. common runtime-PM put/disable tail, returning the saved original error.

This is specifically the switch-initialization failure branch. The preceding
host-init failure has a separate `failed to initialize host\n` diagnostic and
skips `ssusb_host_exit`; its route is already documented in
`mtu3-probe-host-init-error-unwind-review-20261211.md`. Factory call targets
for host/gadget exit and clock disable are corroborated by the retained USB
KALLSYMS map and their focused reports.

## Source discrepancy and correction

Before this review, active `mtu3_probe()` had `if (ret) goto host_exit;` after
`ssusb_otg_switch_init()` and omitted the Image's caller-side error log. Added
only `dev_err(dev, "failed to initialize switch\n");` before the existing
`goto host_exit` in `mtu3_plat.c:552-556`. The active branch now matches the
Image's diagnostic, cleanup order, and saved-errno return. The cleanup itself
was already present and was not changed.

This closes only the OTG-switch-init caller error branch. It does not claim
that the switch-init error occurred at runtime, identify a runtime cause, prove
USB enumeration, or close the remaining MTU3 probe/driver source. Static only;
no build, test, configuration generation, device access, boot, or flash was
performed.
