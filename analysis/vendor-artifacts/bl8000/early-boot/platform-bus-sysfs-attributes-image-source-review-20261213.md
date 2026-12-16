# Factory platform bus sysfs group and file-creation path

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active tree: `sources/linux-4.19.191-stock-reconstruction`

## Scope and evidence

This continues the `device_add()` registration path through the platform bus's
device attribute group. The generic `bus_add_device()` →
`device_add_groups()` → `sysfs_create_groups()` call order and its error unwind
were already reviewed in
`device-add-groups-image-source-review-20261213.md`. This supplement resolves
which factory group and attributes that path selects for the BL8000 platform
device, then checks the exact `internal_create_group()`,
`sysfs_add_file_mode_ns()`, and `__kernfs_create_file()` bodies.

All Ghidra reads came from the existing 12.2 project in
`-readOnly -noanalysis` mode. Function evidence includes raw instructions,
pseudocode and incoming xrefs. Factory data exports cover the bus object,
group pointer array, group, attribute pointer array, both attributes, both
attribute names, and the device `sysfs_ops` table.

| Factory object/function | Image VA | Identity/evidence |
|---|---:|---|
| `platform_bus_type` | `0xffffff8009e28e40` | Exact KALLSYMS; 64-byte data and xrefs in `platform-bus-type-image-bytes-20261213.txt` and `platform-bus-type-image-xrefs-20261213.tsv` |
| `internal_create_group` | `0xffffff80084b337c` | Exact local KALLSYMS identity `internal_create_group.llvm.5576262126420846292`; `internal-create-group-image-export-20261213.txt` and `internal-create-group-image-xrefs-20261213.tsv` |
| `sysfs_add_file_mode_ns` | `0xffffff80084b1d24` | Exact KALLSYMS; `sysfs-add-file-mode-ns-image-export-20261213.txt` and `sysfs-add-file-mode-ns-image-xrefs-20261213.tsv` |
| `__kernfs_create_file` | `0xffffff80084b1348` | Exact KALLSYMS; `kernfs-create-file-image-export-20261213.txt` and `kernfs-create-file-image-xrefs-20261213.tsv` |
| `device_ktype` / `dev_sysfs_ops` | `0xffffff8009e28620` / `0xffffff8009a9ac68` | Factory table bytes/xrefs in the earlier `sysfs-create-dir-kernfs-image-source-review-20261213.md` evidence set and `device-sysfs-ops-image-bytes-20261213.txt` plus xrefs |

## Factory-selected group and entries

The factory `platform_bus_type` object has its `dev_groups` pointer at
`+0x20`, consistent with the active `struct bus_type` declaration. That slot
points to the NULL-terminated group array at `0xffffff8009e28f20`, which
contains one group pointer (`0xffffff8009a9ad78`) and then NULL. The group has
`name == NULL`, null visibility callbacks, `attrs` at
`0xffffff8009e28f30`, and `bin_attrs == NULL`. The attribute array contains
exactly two pointers and a NULL terminator:

| Attribute | Factory object | Name | Mode | Factory callback entries |
|---|---:|---|---:|---|
| platform modalias | `0xffffff8009e17a78` | `modalias` | `0444` | `modalias_show` thunk `0xffffff8009274c34`; no store callback |
| driver override | `0xffffff8009e04b40` | `driver_override` | `0644` | `driver_override_show` thunk `0xffffff8009273d40`; `driver_override_store` thunk `0xffffff8009267638` |

Factory `device_ktype` points to `dev_sysfs_ops` at `0xffffff8009a9ac68`.
That table has non-null `dev_attr_show` and `dev_attr_store` CFI entries at
`0xffffff8009260410` and `0xffffff80092660c0`. The exact KALLSYMS resolutions
for the group worker, file helper and all five CFI callbacks are saved in
`platform-sysfs-attribute-kallsyms-lookups-20261213.txt`.

The active data declarations match these factory records:

- `drivers/base/platform.c:858–876, 878–923, 926–931` declares the two names,
  callbacks, modes and `platform_dev_attrs` array, then uses
  `ATTRIBUTE_GROUPS(platform_dev)`.
- `drivers/base/platform.c:1170–1177` installs `platform_dev_groups` in
  `platform_bus_type.dev_groups`.
- `include/linux/device.h` places `dev_groups` at the matching field after
  `bus_groups`.
- The active `device_ktype` data already reviewed leaves `default_attrs` null,
  while its `sysfs_ops` field points at `dev_sysfs_ops`.

No table mismatch was found.

## Checked factory branches against active source

### `internal_create_group()` — Image VA `0xffffff80084b337c`

The bus path calls this worker with `update == 0`. Its checked creation branch
matches `fs/sysfs/group.c:107–158` and the inlined `create_files()` logic at
lines 33–104:

1. Require a live kobject sysfs directory; the factory `kobj->sd` is loaded
   from the same field used by the prior `sysfs_create_dir_ns()` path.
2. Verify the group has `attrs` or `bin_attrs`; the selected platform group
   has an attribute array and no binary array, so it passes this guard.
3. Obtain uid/gid through `kobject_get_ownership()`.
4. Because the group name is NULL, reuse `kobj->sd`; no subdirectory is made.
5. Iterate the two NULL-terminated text attributes in order. Both visibility
   callbacks are NULL, so use the stored modes. The Image checks the allowed
   permission mask, masks the mode, and invokes `sysfs_add_file_mode_ns()`
   with `is_bin == false`. `bin_attrs` is NULL, so the binary-file loop is
   skipped.
6. On a file error, remove the group's text and binary attribute names,
   release the kernfs node reference, and return the error. A second-file
   failure therefore removes the first file too. Success releases the node
   reference and returns zero.

The Image's group-list caller then observes the one-group NULL terminator. If
the group fails, `sysfs_create_groups()` returns that error; the existing
`bus_add_device()` error path unwinds device registration before driver probe.
This describes control flow only and does not claim either file was created at
runtime.

### `sysfs_add_file_mode_ns()` — Image VA `0xffffff80084b1d24`

The selected files are text files (`is_bin == false`). The Image obtains the
private kobject from the parent kernfs node, follows its ktype to
`dev_sysfs_ops`, and uses the two non-null `show`/`store` slots. Neither
attribute has `SYSFS_PREALLOC`, so the active source's ordinary read/write
`sysfs_file_kfops_rw` selection at `fs/sysfs/file.c:256–284` applies; the
per-file `0444` or `0644` mode still controls allowed user access. The Image
sets size to `PAGE_SIZE`, calls `__kernfs_create_file()` with mode masked to
`0777`, the ownership values, ops table, attribute pointer, null namespace and
null lockdep key, then returns zero or propagates `PTR_ERR()`. `-EEXIST`
dispatches to `sysfs_warn_dup()`. These branches match
`fs/sysfs/file.c:247–315`.

### `__kernfs_create_file()` — Image VA `0xffffff80084b1348`

The factory function allocates through `kernfs_new_node()` with regular-file
type bits and `KERNFS_FILE`, returns `-ENOMEM` for a null allocation, then
stores the ops table, `PAGE_SIZE`, namespace and attribute-private pointer.
It sets the node flags for the selected ops' `seq_show`, `mmap` and `release`
callbacks, calls `kernfs_add_one()`, and drops the node reference on insertion
failure before returning the error. This matches
`fs/kernfs/file.c:978–1025`. The lower `kernfs_new_node()` and
`kernfs_add_one()` branches have separate bounded evidence in
`bus-add-device-sysfs-link-image-source-review-20261213.md`.

## Source hashes

- Factory Image: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- `drivers/base/platform.c`: `a93d022205066fb569b9cb2fad095179238a0722f7f3ba1aa902edcac165cc9a`
- `drivers/base/core.c`: `eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`
- `include/linux/device.h`: `a582740d693b4992bd86ca6072573f9b91602e0c3d10e909b21644fbc96da4cb`
- `include/linux/sysfs.h`: `d49b7d8751075515152ed062763246b1ef6ddd7b3166a2b2aaa597acad1ec73d`
- `fs/sysfs/group.c`: `4376262afa60ec1084ecca0034da9851280478855c4651a20c87f5e240a97ff2`
- `fs/sysfs/file.c`: `2271c9b32857891f868014630b58a62cd2dbfd0720e7b0dc666a2ed630cacc4d`
- `fs/kernfs/file.c`: `4d62ea8f1ff4c6e1889866a670fe87036b4c8b2abac0c67c1a2b0653a7a301b5`

## Boundary and disposition

Factory table data and these helper branches agree with the active source; no
source edit is indicated. This closes the selected platform-device group
contents, group-list loop and file-creation wrapper paths at bounded
static-semantic scope. The actual kernfs allocation/insertion outcome remains
runtime state. Full VFS/sysfs operation callbacks, exact runtime owner values,
all other bus/kobject group tables and compiled-object parity remain outside
scope. No build, test, config generation, device operation, boot or flash was
performed.
