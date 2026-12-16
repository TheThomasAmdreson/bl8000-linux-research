# Factory ConfigFS USB composition: source and capture reconciliation — 2026-12-05

## Scope and evidence

This review resolves the intended function composition for the retained
factory Android boot. It uses the same-boot files under
`diagnostics/android-stock-boot-20261130/`, plus the exact init scripts
extracted from the backed-up factory `super.img`. It does not claim that a
ConfigFS tree snapshot was captured at the instant of USB enumeration.

Extracted inputs are preserved in `stock-usb-init-sources/`:

| Input | SHA-256 |
|---|---|
| `vendor-init.mt6877.rc` | `934d72f7afcaa2987c2b4dcd726514e9050bec827b49d71026960f4736d7160f` |
| `vendor-init.mt6877.usb.rc` | `6e70c2bc5dfc4e0ad4e7d9fbb774829ca0fc79d4fbddc0d6e48389057d5be842` |
| `system-init.rc` | `3c3eb10b86d1f4a1c41fd8d4f4726df0ddcb1bd56cefa8065b66518fbdcc684e` |
| `system-init.usb.configfs.rc` | `1384154db54fe5a8b3fb62f9c8e9c6732c379066c941364c25d853ac55aa994b` |

The vendor init imports `init.mt6877.usb.rc`; the system init imports
`init.usb.configfs.rc`. The capture reports `sys.usb.config=adb`,
`sys.usb.configfs=1`, `sys.usb.ffs.ready=1`, `vendor.usb.acm_enable=0`,
`vendor.usb.acm_cnt=0`, controller `usb0`, and PID `0x201C`. Its dmesg has a
successful high-speed configuration and `USB_STATE=CONFIGURED`.

## Reconstructed selected branch

For `sys.usb.config=adb`, the system rule starts `adbd`; after FunctionFS is
ready, it sets configuration string `adb`, links `functions/ffs.adb` at
`configs/b.1/f1`, binds UDC `usb0`, then sets `sys.usb.state=adb`.

The vendor rule gated by `vendor.usb.acm_enable=0` sets the same configuration
string, PID, `ffs.adb` link at `f1`, UDC, and final state. The sibling vendor
branch with `acm_enable=1` would instead create mass-storage, ADB, and ACM
links; the captured value excludes that branch. The system rules for MTP/PTP
and other modes do not match `sys.usb.config=adb`.

Thus the selected factory route reconstructs a single active function,
FunctionFS ADB. It does not include ACM, RNDIS, mass-storage, MTP, or PTP in
the selected configuration. The mounts for ADB/MTP/PTP only establish that
those FunctionFS instances exist; they do not imply that all are linked into
the active gadget.

## Boundaries

The system and vendor rules both describe the same ADB link and both write
the UDC. The retained capture does not establish which matching action wrote
the final UDC binding or their exact execution ordering. Because their
selected ADB actions agree on function composition, this does not change the
reconstructed active function set. The absence of a ConfigFS link-tree dump
means this remains an init-source plus same-boot-state reconstruction, not a
direct observation of the links at SET_CONFIGURATION.

Attempt #103 is a separate Alpine initramfs experiment whose ACM+RNDIS setup
and ACM shell response remain valid evidence for that attempt only. It must
not be used to infer the stock Android function list. This closes the
factory-route/function-composition question at bounded static/runtime
correlation level; it does not close USB enumeration parity for the
reconstructed kernel or the global boot audit. No build, test, device,
reboot, or flash operation was performed.
