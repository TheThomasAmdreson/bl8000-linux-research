# MTU3 gadget registration setup comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Function: `mtu3_gadget_setup`, VA `0xffffff8008ca986c`, Image offset `0x00c2986c`, end `0xffffff8008ca9a53`  
Raw listing: `mtu3-gadget-setup-stock-disassembly-20261202.s`

The Image receives `x0=mtu`. It sets `mtu->g.ops` to the stock object
`mtu3_gadget_ops` at `0xffffff8009b147b0`; with the verified gadget offset
`mtu+0xa0`, this field is at `mtu+0xd8`. It copies `mtu->max_speed` from
`mtu+0x5a8` to `gadget.max_speed` at `mtu+0xfc`, sets gadget speed to
`USB_SPEED_UNKNOWN`, clears the observed gadget/MTU active and delayed-status
bits, sets gadget name to the Image string `mtu3`, and initializes
`gadget.ep_list` at `mtu+0xe8`.

The source's `mtu3_gadget_init_eps(mtu)` is inlined. It sets `ep0->maxpacket`
to 512 through `usb_ep_set_maxpacket_limit(ep0, 512)` at
`0xffffff8008cda068` and initializes endpoint-list links. For each hardware
endpoint from 1 through `num_eps-1`, it calls
`mtu3_init_hw_ep(mtu, in_ep, epnum, true)` and
`mtu3_init_hw_ep(mtu, out_ep, epnum, false)`; this matches the active
`mtu3_gadget_init_eps()` source loop and argument roles.

Finally, the Image calls CFI entry `usb_add_gadget_udc.cfi_jt` at
`0xffffff8009251558` with `x0=*(mtu+0x10)=mtu->dev` and
`x1=mtu+0xa0=&mtu->gadget`. This reaches `usb_add_gadget_udc()` and its
two-argument wrapper into `usb_add_gadget_udc_release(parent, gadget, NULL)`.
On failure, the function logs `failed to register udc` through `_dev_err`
(`0xffffff8008882708`) and returns the original error; otherwise it returns
zero. The caller therefore registers the UDC during `ssusb_gadget_init()`
and receives any generic core/pending-driver error without masking it.

The exact `mtu3_gadget_ops` object confirms `func_wakeup` at `+0x10` (NULL for
MTU3), followed by `set_selfpowered` at `+0x18`; populated callbacks include
`get_frame` `+0x00`, `wakeup` `+0x08`, `pullup` `+0x30`, `udc_start` `+0x48`,
and `udc_stop` `+0x50`. The trailing `udc_set_speed`, `match_ep`, and `restart`
slots are NULL. The exact `usb_gadget_func_wakeup` wrapper confirms the
`func_wakeup` prototype and invocation ABI. The active reconstruction header
now represents this layout. It had previously placed these four later
callbacks eight bytes too early, which would have broken generic UDC
dispatch even though their designated initializer names looked correct.

This closes the bounded MTU3 gadget-setup call boundary and exposes why the
vendor ABI slot is required. It does not close `ssusb_gadget_init()` resource
error paths or prove that role-switch code entered gadget mode in any given
boot. No build, test, boot, flash, or device operation was performed.

## 2026-12-13 endpoint initialization and maxpacket follow-up

The two `mtu3_gadget_setup()` loop calls to the static `init_hw_ep()` body at
`0xffffff8008caa254` were exported from the saved Ghidra project
read-only/no-analysis and compared with `mtu3_gadget.c:682–722`. EP0 and
non-EP0 field initialization, names, ops, endpoint-list operations and
capability flags match; exact body evidence and limits are in
`mtu3-init-hw-ep-image-source-review-20261213.md`.

The nested `usb_ep_set_maxpacket_limit()` call was resolved by factory
KALLSYMS to `0xffffff8008cda068`. Its Image writes the value into the adjacent
`maxpacket`/`maxpacket_limit` halfwords and then enters the tracepoint path;
this matches active `drivers/usb/gadget/udc/core.c:62–69`. Detailed body,
caller values and tracepoint/runtime limits are in
`usb-ep-set-maxpacket-limit-image-source-review-20261213.md`. No source
discrepancy or patch was found. This closes only these selected initialization
helpers; gadget binding/enumeration and complete MTU3 startup remain open.
