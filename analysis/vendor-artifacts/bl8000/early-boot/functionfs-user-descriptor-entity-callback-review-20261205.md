# Factory FunctionFS user-descriptor entity callback — 2026-12-05

## Exact target and CFI

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
KALLSYMS names `__ffs_data_do_entity` at
`0xffffff8008cee894` (Image offset `0xc6e894`); its next function starts at
`0xffffff8008cee944`, giving a bounded size of `0xb0`. The callback CFI thunk
at `0xffffff80092554a4` starts with direct AArch64 branch word `0x17ea64fc`
to that function. Raw exact-Image listing:
`ffs-data-do-entity-stock-disassembly-20261205.s`.

## Reconciled logic

The callback receives `(type, valuep, desc, helper)` in `w0, x1, x2, x3` and
returns an integer in `w0`, matching active `f_fs.c:2105`.

- `FFS_DESCRIPTOR` and unknown/default entity values return zero without
  changing helper state.
- `FFS_INTERFACE` updates `helper->interfaces_count` to
  `*valuep + 1` when the descriptor index is at least the previous maximum.
- `FFS_STRING` raises `helper->ffs->strings_count` to the largest referenced
  one-based string index; index zero remains reserved for the language table.
- `FFS_ENDPOINT` increments the endpoint count, rejects count 31 or greater
  with `-EINVAL`, and either records the first-speed address in
  `eps_addrmap[count]` or rejects a later-speed address mismatch with
  `-EINVAL`. The exact Image loads `eps_addrmap` from `ffs+0x114`, then indexes
  by the incremented count, so the first endpoint occupies entry 1. Its
  `cmp #0x1e`/unsigned `b.hi` check corresponds to the source condition
  `count >= FFS_MAX_EPS_COUNT` where the configured limit is 31.

All three state-changing cases and their exits agree with active
`drivers/usb/gadget/function/f_fs.c`. This callback is the entity-count/address
validation part of parsing userspace-written descriptors; it does not close
the inlined `ffs_do_descs()`/`ffs_do_single_desc()` byte-walk in its caller,
the full `__ffs_data_got_descs()` transaction, or the mount/data lifecycle.
No compiler-byte parity or runtime descriptor-write claim is made. No build,
test, flash, boot, reboot, or device operation was performed.
