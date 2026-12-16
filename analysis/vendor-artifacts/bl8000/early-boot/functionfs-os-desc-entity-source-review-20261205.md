# Factory FunctionFS OS descriptor entity callback — 2026-12-05

## Exact target and callback

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The bounded body `__ffs_data_do_os_desc` is at
`0xffffff8008cee944..0xffffff8008ceea80` (size `0x13c`); its CFI thunk is
`0xffffff8009258a34`, whose direct branch word `0x17ea57c4` reaches the body.
Raw Image listing: `ffs-user-os-desc-entity-stock-disassembly-20261205.s`.

The callback ABI is `(enum ffs_os_desc_type type, struct usb_os_desc_header *h,
void *data, unsigned len, void *priv)` in `w0,x1,x2,w3,x4`; it returns `int`
in `w0`. `priv` is `struct ffs_data *`. Source: active reconstruction
`drivers/usb/gadget/function/f_fs.c`, `__ffs_data_do_os_desc()`.

## Reconciled behavior

- Type 1 (`FFS_OS_DESC_EXT_COMPAT`): require `len >= 24`, validate
  `bFirstInterfaceNumber < ffs->interfaces_count`, force `Reserved1` to 1 if
  needed (with the source debug message), require all six `Reserved2` bytes
  zero, then return 24. Invalid data returns `-EINVAL` (`-22`).
- Type 2 (`FFS_OS_DESC_EXT_PROP`): require `len >= 10` and
  `h->interface < interfaces_count`; read `dwPropertyDataType` and accept
  values 1 through 7; read `wPropertyNameLength`; require the effective size
  to be at least `14 + pnl`; read `dwPropertyDataLength` at `data + 10 + pnl`;
  require effective size exactly `14 + pnl + pdl`. On success increment
  `ms_os_descs_ext_prop_count`, add `pnl * 2` to
  `ms_os_descs_ext_prop_name_len`, add `pdl` to
  `ms_os_descs_ext_prop_data_len`, and return effective size.
- Other types return `-EINVAL`.

## Important width behavior, confirmed rather than a mismatch

The source declares local `u8 length`, then assigns the 32-bit little-endian
`d->dwSize` to it. The Image correspondingly uses `ldrb w0, [x2]` at
`0xffffff8008cee9f0`, rather than loading all four `dwSize` bytes. All later
size comparisons and the return use this low byte. Thus the active source and
Image agree, including truncation modulo 256; the apparent discrepancy with a
full 32-bit size check was false. This is a source quirk to preserve when
reconstructing this callback. The property type and property data length remain
full 32-bit reads. Source structure declaration is
`include/uapi/linux/usb/functionfs.h:81-85`.

Assembly also confirms property counters at `ffs+0xec`, `ffs+0xf0`, and
`ffs+0xf4`; the Image adds twice the 16-bit name length and the full 32-bit
data length. Compatibility descriptor writes `Reserved1` at byte offset 1.

This closes only this entity callback. The caller's full descriptor-stream
walk/transaction, FunctionFS mount/data lifecycle, and factory active ConfigFS
function set remain open. No build, test, flash, boot, reboot, or device
operation was performed.
