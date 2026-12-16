# Factory `sysfs_create_bin_file()` vs active source

## Identity and evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS `sysfs_create_bin_file` at
  `0xffffff80084b2340`; body `0xffffff80084b2340–0xffffff80084b2457`.
- Saved-project Ghidra 12.2 read-only/no-analysis raw listing and pseudocode:
  `sysfs-create-bin-file-ghidra-readonly-20261214.txt`; entry refs:
  `sysfs-create-bin-file-xrefs-ghidra-readonly-20261214.txt`.
- Same-Image KALLSYMS target map:
  `sysfs-create-bin-file-targets-kallsyms-20261214.txt`.
- Active implementation: `fs/sysfs/file.c:247–323,531–547`;
  ownership API: `lib/kobject.c:48–57`.

## Reviewed control flow

Factory `sysfs_create_bin_file(kobj, attr)` matches the active wrapper and its
inlined `sysfs_add_file_mode_ns()` path in the checked branches:

1. It rejects NULL `kobj`, NULL `attr`, or NULL `kobj->sd` with
   `BRK #0x800`, matching `BUG_ON(!kobj || !kobj->sd || !attr)` in
   `sysfs_create_bin_file()`.
2. It calls factory KALLSYMS `kobject_get_ownership` at
   `0xffffff800922c2ac`, then passes the resulting uid/gid to
   `__kernfs_create_file` at `0xffffff80084b1348`.
   The called ownership helper already has a separate factory/source review:
   `sysfs-create-dir-kernfs-image-source-review-20261213.md`. It initializes
   root uid/gid and invokes the optional ktype callback when present; the
   factory CFI guard is instrumentation around that source call.
3. The factory chooses a `kernfs_ops` table from the binary-attribute callbacks:
   `mmap` first; otherwise read/write, read-only, write-only, or empty. The
   five referenced table addresses resolve in same-Image KALLSYMS to
   `sysfs_bin_kfops_mmap` (`0xffffff8009a270d0`), `_rw` (`...a27140`), `_ro`
   (`...a271b0`), `_wo` (`...a27220`), and `sysfs_file_kfops_empty`
   (`...a27060`). This matches `sysfs_add_file_mode_ns()`'s `is_bin` branch.
   For the immediately preceding `__of_add_property_sysfs()` caller, the
   descriptor has a read callback and no write/mmap callbacks, so the
   statically selected table is the read-only one; this is call-argument
   flow, not proof the helper ran at runtime.
4. It passes `attr->name`, `attr->mode & 0777`, uid, gid, `attr->size`, the
   selected ops, the attribute pointer, NULL namespace and NULL lock-class
   key to `__kernfs_create_file`. These arguments match
   `sysfs_add_file_mode_ns()` and the active `__kernfs_create_file()` API.
5. Success returns 0. On error it propagates `PTR_ERR`; specifically
   `-EEXIST` calls factory KALLSYMS `sysfs_warn_dup` at
   `0xffffff80084b2b0c` before returning, matching the source error branch.
   Factory stack-canary failure calls `__stack_chk_fail` and is a separate
   compiler-generated path.

No source discrepancy was found and no source patch was made. Active source
hashes: `fs/sysfs/file.c`
`2271c9b32857891f868014630b58a62cd2dbfd0720e7b0dc666a2ed630cacc4d`,
`lib/kobject.c`
`b597d6ef723195b1c08b2fd9fadb149b3fa25593911431ebb8d8a5d583c3a31f`, and
`fs/kernfs/dir.c`
`eb3ae871f12d548528ce735d9a16a24c553f9f928bf281a198aa5f51e12b7549`.

Limits: the generic `__kernfs_create_file()` internals are not re-audited in
this report; dynamic kobject ownership callbacks, allocation outcomes, and
runtime sysfs creation are not established. The saved factory config has
`CONFIG_DEBUG_LOCK_ALLOC` unset, but its provenance is not cryptographically
bound to this Image. Row 66 stays Partial for broader MTU3/xHCI/USB closure.
Static only; no build, test, config generation, device access, boot, or flash.
