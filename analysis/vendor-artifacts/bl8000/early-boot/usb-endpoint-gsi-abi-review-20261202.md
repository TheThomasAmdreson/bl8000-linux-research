# USB endpoint layout and GSI callback ABI review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Evidence functions: `mtu3_gadget_setup`, VA `0xffffff8008ca986c`, and
`usb_gsi_ep_op`, VA `0xffffff8008cdb490` (Image offset `0x00c5b490`).
Listings: `mtu3-gadget-setup-stock-disassembly-20261202.s` and
`usb-gsi-ep-op-stock-disassembly-20261202.s`.

## `struct mtu3_ep` stride

The Image's endpoint initialization loop advances each `mtu3_ep` by `0xd8`
bytes (`num * 0xd8` before calling `mtu3_init_hw_ep`). Exact
`usb_func_ep_queue` reads the endpoint address byte at `ep+0x35`; this places
`usb_ep.address` after the preceding bitfields. The active header now has the
BL8000 endpoint-tail fields (`enum ep_type`, `ep_num`, `ep_intr_num`,
`endless`) after the two descriptor pointers. With the Image-derived
`address+0x35`, descriptors at `+0x38/+0x40`, and the tail occupying the final
eight bytes, `sizeof(struct usb_ep)` is `0x50`. The active `mtu3_ep` member
sequence then yields the Image's exact `0xd8` stride. Without these vendor
tail fields, the stride would be eight bytes short. This reconciles both the
direct address access and the endpoint-array step; other `usb_ep` field
offsets still need coverage from their own access sites.

## GSI callback

The Image's exported `usb_gsi_ep_op` wrapper performs these steps:

1. Reject a null endpoint, null `ep->ops`, or null callback with
   `-EOPNOTSUPP`.
2. Load the callback from `ep->ops+0x58`.
3. Run `__cfi_slowpath` with type ID `0x1928ac8ca2ca5be9`.
4. Call the callback with `(ep, request, operation)` and return its result.

The active `usb_ep_ops` structure ended at `fifo_flush` (`+0x50`) and lacked
the stock `gsi_ep_op` member at `+0x58`. Restored that callback slot, the
vendor GSI request/operation declarations, `usb_gsi_ep_op()` and its exact
null/error/dispatch behavior in active headers and `drivers/usb/gadget/udc/core.c`.
The Image KALLSYMS includes both `usb_gsi_ep_op` and `usb_func_ep_queue`,
confirming these vendor APIs are compiled into the factory kernel. Exact
`usb_func_ep_queue` body and the GSI request structure's field offsets remain
open.

No build/test was run. This closes the bounded endpoint-size and GSI dispatch
ABI slice only; it does not close all USB request/endpoint consumers or
whole-controller source parity.

## Primary reconstruction migration and offset correction (2026-12-02)

Rechecking `sources/linux-4.19.191-stock-reconstruction` found that the
endpoint-tail fields, `usb_gsi_ep_op` callback/API, and the vendor GSI/request
declarations were absent there, despite being present in the separate
`linux-4.19.191-kernel6` copy. Migrated the endpoint tail (`ep_type`, `ep_num`,
`ep_intr_num`, `endless`), callback slot, wrapper and donor GSI declarations
into the active reconstruction, and added the donor `usb_request.udc_priv`
field. The `usb_request.udc_priv` field is independently Image-confirmed by the `0x60` request size and MTU3 container offsets documented in `usb-request-mtu3-layout-review-20261202.md`. The GSI request member layout remains candidate-derived and Image-unverified.

Correction to the earlier endpoint-address inference: Image `usb_func_ep_queue`
does read a byte at `ep+0x35` in its debug-log branch. The current candidate
header's `usb_ep.address` is not established to occupy that byte by this
evidence; the source says `ep->address`, while the instruction gives only a
relative byte load. The exact member/structure interpretation is open and must
not be stated as proven. No compile or device operation was performed.
