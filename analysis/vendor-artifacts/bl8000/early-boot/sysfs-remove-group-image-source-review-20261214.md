# Factory `sysfs_remove_group()` Image/source review — 2026-12-14

## Binary and retained evidence

Factory Image `analysis/vendor-artifacts/bl8000/vendor-4.19.Image` SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved Ghidra 12.2 DEV project was queried read-only with analysis disabled;
no import or reanalysis was performed. KALLSYMS resolves
`sysfs_remove_group` to `0xffffff80084b38a4` (also recorded in
`device-add-groups-kallsyms-targets-20261213.txt` and
`dpm-sysfs-remove-kallsyms-targets-20261213.txt`).

Focused raw instructions, pseudocode, and exact-entry references:
`sysfs-remove-group-image-evidence-20261214.json`, SHA-256
`5ed3f8c7406d36431b96b5201a00d0c58f6754c82e601422e984286d4af4cd21`.
The analyzed body is `0xffffff80084b38a4..0xffffff80084b3997` (60
instructions). Ghidra reports 58 incoming edges: 57 call references and one
data reference. This is static ReferenceManager coverage, not runtime reachability.

## Verified Image branch and source comparison

The `kobject` parameter's `sd` field is loaded from offset `+0x30`.

- If `grp->name` is non-NULL, Image calls the `kernfs_find_and_get_ns`
  implementation at `0xffffff80084aebd8` with parent, name, and a NULL
  namespace. A missing node reaches the warning helper at
  `0xffffff800822cd44` and the `brk #0x800` trap; there is no subsequent
  `kernfs_put()` on this path because no node reference was acquired.
- If `grp->name` is NULL, Image takes the existing parent and calls
  `kernfs_get()` at `0xffffff80084ae1ac`.
- It traverses both optional NULL-terminated arrays, `grp->attrs` at offset
  `+0x18` and `grp->bin_attrs` at `+0x20`, and removes each entry by name via
  `0xffffff80084afc08` with a NULL namespace. These loops are the inlined
  `remove_files()` behavior.
- For a named group only, Image locks the mutex at data address
  `0xffffff8009de3520`, calls the removal body at `0xffffff80084af70c`, then
  unlocks. The lock/call/unlock sequence matches active `kernfs_remove()`'s
  `kernfs_mutex` → `__kernfs_remove()` → unlock structure, with the wrapper
  sequence emitted in this caller. The exact KALLSYMS name for the inner
  removal body is not independently resolved in this review. Image then calls
  `kernfs_put()` at `0xffffff80084ae2ac` for both named and unnamed groups.

This matches active `fs/sysfs/group.c:23–34,247–277`: `remove_files()` removes
the regular and binary attributes; a named group is looked up and warned on if
absent, the unnamed case takes a reference to `kobj->sd`, named groups are
removed, and the final node reference is dropped. The active source's named
group removal delegates to `kernfs_remove()`, whose lock and removal order is
at `fs/kernfs/dir.c:1275–1352`. The source files compared are the active tree;
`fs/sysfs/group.c` SHA-256 is
`4376262afa60ec1084ecca0034da9851280478855c4651a20c87f5e240a97ff2`.
No source discrepancy was confirmed; no patch was made.

## Limits and remaining nested scope

The factory pseudocode uses unnamed `FUN_...` names for several callees; helper
identities above are attributed by the saved KALLSYMS maps, existing
`internal_create_group()` evidence, and matched argument/lock behavior. This
review closes the `sysfs_remove_group()` wrapper branches only. It does not
independently close all internals of `kernfs_find_and_get_ns()`,
`kernfs_remove_by_name_ns()`, `__kernfs_remove()`, kernfs draining/refcounts,
or the 57 incoming callers. It establishes no runtime sysfs state, no
particular caller's reachability, and no compiled-object parity. No build,
test, config generation, device action, boot, or flash was performed.
