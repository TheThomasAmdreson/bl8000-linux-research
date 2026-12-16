# Factory `sysfs_merge_group()` — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS symbol `sysfs_merge_group`: VA `0xffffff80084b3a00`, body
range `0xffffff80084b3a00–0xffffff80084b3b1f`. A focused read-only/no-analysis
Ghidra export records 72 raw AArch64 instructions, pseudocode and 18 incoming
references in `sysfs-merge-group-image-evidence-20261214.json`. Exact symbol
identity is retained in `sysfs-merge-group-kallsyms-lookup-20261214.txt`.
Active source `fs/sysfs/group.c` SHA-256:
`4376262afa60ec1084ecca0034da9851280478855c4651a20c87f5e240a97ff2`.

## Compared flow

Factory behavior matches active `group.c:300–327`:

1. Look up and acquire the existing group directory by `kobj->sd`,
   `grp->name`, NULL namespace. Missing directory returns `-ENOENT`.
2. Obtain kobject uid/gid ownership. Iterate NULL-terminated `grp->attrs` and
   call the file-add helper with the parent, attribute, non-binary flag,
   `attr->mode`, uid/gid and NULL namespace. Empty attrs return success after
   releasing the parent reference.
3. If an add fails, unwind in reverse order from the failing/last-attempted
   entry through the earlier entries, ignoring removal return values; release
   the parent and return the original add error. On success, release the parent
   and return zero.
4. The factory stack-canary failure path is retained at the end of the body.

This compares the wrapper's lookup, iteration, arguments, rollback ordering,
error preservation and reference release. The call targets are independently
covered by saved evidence: `kernfs_find_and_get_ns()` plus the direct lookup,
removal and put helpers in the linked sysfs-unmerge reports;
`kobject_get_ownership()` in `sysfs-create-dir-kernfs-image-source-review-20261213.md`;
and `sysfs_add_file_mode_ns()` plus its file/kernfs creation path in
`platform-bus-sysfs-attributes-image-source-review-20261213.md`. The exact
factory call arguments here match those source-checked interfaces. The group
attribute table itself was compared in
`dpm-sysfs-attribute-groups-image-source-review-20261214.md`. Thus the
`sysfs_merge_group()` wrapper and its relevant direct callee edges match at
bounded scope; lower allocator, VFS and runtime creation results remain outside
the claim. The matching `sysfs_unmerge_group()`/kernfs rollback helpers are
covered by their linked reports. No source correction is supported. This does
not prove an optional PM group was merged for a runtime device. No #103 runtime
evidence was used. No build, test, config generation, device access, boot, or
flash was performed.
