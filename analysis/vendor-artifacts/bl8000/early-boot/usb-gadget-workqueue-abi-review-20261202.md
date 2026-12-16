# MTU3 USB gadget and workqueue ABI review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Function evidence: `mtu3_gadget_setup`, VA `0xffffff8008ca986c`; raw listing
`mtu3-gadget-setup-stock-disassembly-20261202.s`.

## Offsets read directly from the Image

`mtu3_gadget_setup` receives `struct mtu3 *` in `x0`. The Image writes the
`usb_gadget_ops *` at `mtu+0xd8`; the same function passes `mtu+0xa0` as the
embedded gadget to `usb_add_gadget_udc`. Therefore:

| Member | Image offset from `struct mtu3` | Offset from embedded gadget |
|---|---:|---:|
| `g` | `0xa0` | `0x00` |
| `g.ops` | `0xd8` | `0x38` |
| `g.max_speed` | `0xfc` | `0x5c` |
| `g.speed` | `0x100` | `0x60` |
| `g.name` | `0x108` | `0x68` |
| `g.ep_list` | `0xe8` | `0x48` |

The `usb_gadget_ops` object at VA `0xffffff8009b147b0` has a NULL pointer at
slot `+0x10`, followed by `set_selfpowered` at `+0x18`. The generic UDC bind
listing independently reads `udc_start`, `udc_stop`, and `udc_set_speed` at
`+0x48`, `+0x50`, and `+0x58`.

The exact 14-slot table contents through `+0x68` are:

| Offset | Callback | Image pointer |
|---:|---|---:|
| `+0x00` | `get_frame` | `0xffffff800926384c` |
| `+0x08` | `wakeup` | `0xffffff8009263850` |
| `+0x10` | `func_wakeup` | NULL |
| `+0x18` | `set_selfpowered` | `0xffffff80092616ac` |
| `+0x20` | `vbus_session` | NULL |
| `+0x28` | `vbus_draw` | NULL |
| `+0x30` | `pullup` | `0xffffff80092616a8` |
| `+0x38` | `ioctl` | NULL |
| `+0x40` | `get_config_params` | NULL |
| `+0x48` | `udc_start` | `0xffffff800925564c` |
| `+0x50` | `udc_stop` | `0xffffff800926382c` |
| `+0x58` | `udc_set_speed` | NULL |
| `+0x60` | `match_ep` | NULL |
| `+0x68` | `restart` | NULL |

The active header now includes the final `restart` callback slot as well.
The offset and NULL value are directly read from the table; the callback
prototype is preserved from the BL8000 vendor header because this controller
does not populate or invoke it in the inspected stock path.

The exact Image body of `usb_gadget_func_wakeup` at VA
`0xffffff8008cdb500` checks gadget speed at `gadget+0x58`, loads `ops` at
`gadget+0x38`, then loads the callback at `ops+0x10` and invokes it with the
gadget and interface ID arguments. This confirms the slot's name, prototype,
and call convention; the slot is NULL in the MTU3 ops table, so the wrapper
returns `-EOPNOTSUPP` for this controller. The active header now uses the
recovered `func_wakeup` prototype instead of a neutral placeholder. Its raw
listing is `usb-gadget-func-wakeup-stock-disassembly-20261202.s`.

Other direct offsets in the Image place `gadget_driver` at `mtu+0x508`,
`max_speed` at `mtu+0x5a8`, and the halfword containing MTU3 state flags at
`mtu+0x5ac`. Since `g` starts at `mtu+0xa0`, the next `mtu3` member begins
`0x468` bytes after `g`.

## Reconstruction correction

With `CONFIG_LOCKDEP` disabled in the candidate configuration, the active
upstream `work_struct` fields occupy `0x20` bytes. The Image's gadget offsets
require a `0x30`-byte work member: `work` ends at gadget `+0x30`, `udc` is at
`+0x30`, and `ops` is at `+0x38`. Added the two 8-byte Android KABI reserves
at the end of active `struct work_struct` and included `android_kabi.h`.
This reproduces the 16-byte size increase present in the BL8000 donor header
without changing the offsets of `data`, `entry`, or `func`.

Restored active `struct usb_gadget_ops` with the recovered
`func_wakeup(struct usb_gadget *, int)` member between `wakeup` and
`set_selfpowered`. The Image's MTU3 ops table leaves this callback NULL, but
its slot still shifts later callbacks to the stock offsets listed above.

The next-member offset exposed a second missed ABI delta: active
`struct usb_gadget` lacked the stock `remote_wakeup` bit and four trailing
KABI reserves. Restored the bit and four 8-byte reserves. The bit shares the
existing bitfield storage unit; the reserves add the missing 32 bytes to
`sizeof(struct usb_gadget)`, bringing the expected next-member boundary to
`mtu+0x508`. The embedded `struct device` already contains the eight stock
reserves and has matching member order in active source.

The earlier `udc-bind-to-driver-source-review-20261202.md` and
`mtu3-gadget-setup-source-review-20261202.md` said the active header already
contained the `+0x10` slot. That statement did not match the header on disk at
the start of this continuation. It is now restored with its recovered
prototype; those earlier statements should be read as documenting the
intended ABI, not as proof that the edit had persisted.

This reconciles the audited local `work_struct`, gadget ops, embedded device,
and `mtu3` next-member offsets against the Image. It does not establish every
member offset or full translation-unit compiler parity. Candidate KABI
reserves in unrelated headers are not inferred from donor presence alone.
Static analysis only; no build, test, boot, flash, or device operation was
performed.
