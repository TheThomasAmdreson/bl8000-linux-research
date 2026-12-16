# Factory `device_add()` `SysEntryError` unwind — Image/source review

## Evidence identity

Factory Image `analysis/vendor-artifacts/bl8000/vendor-4.19.Image` SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Reused the complete indexed `device_add()` raw body, pseudocode and entry
references at `0xffffff800887fad0` from
`device-add-image-evidence-20261213.json`, SHA-256
`32e5f5f74686c830da2f2c0ec81be204866242a9b0eace90a1465d23b787ba25` (651
instructions; no new Ghidra export). The matching disassembly is
`device-add-stock-disassembly-20261201.s`, SHA-256
`0e0660dac4f3978d29053a1689690c053a35b3c2bdb70e27202dc800634dbe6c`.
Active `drivers/base/core.c` SHA-256:
`6d6d986d5c6cc92e1cbdc39d9a7e53bd28e85680a9633753802c5e3d7d24c21a`.

## Factory branch and unwind order

The nonzero-major path creates `dev_attr_dev`, then calls the sysfs link helper
at `0xffffff80084b2fe8` from `0xffffff8008880184`. The zero-return branch at
`0xffffff8008880188` continues to bus notification. On a nonzero result,
Image saves the original errno in callee-saved `w22` at `0xffffff8008880190`.
If the reloaded major is nonzero, it removes the already-created `dev_attr_dev`
through `0xffffff80084b2220` at `0xffffff80088801ac`; otherwise it skips only
that file removal. Both paths join at `0xffffff8008880128`.

The observed shared cleanup sequence is:

1. `device_pm_remove()` at `0xffffff8008896dd0`, then
   `dpm_sysfs_remove()` at `0xffffff8008890b58`;
2. `bus_remove_device()` at `0xffffff8008883dd4`;
3. remove device groups and applicable type/class groups; remove the optional
   `of_node`, `device` and `subsystem` symlinks in the inlined
   `device_remove_attrs()` / `device_remove_class_symlinks()` route;
4. remove the earlier `uevent` file, issue `KOBJ_REMOVE`, get the glue
   directory, and call `kobject_del()`;
5. run common glue cleanup, drop the parent reference, free and clear
   `dev->p`, then drop the registration reference.

The branch's errno remains in `w22` across these calls and is returned at
`0xffffff800887fc74` (`mov w0, w22`) after common reference cleanup. The
Image's reload of `dev->devt` before removing `dev_attr_dev` matches the source
guard at `SysEntryError`; the sysfs-link error itself is not replaced by a
cleanup return.

## Source comparison and scope

This maps to active `drivers/base/core.c:2600–2602,2643–2668`: failure from
`device_create_sys_dev_entry()` enters `SysEntryError`, removes `dev_attr_dev`
when `MAJOR(dev->devt)` is nonzero, and falls through `DevAttrError`,
`DPMError`, `BusError`, `AttrsError`, `SymlinkError`, and `attrError` in
reverse setup order. Every stage reached on this branch was created earlier
in `device_add()`; the factory gates and cleanup order match the source.

The nested stage comparisons are retained in
`device-add-devt-sysfs-link-image-source-review-20261212.md`,
`device-add-dev-attribute-error-unwind-image-source-review-20261213.md`,
`dpm-sysfs-remove-image-source-review-20261213.md`,
`bus-remove-device-image-source-review-20261214.md`,
`device-add-attrs-group-rollback-image-source-review-20261213.md`,
`device-add-class-symlink-error-image-source-review-20261213.md`,
`device-add-uevent-file-error-unwind-image-source-review-20261213.md`, and
`device-add-kobject-add-error-unwind-image-source-review-20261213.md`. No
source discrepancy was found in the complete caller unwind edge; no patch was
made.

This closes the `SysEntryError` caller route at bounded static scope. It does
not establish that a nonzero-major device takes the error branch at runtime,
that any sysfs operation succeeds, or full internals/compiled-object parity
for every nested helper. MTU3 OF source construction has `devt == 0`, so that
device skips the major-number route. No build, test, config generation, device
action, boot, or flash was performed.
