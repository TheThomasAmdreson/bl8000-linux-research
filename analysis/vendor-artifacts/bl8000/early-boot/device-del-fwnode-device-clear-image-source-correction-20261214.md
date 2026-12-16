# Factory `device_del()` fwnode backpointer cleanup — Image/source correction

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS: `device_del` at `0xffffff8008880714`; `device_unregister` at `0xffffff8008880c10`.  
Active source: `drivers/base/core.c`; before SHA-256 `eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`, after the minimal correction SHA-256 `1eda0da315a4926c028b9a3732e8f7e0b807b1c1a2a6d2784967633f43bcd76a`.

## Saved evidence and facets

The address index had no entries for either teardown function. One read-only,
no-analysis batch ran `ExportSelectedFunctionEvidence.java` on the existing
Ghidra 12.2 project for both factory addresses.
`device-del-unregister-image-evidence-20261214.json` (SHA-256
`7020d28b454e14af5e6e0a243c727defa1afcca08d963573caff8e7ca413356b`) contains instructions, pseudocode
and exact-entry references for both functions. `device_del` is 315 instructions
at `0xffffff8008880714..0xffffff8008880c0f` with 74 incoming references;
`device_unregister` is 26 instructions at
`0xffffff8008880c10..0xffffff8008880c77` with 91 incoming references. The
factory KALLSYMS names and relevant cleanup targets are in
`device-del-unregister-kallsyms-20261214.txt`. The `device_del` reference list
includes the `device_unregister()` call at `0xffffff8008880c30` and the
`bus_remove_device()` call at `0xffffff80088809ac`; the remaining references
are outside this bounded comparison.

## Confirmed Image/source difference

Immediately after locking the device, setting `dev->p->dead`, and unlocking,
the factory Image executes this check at `0xffffff800888076c..0xffffff8008880780`:

1. Load `dev->fwnode` from `dev+0x300`; skip if NULL.
2. Load `fwnode->dev` from `fwnode+0x10`; skip unless it equals the current
   device pointer.
3. Store NULL to `fwnode->dev`.

The field identities are supported by active `struct fwnode_handle`
(`secondary`, `ops`, then `dev`) and `struct device::fwnode`, as well as the
factory `device_add()`/fw_devlink offset mapping recorded in the existing
reports. The active `device_del()` previously omitted the conditional clear.
Without it, the firmware-node backpointer can retain this device after removal,
which changes later `get_dev_from_fwnode()`/supplier lookups. The equality guard
also matters: it leaves a backpointer alone if it no longer names this device.

## Minimal source correction

Added the Image-ordered branch immediately after `device_unlock(dev)` in active
`drivers/base/core.c`:

```c
if (dev->fwnode && dev->fwnode->dev == dev)
	dev->fwnode->dev = NULL;
```

This matches the factory predicates, write target, and ordering before
`BUS_NOTIFY_DEL_DEVICE` and `dpm_sysfs_remove()`. The surrounding Image
sequence also calls parent/deferred-device/property/link/bus/PM teardown and
then removes the kobject; the active source has the corresponding calls in the
same order. This focused report does not claim compiled layout parity or audit
every nested helper body. No runtime removal or MTU3-specific event is inferred.

No #103 evidence was used. No build, test, config generation, device access,
boot, or flash was performed.
