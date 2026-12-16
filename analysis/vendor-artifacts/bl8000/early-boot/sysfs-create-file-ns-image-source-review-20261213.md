# Factory `sysfs_create_file_ns()` — Image/source review

## Identity and retained evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact KALLSYMS symbol `sysfs_create_file_ns`, VA `0xffffff80084b1e8c`.
- Read-only Ghidra export: `sysfs-create-file-ns-image-evidence-20261213.json`, SHA-256 `aee3f6ccb8909096fd3033cc05255744986c517f6e688ca928394b9084fb240e`. It contains all 39 instructions, 41 references to the entry, and successful pseudocode. The saved program was opened with `-readOnly -noanalysis`; no reanalysis or project write was requested.

## Factory behavior and source mapping

Factory pseudocode and instructions show:

1. A guard for null `kobj`, null `attr`, or null `kobj->sd` (`kobj+0x30`). On violation it reaches a non-returning software breakpoint, matching `BUG_ON(!kobj || !kobj->sd || !attr)` in active `fs/sysfs/file.c:323–333`.
2. A call to exact KALLSYMS `kobject_get_ownership` at `0xffffff800922c2ac`, passing local uid/gid outputs.
3. A call to `sysfs_add_file_mode_ns` at `0xffffff80084b1d24` with `kobj->sd`, the attribute, `is_bin=false`, `attr->mode`, the resolved uid/gid and the caller namespace.
4. Stack-canary verification before return.

This is the active source wrapper at `fs/sysfs/file.c:323–333`. For `device_add()`'s initial uevent file, the caller provides the device kobject, `dev_attr_uevent`, and NULL namespace at factory callsite `0xffffff800887fd3c`. The prior platform-bus sysfs report checks the same `sysfs_add_file_mode_ns()` implementation at bounded scope; `sysfs-create-dir-kernfs-image-source-review-20261213.md` checks the ownership helper. The resulting chain is consistent through file creation and error propagation.

## Result and limits

No source discrepancy is indicated. This closes the factory wrapper body and caller argument edge at bounded scope. It does not claim that the file is created successfully at runtime, nor does it close unrelated sysfs/kernfs operations or the full `device_add()` unwind. No build, test, config generation, device action, boot, or flash was performed.
