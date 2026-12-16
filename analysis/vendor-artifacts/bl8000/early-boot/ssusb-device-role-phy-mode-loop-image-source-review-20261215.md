# SSUSB DEVICE-entry PHY mode loop — factory Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Caller: KALLSYMS `ssusb_role_sw_set`, VA `0xffffff8008cad678`.
- DEVICE-mode callsite: VA `0xffffff8008cad74c`; surrounding loop:
  `0xffffff8008cad728..0xffffff8008cad764`.
- Retained raw listing `ssusb-role-switch.s`, SHA-256
  `df0c630cb20ca60f0a5996eed18052555d4adea05d9a3b1077deeeec4862706b`.
- Active `drivers/usb/mtu3/mtu3_dr.c` SHA-256
  `d566b31bc59961505252365abbe10b005f93763b181d3c24d4766babb8e7f586`;
  `drivers/phy/mediatek/phy-mtk-tphy.c` SHA-256
  `cff7159b8a22d3ec71f22131c2ecd71bbb794b1bd5890c6a7edb063cc6256a1d`;
  `drivers/phy/phy-core.c` SHA-256
  `96f9843155d48f1a6d05855db2ab350586f61738d2bd084d51d1be04982ba649`.
- Authenticated merged factory FDT SHA-256:
  `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.

## Factory DEVICE-entry branch

When `(role == USB_ROLE_DEVICE)` differs from `sw_state.VBUS_VALID`, the
factory callback enters DEVICE setup. After optional SPM and clock-manager
calls, it walks `phys[]` in ascending index order, bounded by `num_phys`, and
calls `phy_set_mode_ext(phys[i], 6, 0)` (`PHY_MODE_USB_DEVICE`). A zero return
continues the loop. A nonzero return emits the `phy_set_mode_ext fail` log and
also continues; the error does not abort role setup. The loop then proceeds
to PHY power-on, IP software reset, `mtu3_device_enable()`, and the VBUS_VALID
mailbox sequence.

At this role-switch callsite, the return from `mtu3_device_enable()` is not
tested: after the call at `0xffffff8008cad7dc`, control falls directly into
the VBUS_VALID log/trace sequence. Thus an error from its clock check does
not stop this caller from requesting forced VBUS and calling `mtu3_start()`.
The active role setter likewise discards the return. This is distinct from
other `mtu3_device_enable()` callers that may propagate its result.

The VBUS_VALID sequence emits the mailbox log/trace, requests forced VBUS,
calls `pm_stay_awake()`, calls `mtu3_start()`, and sets `sw_state` bit 1. The
Image shows those effects inline in the role callback. Active source calls
`ssusb_set_mailbox(..., MTU3_VBUS_VALID)` after `mtu3_device_enable()`; that
helper implements the same log/trace and ordered side effects. This is
function-boundary abstraction in C, not a claim of identical compiler
inlining or instruction sequence.

## Source and FDT correspondence

Active `ssusb_phy_set_mode(ssusb, PHY_MODE_USB_DEVICE)` at `mtu3_dr.c:445–454`
uses the same ascending `phys[i]` loop, passes submode 0, logs nonzero results,
and continues. The authenticated FDT's MTU3 `phys = <0xcb 3 0xd0 4>` supplies
USB2 then USB3 instances at indices 0 and 1. The reviewed generic-PHY wrapper
dispatches through `phy->ops->set_mode`; the existing
`mtk-tphy-set-mode-source-review-20261205.md` confirms that mode 6 applies the
DEVICE register/property branch only for USB2 instance type 3, while USB3
returns zero without USB2 mode writes. Active `ssusb_set_mailbox()` case
`MTU3_VBUS_VALID` matches the factory side-effect order above.

No source discrepancy was found in this DEVICE-entry slice; no patch. The
static path does not prove that the role callback ran, either PHY probe or
mode callback succeeded, PHY power-on succeeded, VBUS was present, gadget
start completed, or ACM responded. Final LK FDT and runtime supplier/provider
state remain outside this source-parity result. No build, test, config
generation, device access, boot, or flash was performed.
