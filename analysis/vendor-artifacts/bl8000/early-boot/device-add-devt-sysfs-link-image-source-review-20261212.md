# `device_add()` devt sysfs-link branch — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Image function: `device_add`, Ghidra VA `0xffffff800887fad0` (raw-listing
offset `0x7ffad0`; raw listing offsets are `0x80000` below Ghidra Image VAs).  
Active source: `drivers/base/core.c:2434–2475, 2593–2612`; MTU3 OF allocation:
`drivers/of/platform.c:114–161`; platform allocation:
`drivers/base/platform.c:266–282`.

## Checked Image branch

The saved `device-add-stock-disassembly-20261201.s` contains this sequence
after `device_pm_add()`:

* `0x8000c8–0x8000d0` loads `dev->devt` from offset `+0x308`, compares it
  against `0x00100000`, and skips the devt-specific block when the value is
  below that threshold. For Linux `dev_t`, this is the nonzero-major test
  (`MAJOR(dev->devt) == 0` skips).
* If the major is nonzero, instructions `0x80013c–0x800158` select
  `class->dev_kobj` or the global `sysfs_dev_char_kobj`, then skip link
  creation if the selected kobject is NULL. This matches
  `device_to_dev_kobj()` and the `if (kobj)` guard in
  `device_create_sys_dev_entry()`.
* `0x80015c–0x800174` derives major/minor (`devt >> 20`, `devt & 0xfffff`)
  and calls the Image `sprintf` target at offset `0x11b7e48` to form the
  devt name. `0x80017c–0x800184` passes selected directory, device kobject,
  and that name to `sysfs_create_link` at Image offset `0x432fe8`.
* A failed link creation at `0x800188` enters cleanup. If major is nonzero,
  it first removes the already-created `dev_attr_dev` file at
  `0x80019c–0x8001ac`; it then removes PM/DPM state and joins the common
  bus/sysfs unwind. This matches `SysEntryError` in `device_add()`.

These observations resolve the previously open helper annotation in
`android-sync-state-driver-core-source-gap-20261201.md`: the helper is
expanded inline, and its link-creation operation is the direct
`sysfs_create_link` call, with the expected directory selection and failure
cleanup. The same saved listing identifies the call targets; no new Ghidra
export was needed.

## MTU3 relevance and limits

Active `platform_device_alloc()` allocates the containing platform object with
`kzalloc()` and `device_initialize()` does not assign `devt`. `of_device_alloc()`
does not assign it either. Thus the reconstructed MTU3 OF-created platform
device has `devt == 0` on this source path, so `device_add()` skips the
nonzero-major block for that device. This is a source-derived construction
path, not evidence of a particular runtime attempt. No factory FDT property
can independently establish `devt`; it is a kernel-internal field.

The review closes this one conditional registration edge at bounded
Image/source-semantic scope. It does not close all `device_add()` inline
helpers, the full function's remaining return/unwind paths, or compiled-object
parity. No discrepancy or source patch was found. No build, test, config
generation, device action, boot, or flash was performed.
