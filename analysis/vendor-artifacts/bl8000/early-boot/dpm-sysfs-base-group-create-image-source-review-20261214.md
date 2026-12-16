# Factory `dpm_sysfs_add()` base PM group creation — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS symbols: `sysfs_create_group` at
`0xffffff80084b3360`; its worker
`internal_create_group.llvm.5576262126420846292` at
`0xffffff80084b337c`. The worker body ends at `0xffffff80084b381b`.
`dpm_sysfs_add()` directly calls the worker at `0xffffff8008890960` with
`update == 0` and the factory `pm_attr_group` at `0xffffff8009a9afc0`; the
optimized call site does not go through the seven-instruction wrapper entry.
Combined read-only/no-analysis raw/pseudocode/xrefs are in
`sysfs-create-group-image-evidence-20261214.json`; symbol lookup is in
`sysfs-create-group-kallsyms-lookup-20261214.txt`.

Active source `fs/sysfs/group.c` SHA-256:
`4376262afa60ec1084ecca0034da9851280478855c4651a20c87f5e240a97ff2`.

## Factory base-group path

The saved group-table review establishes that the base `pm_attr_group` name is
`power`, its `attrs` pointer references a single BSS NULL slot, and its
`bin_attrs` is NULL. The BSS slot's zero value is startup-derived from the
Image entry clear; it is not read from file-backed Image bytes. The captured
same-banner config has `CONFIG_PM_ADVANCED_DEBUG=n`, consistent with the
conditional active source table.

In the `update == 0` worker branch, the Image:

1. Requires a non-NULL kobject and `kobj->sd`, matching the create-mode
   `BUG_ON` at active `group.c:115`.
2. Tests that at least one of `attrs` or `bin_attrs` pointers is non-NULL. The
   base table passes because its `attrs` pointer exists, even though its first
   element is NULL; it does not take the WARN/`-EINVAL` path at lines 120–124.
3. Obtains uid/gid via `kobject_get_ownership()`. For a named group and
   `update == 0`, calls `kernfs_create_dir_ns()` with the kobject's sysfs node,
   name `power`, mode `0x1ed` (0755), uid/gid, private kobject and NULL
   namespace. The helper's create/error branches are checked in
   `sysfs-create-dir-kernfs-image-source-review-20261213.md`.
4. Takes the worker's temporary kernfs reference. The empty text-attribute
   array and NULL binary-attribute array skip both file loops; there is no
   `sysfs_add_file_mode_ns()` call for this base group. It releases the
   temporary reference and returns zero. On directory creation error, the
   Image propagates `PTR_ERR()` and follows the `-EEXIST` duplicate-warning
   path, matching active `group.c:138–142`.

This matches the `sysfs_create_group()` wrapper at `group.c:170–175` and its
`internal_create_group()` implementation at `107–158`, specialized by the
factory PM table. The direct ownership, directory creation, and reference
helpers have their own bounded reports; the temporary `kernfs_get()`
reference operation is also checked in
`kernfs-get-image-source-review-20261214.md`. `dpm_sysfs_add()`'s caller report
checks that this first group's error is returned directly and success
continues into the optional group branches.

No source correction is supported. This establishes the factory Image's
base-group creation code and table state, not runtime creation success, the
contents of BSS before the entry clear, or the state of a device's `kobj->sd`
at a particular boot. No #103 evidence was used. No build, test, config
generation, device access, boot, or flash was performed.
