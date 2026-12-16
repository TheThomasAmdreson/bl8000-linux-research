# MTK USB extcon notifier/work lifetime — factory Image and source review

## Evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Probe listing: `extcon-probe.s`, SHA-256
`0946056a5283d3bd6b227843bbba53fb11151f8d9822655eb64589fc97144115`.
Remove/shutdown listing:
`extcon-lifecycle-remove-shutdown-stock-disassembly-20261205.s`, SHA-256
`0125f4467d9b17b9e45c92463a8ff9033b764c8266abb0d7d24daf91c158cbf5`.
Both callbacks are members of the registered platform-driver object, as
established in `extcon-lifecycle-source-review-20261205.md`. Active source
`drivers/misc/mediatek/extcon/extcon-mtk-usb.c` has SHA-256
`0f83dfc5910c7a80a0f992e2c0db977df9183af10cb97a0f7248d7fa14ca5456`.

## Resources acquired by probe

The exact factory `mtk_usb_extcon_probe` starts at Image offset `0xb27354`
and completes at `0xb27a9c`. Its bounded instruction/source review establishes
the following lifetime-bearing resources:

- It creates and stores the per-device `extcon_usb` workqueue at
  `extcon+0x20`.
- The power-supply initialization stores its notifier callback and registers
  `psy_nb`; the TCPC initialization stores its notifier callback, registers
  `tcpc_nb`, and, on success, stores the TCPC device pointer. The two callback
  bodies and their `container_of()` back-references are separately closed in
  `extcon-notifier-callback-source-closure-20261204.md`.
- Every role request allocates a zeroed 0x98-byte record containing the
  extcon pointer at `+0`, delayed work at `+8`, and requested role at `+0x90`;
  it queues on CPU 8 to the per-device workqueue. The normal worker updates
  extcon/role-switch state and frees the individual role record.
- The optional ID-pin path initializes `wq_detcable` and its IRQ handler
  queues that delayed work on `system_power_efficient_wq`.

These are consistent with the active probe, notifier callbacks and work
helpers. The role-worker logic is bounded in
`extcon-update-role-source-review-20261203.md`.

## Remove callback and cleanup actually present

The registered factory remove callback is at Image offset `0xb27ab8`; its
entire body ends at `0xb27add`. It loads platform drvdata, checks
`dev_conn.id`, conditionally calls `device_connection_remove(&dev_conn)`, and
returns 0. No other cleanup call or state clear occurs in that body. The
active `mtk_usb_extcon_remove()` has the same bounded body.

Specifically, neither the factory remove body nor the active remove callback
unregisters `psy_nb` or `tcpc_nb`, destroys `extcon_usb`, synchronously cancels
the ID-pin delayed work, clears the global `g_extcon`, or releases the role
switch. A source-file search also finds no matching notifier-unregister,
workqueue-destroy, or delayed-work-cancel call in this driver. This is a
bounded lifecycle fact, not a claim that those events occur during an ordinary
built-in boot.

## Consequence and disposition

The callbacks retain pointers back to the per-device extcon object, and the
queued work dereferences that object. If a successfully probed instance is
removed or the driver is unloaded while those producers or work remain live,
the absent teardown creates a potential stale-pointer/use-after-free hazard.
The exact runtime reachability and whether this built-in configuration ever
unbinds the provider are unknown. No failure in the retained factory boot is
attributed to this lifetime issue.

Because this project is reconstructing factory behavior, the active source
currently reproduces the observed factory remove behavior; no cleanup patch
is warranted from this evidence. The review closes notifier/work teardown
behavior at the bounded probe/remove source-flow level while leaving runtime
unload reachability, notifier-chain internals and whole-driver compiler parity
open. No build, test, boot, reboot, flash or device operation was performed.
