# Factory `device_del()` main control flow — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory symbol: `device_del`, VA `0xffffff8008880714`, body through
`0xffffff8008880c0f`.  
Evidence: `device-del-unregister-image-evidence-20261214.json`, SHA-256
`7020d28b454e14af5e6e0a243c727defa1afcca08d963573caff8e7ca413356b`.
It contains all 315 raw instructions, pseudocode and 74 recorded incoming
references. The export is from the saved Ghidra 12.2 project in
read-only/no-analysis mode.

## Compared caller flow

Compared the complete pseudocode and branch instructions with active
`drivers/base/core.c:2763–2825` and its `device_remove_attrs()` helper at
1928–1941. The main sequence and tested guards match:

1. Lock device, set its dead flag, unlock; conditionally clear
   `fwnode->dev` only when it equals the device. This Image/source delta is
   separately documented in `device-del-fwnode-device-clear-image-source-correction-20261214.md`.
2. Notify `BUS_NOTIFY_DEL_DEVICE` only with a bus, then remove PM sysfs state;
   unlink from the parent's child list only with a parent.
3. Gate devtmpfs/sysfs `dev` cleanup on nonzero major number. If class exists,
   remove class symlinks, serialize interface `remove_dev` callbacks, unlink
   the class node, and unlock in the same order.
4. Remove `uevent` and online attributes and remove device/type/class groups
   in the same order as the inlined Image sequence and `device_remove_attrs()`.
5. Call bus removal, PM removal, deferred-probe removal,
   `device_remove_properties()`, and `device_links_purge()` in order. The
   property helper is separately checked in
   `device-remove-properties-image-source-review-20261214.md`; the purge-list
   operation is separately corrected in
   `device-del-links-purge-image-source-correction-20261214.md`.
6. Conditionally call `platform_notify_remove`, then conditionally notify
   `BUS_NOTIFY_REMOVED_DEVICE`; emit `KOBJ_REMOVE`, get/delete/clean up the
   glue directory, and drop the saved parent reference.

The Image's inlined class-interface loop checks each callback before invoking
it while holding the class mutex. Its WARN/BRK diagnostics are recorded as
compiled warning sites; this comparison does not infer a runtime trap.

## Result and limits

No additional source discrepancy was found in the complete caller CFG after
the two focused corrections above. This establishes bounded function-level
branch/order correspondence; it does not close nested sysfs, class, bus, PM,
list, kobject or reference-count helper internals, nor prove any runtime
device removal. No #103/pstore inference was used. No build, test, config
generation, device access, boot, or flash was performed.
