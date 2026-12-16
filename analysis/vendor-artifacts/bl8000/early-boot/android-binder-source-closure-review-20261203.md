# Android Binder source/config closure review — 2026-12-03

## Factory evidence and active gap

The captured stock config selects `CONFIG_ANDROID=y`,
`CONFIG_ANDROID_BINDER_IPC=y`,
`CONFIG_ANDROID_BINDER_DEVICES="binder,hwbinder,vndbinder"`, and
`CONFIG_ANDROID_BINDERFS=y`; it leaves Binder selftest and user tracking off.
The factory Image initcall inventory contains
`__initcall_185_6312_binder_init6` at Image offset `0x01cb9728`, level 6,
callback thunk `0xffffff8009271d44`. This proves that a Binder initcall is
present in the factory Image; it does not by itself prove that its body or
device registration completed during any particular boot.

The active reconstruction already contained `drivers/android/binder.c`,
`binder_alloc.c`, and the Android Binder UAPI header. The BinderFS restoration
below adds its source and shared Binder interfaces. `binder_init()` remains a
no-argument level-6 device initcall; its candidate now initializes the
allocator shrinker and state, sets up optional debugfs, creates legacy misc
devices only when BinderFS is disabled, then calls `init_binderfs()`. The
Binder and allocator source provenance does not establish factory-Image body
equivalence.

Before the first Binder pass, the BL8000 defconfig selected only `ANDROID=y`.
It now selects Binder IPC, BinderFS and the exact captured device string.
Kconfig resolution completed after the BinderFS source/Kconfig change in
`/tmp/bl8000-binderfs-config-audit` via the defconfig and `olddefconfig`
targets; all three settings resolve as enabled. This was configuration
resolution only, not kernel compilation.

## Unresolved source gap

The factory Image contains BinderFS. Exact-base KALLSYMS extraction resolves
`init_binderfs` at `0xffffff8009c84c44` and `binder_init` at
`0xffffff8009c84d00`; the latter calls the former after initializing the
allocator shrinker and Binder state. The `init_binderfs` body tokenizes
`binder_devices_param`, rejects names longer than 255 bytes, reserves a
1<<20-major/minor range with `alloc_chrdev_region`, registers `binder_fs_type`,
and unregisters the range if filesystem registration fails. This is strong
function-level evidence that the factory Image includes BinderFS and that the
captured `ANDROID_BINDERFS=y` is plausible. It supersedes the earlier
incomplete negative KALLSYMS search above; that claim was wrong because the
targeted range had not been extracted.

Before the restoration pass below, the active tree lacked BinderFS
implementation, `binder_internal.h`, BinderFS UAPI and Kconfig. The available
Xiaomi Ruby source has a matching `init_binderfs()` architecture and is useful
as a donor, not proof of BL8000 parity. Exact structure layouts, every
BinderFS operation, device-creation semantics and all error paths are not yet
closed. Binder init/misc registration parity, allocator behavior and runtime
service-manager use remain open. The level-6 descriptor does not prove
runtime #103 behavior.

## BinderFS source restoration pass

Exact Image KALLSYMS over `0xffffff8008eb5fd8..0xffffff8008eb6e20` confirms
these named bodies: `is_binderfs_device`, `binderfs_remove_file`,
`binderfs_create_file`, `binderfs_mount`, `binderfs_kill_super`,
`binderfs_fill_super`, `binderfs_parse_mount_opts`,
`binderfs_binder_device_create`, `binderfs_evict_inode`, `binderfs_remount`,
`binderfs_show_mount_opts`, `binderfs_unlink`, `binderfs_rename`,
`binder_ctl_ioctl`, and `binderfs_create_dir`. The captured Image strings
include `binder-control`, `binder_logs`, and the standard transaction log
names. No `proc_transaction` string was found, so the Xiaomi-only
`proc_transaction` directory and its `binderfs_info` member were excluded.
The symbol range is preserved in `binderfs-image-symbol-range-20261203.txt`.

Restored the generic BinderFS source and UAPI scaffold into the active tree,
added its Kconfig/Kbuild selector, and connected the active Binder candidate:
shared binder device/context structures, BinderFS-vs-misc open dispatch,
device refcounting, per-process BinderFS log entry cleanup, and the
`binder_init()` BinderFS init/legacy-device conditional. The candidate
`binderfs.c` is based on the local `bl8000-linux-4.19` worktree, which is a
worktree of the Xiaomi Ruby source repository; its BinderFS file is
byte-identical to the Ruby donor before removal of the unsupported MIUI
`proc_transaction` extension. This is donor-derived reconstruction, not
factory-source provenance.

Bounded function cross-checks support the integration shape: factory
`binder_open` at `0xffffff8008eb9160` branches on `is_binderfs_device`, gets
the device from inode private data or misc-device private data, increments a
reference, binds the process to the device context, and creates a process log
entry when the mounted filesystem provides the proc log directory. Factory
`binder_release` at `0xffffff8008eb9490` removes that entry before queuing
deferred release. Factory `binder_init` at `0xffffff8009c84d00` invokes
`init_binderfs` after allocator/state initialization and removes debugfs on
failure. These slices support the restored call graph, but do not prove all
structure offsets or every body in the donor file.

The bounded device-create/ioctl listing exposed and corrected a donor UAPI
width mismatch. Factory `binder_ctl_ioctl` at `0xffffff8008eb6c9c` compares
against ioctl value `0xc1086201` and copies `0x108` (264) bytes. In
`binderfs_binder_device_create` at `0xffffff8008eb677c`, the Image stores
`major` at request `+0x100` and `minor` at `+0x104`; together with the
256-byte name, this establishes two 32-bit fields and
`sizeof(struct binderfs_device) == 264`. The donor header used 8-bit fields;
the active UAPI now uses `__u32` for both values. The corrected
`_IOWR('b', 1, ...)` size therefore matches the Image command. This is direct
ABI evidence, not a runtime ioctl check.

The factory `binderfs_fill_super` allocation requests `0x30` bytes for
`binderfs_info`; the function stores the proc-log directory at info `+0x28`.
The active structure has that exact 0x30-byte layout. The size also rules out
the Xiaomi-only trailing `proc_transaction_log_dir` pointer, independently
consistent with the missing Image string.

### BinderFS function/argument map

The C signatures below are the donor-derived candidate prototypes, checked
against the function entries, callsites and AArch64 argument use in the saved
Image listing. KALLSYMS names alone do not prove C prototypes; rows marked
bounded have direct instruction/callsite support.

| Image symbol / VA | Candidate ABI (arguments → return) | Status |
| --- | --- | --- |
| `is_binderfs_device` `0xffffff8008eb5fd8` | `inode* → bool` | bounded; reads inode superblock magic |
| `binderfs_remove_file` `0xffffff8008eb5ff4` | `dentry* → void` | bounded; release calls it with saved process entry |
| `binderfs_create_file` `0xffffff8008eb606c` | `parent dentry*, name*, file_operations*, data* → dentry*` | bounded; fill-super passes files/data; binder-open passes PID data |
| `binderfs_mount$…` `0xffffff8008eb61ac` | `file_system_type*, flags, dev_name*, data* → dentry*` | symbol/signature candidate |
| `binderfs_kill_super$…` `0xffffff8008eb61cc` | `super_block* → void` | symbol/signature candidate |
| `binderfs_fill_super$…` `0xffffff8008eb61f4` | `super_block*, data*, silent → int` | bounded; allocates `binderfs_info` and constructs root/control/devices/logs |
| `binderfs_parse_mount_opts` `0xffffff8008eb662c` | `options*, binderfs_mount_opts* → int` | bounded; option fields at info `+0x18` |
| `binderfs_binder_device_create` `0xffffff8008eb677c` | `ref inode*, user request*, kernel request* → int` | bounded; allocates device/inode, minor and ioctl result |
| `binderfs_evict_inode$…` `0xffffff8008eb6acc` | `inode* → void` | bounded; clears inode, returns minor, drops device ref |
| `binderfs_remount$…` `0xffffff8008eb6b68` | `super_block*, flags*, data* → int` | symbol/signature candidate |
| `binderfs_show_mount_opts$…` `0xffffff8008eb6bc0` | `seq_file*, root dentry* → int` | symbol/signature candidate |
| `binderfs_unlink$…` `0xffffff8008eb6c20` | `dir inode*, dentry* → int` | bounded; protects control dentry then calls `simple_unlink` |
| `binderfs_rename$…` `0xffffff8008eb6c54` | `old dir*, old dentry*, new dir*, new dentry*, flags → int` | bounded; protects both control dentry endpoints then calls `simple_rename` |
| `binder_ctl_ioctl$…` `0xffffff8008eb6c9c` | `file*, command, arg → long` | bounded; checks `BINDER_CTL_ADD`, copies 264-byte request |
| `binderfs_create_dir` `0xffffff8008eb6dc0` | `parent dentry*, name* → dentry*` | bounded; used to create `binder_logs/proc` |

Relevant data symbols are `binderfs_super_ops` at
`0xffffff8009b31298`, `binderfs_dir_inode_operations` at
`0xffffff8009b313c0`, `binderfs_minors_mutex` at `0xffffff8009f1e050`,
`binderfs_minors` at `0xffffff8009f1e070`, and `binderfs_dev` at
`0xffffff800a865c80`. They confirm the filesystem operations tables and the
global minor allocator named by the candidate, while not proving runtime
registration.

The same listing closes the active `binderfs_info` and `binder_device` layouts
for the fields used by this path:

| Object/member | Image offset | Image evidence |
| --- | ---: | --- |
| `binderfs_info.ipc_ns` | `+0x00` | current IPC namespace stored during superblock setup |
| `binderfs_info.control_dentry` | `+0x08` | control inode/dentry recorded by control-node creation |
| `root_uid`, `root_gid` | `+0x10`, `+0x14` | uid/gid stores during fill-super |
| mount `max`, `stats_mode` | `+0x18`, `+0x1c` | parse/default stores and subsequent loads |
| `device_count` | `+0x20` | increment/decrement under the minors mutex |
| `proc_log_dir` | `+0x28` | Binder logs `proc` directory saved by `init_binder_logs` |
| `sizeof(binderfs_info)` | `0x30` | `kzalloc(0x30)` in fill-super |
| `binder_device.miscdev` | `+0x10` | minor at `+0x10`, name at `+0x18`, file ops at `+0x20` |
| `binder_device.context` | `+0x60` | manager node, mutex at `+0x68`, UID at `+0x88`, name at `+0x90` |
| `binder_device.binderfs_inode` | `+0x98` | paired store with context name during device creation |
| `binder_device.ref` | `+0xa0` | initialized to one in device creation |
| `sizeof(binder_device)` | `0xa8` | exact `kzalloc(0xa8)` allocation size |

These offsets agree with the active internal header's member ordering and the
ARM64 4.19 object definitions. They supersede the prior “exact member offsets
open” item for these two structures; the process fields listed below are now
also bounded, while remaining `binder_proc` members and allocator layouts need
their own comparisons.

The factory `binder_open` listing also allocates a `0x240`-byte
`binder_proc`. `binder_release` reads the optional binderfs process-log dentry
at `proc+0x238`, calls `binderfs_remove_file()` when non-null, and clears that
slot before deferred release. The first source integration placed that member
too early; this was corrected after examining the factory process-free path.
Factory `binder_proc_dec_tmpref` at `0xffffff8008ec72c4` establishes
`tsk` at `+0x48`, `cred` at `+0x78`, `context` at `+0x228`, and the
`binderfs_entry` observed by release at `+0x238`; factory allocation size is
`0x240`. The context pointer is used to decrement the device ref at
`context+0x40` (device `+0xa0`); on last ref the Image frees context name at
`context+0x30` (device `+0x90`) and then the device. It subsequently releases
the Binder allocator, task and credential references, then frees the proc.
The active candidate now holds `filp->f_cred` and places `binderfs_entry` at
the structure tail after `outer_lock`, matching these field roles. Exact
compiled offsets and size remain unverified until a permitted kernel-object
build. Disassembly SHA-256 is recorded below.

Remaining Binder gaps: remaining `binder_proc`/allocator layouts and all
active Binder allocator/ioctl
body parity; and runtime mount/device/service-manager behavior. BinderFS
Kconfig resolution is complete, but no compile, test, boot, or flash has been
performed.

### `binderfs_fill_super` and mount-option behavior pass

The saved factory body at `0xffffff8008eb61f4..0xffffff8008eb6628` and the
candidate `binderfs_fill_super()` agree on the observed sequence: initialize
superblock flags/ops; zero-allocate the `0x30`-byte `binderfs_info`; retain the
current IPC namespace; initialize `max=1<<20` and parse mount options; derive
root UID/GID through the superblock user namespace with global-root fallback;
create the root directory; create `binder-control`; instantiate the configured
comma-separated default devices; optionally create global Binder logs; return
the first negative error. Factory error exits return through the mount path,
while the already-created dentry/inode lifetime is left to VFS teardown; the
candidate has the same direct-return structure. The Image's default-device
loop passes a NULL user buffer, while ioctl-created devices use the user
request path.

The factory `binderfs_parse_mount_opts` body at
`0xffffff8008eb662c..0xffffff8008eb677c` agrees with the candidate's supported
tokens and checks: empty tokens are skipped; `max` must parse as an integer in
`[0, 1<<20]`; `stats` requires `CAP_SYS_ADMIN` and accepts only `global`; bad
tokens return `-EINVAL`; allocation failure while duplicating `stats` returns
`-ENOMEM`. Remount reuses the parser and restores the prior stats mode if it
changes. This is body-level semantic agreement for these paths, not compiled
binary parity.

One factory lifetime quirk is now explicitly recorded: the inline
`binder-control` construction in `fill_super` reserves/records its minor and
stores its `binder_device` in the inode, but the bounded body contains no
increment of `binderfs_info.device_count` (`info+0x20`). The factory
`binderfs_evict_inode` nevertheless decrements that counter for every
character inode with non-NULL `i_private`, including the control inode; the
active donor-derived candidate has the same behavior. Treat this as observed
factory behavior pending broader evidence, not as a reason to normalize the
counter logic. Relevant evidence is in the same bounded Image listing at
`0xffffff8008eb61f4..0xffffff8008eb6b64`.

### `binderfs_binder_device_create` error-path pass

Factory entry `0xffffff8008eb677c` has ABI
`x0=ref_inode`, `x1=user_request_or_NULL`, `x2=kernel_request`; it returns an
errno in `w0`. The active candidate matches the bounded Image flow:

1. Resolve `sb` from `ref_inode`, `binderfs_info` from `sb->s_fs_info`, take
   the global minors mutex, increment `device_count` (`info+0x20`), compare
   against `mount_opts.max` (`info+0x18`), and allocate a minor from the global
   IDA. Over-limit returns `-ENOSPC`; failed IDA allocation propagates its
   negative errno. Both undo the count while still locked.
2. Drop the mutex after successful reservation. Allocate the `0xa8`-byte
   `binder_device`, then `new_inode(sb)`. Allocation failures enter common
   rollback with `-ENOMEM`.
3. Initialize inode number (`minor+3`), char-device mode/major/minor, Binder
   fops, mount root uid/gid, and timestamps. Force `req->name[255]=NUL`, get
   its length, and duplicate the name including its terminator.
4. Initialize device ref to one; point it at the inode; set context manager UID
   to invalid; share the allocated name with context and miscdevice; set minor;
   initialize the context-manager mutex. Write major/minor to request offsets
   `+0x100/+0x104`.
5. If `userp != NULL`, copy the full `0x108`-byte request before directory
   lookup; a user-copy fault returns `-EFAULT` through common rollback. Then
   lock the root inode, `lookup_one_len(name)`, propagate lookup errno, reject
   an existing positive dentry with `-EEXIST`, or attach `device` to
   `inode->i_private`, instantiate and notify, unlock, and return zero.
6. Common rollback frees duplicated name and device, locks minors mutex,
   decrements device_count, frees the reserved minor, unlocks, `iput(inode)`,
   and returns the saved error. The Image uses `-ENOMEM` for allocation/name
   failure, the helper's errno for lookup, `-EFAULT` for copy failure, and
   `-EEXIST` for collision. `inode_lock` is released on both lookup and
   positive-dentry failure edges before entering common rollback.

This is a source-to-Image semantic match for the function body and its visible
error/unwind edges, not proof of compiler-identical output or unseen helper
semantics. The inline control-device constructor is a separate path in
`binderfs_fill_super` and is covered by the counter observation above.

### Binder global-log mount path

The optional `stats=global` branch in the factory `binderfs_fill_super`
creates `binder_logs`, then calls the same `binderfs_create_file` body for
`stats`, `state`, `transactions`, `transaction_log`, and
`failed_transaction_log`, passing NULL for the first three data pointers and
the two global transaction-log objects for the latter two. It creates a
`proc` subdirectory last and stores that dentry in `binderfs_info+0x28`.
Failure from any create helper is returned directly; the partially built tree
is left to the mount failure teardown. The active `init_binder_logs()` uses
this same order, fops/data pairing and direct-error return pattern. This
closes the BinderFS mount-tree operation map at the source-semantics level;
the referenced `binderfs_create_file`/`binderfs_create_dir` internals were
individually bounded earlier, but VFS helper semantics and compiled parity
remain outside this comparison.

### Binder-control ioctl and protected dentry operations

Factory `binder_ctl_ioctl` at `0xffffff8008eb6c9c` matches the active
candidate's dispatch: only command `0xc1086201` (`BINDER_CTL_ADD`) is accepted;
all other commands return `-EINVAL`. It copies a `0x108`-byte request from
the user pointer, returns `-EFAULT` on copy failure, then calls
`binderfs_binder_device_create(inode, user_request, kernel_request)` and
sign-extends its errno to the syscall return. The Image performs the expected
arm64 user-range/access check and copy helper; exact micro-implementation is
kernel uaccess machinery, while the source-level ABI and error flow match.

Factory `binderfs_unlink` (`0xffffff8008eb6c20`) compares the target dentry to
`binderfs_info.control_dentry`; it returns `-EPERM` for that protected entry,
otherwise calls `simple_unlink(dir,dentry)`. `binderfs_rename`
(`0xffffff8008eb6c54`) protects both old and new dentries with the same check,
then delegates to `simple_rename(old_dir,old_dentry,new_dir,new_dentry,flags)`;
either protected endpoint returns `-EPERM`. Both match the active candidate.
This closes the BinderFS control-operation and ioctl dispatch bodies at source
semantics, but does not establish generic VFS/uaccess helper parity.

### Factory Binder core ioctl audit — confirmed missing ABI restored

The exact Image KALLSYMS entry is `binder_ioctl` at
`0xffffff8008eb84ac`; its body ends at the next symbol `binder_mmap` at
`0xffffff8008eb8ffc`. Its AArch64 ABI is `x0=file*`, `w1=cmd`, `x2=arg`;
the active candidate receives these through
`binder_ioctl(file*, unsigned int, unsigned long)`. This dispatch exposes two
commands absent from the previous active candidate and UAPI header:

The bounded switch recognizes Image commands `BINDER_WRITE_READ`
(`0xc0306201`), `BINDER_SET_MAX_THREADS` (`0x40046205`), legacy and extended
context-manager registration (`0x40046207`, `0x4018620d`), `BINDER_THREAD_EXIT`
(`0x40046208`), `BINDER_VERSION` (`0xc0046209`), and node queries
(`0xc018620b`, `0xc018620c`). Other commands return `-EINVAL`; specifically,
the candidate UAPI's `BINDER_SET_IDLE_TIMEOUT` and `BINDER_SET_IDLE_PRIORITY`
values are not handled by the factory ioctl body. UAPI declarations alone do
not imply factory support.

| Command | Factory value / payload | Factory behavior | Reconstruction |
| --- | --- | --- | --- |
| `BINDER_GET_NODE_INFO_FOR_REF` | `0xc018620c`, 24-byte six-`u32` struct | Copy request; only `handle` may be nonzero; caller must own context-manager node; resolve strong node ref; return local+internal strong count and local weak count; copy result out | Added UAPI struct/command, helper, and ioctl branch |
| `BINDER_SET_CONTEXT_MGR_EXT` | `0x4018620d`, 24-byte `flat_binder_object` | Copy object (factory error `-EINVAL`); pass it into the same context-manager registration helper used by legacy command 7 | Added UAPI command, copy branch, and FBO-aware helper |

For command 12, the bounded Image path checks request words at offsets
`+0x04,+0x08,+0x0c,+0x10,+0x14` for zero, locks
`proc->context->context_mgr_node_lock`, verifies a manager node exists and its
`proc` equals the caller, then calls the factory `binder_get_node_from_ref`
target at `0xffffff8008ec7c10` with `(proc, handle, true, NULL)`. It reads node
counts at `+0x48` (local strong), `+0x50` (internal strong), and `+0x4c`
(local weak), releases the node reference, then copies all 24 bytes back. The
factory returns `-EINVAL` for nonzero output/reserved fields or unknown handle,
`-EPERM` when caller is not context manager, and `-EFAULT` for user-copy
failure. The added candidate helper follows this control flow and locking.

Factory `binder_ioctl_set_ctx_mgr` at `0xffffff8008ebe1a8` is called for both
legacy and extended registration. It receives the Binder file in `x0` and
`flat_binder_object*` or NULL in `x1`. The Image checks for an existing
manager (`-EBUSY`), invokes `security_binder_set_context_mgr` using the saved
credential at `proc+0x78`, validates or initializes the manager UID, calls
`binder_new_node(proc,fbo)`, increments local weak/strong counts, sets both
node reference flags, installs it as the manager, and drops the temporary node
reference. The active source had instead passed `proc->tsk` to the LSM hook
and always called `binder_new_node(proc,NULL)`. This factory-backed mismatch
is corrected: the security wrapper and LSM hook type now take
`const struct cred *`, SELinux obtains the manager SID via `cred_sid()`, and
the optional FBO reaches `binder_new_node()`.

The factory `security_binder_set_context_mgr` at `0xffffff80085cdf74` forwards
its first argument unchanged to the selected LSM hook. The exact SELinux hook
at `0xffffff80085d89e0` dereferences the argument's `security` pointer at
`+0x78` to obtain the SID, confirming a `struct cred *`, not a `task_struct *`.
This corroborates the API signature change across Binder, generic security
dispatch, and SELinux.

The candidate UAPI/core addition uses Xiaomi Ruby only as scaffolding; command
values, payload sizes, field checks, authorization, node offsets, call targets
and credential argument above come from the BL8000 Image. Exact listings:
`binder-ioctl-stock-image-disassembly-20261203.s` and
`binder-set-context-mgr-stock-disassembly-20261203.s`,
`security-binder-set-context-mgr-stock-disassembly-20261203.s`, and
`selinux-binder-set-context-mgr-stock-disassembly-20261203.s`.

`binder_ioctl` also contains kernel instrumentation (tracepoints, wait-event
and usercopy hardening) that expands the Image body beyond the C switch; the
dispatch and error cases were identified separately. No compile or runtime
validation was performed, so the changed Binder/LSM prototypes and final
object layout still need compile-time closure.

## Binder allocator layout and pointer conversion (2026-12-03)

The factory Image was also opened in REA/Ghidra as raw AArch64 at
`0xffffff8008080000` (SHA-256 matches the Image below). The first Ghidra
function-analysis request for `binder_alloc_mmap_handler` exceeded the MCP
client's 450-second deadline and produced no function evidence; the REA session
remains open with no cleanup pending. The findings in this section therefore
come from the preserved `llvm-objdump` instruction listings and call-site
analysis, not from Ghidra pseudocode.

The bounded factory Image listing
`binder-allocator-stock-image-disassembly-20261203.s` has SHA-256
`282e4468cc5829446910305f652650efca50af327a59beac1c97fe738f12a67c`.
Image KALLSYMS gives these function entry points:

| Function | Factory Image address | AArch64 arguments inferred from call sites |
| --- | --- | --- |
| `binder_alloc_prepare_to_free` | `0xffffff8008ec9e7c` | `x0=alloc`, `x1=user buffer address` |
| `binder_alloc_new_buf` | `0xffffff8008ec9f14` | `x0=alloc`, `x1=data_size`, `x2=offsets_size`, `x3=extra_buffers_size`, `w4=is_async`, `w5=pid/tgid` |
| `binder_alloc_free_buf` | `0xffffff8008eca6f4` | `x0=alloc`, `x1=binder_buffer *` |
| `binder_alloc_mmap_handler` | `0xffffff8008eca940` | `x0=alloc`, `x1=vma` |
| `binder_alloc_deferred_release` | `0xffffff8008ecac4c` | `x0=alloc` |
| `binder_alloc_free_page` | `0xffffff8008ecb0d4` | `x0=lru item`, `x1=list_lru_one`, `x2=LRU lock`, `x3=callback arg` |
| `binder_update_page_range` | `0xffffff8008ecb9b4` | `x0=alloc`, `w1=allocate/free`, `x2=start`, `x3=end` |
| `binder_shrink_count` | `0xffffff8008ecc4ec` | `x0=shrinker`, `x1=shrink_control` |
| `binder_shrink_scan` | `0xffffff8008ecc50c` | `x0=shrinker`, `x1=shrink_control` |
| `binder_alloc_init` | `0xffffff8008ecb598` | `x0=alloc` |
| `binder_alloc_copy_user_to_buffer` | `0xffffff8008ecb640` | `x0=alloc`, `x1=buffer`, `x2=buffer offset`, `x3=user source`, `x4=size` |
| `binder_alloc_copy_to_buffer` | `0xffffff8008ecb7f4` | `x0=alloc`, `x1=buffer`, `x2=offset`, `x3=kernel source`, `x4=size` |
| `binder_alloc_do_buffer_copy` | `0xffffff8008ecb81c` | `x0=alloc`, `w1=direction`, `x2=buffer`, `x3=offset`, `x4=source/destination`, `x5=size` |
| `binder_alloc_copy_from_buffer` | `0xffffff8008ecb994` | `x0=alloc`, `x1=kernel destination`, `x2=buffer`, `x3=offset`, `x4=size` |

The exact Image stores the allocator's current group-leader PID at `alloc+0x74`
and initializes the buffers list head at `alloc+0x38` (`binder_alloc_init`).
`binder_alloc_mmap_handler` stores `vma->vm_start` (the user mapping VA) at `+0x30`,
the allocated page metadata at `+0x60`, buffer size at `+0x68`, free async
space at `+0x58`, VMA at `+0x20`, and `vma->vm_mm` at `+0x28`. The buffer list
head is `+0x38`; the two RB-tree roots are `+0x48` and `+0x50`; the PID is
`+0x74`. This layout matches the active `binder_alloc` after removing its
donor-only `user_buffer_offset` member: the field formerly at `+0x38` made
every later member eight bytes too late. The retained `pages_high` then lands
at `+0x78`, and the structure is 0x80 bytes, matching the proc context boundary
(`binder_proc` context at `+0x228`, allocator at `+0x1a8`).

**Correction to the first allocator note:** the factory mmap handler is not
the donor's vmalloc-backed design. The factory `binder_mmap` call at
`0xffffff8008eb909c` passes `x0=proc+0x1a8`, `x1=vma`. At handler entry, the
factory writes `vma->vm_start` directly to `alloc+0x30`; the initial buffer's
`data` field at `+0x58` is initialized from that same allocator field. The
free-buffer lookup compares this address directly against the pointer read
from `BC_FREE_BUFFER`. Thus the factory's buffer bookkeeping address is the
user mapping VA and the effective VA delta is zero; it is not a kernel
vmalloc base. The new-buffer/copy path accesses backing pages through the
page-array PFN/direct-map route. The candidate now stores `vma->vm_start` as
the buffer base, allocates page metadata, builds its initial free buffer at
that user VA, and omits vmalloc/VIPT alias setup. The VA-delta accessor remains
in compatibility paths but evaluates to zero for this mapping. The field
removal and mmap-base correction match the observed layout; full allocator
parity remains open pending detailed page lifetime and error-unwind review.

The bounded copy listing is
`binder-allocator-copy-stock-image-disassembly-20261203.s`. Its entry map is:

| Function | Factory Image address | Arguments inferred from wrapper/body |
| --- | --- | --- |
| `binder_alloc_copy_user_to_buffer` | `0xffffff8008ecb640` | `x0=alloc`, `x1=buffer`, `x2=offset`, `x3=user source`, `x4=size` |
| `binder_alloc_copy_to_buffer` | `0xffffff8008ecb7f4` | `x0=alloc`, `x1=buffer`, `x2=offset`, `x3=kernel source`, `x4=size` |
| `binder_alloc_do_buffer_copy` | `0xffffff8008ecb81c` | `x0=alloc`, `w1=direction`, `x2=buffer`, `x3=offset`, `x4=source/destination`, `x5=size` |
| `binder_alloc_copy_from_buffer` | `0xffffff8008ecb994` | `x0=alloc`, `x1=buffer`, `x2=offset`, `x3=kernel destination`, `x4=size` |

KALLSYMS resolves the helper calls to `__check_object_size`
(`0xffffff8008404ab0`), `__arch_copy_from_user`
(`0xffffff800808b800`), `memcpy` (`0xffffff800808c280`) and `memset`
(`0xffffff800808c580`). These direct targets corroborate the copy directions
and page-fragment handling above.

`binder_alloc_copy_user_to_buffer` is a separate user-copy implementation. It
validates the buffer/range, resolves each backing page through
`alloc->pages[index].page_ptr`, forms a kernel direct-map alias from that
page's PFN, then calls `__check_object_size` and `__arch_copy_from_user` for
each page fragment. A short user copy is zero-filled with `memset` and returned
as a nonzero uncopied byte count. The wrappers `binder_alloc_copy_to_buffer`
and `binder_alloc_copy_from_buffer` call the common routine with direction 1
and 0. That routine validates offset alignment/range, buffer state and extent,
resolves the same page aliases, and copies page by page with `memcpy` (with
`memset` on its direction's zero-fill path). This is why donor direct copies
through `buffer->data` are not equivalent when that member is a user VA.

The backing-page helper called from the allocator at
`0xffffff8008ecb9b4` is also preserved as
`binder-allocator-page-range-stock-image-disassembly-20261203.s`. It receives
`x0=alloc`, `w1=allocate/free`, `x2=start`, `x3=end`. It validates and walks
the VMA address interval, indexes the `+0x60` page array by `(addr-buffer)>>12`,
and inserts/removes user mappings while tracking the pages on the Binder LRU.
The bounded factory body contains no call to `map_kernel_range_noflush` or
`unmap_kernel_range`; kernel copies instead resolve each `struct page` PFN to
the direct map in the copy helpers. The candidate `binder_update_page_range`
now inserts pages only into the user VMA and omits parallel kernel-range
mapping. Shrinker/deferred cleanup likewise frees pages without kernel-range
unmapping. The page-range disassembly loads GFP mask `0x006080c2` into `x0`
before calling `__alloc_pages_nodemask` at `0xffffff800839815c`. Under this
tree's `gfp.h`, that mask is `GFP_KERNEL | __GFP_HIGHMEM | __GFP_ZERO`; the
candidate allocation flags now retain all three. The direct-map alias behavior
is independently shown by the copy-helper disassembly and depends on the
arm64 memory-zone configuration.

KALLSYMS/call-target cross-checks resolve the page lifecycle calls to
`vm_insert_page` (`0xffffff80083ceee4`), `zap_page_range`
(`0xffffff80083ce9f0`), `__free_pages` (`0xffffff8008396d7c`),
`list_lru_del` (`0xffffff80083c9704`), and `list_lru_isolate`
(`0xffffff80083c9800`). These agree with the candidate's lazy user mapping,
shrinker user unmap/free, and LRU state transitions. A tracepoint-key check
using Image KALLSYMS resolves the shrinker callback's four dynamic trace sites
to `binder_unmap_user_start/end` (`__tracepoint` objects at
`0xffffff8009f63a08/0xffffff8009f63a30`) and
`binder_unmap_kernel_start/end` (`0xffffff8009f63a58/0xffffff8009f63a80`).
The kernel-named trace pair does not surround a kernel-range unmap call in the
bounded body: it runs after `up_read`/`mmput_async`, brackets `__free_pages`
and clearing `page_ptr`, then the LRU spinlock is reacquired. The candidate
previously omitted that pair; it now emits both events in the observed order.
The `binder_alloc_free_page` entry ABI is `x0=item`, `x1=list_lru_one`,
`x2=LRU spinlock`, `x3=unused callback arg`; its recovered call targets include
`mutex_trylock` (`0xffffff800923e870`), `__cmpxchg_case_mb_4`
(`0xffffff800864eb84`, the mmap-sem try-read path), `list_lru_isolate`
(`0xffffff80083c9800`), `zap_page_range` (`0xffffff80083ce9f0`),
`up_read` (`0xffffff800829f444`), `mmput_async` (`0xffffff80082292d4`),
`__free_pages` (`0xffffff8008396d7c`), `_raw_spin_lock`
(`0xffffff8009242b58`), and `_raw_spin_unlock`
(`0xffffff8009242cac`). Failure to lock the allocator, a null page, failed
`mmget_not_zero`, or failed `down_read_trylock` returns `LRU_SKIP`; the latter
first drops the acquired mm reference. A null VMA skips only user zap/traces;
the page is still freed with the kernel-named trace pair. Successful cleanup
reacquires the LRU spinlock, unlocks the allocator, and returns
`LRU_REMOVED_RETRY`. These branches match the active callback's control flow.
### `binder_update_page_range` tracepoint closure

Image KALLSYMS identifies the seven page-range tracepoint objects used by this
function: `binder_update_page_range` at `0xffffff8009f638f0`,
`binder_alloc_lru_start/end` at `0xffffff8009f63918/0xffffff8009f63940`,
`binder_free_lru_start/end` at `0xffffff8009f63968/0xffffff8009f63990`, and
`binder_alloc_page_start/end` at `0xffffff8009f639b8/0xffffff8009f639e0`.
The entry event is emitted only after the empty/reversed interval check and
passes `(alloc, allocate, start, end)`; the stock trace callback setup uses
those four arguments in `x1..x4` after its trace-data pointer in `x0`. For an
already resident page on an allocate request, the function emits LRU-start,
calls `list_lru_del`, then emits LRU-end with `(alloc, page_index)`. For an
absent page it emits alloc-page-start before the exact GFP allocation and
alloc-page-end only after successful `vm_insert_page` and high-watermark
update. Free-range traversal and the failure unwind both emit free-LRU-start,
call `list_lru_add`, then emit free-LRU-end with the same arguments. These
event names, argument values, and ordering agree with the active
`binder_trace.h` macros and `binder_update_page_range` call sites. This closes
the page-range trace-site and raw payload-layout comparison. The bounded
generated event bodies are preserved in
`binder-allocator-trace-record-stock-disassembly-20261203.s` (SHA-256
`9fa0edf3d73133cd381ed3af1403a027c2e2f5bcf9b105aa5c7abdfb7b15b983`).
Image `trace_event_raw_event_binder_update_page_range` at
`0xffffff8008eba93c` reserves `0x20` bytes and writes `proc` at event+8,
`allocate` at +0x0c, `offset=start-alloc->buffer` at +0x10, and `size=end-start`
at +0x18. The shared `trace_event_raw_event_binder_lru_page_class` at
`0xffffff8008ebab0c` reserves `0x18` bytes and writes `proc` at +8 and
`page_index` at +0x10. Both layouts and field sources match the active trace
macros. The trace-record source-level layout is now compared; compiler-level
static-key/trace registration parity and the whole allocator remain open.

The forward allocation loop's
failure edges were traced through the common reverse-unwind path. Factory
`vm_insert_page` failure at `0xffffff8008ecbfb8` frees the just-allocated page
at `0xffffff8008ecbfd0`, clears its page pointer at `0xffffff8008ecbfd8`, then
branches to `0xffffff8008ecc0e0` unless this was the first page. Allocation
failure at `0xffffff8008ecbfa0` skips the free (there is no page) and enters
the same path. That path steps backward by one page (`0xffffff8008ecc124`),
computes the prior page index, and runs the free-LRU trace/list insertion
callback before repeating; it restores already allocated pages to the LRU
while unwinding. At the first page it exits through `0xffffff8008ecc058`,
releases `mmap_sem` and the mm reference if held, and returns `-ENOMEM` when
the VMA exists or `-ESRCH` when it does not. This matches the candidate's
error labels inside `free_range`: the failed page is freed/cleared, then the
loop decrements and marks each earlier page LRU. The no-VMA path reaches the
same cleanup without entering the allocation loop. The tracepoint sites,
callback arguments/order, and raw event-record payloads are now identified;
compiler-specific static-key/registration machinery remains open. This closes the
page-allocation error/unwind CFG only.

### Shrinker count/scan entry points

The retained listing `binder-allocator-shrinker-stock-disassembly-20261203.s`
(SHA-256 `c8be48ddefd8f164dd6d4a80cc6f1bb9bb22a9a7a96710096721f0e126a0db2b`)
covers the Image KALLSYMS entries `binder_shrink_count` at
`0xffffff8008ecc4ec` and `binder_shrink_scan` at `0xffffff8008ecc50c`.
`binder_shrink_count(x0=shrinker, x1=shrink_control)` calls
`list_lru_count_node` at `0xffffff80083c9930` with the global Binder LRU and
node ID 0, then returns its result. `binder_shrink_scan` reads the requested
scan count from `shrink_control+8`, passes the Binder LRU, node ID 0, CFI
callback thunk `0xffffff80092642b0` (`binder_alloc_free_page.cfi_jt`), NULL
callback data, and a pointer to its local remaining-count value to
`list_lru_walk_node` at `0xffffff80083c9c0c`. It accumulates isolated-page
counts and repeats while the remaining count is nonzero; the shown loop is
consistent with the active source's inline `list_lru_walk` wrapper over node
walks. The source's `binder_shrink_count`/`binder_shrink_scan` wrappers and
callback wiring agree at this boundary; NUMA/node-mask behavior depends on
the resolved factory config and remains part of configuration closure.

### `binder_alloc_mmap_handler` allocation and unwind

Factory entry `0xffffff8008eca940` has ABI `x0=alloc`, `x1=vma`; its bounded
body is in `binder-allocator-stock-image-disassembly-20261203.s`. It takes the
global mmap mutex, returns `-EBUSY` if `alloc->buffer` (`+0x30`) is already
non-NULL, otherwise stores `vma->vm_start` there and releases the global mutex
before allocations. It allocates `((vm_end-vm_start)>>12)` page descriptors
with `kcalloc(..., GFP_KERNEL)`, stores the range size at `alloc+0x68`, then
allocates one zeroed `0x68`-byte `binder_buffer`. If page-array allocation
fails it clears `alloc->buffer` under the mmap mutex and returns `-ENOMEM`; if
metadata allocation fails it first frees and clears `alloc->pages`, then
clears the buffer base and returns `-ENOMEM`. Both failure classes emit the
same rate-limited diagnostic with distinct message text. On success it sets
the initial buffer's `data` to the user VMA base, links it into the buffer
list, marks/inserts it free, sets async space to half the VMA size, stores
`vma->vm_mm` at `alloc+0x28`, executes the write barrier, then publishes the
VMA at `alloc+0x20` and takes an mm reference. It returns zero. The active
handler follows this allocation order, error unwind, initial-buffer setup,
and VMA publication ordering; no later failing operation exists after the
initial metadata object is allocated. Its bounded semantic CFG is reviewed;
generated-instruction parity remains unverified.

### `binder_alloc_new_buf` sizing, free-tree search and commit

The narrowed Image listing is `binder-allocator-new-buf-stock-disassembly-20261203.s`
(SHA-256 `85bc86c488c92d83c6d6ed6ff883954a174c744240a2ba61c0d6d9ce24e6ba5a`).
The entry at `0xffffff8008ec9f14` has ABI `x0=alloc`, `x1=data_size`,
`x2=offsets_size`, `x3=extra_buffers_size`, `w4=is_async`, `w5=pid/tgid`;
the same function holds `alloc->mutex` across the internal allocation and
releases it on all return paths. Missing VMA returns `ERR_PTR(-ESRCH)`.
Data/offset and extra-size alignment use 8-byte rounding with overflow checks
that return `-EINVAL`; async quota is checked against aligned requested bytes
plus the `0x68` metadata size before zero-byte requests are padded to 8 bytes.
Insufficient async quota returns `-ENOSPC`.

The free-size RB tree search finds the smallest buffer at least as large as
the request, retaining an exact-fit node when found. If no fit exists, the
Image walks the allocated and free trees to collect total/count/largest
statistics, emits the no-address-space diagnostics, and returns `-ENOSPC`.
Before changing either RB tree, it computes the requested page interval,
clipped at the end page already owned by this buffer, then calls
`binder_update_page_range(alloc, 1, start, end)`; any error is propagated as
an error pointer. A larger best-fit buffer is split by allocating a zeroed
`0x68`-byte tail descriptor, linking it after the head and inserting it in the
free-size tree. If that descriptor allocation fails, the just-prepared page
range is released and `-ENOMEM` is returned without committing the RB-tree
transition. Success erases the selected head from the free tree, marks it
allocated and not user-freeable, inserts it in the address-ordered allocated
tree, records the payload sizes/async flag/tgid at `+0x60`, then charges async
space by aligned size plus `0x68`. The active source follows these sizing,
overflow, quota, best-fit, pre-map, split rollback and commit-order rules at
the bounded semantic CFG level. Compiler-level parity and dynamic allocation
runtime remain unverified.

### `binder_alloc_free_buf` and free-buffer coalescing

The exact bounded listing `binder-allocator-free-buf-stock-disassembly-20261203.s`
(SHA-256 `6f983bd2897cbb656f97146dfa005ede13b2d65ada1a91df4b8570b80246106c`)
covers `binder_alloc_free_buf` (`0xffffff8008eca6f4`), its locked worker
(`0xffffff8008eca72c`), and `binder_delete_free_buffer`
(`0xffffff8008ecc2d8`). The public wrapper ABI is `x0=alloc`, `x1=buffer`; it
locks `alloc->mutex`, calls the internal helper unchanged, then unlocks. The
internal path computes `buffer_size` from the next list element (or allocator
end for the final buffer) and the returned byte count as the sum of the three
8-byte-aligned payload regions. It BUG-checks non-free state, no outstanding
transaction, payload not exceeding buffer size, and buffer data within the
allocator interval. Async transactions refund `size + sizeof(binder_buffer)`
to `free_async_space` before page accounting.

It frees only fully covered pages in `[PAGE_ALIGN(data),
floor_page(data+buffer_size))`, then erases the buffer from the allocated RB
tree and marks it free. Coalescing is ordered next-neighbor first, then
previous-neighbor: erase that neighbor from the free-size tree, call
`binder_delete_free_buffer` on the adjacent metadata, then insert the final
surviving buffer into the size-ordered free tree. The delete helper preserves
a page if it is shared with the previous or next buffer or if the buffer start
is page-aligned; otherwise it calls `binder_update_page_range(alloc, 0,
page_start, page_start+PAGE_SIZE)` before unlinking and freeing the metadata.
This matches the active source's free accounting, page-range, RB-tree and list
ordering at the bounded CFG level. The listing also confirms that these paths
use buffer data as user-VA address arithmetic, not as a kernel dereference.
Generated-instruction parity remains open.

`binder_alloc_prepare_to_free` at `0xffffff8008ec9e7c` has ABI
`x0=alloc`, `x1=user_ptr`; it holds `alloc->mutex` while searching the root at
`alloc+0x50`, comparing the user pointer against `binder_buffer.data` at
`buffer+0x58` (the factory's user-VA base means the conversion delta is zero).
The Image follows the left child when `data > user_ptr`, the right child when
`data < user_ptr`, and accepts only exact equality. A free-state bit on a node
triggers the invariant trap. For an exact live-buffer match, missing
`allow_user_free` returns `ERR_PTR(-EPERM)`; otherwise the function clears
that one permission bit and returns the buffer. A miss returns NULL. The
active source has the same lock/search/permission state transition. The
bounded function listing is
`binder-allocator-prepare-free-stock-disassembly-20261203.s` (SHA-256
`a7bc1e2dd0b586f967c78c9173b06f1528a92c3b8461ea2f306faaef9dbe13b9`). The
allocator listing
shows mmap deriving the buffer size from the VMA endpoints, storing the VMA
start as the buffer base, and allocating per-page metadata; no vmalloc range
creation is present in the bounded handler body. The lifecycle symbol map and
bounded listing now cover `binder_alloc_deferred_release`,
`binder_alloc_free_page`, `binder_update_page_range`, `binder_shrink_count`,
and `binder_shrink_scan`; their principal page/LRU order is reflected in the
candidate. Allocation/map failure unwind and page-range trace sites,
arguments, ordering, and raw event layouts are compared as described above.
Remaining items include generated-instruction parity for mmap, config-dependent
tracepoint registration, and other allocator entry points.

The caller `binder_transaction` at `0xffffff8008ec23cc` confirms the full
`binder_alloc_new_buf` ABI at its call site `0xffffff8008ec337c`: `x0` is
`target_proc->alloc`; `x1/x2` are the two sizes loaded from the transaction;
`x3` is extra space; `w4` is the async flag; `w5` is loaded from current's
`task_struct` at `+0x5b4` (the factory tgid field). In the callee, the saved
sixth argument is written to `binder_buffer+0x60`. The active candidate had
only five arguments and no tail PID field. Restored the sixth `pid_t` argument,
appended `pid` after the data pointer in `struct binder_buffer`, and pass
`current->tgid` from the caller. The caller still assigns `debug_id` and
transaction/node pointers separately, matching the observed division of work.
The Image also requests a `0x68`-byte allocation for split buffer metadata at
`0xffffff8008eca38c`; the reconstructed layout now has that exact size:
`data` at `+0x58`, tgid at `+0x60`, end at `+0x64`, rounded to `0x68` by
alignment. The caller sets the debug-id bits in the flags word at `+0x28`, and
stores transaction/target-node pointers at `+0x30`/`+0x38`.

### Binder core still dereferences factory user-VA buffers

Factory `binder_transaction_buffer_release` starts at
`0xffffff8008ec1a6c`. Its callsites at `0xffffff8008ec1c54`, `...1c98`,
`...201c`, `...2060`, and `...21bc` call
`binder_alloc_do_buffer_copy(alloc, direction=0, buffer, offset, stack_dst,
size)` before examining offset values/object fields. For example, `...1c54`
copies 8 bytes to `sp+0x40`; `...1c98` copies up to `0x28` bytes to a stack
temporary; `...21bc` copies 4 bytes to a stack local. These observed callsites
establish that the factory core reads the user-VA-backed transaction buffer
through allocator helpers and temporary kernel storage.

`binder_transaction_buffer_release` now reads offsets, complete typed objects,
FDA parents, and FD-array elements through allocator copy helpers. The
transaction parser now reads offsets/objects through those helpers, uses
stack-local typed objects for translation, and writes translated objects
through `binder_alloc_copy_to_buffer`. `binder_validate_ptr` and
`binder_validate_fixup` now resolve object/parent chains through the helpers;
FD-array payload translation and pointer parent-fixup writes do likewise.
Transaction input data, offsets, and SG payloads use the allocator user-copy
helper. The remaining `buffer->data` references in Binder core are address
arithmetic for layout/user-address derivation, release boundaries, and
diagnostics rather than direct payload dereferences. The allocator's mmap/page
lifetime model is still not factory-equivalent, so these callsite conversions
alone do not close Binder parity.

### Candidate helper restoration pass

The candidate now has `binder_alloc_copy_user_to_buffer`,
`binder_alloc_copy_to_buffer`, `binder_alloc_copy_from_buffer`, and their
page-fragment implementation in `binder_alloc.c`. They resolve each offset
through `alloc->pages[index].page_ptr` and `page_to_virt()`, apply the observed
range/alignment/state checks, split at page boundaries, use `copy_from_user`
for user input, and use `memcpy` for kernel copies. `binder_transaction` now
uses the user-copy helper for its main data, offsets, and scatter/gather user
payloads. This makes the copy path work over the current backing page array and
provides the allocator API needed for the factory VMA model. Validation,
translation, release, and fixup paths now stage data in local objects and use
allocator helpers. It does **not** yet switch mmap/page lifetime to the factory
model. No build or runtime validation has been performed.

Changes made to `drivers/android/binder_alloc.h`, `binder_alloc.c`, and
`binder.c` restore observed field offsets and the sixth argument, but they do
not yet restore the factory page backing/copy architecture. They have not been
compiled or run. The full allocator audit remains open.

## Reproduction data

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Captured config: `build/stock-config-audit/.config`.
- Initcall descriptor index: `analysis/vendor-artifacts/bl8000/early-boot/initcall-descriptor-callbacks-20261201.md`, row at `0x01cb9728`.
- Active defconfig SHA-256: `8a8b52fbfa8ff786305aa2309df3d50da13d7d82657ccb4df9ec3fbb2e5d822c`.
- Active resolved BinderFS config SHA-256: `41c91afc7fe351c26697185f8a1f77d23999e4d9cb0cb79c2f70966a74ef56ed`; `ANDROID_BINDER_IPC=y`, `ANDROID_BINDERFS=y`, and exact Binder devices string resolved.
- Active `drivers/android/binder.c` SHA-256 after tgid, allocator copy-helper callsites, stack-local transaction object parsing, copy-based parent validation/fixup, and buffer-release/FD-array conversion: `28b0081c171ac01ea47316a32cba84c0c1f664459086b00090f2e1e5b130ffec`.
- Active Binder UAPI SHA-256 after restored ioctl 12/13: `e25f873c19e37b614fe9aed8530d01b7898abd1ced0ab743c0643992b56fa6d7`.
- Active LSM Binder credential-hook SHA-256s: `include/linux/security.h` `9e387c35fa7b9d3560e91f031f87aea73d741befe5980a711fea03b89aa759c7`; `include/linux/lsm_hooks.h` `e450c63a099eb11bf5f3988dfdc9618e9d895f8a30c4a3b2bc5cf3a30dfa791d`; `security/security.c` `b5957f2dc681db08e4255c25191f1bdb8ce8643ee331568ee6562230c576e6b8`; `security/selinux/hooks.c` `c0a60a4883491b7dfa2d6f58ac62aa5fde105aac58e3a66a192ac2c95d9d8e6f`.
- Active `drivers/android/binderfs.c` SHA-256: `f8923a5ef4a84cf46d51ca588f07e6bd4036d4d06a8ebf9ff29c91aed5c8c2f1`.
- Active `drivers/android/binder_internal.h` SHA-256: `19b6d552092a3b1393a682d43112b39ce4fee74f7d4c95cd2143698f4a9818fc`.
- Active `include/uapi/linux/android/binderfs.h` SHA-256 after the Image-derived 32-bit major/minor correction: `dbc303f85216aa386e486a9a138cb108fccceca3f30c65acc8027cd623575d78`.
- Active `drivers/android/binder_alloc.h` SHA-256 after VA-delta, tail-PID and copy-helper API corrections: `4e172567902724dc2d549f982b9b8d914306e56ff6ab412e61a684332a7044e7`.
- Active `drivers/android/binder_alloc.c` SHA-256 after VA-delta, allocator ABI, page-copy-helper and factory VMA/page-lifetime mapping corrections, reverse-unwind parity, and the shrinker callback's four Image-observed tracepoints: `82c1136042d12686cb09be77ba58753bb874f50b69039bb98eb22503a2c37db5`.
- Factory allocator lifecycle KALLSYMS map SHA-256: `2f8a7499f82047ac4a5674be1bb276cbad806fa42a7308de2fa4edb94f1355fe`.
- Factory deferred-release/shrinker/page-range listing SHA-256: `872b1397e93a53c3d2b85f8f24049db81cacf60e6780fede63af44bd01d74723`.
- Bounded BinderFS Image disassembly SHA-256: `79396b7dc80145467b9ab368fb547dc9b77416f81f6f14cc6651183eb115e2d1`.
- Binder open/release disassembly SHA-256: `1d6a00de997580b1e0f95e7f44ea89c4e293467fe319f7f9ff4d825b7dee7536`.
- Binder proc refcount/final-free disassembly SHA-256: `cee57cfb2e05b02342a06639cac8a177a37f343dc02cb667307f35849246722e`.
- Factory Binder ioctl dispatch listing SHA-256: `14e5f5b96272bbe6861d9f0ed9434adce7b1665c9c011e6fc092b23e229e841b`.
- Factory Binder context-manager helper listing SHA-256: `33b3e9be4c26a1fb15fae6cfbc0fc3ebc62b7af4a77b868b756ca303c5da0b92`.
- Factory Binder allocator core listing SHA-256: `282e4468cc5829446910305f652650efca50af327a59beac1c97fe738f12a67c`.
- Factory Binder allocator copy-helper listing SHA-256: `3c8dccd176547cb863c2f37cda4912ca33847f6fd557936b2d3b9a50859683e0`.
- Factory Binder allocator page-range listing SHA-256: `cc4b7498dac230985319438aa3a7ad371f31df01d900fa4e0581f630ea86912f`.
- Factory security context-manager wrapper listing SHA-256: `9bd60bb1028536589d3e0c43f0e2ddb4eb7c9a07e50b3da7e3ab5e947611522b`.
- Factory SELinux context-manager hook listing SHA-256: `100b6c19b602a9d3414bf43f6e9ab8dac126815f0c375b19c2f2ead2a0b96754`.
- `binderfs_evict_inode` Image evidence: inode `i_private` supplies `binder_device`; `clear_inode()` runs first; non-device inodes return; character-device eviction decrements `binderfs_info.device_count` at `+0x20`, frees the minor from the IDA using `device.miscdev.minor` at `+0x10`, then `refcount_dec_and_test(device.ref at +0xa0)` frees `device.context.name` at `+0x90` and the device on the last reference. This matches the active candidate's lifetime order. Bounded listing: `binderfs-functions-stock-disassembly-20261203.s`, entry `0xffffff8008eb6acc`.
- Exact BinderFS KALLSYMS range: `binderfs-image-symbol-range-20261203.txt`.

## Factory function-body extraction attempt

The first REA/Ghidra attempt opened the exact Image at the wrong base
`0xffffff8008000000`; none of its address-based output is usable as factory
code evidence. Import did not complete within the initial
330-second provider startup limit. After raising the next-startup limit to
900 seconds and confirming the first process had exited, the retry exceeded
the MCP client's 450-second call deadline before returning Evidence. No
decompiled body was produced. The Binder findings above instead come from
independently verified KALLSYMS addresses and bounded LLVM disassembly of the
raw Image using corrected base `0xffffff8008080000`; the failed Ghidra attempt
remains unusable. The active `binder_init()` C body remains a candidate source
description.

The boot audit remains open. No kernel objects, Image, boot image, or test
were built; no device or flash operation was performed.

### `binder_alloc_deferred_release` teardown comparison (2026-12-03)

Factory entry `binder_alloc_deferred_release` at `0xffffff8008ecac4c` takes
`x0=alloc`. The bounded Image CFG locks `alloc->mutex` and BUGs if the VMA
pointer at `alloc+0x20` is still set. It drains the allocated-buffer RB root
at `alloc+0x50`, BUG-checking each buffer's transaction pointer at `+0x20`
before calling the already audited locked free routine. It then removes and
frees buffer descriptors from the list head at `alloc+0x38`, warning when a
descriptor was not free and warning once if the list is unexpectedly still
nonempty after a deletion.

If the page array at `alloc+0x60` exists and `buffer_size` at `alloc+0x68` is
at least one page, the Image scans `buffer_size / PAGE_SIZE` entries. Each
entry has a `0x20` stride and `page_ptr` at `+0x10`. For non-NULL pages it
removes the entry from the global Binder LRU, optionally emits the
buffer-allocation debug record (base VA from `alloc+0x30`, page index and
active/on-LRU state), frees the physical page, and increments the page count.
It then frees the page array, unlocks the allocator, drops the retained mm
reference at `alloc+0x28` when non-NULL, and emits the close summary. The
active candidate follows this same ordering and uses the corresponding
fields and helpers. This is a bounded semantic CFG match; format-string and
compiler-level parity are not established. Listing:
`binder-allocator-lifecycle-stock-image-disassembly-20261204.s`, SHA-256
`872b1397e93a53c3d2b85f8f24049db81cacf60e6780fede63af44bd01d74723`.
