# Factory `device_add()` `DPMError` unwind — Image/source review

## Evidence identity

Factory Image `analysis/vendor-artifacts/bl8000/vendor-4.19.Image` SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Reused the complete indexed `device_add()` Image body at
`0xffffff800887fad0` from
`device-add-image-evidence-20261213.json`, SHA-256
`32e5f5f74686c830da2f2c0ec81be204866242a9b0eace90a1465d23b787ba25` (651
instructions, pseudocode and entry references). No new Ghidra export was
needed. Nested function evidence is retained in
`dpm-sysfs-add-group-order-image-source-review-20261214.md` and
`bus-remove-device-image-source-review-20261214.md`.

## Factory caller branch

After `bus_add_device()` returns zero, factory `device_add()` calls
`dpm_sysfs_add()` at `0xffffff8008890930` from `0xffffff800887ff2c`. It saves
the return in `w22` at `0xffffff800887ff30`. A zero result branches to the
later `device_pm_add()` call at `0xffffff80088800c4`; a nonzero result falls
through the conditional branch at `0xffffff800887ff34`, calls
`bus_remove_device()` at `0xffffff8008883dd4`, and joins shared cleanup at
`0xffffff800887ff40`.

Therefore this edge removes the bus registration, then unwinds device
attributes/groups, class links, the earlier `uevent` file, kobject/glue state,
parent and private state. It does not call `device_pm_remove()` or
`dpm_sysfs_remove()`: `device_pm_add()` has not run yet, and
`dpm_sysfs_add()` itself unwinds its partially created PM groups before
returning an error. The original errno remains in `w22` and is returned after
common cleanup.

## Source comparison

This maps to active `drivers/base/core.c:2587–2593,2649–2655`: successful
`bus_add_device()` is followed by `dpm_sysfs_add()`; failure enters `DPMError`
and calls `bus_remove_device()` before earlier attributes/class/sysfs cleanup.
Active `drivers/base/power/sysfs.c:647–690` performs the helper's own reverse
group rollback on each failed creation/merge; active `drivers/base/bus.c`
removes the successful bus registration at the caller's `DPMError` label.
Factory branch gates and cleanup order match the active source at bounded
caller scope. No source discrepancy was found; no patch was made.

## Limits

This closes the `DPMError` caller edge and its nested PM-group rollback at
bounded static scope. It establishes no runtime sysfs failure, PM callback
state, successful group creation, or compiled-object parity. MTU3 traverses
these source registration calls, but no runtime branch is inferred. No build,
test, config generation, device action, boot, or flash was performed.
