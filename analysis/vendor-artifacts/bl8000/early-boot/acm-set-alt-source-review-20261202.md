# ConfigFS ACM `acm_set_alt()` source comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Function: `acm_set_alt`, VA `0xffffff8008121ec0`, Image offset `0x00a1ec0`  
Next KALLSYMS function: `acm_setup`, VA `0xffffff8008122018`  
Raw listing: `acm-set-alt-stock-disassembly-20261202.s`

This is the ordinary ConfigFS ACM function used by the #103 candidate route;
it is distinct from FASTMETA's Android wrapper callbacks.

## ABI and object fields

The callback ABI is `int acm_set_alt(struct usb_function *f,
unsigned intf, unsigned alt)`, with `f` in `x0`, interface ID in `w1`, and alt
in `w2`. The body does not inspect `alt`, matching the source comment that
only alternate setting zero is expected. Image field accesses identify
`ctrl_id=f_acm+0x120`, `data_id=+0x121`, `port_num=+0x122`, notification
endpoint `+0x128`, bulk IN endpoint `+0xf0`, and bulk OUT endpoint `+0xf8`.
The embedded `gserial` starts at the function object address used by these
callbacks.

## Branch comparison

- Control interface: exact ID match calls `usb_ep_disable(notify)`. If
  `notify->desc` at endpoint offset `+0x38` is NULL, it calls
  `config_ep_by_speed(gadget, f, notify)`; a nonzero result returns
  `-EINVAL`. It then calls `usb_ep_enable(notify)` and ignores that helper's
  return value, as the source does.
- Data interface: if `notify->enabled` (endpoint byte `+0x2d`) is set, it
  optionally emits the dynamic-debug reset message and calls
  `gserial_disconnect(&acm->port)`. If either bulk endpoint descriptor at
  `+0x38` is NULL, it configures IN then OUT with `config_ep_by_speed()`. If
  either call fails, it clears both descriptor pointers and returns
  `-EINVAL`. Otherwise it calls `gserial_connect(&acm->port, port_num)`.
- Any interface ID other than `ctrl_id` or `data_id` returns `-EINVAL`.
  Successful control/data paths return zero.

Direct helper call VAs resolve by exact factory KALLSYMS to
`usb_ep_disable` (`0xffffff8008cda318`), `config_ep_by_speed`
(`0xffffff8008cd05e4`), `usb_ep_enable` (`0xffffff8008cda17c`),
`gserial_disconnect` (`0xffffff8008cdf03c`), and `gserial_connect`
(`0xffffff8008cdeb50`). The `config_ep_by_speed` ABI is `(gadget, f, ep)`;
gserial connect receives `(&acm->port, port_num)`.

## Generic speed selection and UDC callback bridge

The generic helpers between ACM and the MTU3 callback were checked against
the same Image:

- `config_ep_by_speed_and_alt` is at `0xffffff8008cd02e8`; wrapper
  `config_ep_by_speed` is at `0xffffff8008cd05e4`. The helper rejects NULL
  inputs, chooses SSP/SS/HS/FS descriptor arrays from `gadget->speed` and
  speed capability, locates alternate setting 0 and the endpoint matching
  `_ep->address`, then stores the selected descriptor and maxpacket. For
  SuperSpeed it finds the following companion descriptor and sets
  `comp_desc`, `maxburst`, and isochronous `mult`; High Speed periodic
  endpoints derive mult from `wMaxPacketSize`. This matches
  `composite.c::config_ep_by_speed_and_alt()`. Raw listing:
  `config-ep-by-speed-stock-disassembly-20261202.s`.
- `usb_ep_enable` is at `0xffffff8008cda17c`. If the endpoint is already
  enabled it returns success through the trace path. Otherwise it rejects a
  descriptor with zero maxpacket, dispatches the first slot of `ep->ops`
  through CFI, sets `ep->enabled` only on callback success, emits
  `trace_usb_ep_enable(ep, ret)`, and returns the callback result. For MTU3
  the allowed callback is `mtu3_gadget_ep_enable` at
  `0xffffff8008caa3d4`, with CFI jump-table entry
  `0xffffff8009253f84` and type suffix
  `e942fe1a0e92e78cee604e2c023d008d`; this matches the endpoint callback
  table and prototype in the reconstruction. Raw listing:
  `usb-ep-enable-stock-disassembly-20261202.s`.

This joins the stock ACM control/data interface handling to endpoint
descriptor selection and the MTU3 hardware configuration path reviewed in
`mtu3-gadget-ep-enable-source-review-20261202.md`. The #103 pstore's
high-speed configuration message belongs to its separate candidate runtime;
it does not supply the exact factory descriptor values or prove this same
composition was selected by stock userspace.

No branch, field offset, error value, endpoint ordering, or return mismatch
was found against active `function/f_acm.c`. This closes only `acm_set_alt()`;
it does not prove the candidate's whole ACM object is byte-equivalent to the
factory Image or establish #103's later reset cause.

No build, test, boot, flash, or device operation was performed.
