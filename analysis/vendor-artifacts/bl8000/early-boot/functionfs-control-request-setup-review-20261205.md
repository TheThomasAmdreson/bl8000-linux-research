# Factory FunctionFS setup-request callback — 2026-12-05

## Exact target

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
`ffs_func_setup` is at
`0xffffff8008cf1394..0xffffff8008cf153c` (size `0x1a8`); its CFI thunk is
`0xffffff800926730c`, instruction word `0x17ea2822` (direct branch to body).
Exact listing:
`ffs-func-setup-stock-disassembly-20261205.s`.

ABI: `(struct usb_function *f, const struct usb_ctrlrequest *creq)` arrives in
`x0,x1`; return is `w0`. The Image recovers `ffs_data` from the embedded
function (`f` contains `ffs_data` at `f-0x28`) and tests `FFS_ACTIVE` value 2
at `ffs+0x60`. Inactive instances return `-ENODEV` (`-19`). Source:
`drivers/usb/gadget/function/f_fs.c::ffs_func_setup()`.

## Recipient and index translation

- `USB_RECIP_INTERFACE` (masked recipient value 1): the Image reads low-byte
  `wIndex`, searches the signed interface-number map (skipping negative
  entries), and computes the virtual interface index. Missing mappings return
  `-EDOM` (`-33`). This agrees with the source's `u8` parameter to
  `ffs_func_revmap_intf`, despite the source expression initially decoding
  `wIndex` as 16-bit.
- `USB_RECIP_ENDPOINT` (recipient value 2): the Image masks `wIndex` to the
  USB endpoint-number nibble, reverse-maps it, and returns `-EDOM` on failure.
  If `FUNCTIONFS_VIRTUAL_ADDR` is set, it replaces the mapped index with
  `eps_addrmap[index]` (array base observed at `ffs+0x114`).
- Other recipients: with `FUNCTIONFS_ALL_CTRL_RECIP` set, the original
  16-bit `wIndex` is retained; otherwise return `-EOPNOTSUPP` (`-95`).

## Event publication and response

On success the Image takes `ffs->ev.waitq.lock` with IRQ save, copies the full
8-byte control request into `ffs->ev.setup` at `ffs+0x70`, replaces setup
`wIndex` with the translated value at `ffs+0x74`, and calls the inlined event
queue path for `FUNCTIONFS_SETUP`. The queue removes an older queued setup as
the source `__ffs_event_add()` specifies; if an eventfd is registered at
`ffs+0x168`, it signals it with value 1. The lock is then released.

The final return checks `wLength` at `creq+6`: zero returns
`USB_GADGET_DELAYED_STATUS` (`0x7fff`), nonzero returns 0. This agrees with
the active source and lets the FunctionFS userspace process answer through
EP0. The SETUP event and setup-state cancellation behavior are therefore part
of the same source-level chain as `ffs_ep0_write` and `ffs_func_setup`; this
does not prove a specific Android service consumed a request in the retained
factory capture.

No build, test, flash, boot, reboot, or device operation was performed.
