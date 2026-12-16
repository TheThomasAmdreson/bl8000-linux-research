# MTU3 gadget endpoint set-wedge review

## Evidence and symbol map

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `mtu3_gadget_ep_set_wedge`: VA `0xffffff8008cab1d8`, Image offset
  `0xc2b1d8`; next symbol `mtu3_gpd_ring_alloc` at `0xffffff8008cab200`.
- ABI: `x0=usb_ep *`; no second argument.
- Delegated generic helper: `usb_ep_set_halt` at
  `0xffffff8008cdaa74` (Image offset `0xc5aa74`), next
  `usb_ep_clear_halt` at `0xffffff8008cdabdc`.
- Active source: `drivers/usb/mtu3/mtu3_gadget.c`; generic helper source is
  `drivers/usb/gadget/udc/core.c`.
- Raw function SHA-256:
  `b4b2745ea803959fc0c7f793c9264fcdce7648911c1eaf017b369b7187af1713`.

## Exact bounded behavior

The Image's complete 40-byte function is:

1. If `ep == NULL`, return `-EINVAL` without writing endpoint state or
   calling the generic helper.
2. Store byte value 1 at `ep + 0xd4`, the already-confirmed MTU3
   `wedged` field.
3. Call `usb_ep_set_halt(ep)` and return its result.

Active source matches this sequence: `mep = to_mtu3_ep(ep)`; NULL guard;
`mep->wedged = 1`; `return usb_ep_set_halt(ep)`. The generic 4.19 helper
dispatches `ep->ops->set_halt(ep, 1)`, emits `trace_usb_ep_set_halt(ep, ret)`,
and returns the callback result. The factory callback table maps `set_halt` to
`mtu3_gadget_ep_set_halt`; its Image/source slice is documented in
`mtu3-dequeue-set-halt-trace-source-review-20261205.md`.

No discrepancy or source edit was needed for `set_wedge`. This is a bounded
callback closure only; it does not prove a USB host issued SET_FEATURE,
compiler parity, or full MTU3/boot closure. No build, test, device operation,
boot, reboot, or flash was performed.
