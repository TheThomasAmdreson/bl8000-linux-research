# sysfs directory creation path — factory Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active tree: `sources/linux-4.19.191-stock-reconstruction`

## Scope and evidence

This review follows `kobject_add_internal()` into sysfs directory creation,
through the ownership callback and kernfs directory wrapper. All three functions
were exported from the existing Ghidra 12.2 project in read-only/no-analysis
mode. The saved export contains pseudocode and raw instructions; companion
files contain incoming references.

| Factory function | Image VA | KALLSYMS identity | Evidence files |
|---|---:|---|---|
| `sysfs_create_dir_ns` | `0xffffff80084b2bb4` | exact | `sysfs-create-dir-ns-image-export-20261213.txt`, `sysfs-create-dir-ns-image-xrefs-20261213.tsv` |
| `kernfs_create_dir_ns` | `0xffffff80084af044` | exact | `kernfs-create-dir-ns-image-export-20261213.txt`, `kernfs-create-dir-ns-image-xrefs-20261213.tsv` |
| `kobject_get_ownership` | `0xffffff800922c2ac` | exact | `kobject-get-ownership-image-export-20261213.txt`, `kobject-get-ownership-image-xrefs-20261213.tsv` |

The saved `sysfs_create_dir_ns` xrefs include the direct call at
`0xffffff800922d484` from `kobject_add_internal()` (`0xffffff800922d2fc`). The
`kernfs_create_dir_ns` call is at `0xffffff80084b2c30`; ownership dispatch is at
`0xffffff80084b2c10`. The factory Image/source comparison is bounded to these
functions and their direct call/return/error behavior.

## Compared behavior

### `sysfs_create_dir_ns()`

The factory Image implements the active `fs/sysfs/dir.c:40–68` flow:

1. A null kobject reaches the Image's `BUG_ON` trap path.
2. Select `kobj->parent->sd`, or the sysfs root node if there is no kobject
   parent. A null selected kernfs parent returns `-ENOENT`.
3. Call `kobject_get_ownership()` for the uid/gid pair.
4. Call `kernfs_create_dir_ns(parent, kobject_name(kobj), 0x1ed, uid, gid,
   kobj, ns)`. Mode `0x1ed` is `0755`, matching
   `S_IRWXU | S_IRUGO | S_IXUGO`.
5. Propagate `PTR_ERR(kn)`; on `-EEXIST`, first invoke `sysfs_warn_dup()` with
   the selected parent and object name.
6. On success, store the returned node in `kobj->sd` and return zero.

No branch or argument discrepancy was found against the active source.

### `kobject_get_ownership()`

Factory function `0xffffff800922c2ac` zeros both output words, loads the
optional `get_ownership` callback from the kobject type, and invokes it only
when non-null. The active `lib/kobject.c:48–55` initializes these values to
`GLOBAL_ROOT_UID` and `GLOBAL_ROOT_GID` (both zero in this representation) and
then calls `kobj->ktype->get_ownership(kobj, uid, gid)` when present. The Image
also contains a CFI validity check before the indirect call; this is compiler
instrumentation around the same source callback and does not change the
null-callback/default-owner behavior.

The Image uses `kobj + 0x28` for the `ktype` pointer, then callback offset
`+0x28` in that type. These offsets agree with the active declarations in
`include/linux/kobject.h` for the source layout reviewed here. This is not a
claim of compiled-object or complete vendor-structure parity.

For the MTU3 device object, factory KALLSYMS identifies
`device_ktype` at `0xffffff8009e28620`. Its 48-byte read-only data export has
six pointer slots; the third slot (`default_attrs`, offset `+0x10`) is eight
zero bytes. The exact data xref from factory `device_initialize()` at
`0xffffff800887f944` is consistent with the active initializer at
`drivers/base/core.c:2117–2121`, which calls
`kobject_init(&dev->kobj, &device_ktype)`. The active `device_ktype`
initializer at lines 1547–1552 leaves `default_attrs` unset. Therefore the
factory device ktype takes the empty `populate_dir()` default-attribute branch
for this MTU3 registration; this closes that branch without claiming that the
later `device_add_groups()`/`sysfs_create_groups()` path is empty.

Table evidence: `device-ktype-image-bytes-20261213.txt` and
`device-ktype-image-xrefs-20261213.tsv`.

### `kernfs_create_dir_ns()`

Factory function `0xffffff80084af044` matches active
`fs/kernfs/dir.c:1010–1035`:

1. Call `kernfs_new_node(parent, name, mode | 0x4000, uid, gid, 1)`, adding
   `S_IFDIR` and selecting `KERNFS_DIR`.
2. Return `ERR_PTR(-ENOMEM)` when node allocation returns null.
3. On allocation success, copy the parent's kernfs root, namespace tag, and
   private kobject pointer into the new node.
4. Call `kernfs_add_one(kn)` and return `kn` on success.
5. On insertion error, call `kernfs_put(kn)` and return `ERR_PTR(rc)`.

The `kernfs_new_node()`, `kernfs_add_one()`, and `kernfs_put()` internals have
separate focused evidence in `bus-add-device-sysfs-link-image-source-review-20261213.md`;
this report does not expand their lower allocator, locking, RCU, or reference
count internals beyond those bounded reviews.

## Sources and hashes

- `fs/sysfs/dir.c:40–68`, SHA-256 `ed8e85255d40d2f37797d370f8b060a477960086c302e7ceb4529d43114380d1`
- `fs/kernfs/dir.c:1010–1035`, SHA-256 `eb3ae871f12d548528ce735d9a16a24c553f9f928bf281a198aa5f51e12b7549`
- `lib/kobject.c:48–55`, SHA-256 `b597d6ef723195b1c08b2fd9fadb149b3fa25593911431ebb8d8a5d583c3a31f`
- `drivers/base/core.c:1547–1552, 2117–2121`, SHA-256 `eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`
- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

Ghidra export hashes:

- sysfs export `0e7c495893e1afe43a53258f53531da39d9a8433d69c88a4f7bb9ff5d774f0d2`; xrefs `2c457b92a50123a1f883021db12bd5399a8ec025471ebfeec253baa5a6e17dcb`
- kernfs export `8ebee1c237284c9ed4c3939157976bb72f5364ac1acda97551ffe5f082b7b833`; xrefs `3ce0dc339b7fb567de48b0021c09af38b2dceb7ea97c7fe9d9eeb9e4ee705506`
- ownership export `bb18b885e7624796036cba3516cf213723a10f86d0095ee26e3ea59813843483`; xrefs `516caee4369a8b96644b2fa0dee3e97389cd9dd5dfcb09e60b4ce68b2ba8783f`

## Boundary and disposition

These directory-creation and ownership helper branches match active source; no
source patch is indicated. The reviewed scope closes this nested portion of
the `kobject_add_internal()` registration path. It does not close
`sysfs_create_file()` internals for other ktypes or later device attribute
groups, global sysfs/kernfs initialization, every possible kobject type,
runtime allocation/ownership outcomes, or compiled-object/layout parity. The
factory `device_ktype.default_attrs == NULL` result is specific to the reviewed
MTU3 device registration.
Factory #103 runtime attribution is not used as a closure condition. No build,
test, config generation, device operation, boot, or flash was performed.
