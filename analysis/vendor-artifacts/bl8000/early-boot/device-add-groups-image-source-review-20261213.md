# Factory `device_add_groups()` / `sysfs_create_groups()` review — 2026-12-13

## Binary and saved-project evidence

Factory Image `analysis/vendor-artifacts/bl8000/vendor-4.19.Image` SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved `vendor-4.19.Image` Ghidra 12.2 project was queried read-only with
analysis disabled. Function/pseudocode/raw listing and exact-entry reference
exports are in:

- `device-add-groups-cfi-export-20261213.txt` — CFI entry at
  `0xffffff800925b0d0`, SHA-256
  `84333830ca01957d78b193e27e2b122b37056abaf829048a45a5a40b6dfc6e73`.
- `device-add-groups-cfi-xrefs-20261213.tsv` — SHA-256
  `6ab7a90c3065f632336c0f95a187a5f0a864e0aa55195f82d5e2af15d174518e`.
- `device-add-groups-chain-export-20261213.txt` — function bodies and
  instructions at `0xffffff800887f4d0` and `0xffffff80084b381c`, SHA-256
  `f1adc29637a1d03923db8af4733d1d5af3cf1ded922f2a2aeed8413054ddf745`.
- `device-add-groups-chain-xrefs-20261213.tsv` — xrefs to
  `0xffffff800887f4d0`, SHA-256
  `14a4144127c255e76cadc8d1813a3516ec1ba564ef989887a37eaea4464551a7`.
- `sysfs-create-groups-xrefs-20261213.tsv` — xrefs to
  `0xffffff80084b381c`, SHA-256
  `e12f2f9d01557284a6669a511c18c7d15a402a8fd6a921eeeab64b75e1dd2264`.
- `device-add-groups-kallsyms-targets-20261213.txt` resolves the exact
  addresses as `device_add_groups` (`0xffffff800887f4d0`),
  `sysfs_create_groups` (`0xffffff80084b381c`),
  `internal_create_group.llvm.5576262126420846292`
  (`0xffffff80084b337c`) and `sysfs_remove_group` (`0xffffff80084b38a4`).
- Active-source SHA-256: `drivers/base/core.c` =
  `eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`;
  `fs/sysfs/group.c` =
  `4376262afa60ec1084ecca0034da9851280478855c4651a20c87f5e240a97ff2`;
  KALLSYMS target export =
  `c50e79ca1cd8770990342da2f1a889ff7265e3c3ce31c4dd2d9e6ca1a0b12455`.

## Reconstructed route and branch

`bus_add_device()` calls the CFI entry `device_add_groups.cfi_jt` at
`0xffffff800925b0d0` (`bus-add-device-ghidra-export-20261213.txt`, call at
`0xffffff8008883c00`). The thunk branches to `device_add_groups` at
`0xffffff800887f4d0`. That function adds `0x10` to the device pointer, the
factory `struct device` kobject offset, then calls `sysfs_create_groups()` at
`0xffffff80084b381c` with the group-array pointer.

The factory `sysfs_create_groups()` checks for a null group array/first entry,
then calls `internal_create_group()` for each NULL-terminated group. A failure
on the first item returns its errno directly; a later failure removes only
previously created groups, in reverse order, then returns that errno. Success
returns zero. This matches active `drivers/base/core.c:1743–1747` and
`fs/sysfs/group.c:190–211`: `device_add_groups()` delegates using
`&dev->kobj`, while `sysfs_create_groups()` iterates the list and unwinds
earlier groups through `sysfs_remove_group()`.

This branch feeds directly into `bus_add_device()`'s existing unwind: a group
creation failure reaches its `out_put` path; a later sysfs-link failure invokes
`device_remove_groups()` before dropping the bus reference. The source order
matches the factory control flow. No discrepancy or source patch was found.

## Xref scope and limits

The Ghidra query for the CFI entry reports four references: direct calls from
`bus_add_device` at `0xffffff8008883c00` and another function at
`0xffffff8008e59088`, plus data refs at `0xffffff8009308788` and
`0xffffff8009bb9388` whose roles are unresolved. The query for
`device_add_groups` reports the CFI thunk branch and one unresolved data ref.
The query for `sysfs_create_groups` reports 16 references (15 calls and one
data reference); this bounds the retained ReferenceManager results but does
not exclude computed/unrecorded references.

The worker's detailed per-attribute/file creation mechanics inside
`internal_create_group()` are outside this review; only the group-list control
flow and its rollback are closed here. No runtime sysfs state, attribute
creation success, compiled-object parity, or exact #103 runtime event is
inferred. Static only; no build, test, config generation, device action, boot,
or flash.
