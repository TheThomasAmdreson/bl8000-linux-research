# Factory `sysfs_unmerge_group()` — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS symbol: `sysfs_unmerge_group`, VA `0xffffff80084b3b20`,
Ghidra body range:
`0xffffff80084b3b20–0xffffff80084b3b83`.  
Active source: `sources/linux-4.19.191-stock-reconstruction/fs/sysfs/group.c`,
SHA-256 `4376262afa60ec1084ecca0034da9851280478855c4651a20c87f5e240a97ff2`.

## Evidence and branches checked

The saved Ghidra project `vendor-4.19.Image` was opened with
`-readOnly -noanalysis`; one focused export contains raw AArch64 instructions,
pseudocode and incoming references in
`sysfs-unmerge-group-image-evidence-20261214.json`. The exact KALLSYMS identity
is retained in `dpm-sysfs-remove-kallsyms-targets-20261213.txt`. Ghidra reports
24 entry references, including the three rollback calls in `dpm_sysfs_add()`
at `0xffffff80088909e8`, `0xffffff80088909f8` and `0xffffff8008890a08`.
Incoming references are static xrefs, not proof of runtime execution.

The disassembly/pseudocode establish these behaviors:

1. Load `kobj->sd` (offset `0x30` in the first argument), `grp->name`, and a
   NULL namespace, then call the factory implementation at
   `0xffffff80084aebd8`. If it returns NULL, return without removal.
2. If a parent node is found, read `grp->attrs` (pointer at group offset
   `0x18`). For each NULL-terminated attribute, call the factory implementation
   at `0xffffff80084afc08` with the parent, `attr->name`, and NULL namespace.
3. Release the acquired parent with the factory implementation at
   `0xffffff80084ae2ac` and return. The Image body does not traverse the
   group's binary-attribute array.

These are the relevant branches in active `group.c:330–347`: `kernfs_find_and_get`
on the named group directory; conditional forward traversal of `grp->attrs`
with `kernfs_remove_by_name`; then `kernfs_put`. The unnamed group case is
handled by that lookup helper using the NULL name. The factory body matches the
active helper's control flow and arguments; no source correction is supported.

This closes the `sysfs_unmerge_group()` wrapper reached by the three
`dpm_sysfs_add()` PM-group rollback calls. Its `kernfs_find_and_get_ns()`
callee now has an independent bounded review at
`kernfs-find-and-get-ns-image-source-review-20261214.md` and the batched
`kernfs-unmerge-kernfs-helper-image-source-review-20261214.md`. These bounded
reviews cover the direct `kernfs_find_ns()`, `kernfs_remove_by_name_ns()` and
`kernfs_put()` bodies. Their nested hash/compare, atomic, allocator and
security helpers remain outside those bounded reviews. These artifacts also do
not prove any rollback branch executed on a device. In
particular, the three `dpm_sysfs_add()` calls are one part of a broader sysfs
registration/unwind audit; checklist row 65 remains Partial. No #103 runtime
observation was used. No build, test, config generation, device access, boot,
or flash was performed.
