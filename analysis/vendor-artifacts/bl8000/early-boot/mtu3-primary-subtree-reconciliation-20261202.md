# Reconcile reviewed MTU3 source with the primary tree

Date: 2026-12-02

## Source-tree comparison

Compared the complete MTU3 driver directory in
`sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3` against the
primary `sources/linux-4.19.191-kernel6/drivers/usb/mtu3` after QMU migration.
The comparison found one additional stale reviewed callsite: primary
`mtu3_gadget_ep0.c` lacked the `trace_mtu3_handle_setup(&setup)` event after
`ep0_read_setup()`. The exact Image contains `__tracepoint_mtu3_handle_setup`
at `0xffffff8009f62360` and the bounded `mtu3_ep0_isr` trace dispatch at
`0xffffff8008ca790c`; the corresponding callsite is listed in
`early-boot/mtu3-tracepoint-reconstruction-20261201.md`. Copied the already
reviewed EP0 source into the primary tree. Both copies now have SHA-256
`3bcbae6ab1db0c10203419e731b0388ea77ecbf5cf410392ac1895c3505920e6`.

## Remaining directory differences

The directory comparison now reports only these four intentional differences
between the reconstruction and primary trees:

* `mtu3.h` / `mtu3_dr.c`: the primary source models Image `op_mode == 1` as
  `MTU3_DR_OPERATION_NORMAL`, prioritizes `manual_drd_enabled`, returns on
  extcon notifier registration errors, and follows the observed exit order.
  These are later bounded Image corrections recorded in
  `ssusb-role-switch-state-machine-20261201.md` and
  `ssusb-otg-switch-init-analysis-20261201.md`.
* `mtu3_host.c`: primary adds the separately Image-reviewed wakeup version
  `101` branch; details are in `ssusb-wakeup-set-source-review-20261202.md`.
* `mtu3_hw_regs.h`: primary adds the Image-observed U1/U2 MAC offsets and
  clarifies controller-specific register offsets; these are definitions and
  comments required by the primary role-switch implementation.

All other files in this MTU3 directory now match the reviewed reconstruction
byte-for-byte at this comparison, including QMU and EP0 tracepoint paths. This
is limited to source reconciliation within the MTU3 directory; it does not
close transitive USB dependencies, build/object parity, or attempt #103 runtime
attribution. No build, test, device operation, or flash was performed.

## Active-tree correction — 2026-12-04

The comparison above records the historical direction used on 2026-12-02 and
must not be read as naming the current active tree. The current authoritative
source is `linux-4.19.191-stock-reconstruction`; `kernel6` is historical
experiment #6. A fresh review of the active `mtu3_dr.c` found that the
operation-mode enum, manual-mode branch priority, extcon notifier error
returns, and OTG exit ordering had drifted from the Image-reviewed state
recorded in `ssusb-role-switch-state-machine-20261201.md` and
`ssusb-otg-switch-init-analysis-20261201.md`. Restored those Image-backed
behaviors in the active tree: NORMAL is value 1 distinct from
`USB_DR_MODE_OTG`; manual mode returns before role-switch/extcon registration;
notifier failures return immediately; exit cancels both work items before
unregistering the role switch. This is static source correction only, not
generated-code or runtime verification. No build/test/device/flash.

## Current MTU3 directory drift census — 2026-12-04

After those corrections, a fresh read-only `diff -qr` of the active MTU3
directory against the historical experiment-6 snapshot reports six differing
files. This comparison is only a change census; the Image and the active
`stock-reconstruction` source determine correctness.

| File | Observed delta in active tree | Evidence/status |
|---|---|---|
| `mtu3_core.c` | Adds early MAC2/BMU interrupt acknowledgements and exits when `softconnect` is false. | Image-specific branches already recorded in `mtu3-irq-softconnect-source-correction-20261204.md`. |
| `mtu3_dr.c` | Only a blank-line difference remains versus experiment 6. | Active source now has the Image-reviewed enum, branch order, notifier error returns and exit ordering described above. |
| `mtu3_host.c` | Only the V1.1 explanatory comment differs; executable source statements match. | Version-101 register path is Image-reviewed in `ssusb-wakeup-set-source-review-20261202.md`. |
| `mtu3_hw_regs.h` | Active tree has additional named offsets/comments. | Keep the active definitions that are directly used by Image-reconstructed controller paths; this census does not validate unrelated definitions. |
| `mtu3_plat.c` | Active tree omits `pdev->name = dev->kobj.name` after `device_rename`. | Image probe review confirms no such store; see `mtu3-probe-startup-route-review-20261202.md`. |
| `mtu3_qmu.h` | Active `MAX_GPD_NUM` is 144 instead of 64. | Image ring bounds confirm 144 entries; see `mtu3-gpd-ring-allocation-source-review-20261204.md`. |

The prior directory-comparison section describes the 2026-12-02 state and
historical tree naming; it is not a current statement that experiment 6 is the
primary source. No compilation, tests, device access, or flash were performed.
