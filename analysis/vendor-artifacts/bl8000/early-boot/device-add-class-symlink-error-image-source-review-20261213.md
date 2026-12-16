# Factory `device_add()` class-symlink branch and failure cleanup

## Evidence

Factory Image `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory `device_add()` is at `0xffffff800887fad0`; its saved
`device-add-image-evidence-20261213.json` provides raw instructions, Ghidra
pseudocode and entry xrefs. No new Ghidra query was needed. Focused KALLSYMS
identities for the link and warning calls are in
`device-add-class-symlink-kallsyms-targets-20261213.txt`.

The active comparison is `drivers/base/core.c:2344–2393,2577–2583,2653–2658`.
`device_add_class_symlinks()` is inlined into the factory caller; the matching
operations are identified by their exact arguments, call order, return tests
and cleanup branches.

## Checked factory branches

* At `0xffffff800887fd60`, factory `sysfs_create_link()` receives the device
  kobject, the OF-node kobject and the name `of_node`. A nonzero result calls
  `_dev_warn()` at `0xffffff80088827e8`, then rejoins at `0xffffff800887fd7c`;
  it does not become the `device_add()` error. This matches the source comment
  that failure to create this optional link does not abort device registration.
* The class pointer test at `0xffffff800887fd7c–0xffffff800887fe38` skips the
  remaining class symlinks when `dev->class` is NULL. The MTU3 OF construction
  path has a valid OF node and leaves `class` zero-initialized, so its relevant
  route is the optional `of_node` attempt plus this skip. That is a static
  construction-path conclusion; no runtime link creation result is claimed.
* For a non-NULL class, the factory creates `subsystem` from the device
  kobject to the class subsystem kobject (`0xffffff800887fd98`); when there is
  a non-partition parent it next creates the `device` link
  (`0xffffff800887fdd0`); it then creates the reverse class-directory link
  named with `dev_name(dev)` (`0xffffff800887fdf8`). Each nonzero return is
  retained in the function's error value.
* Failure of `subsystem` creation removes the optional `of_node` link before
  joining caller cleanup. Failure of `device` creation removes `subsystem`
  and then `of_node`. Failure of the reverse class-directory link removes
  `device`, `subsystem` and `of_node` in that order. Factory calls resolve to
  `sysfs_remove_link()` at `0xffffff80084b3158`.
* The class-helper failure rejoins caller cleanup at
  `0xffffff8008880004`: factory removes `dev_attr_uevent` through
  `sysfs_remove_file_ns()` (`0xffffff80084b2220`), emits `KOBJ_REMOVE` through
  the factory CFI entry, then deletes the kobject. This matches the source
  `SymlinkError` label followed by the common `attrError` cleanup.

In the adjacent later failure path, the raw body also reaches
`sysfs_delete_link()` at `0xffffff80084b30e4` from `0xffffff8008880000` when
unwinding the reverse class-directory link. This corresponds to
`device_remove_class_symlinks()` in active `core.c:2396–2412` and is a distinct
cleanup after class links were created, not one of the create-failure
rollbacks above.

The ordering, error propagation, optional-link warning and reverse cleanup
match active source at bounded control-flow scope. No source discrepancy or
patch was found. The factory captured config has `CONFIG_SYSFS_DEPRECATED=n`,
so the legacy block-symlink special case is not selected for the audited stock
configuration.

## Limits

The class-non-NULL route is closed as a generic static branch; it is skipped
for the MTU3 OF platform device. This does not establish sysfs allocation or
link success, callback/runtime outcomes, or compiled-object parity. Other
`device_add()` unwind labels and lower sysfs/kernfs internals remain separate
audit work. Static only; no build, test, generated config, device action, boot,
or flash.
