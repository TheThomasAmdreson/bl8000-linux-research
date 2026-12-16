# FunctionFS mount/data lifecycle — stock Image review (2026-12-05)

## Scope and evidence

Compared the exact factory `vendor-4.19.Image` (SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`)
against `sources/linux-4.19.191-stock-reconstruction/drivers/usb/gadget/function/f_fs.c`.
The reviewed source block is byte-for-byte identical in the corresponding
`linux-4.19.191-kernel6` file; kernel6 is only a comparison copy, not the target
tree. Exact bounded disassembly is preserved in:

* `ffs-fs-mount-stock-disassembly-20261205.s`
* `ffs-fs-kill-sb-fill-stock-disassembly-20261205.s`

KALLSYMS gives `ffs_fs_mount` at `0xffffff8008cec020` (size `0x550`),
`ffs_fs_kill_sb` at `0xffffff8008cec570`, `ffs_data_put` at
`0xffffff8008cec5f4`, and `ffs_sb_fill` at `0xffffff8008cec68c`. The mount
body's final instruction is at `0xffffff8008cec56c`; its ordinary return is
at `0xffffff8008cec4a0`. The mount-nodev callback argument is the CFI entry
`0xffffff800925d7b4`, corresponding to the `ffs_sb_fill` body above.

## `ffs_fs_mount`: signature, options and defaults

Linux AArch64 call ABI at entry: `x0=t` (`struct file_system_type *`),
`w1=flags`, `x2=dev_name`, `x3=opts`. The function preserves `dev_name` in
`x21`, options in `x22`, and saves `t`/`flags` on its stack. The inlined
`ffs_fs_parse_opts` starts at the entry path `0xffffff8008cec06c` and ends by
joining the allocation path at `0xffffff8008cec260`.

The stack-initialized mount defaults agree with the source:

* file mode `S_IFREG|0600` (`0x8180`), global-root uid/gid;
* root mode `S_IFDIR|0500`;
* `no_disconnect=false`.

An absent/empty option string skips parsing. Otherwise the inlined parser
splits on comma and `=`, calls `kstrtoul(..., base=0, ...)`, and dispatches by
key length plus literal comparison. Supported keys and semantics match the
reconstruction: `mode` sets both modes (`value&0555` root and `value&0666`
file); `rmode` and `fmode` set them independently; `uid`/`gid` translate in
`current_user_ns()` and reject invalid mappings; `no_disconnect` stores
booleanized value. Missing `=`, invalid numeric value, unknown key, or invalid
uid/gid returns `-EINVAL`. The optimized switch uses a table at
`0xffffff8009b165c8`; the strings/masks in the branch bodies are consistent
with the source cases. This closes source-level option behavior, not a
byte-for-byte compiler reconstruction.

## Allocation, device acquisition and ownership transfer

After option parsing, the function allocates and initializes `ffs_data`,
copies file permissions and `no_disconnect`, duplicates `dev_name` with
`GFP_KERNEL`, and calls `ffs_acquire_dev(dev_name)`. A failed allocation or
name duplication returns `-ENOMEM`; failed acquire returns its error. The
pre-mount failure paths release the partially created `ffs_data` through
`ffs_data_put`; acquire failure does not call `ffs_release_dev`, since no
device handle was acquired.

On successful acquire, the returned handle is stored as `ffs->private_data`
and `data.ffs_data=ffs`. The call at `0xffffff8008cec4dc` invokes
`mount_nodev(t, flags, &data, ffs_sb_fill_cfi)`. The callback receives the
stack `data` record; successful `ffs_sb_fill` clears its `ffs_data` field to
NULL, explicitly transferring ownership to `sb->s_fs_info`. If mount fails
while `data.ffs_data` remains non-NULL, mount cleanup calls
`ffs_release_dev(data.ffs_data)` followed by `ffs_data_put(data.ffs_data)`.
If the callback already consumed the pointer, outer cleanup does not release
it a second time. This ownership sentinel and error split match the source.

## `ffs_sb_fill`: superblock and initial nodes

At entry, `x0=sb`, `x1=&ffs_sb_fill_data`, `w2=silent`. It gets `ffs` from
`data->ffs_data`, stores `ffs->sb=sb`, clears `data->ffs_data`, and publishes
`sb->s_fs_info=ffs`. It initializes page block size/shift, FunctionFS magic,
super operations (`simple_statfs`, `generic_delete_inode`) and 1 ns time
granularity, matching source.

It then creates the root inode/dentry from `data.root_mode` and
`data.perms.uid/gid`; creates the `ep0` regular file with `ffs_ep0_operations`
and `i_private=ffs`; returns `-ENOMEM` when root or ep0 creation fails.
The source helper `ffs_sb_create_file` uses `d_alloc_name`, creates an inode,
`dput`s the dentry on inode allocation failure, and finally `d_add`s it.
The exact Image call targets at `0xffffff800842ed30`, `0xffffff8008430698`,
`0xffffff800842eb4c`, and `0xffffff800842cac0` match these helper positions
from the active source/KALLSYMS map. The code at `0xffffff8008cec800` returns
`-ENOMEM` for either failed node creation.

## Unmount and close

`ffs_fs_kill_sb(sb)` first calls `kill_litter_super(sb)`. If `sb->s_fs_info`
is non-NULL, it calls `ffs_release_dev(ffs)` and then
`ffs_data_closed(ffs)` (`0xffffff8008cefa40`). `ffs_data_closed` is distinct
from `ffs_data_put`: it marks closure/wakes the lifecycle, after which refcount
release may eventually destroy data. The separate `ffs_data_put` body
(`0xffffff8008cec5f4..0xffffff8008cec68c`) checks the refcount at `ffs+0x58`;
only the final-reference branch calls `ffs_data_clear`, validates empty list
heads at `+0x80`, `+0x48`, `+0xa0`, then frees the allocated resources and
the `ffs_data` object. List invariant failure reaches `brk #0x800`.

## Audit result and remaining work

The factory Image and selected reconstruction agree at the mount lifecycle's
semantic level: options/defaults, device acquisition, error returns,
`mount_nodev` callback, ownership handoff, root/ep0 setup, release/close, and
final-reference cleanup. This is static control/data-flow agreement; it does
not establish that every option is used in the captured stock boot. The stock
capture does show mounts at `/dev/usb-ffs/adb`, `/dev/usb-ffs/mtp`, and
`/dev/usb-ffs/ptp`.

FunctionFS static audit remains open for rare allocation/unwind branches in
descriptor ingestion, exact runtime ConfigFS link composition at
`SET_CONFIGURATION`, and remaining USB/LK/watchdog handoff evidence. No
build, test, device command, boot or flash was performed.
