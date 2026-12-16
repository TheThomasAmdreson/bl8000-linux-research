# Factory FunctionFS bind prologue source review — 2026-12-05

## Evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The callback body is `ffs_func_bind` at
`0xffffff8008cefbe8..0xffffff8008cf0e30`; complete bounded raw listing is
`functionfs-stock-disassembly-20261205.s`, with exact symbols in
`functionfs-stock-kallsyms-20261205.txt`. In this compiler build,
`ffs_do_functionfs_bind()` and `functionfs_bind()` are inlined into the
callback before the large descriptor-building `_ffs_func_bind()` body.

## Reconstructed prologue flow

`ffs_func_bind(c, f)` receives config in `x0`, `usb_function` in `x1`. The
Image derives `f_fs_opts` from `f->fi` (`[f+0xd8]`) and the containing
`ffs_function` by subtracting `0x38` from `f`. Its early flow agrees with the
active `f_fs.c`:

1. Read `no_configfs` from the options. For ConfigFS mode, call `mutex_lock`
   before reading `dev->desc_ready` and `dev->ffs_data`; legacy mode skips this
   lock. Store the data pointer in `func->ffs`, then conditionally unlock.
   Missing ready descriptors return `-ENODEV`.
2. Save the configuration and its gadget in `func->conf` / `func->gadget`.
3. If this is the first configfs function instance reference, require FFS state
   `FFS_ACTIVE` (value 2), then atomically set `FFS_FL_BOUND` (bit 1). A
   non-active state or preexisting bound bit follows `-EBADFD` (`-77`).
4. Allocate USB string IDs with `usb_string_ids_n(cdev, ffs->strings_count)`.
   On success, allocate the ep0 request with `usb_ep_alloc_request(gadget->ep0,
   GFP_KERNEL)`. The Image immediate `0x006000c0` is the active tree's
   `GFP_KERNEL` bit mask. A null request returns `-ENOMEM`.
5. Store the exact CFI thunk for `ffs_ep0_complete` into `ep0req->complete`,
   put `ffs` in `ep0req->context`, assign consecutive IDs to the FunctionFS
   string tables, save `cdev->gadget` in `ffs->gadget`, and increment the FFS
   data reference. These operations match `functionfs_bind()`.
6. Increment `ffs_opts->refcnt`, set `func->function.strings` to
   `ffs->stringtabs`, then proceed into the inlined descriptor bind body.
   Existing nonzero `refcnt` skips the first-bind initialization but still
   increments the per-instance reference as active source does.

These points are visible in the exact listing around `0xffffff8008cefc14` to
`0xffffff8008cefd0c`; the bound-state error continuation begins at
`0xffffff8008cf0430`, and successful setup joins descriptor processing near
`0xffffff8008cefcfc`. The ep0 callback thunk and its direct target are also
present in the factory KALLSYMS list: thunk `0xffffff8009261fc0` contains
AArch64 `B` word `0x17ea3df3` to `ffs_ep0_complete` at
`0xffffff8008cf178c`. No runtime claim is made from the pointer alone.

## Conclusion and limits

This closes the bind prologue through first-time FunctionFS gadget binding at
the semantic control-flow level: ConfigFS-vs-legacy mutex gate, descriptor
readiness, `FFS_ACTIVE`/bound checks, USB string-ID request, ep0 allocation and
callback/context setup, gadget pointer/reference setup, and options refcount
handling agree with active source. It does not close the remainder of
`_ffs_func_bind()` descriptor/VLA layout, `ffs_do_descs()` traversal/error
cleanup, per-configuration refcount unwind, or `functionfs_unbind()`/mount/data
lifecycle. The individual descriptor callbacks are reconciled separately in
`functionfs-descriptor-callback-source-reconciliation-20261205.md`. The Ghidra
exact-function request timed out; these comparisons use exact Image
disassembly and do not claim compiler-level parity. No build, test, flash,
boot, reboot, or device operation was performed.
