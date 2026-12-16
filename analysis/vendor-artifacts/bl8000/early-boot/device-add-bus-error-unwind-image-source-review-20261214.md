# Factory `device_add()` `BusError` unwind — Image/source review

## Evidence identity

Factory Image `analysis/vendor-artifacts/bl8000/vendor-4.19.Image` SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Reused the complete indexed `device_add()` Image body at
`0xffffff800887fad0` from
`device-add-image-evidence-20261213.json`, SHA-256
`32e5f5f74686c830da2f2c0ec81be204866242a9b0eace90a1465d23b787ba25` (651
instructions, pseudocode and entry references). No new Ghidra export was
needed. Current active source hashes:

- `drivers/base/core.c`:
  `6d6d986d5c6cc92e1cbdc39d9a7e53bd28e85680a9633753802c5e3d7d24c21a`;
- `drivers/base/bus.c`:
  `69027f3878a9b8e382bd00d8df95fcfd4ff5b30eee18de90254cdfe2eaad4add`.

The nested factory `bus_add_device()` body, call map and rollback were already
reviewed from its own saved raw/pseudocode/xrefs in
`bus-add-device-image-source-review-20261213.md`.

## Factory caller branch

Factory `device_add()` calls `bus_add_device(dev)` at
`0xffffff800887ff1c`, saves the return in `w22` at `0xffffff800887ff20`, then
branches on nonzero at `0xffffff800887ff24` directly to cleanup at
`0xffffff800887ff40`. This skips the later `dpm_sysfs_add()`,
`device_pm_add()`, major-number `dev_attr_dev`/devt-link block and
`devtmpfs_create_node()` branch. The error stays in `w22` through cleanup.

The `BusError` cleanup removes device attributes/groups (including the
optional `online` file), then class symlinks, then the previously created
`uevent` file; it emits `KOBJ_REMOVE`, obtains and deletes the kobject, and
falls through common glue, parent, private-state and registration-reference
cleanup. The caller deliberately does not invoke `bus_remove_device()` on this
edge: `bus_add_device()` returned failure, and its own factory/source-matched
rollback removes any bus groups/link already created and drops the bus
reference. This avoids applying the successful bus-registration teardown to
a failed registration.

## Source comparison

The branch maps to active `drivers/base/core.c:2585–2588,2651–2668`: error from
`bus_add_device()` enters `BusError` and then unwinds only earlier successful
stages. Active `drivers/base/bus.c:478–512` returns its original error after
undoing bus groups/link and dropping the bus reference on its internal failure
labels. The factory caller gate/order and source-helper rollback agree at
bounded scope. Relevant focused comparisons are
`bus-add-device-image-source-review-20261213.md`,
`device-add-attrs-group-rollback-image-source-review-20261213.md`,
`device-add-class-symlink-error-image-source-review-20261213.md`, and
`device-add-uevent-file-error-unwind-image-source-review-20261213.md`.
No source discrepancy was found; no patch was made.

## Limits

This closes the `BusError` caller edge and nested `bus_add_device()` rollback
at static control-flow scope. It does not show a runtime bus-registration
failure, which inner bus operation might fail, sysfs results, or compiled
object/layout parity. The normal MTU3 platform-device path does traverse
`bus_add_device()`, but no runtime branch is inferred. No build, test, config
generation, device action, boot, or flash was performed.
