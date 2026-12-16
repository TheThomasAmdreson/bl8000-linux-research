# Factory `bus_probe_device()` and `device_initial_probe()` — Image/source review

## Artifact identity and evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact KALLSYMS: `bus_probe_device` at `0xffffff8008883d00`; `device_initial_probe` at `0xffffff8008886938`; `__device_attach` at `0xffffff800888679c`.
- Saved Ghidra 12.2 read-only/no-analysis export: `bus-probe-device-image-evidence-20261213.json`, SHA-256 `a5581ad10c0314e1d04e4261cc9c7f6815943ffbd91f5da65d230192cea809d3`. It contains raw instructions, pseudocode and direct entry refs for both selected functions (53/6 instructions; 4/1 incoming refs).
- The factory `device_add()` call to `bus_probe_device()` is at `0xffffff8008880360`; the complete caller export is `device-add-image-evidence-20261213.json`.
- Exact helper identities are in `device-add-bus-probe-kallsyms-lookup-20261213.txt` and `bus-probe-device-kallsyms-lookup-20261213.txt`.

## Factory call and branch behavior

Factory `device_add()` invokes `bus_probe_device(dev)` after the bus registration/PM-list steps and before linking the device into its parent's child list, matching active `drivers/base/core.c:2611–2626`.

At `bus_probe_device()` the factory Image:

1. Returns immediately when `dev->bus` (`dev+0xa0`) is NULL.
2. Loads `bus->p`; if `drivers_autoprobe` at `bus->p+0x170` bit 0 is set, calls `__device_attach(dev, true)`.
3. Locks `bus->p->mutex` at `+0xb8`, walks the `bus->p->interfaces` list at `+0xa8`, and conditionally CFI-calls each non-NULL `sif->add_dev(dev, sif)` callback.
4. Unlocks the mutex and returns; this function is `void`, so probe status is not propagated back to `device_add()`.

This matches active `drivers/base/bus.c:510–530`. The factory `device_initial_probe()` wrapper at `0xffffff8008886938` forwards to `__device_attach(dev, 1)`, matching `drivers/base/dd.c:877–880`; the caller inlines that wrapper and calls the same target. Existing `__device_attach()` reviews cover the subsequent driver-iteration/async/defer flow.

The factory `bus_register()` review already confirms it initializes `drivers_autoprobe` to 1 at `bus->p+0x170` (`usb-driver-registration-sync-probe-order-image-source-review-20261212.md`). Thus the registered platform bus selects the automatic initial-probe branch in this static registration design. Whether an individual MTU3 `device_add()` is reached and how a particular probe ends are runtime outcomes and are not inferred here. Interface callback list membership is likewise runtime state; the factory body and locking/call order are source-checked.

## Result and limits

Factory call order, the autoprobe gate, `device_initial_probe()` forwarding, interface-list callback iteration, lock/unlock and void return match active source at bounded scope. No source discrepancy or patch is indicated. This does not establish a successful MTU3 probe, bound driver, or runtime interface callback. Deferred-probe retry remains a separate path. No build, test, generated config, device action, boot or flash was performed.
