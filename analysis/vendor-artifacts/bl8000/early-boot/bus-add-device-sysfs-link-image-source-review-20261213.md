# Factory `bus_add_device()` sysfs-link path — Image/source review — 2026-12-13

## Binary and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Read-only Ghidra 12.2 exports from saved `vendor-4.19.Image` project:

- `sysfs-create-link-ghidra-export-20261213.txt`, function
  `sysfs_create_link` at `0xffffff80084b2fe8`, SHA-256
  `a9b6c72934e257719c024e7352eac3f1a83e0b7bd807df0ab0df4670894346b6`.
- `sysfs-create-link-ghidra-xrefs-20261213.tsv`, exact-entry refs for that
  function, SHA-256
  `b488b6c2110ae866c7b7b963d30ddd34381236dd6fef45752e7cac0c56978d95`.
- `sysfs-do-create-link-sd-ghidra-export-20261213.txt`,
  `sysfs_do_create_link_sd.llvm.7111046603813473896` at
  `0xffffff80084b2f20`, SHA-256
  `4d7da89a8ee954120207da01e6bf9364566cf4ff59f2a5c33d0a5a27c555aca3`.
- `sysfs-do-create-link-sd-ghidra-xrefs-20261213.tsv`, SHA-256
  `eb48f97b79593ba174df07d9aadd78cde8e0426a191b91c5187e2561e1ad083e`.
- `kernfs-create-link-ghidra-export-20261213.txt`,
  `kernfs_create_link` at `0xffffff80084b1a24`, SHA-256
  `1fa6226f863b9684ac1fc00e29e1bc94080ad27a9d71e46a29a8a51be059c2a6`.
- `kernfs-create-link-ghidra-xrefs-20261213.tsv`, SHA-256
  `6d069c5613fca391250ac561ba637d58f9a966830f1541a0d5f98158974182a4`.
- `sysfs-create-link-kallsyms-targets-20261213.txt` resolves the wrapper,
  internal helper, lock/ref helpers, `kernfs_create_link` and duplicate-name
  warning target; SHA-256
  `2d3ae37fe99548fa3f4ebd310af3a43c744eafe2cfe49a935467bd90b22c3314`.
- `kernfs-create-link-kallsyms-targets-20261213.txt` confirms the lower
  allocation/ref/add helpers; SHA-256
  `c41de71058d1896b7c22b56346ba29888a5a3ac9acfc578c2919f5945753fb3e`.

Active-source SHA-256: `fs/sysfs/symlink.c` =
`e9b1b22792a45937977549484daec69320b8089008ef8267fcca215fa2cf4643`;
`fs/kernfs/symlink.c` =
`2ad26dfb713a6bab62b176650fd20669683a754f689358855543c4dee550a237`;
`fs/kernfs/dir.c` =
`eb3ae871f12d548528ce735d9a16a24c553f9f928bf281a198aa5f51e12b7549`;
`include/linux/kobject.h` =
`5a6855ac27c53fd9d4cb681e188c0304be7865a8997d03a920c506681f811017`.
`include/linux/gfp.h` =
`2ecd03d575e90a89a5c9781fd250be7a38b2a98c63cbd343b0cf46a9df4c2108`.

## Checked calls and branches

Factory `bus_add_device()` calls `sysfs_create_link()` twice: first with the
bus devices-kset kobject as parent, the device kobject as target, and
`dev_name(dev)`; then with the device kobject as parent, the bus subsystem
kobject as target, and literal `"subsystem"`. These are calls at
`0xffffff8008883c40` and `0xffffff8008883c64` in the previously retained
`bus-add-device-ghidra-export-20261213.txt`.

At `0xffffff80084b2fe8`, the Image reads the parent kobject's `sd` field at
`+0x30`. Active `struct kobject` places `sd` at that offset for the restored
field order. A missing parent directory returns `-EFAULT`; otherwise the Image
calls `sysfs_do_create_link_sd(parent, target, name, warn=1)`. The internal
helper asserts non-null parent/name, locks `sysfs_symlink_target_lock`, reads
the target kobject's `sd`, and takes a kernfs reference while locked. If the
target directory is absent it unlocks and returns `-ENOENT`. Otherwise it
creates the link and drops the temporary target reference. Success returns
zero; an error is returned unchanged, with `sysfs_warn_dup()` called only for
`warn=1` and `-EEXIST`.

`kernfs_create_link()` at `0xffffff80084b1a24` selects uid/gid from the target
inode attributes when present (otherwise root defaults), requests a new node
with mode `S_IFLNK|S_IRWXUGO` and `KERNFS_LINK`, and maps allocation failure to
`-ENOMEM`. If parent kernfs namespaces are enabled, it copies the target
namespace. It stores the target node, takes the link-owned reference, and calls
`kernfs_add_one()`. Success returns the new node; add failure drops that node
and returns the original error. This corresponds to active
`fs/kernfs/symlink.c:26–56`. The sysfs wrapper and locked target/ref/error
branches correspond to active `fs/sysfs/symlink.c:20–52,66–93`.

No discrepancy or source patch was found. Consequently, for this checked
branch, a missing parent directory produces `-EFAULT`, a missing target
directory `-ENOENT`, and lower kernfs allocation/add errors propagate into
`bus_add_device()`'s existing unwind. If the second link fails, that caller
removes the first link, then removes bus device groups and drops the bus
reference.

## Kernfs node-allocation and insertion follow-up

The saved Ghidra project was queried read-only/no-analysis for the next two
direct callees:

- `kernfs_new_node` at `0xffffff80084ae568` and `kernfs_add_one` at
  `0xffffff80084ae840` are exported with raw instructions and pseudocode in
  `kernfs-link-node-helpers-ghidra-export-20261213.txt`, SHA-256
  `976df603df8d332431cde677daf1d07be9e6ab6a86c5669f62d2595b769d3cb6`.
- Incoming refs are in `kernfs-new-node-ghidra-xrefs-20261213.tsv` (SHA-256
  `b8512c34eb2b51ca5a9b49ceac818eecf178674ea6fa254c529d1bd97d30e418`) and
  `kernfs-add-one-ghidra-xrefs-20261213.tsv` (SHA-256
  `40e121d69ff5b4422ab2ab2d80e0a443004693296bdbdc8e193e5d7e3ac89cd3`).
- `kernfs-link-node-helper-targets-20261213.txt` (SHA-256
  `f7b4b571f0255b7d3cc7e03c3f2b89df26b72a20ca3ddccf5f5a03d6307e89ca`)
  resolves `__kernfs_new_node`, `kernfs_link_sibling`, `kernfs_activate`,
  mutex, timestamp and name helpers.
- `kernfs-link-sibling-ghidra-export-20261213.txt` exports
  `kernfs_link_sibling` at `0xffffff80084ae9b4`, SHA-256
  `a9073fafecc90321781a8051f57e7045b73c68d332a766096f63deb379421479`;
  its xrefs are in `kernfs-link-sibling-ghidra-xrefs-20261213.tsv`, SHA-256
  `197702fd03d5c28817897e9eb290f4951734207571ff0d611cf8b5545cf4eb4a`.
- `kernfs-link-sibling-kallsyms-targets-20261213.txt` resolves the comparator,
  insertion helper and sibling function; SHA-256
  `7b8981048f0b2e1c196e6030657a4c3d5d59a09dd623f47d5642b22a668d135f`.
- `kernfs-activate-ghidra-export-20261213.txt` exports
  `kernfs_activate` at `0xffffff80084aeab4`, SHA-256
  `e84fbd7dfaf0842f23038fcf5045d30240758efedfe6fff2dc0fea423c5ec639`;
  incoming xrefs are in `kernfs-activate-ghidra-xrefs-20261213.tsv`, SHA-256
  `27a23c37fcf1cab1e33c59e82ae4f63a7d5a895154d135f8053f50ef8da30902`.
- `kernfs-activate-kallsyms-targets-20261213.txt` resolves the mutex, RB walk
  and atomic-sub targets; SHA-256
  `79ce1f4f29774a7b5dca7215a3cef12342e048b291cb314c7f52d8001df36f7d`.

`kernfs_new_node()` resolves the parent's root, calls
`__kernfs_new_node()`, takes a reference on a non-null parent, then stores the
parent pointer in the new node. Its control flow matches active
`fs/kernfs/dir.c:686–700`. Factory `kernfs_add_one()` takes the kernfs mutex,
checks that parent namespace state matches the new node, requires a directory,
rejects empty or inactive parents with `-ENOENT`, computes the name hash,
links the sibling, updates parent timestamps when iattrs exist, unlocks, and
activates the node unless the root requests deferred creation. Its checks,
failure returns and success order match active `fs/kernfs/dir.c:762–813`.
No discrepancy or source patch was found.

## Sibling-tree insertion follow-up

Factory `kernfs_link_sibling()` at `0xffffff80084ae9b4` searches the parent's
children RB tree by the precomputed name hash, namespace tag, then `strcmp`.
An equal entry returns `-EEXIST` (`-17`). Otherwise it links the new node at
the found insertion point, rebalances with `rb_insert_color()`, increments the
parent subdirectory count only for a directory node, and returns zero. This
matches active `fs/kernfs/dir.c:347–380`; no discrepancy or patch. The
factory xref query reports two calls (from `kernfs_add_one` and another caller)
and one data reference; it does not exclude computed/unrecorded refs.

## Kernfs node initialization follow-up

The saved project export for `__kernfs_new_node()` at
`0xffffff80084ae5dc` is in `kernfs-new-node-inner-ghidra-export-20261213.txt`
(SHA-256 `3bda7393e0f0e78a14bedef888995ed7454dcd80681559964877e74fe7704720`);
its xrefs are in `kernfs-new-node-inner-ghidra-xrefs-20261213.tsv` (SHA-256
`d7638c0d920712d68c8c20a84c2fee5deb09f1f35bca3bb705763743b1fc72de`), and
direct target identities are in `kernfs-new-node-inner-kallsyms-targets-20261213.txt`
(SHA-256 `2760ccdc225ff5555c5f8a7b89ffce75774b0ac916337030be46eebab7ea2998`).

The Image duplicates the active `fs/kernfs/dir.c:620–683` path: duplicate the
name with `GFP_KERNEL`; allocate a zeroed node; preload the IDR; allocate a
cyclic inode under the IDR spinlock with `GFP_ATOMIC`; update `last_ino` and
generation; initialize inode, reference, active and RB-node fields; and, only
for non-root uid/gid, apply `__kernfs_setattr()`. Each failure path removes
the IDR entry when already allocated and frees node/name in the same order as
the source. Encoded flags corroborate active definitions: Image `0x6000c0`
is `GFP_KERNEL`, `0x6080c0` is `GFP_KERNEL|__GFP_ZERO`, and `0x480020` is
`GFP_ATOMIC`. No discrepancy or source patch was found.

## Kernfs activation follow-up

The saved Image body `kernfs_activate()` at `0xffffff80084aeab4` matches
active `fs/kernfs/dir.c:1242–1273`, with the post-order walk in
`kernfs_next_descendant_post()` at `dir.c:1208–1239` inlined. It takes
`kernfs_mutex`, starts at the leftmost descendant and walks siblings/parents
until the requested root is included. Already-activated nodes are skipped.
For each remaining node it checks the parent/RB-node invariant and that the
active counter is `KN_DEACTIVATED_BIAS`, subtracts that bias, sets
`KERNFS_ACTIVATED`, then unlocks after the walk. The factory uses `rb_first`,
`rb_next`, `mutex_lock/unlock` and `__ll_sc_atomic_sub` at the resolved direct
targets; its branch order and fields match the active source. No discrepancy
or patch.

## Limits

The exact-entry Ghidra queries report 55 incoming references to
`sysfs_create_link`, four to `sysfs_do_create_link_sd`, and five to
`kernfs_create_link`; see the TSV files for each address and reference kind.
This does not exclude computed/unrecorded references. The inlined
`kernfs_ns_enabled()` / `kernfs_active()` gates and `kernfs_add_one()` warning
helpers are only checked within their parent control flow. Lower mutex, RB and
atomic routines are symbol-resolved but not independently compared. Allocator,
IDR and setattr callees below `__kernfs_new_node()` remain outside scope. No
runtime sysfs state, USB device bind, object parity, or #103 event is inferred.
Static only; no build, test, config generation, device action, boot, or flash.
