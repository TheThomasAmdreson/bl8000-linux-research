# USB request / MTU3 request layout review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Function: `mtu3_gadget_queue`, VA `0xffffff8008caaab8`, Image offset
`0x00c2aab8`. Evidence listing:
`mtu3-gadget-queue-stock-disassembly-20261202.s`.

## Direct offsets

The Image treats `x1` as `struct usb_request *` and accesses:

| Expression in `mtu3_gadget_queue` | Stock offset | Interpretation |
|---|---:|---|
| `ldr x8, [x1]` | `+0x00` | `request.buf` |
| `ldr w3, [x1,#8]` | `+0x08` | `request.length` |
| `add x24, x1, #0x60` | `+0x60` | embedded `mtu3_request.list` |
| `ldr x8, [x1,#0x70]` | `+0x70` | embedded `mtu3_request.mep` |
| `str x21, [x1,#0x78]` | `+0x78` | embedded `mtu3_request.mtu` |
| `str x8, [x1,#0x50]` | `+0x50` | `request.status` |

Because `struct mtu3_request` begins with `struct usb_request`, the list at
`+0x60` proves `sizeof(struct usb_request)==0x60` for this build. The next
`mtu3_request` members then land at `mep+0x70` and `mtu+0x78`, as observed.
The active upstream definition ended after `actual` and rounded to `0x58`;
the BL8000 header has an additional `unsigned int udc_priv` after `actual`,
which fills the final word and rounds the request to `0x60`. Restored that
member in active `include/linux/usb/gadget.h`.

This fixes both the request allocation layout and the MTU3 request/list
container offsets; it is not merely an unused trailing ABI field. No
build/test was run. Full request allocator and all controller-specific
request paths still require instruction-level parity review.
