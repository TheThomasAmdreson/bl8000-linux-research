# MTU3 EP0 standard-request cases: instruction/source comparison

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Standard dispatcher is in `mtu3_ep0_isr` at Image offsets
  `0xc27fb0..0xc28018`; case bodies and shared exits are in the bounded
  `0xc28230..0xc28398` and `0xc28644..0xc28684` slices.
- Listing: `mtu3-ep0-standard-request-cases-stock-disassembly-20261203.s`.
- Exact symbol extract: `mtu3-ep0-standard-request-symbols-20261203.txt`.
- Candidate: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_gadget_ep0.c`.

## Cases checked

The switch uses `setup.bRequest` at stack `sp+9`, limits the table index to
`0x31`, and dispatches through a byte-offset table. The special table entry
for `SET_ISOCH_DELAY` (`0x31`) branches into the common local-handled path
with `handled=1`; class/vendor requests bypass this standard-request switch,
and unknown standard requests leave `handled=0` for delegation.

- **SET_ADDRESS (`0x05`)**: masks `wValue` to 7 bits and stores it at
  `mtu+0x5ae`; reads/W1C-order-preserves the device configuration word and
  inserts the address at bits 30:24; then calls exact `usb_gadget_set_state`
  with ADDRESS (6) for nonzero and DEFAULT (5) for zero. It returns handled
  (`1`). This matches the active source.
- **SET_CONFIGURATION (`0x09`)**: state ADDRESS (6) becomes CONFIGURED (7).
  If already CONFIGURED (7), only `wValue==0` changes it back to ADDRESS (6).
  Other states do not change. The case returns `0` so the installed gadget
  setup callback still receives the request, matching source.
- **SET_SEL (`0x30`)**: requires `wLength==6`; otherwise logs and returns
  `-EINVAL`. It initializes the embedded EP0 request with length 6, buffer
  `mtu+0x5a0`, endpoint EP0 and the CFI-checked
  `ep0_set_sel_complete` callback, then calls exact `ep0_queue` at VA
  `0xffffff8008ca8fbc`. A negative queue result propagates; nonnegative
  result becomes handled (`1`). This matches `ep0_set_sel()`.
- **SET_ISOCH_DELAY (`0x31`)**: marks the request handled (`1`) and performs
  no additional state/register update, matching the candidate case.

`GET_STATUS` and CLEAR/SET_FEATURE had separate bounded reviews in
`mtu3-ep0-setup-routing-review-20261202.md` and
`mtu3-ep0-feature-source-review-20261202.md`. Together, these cover each
non-default standard request encoded by the Image jump table. The case
effects and delegation/handled values match the active C candidate; the
statement does not claim byte-for-byte compiler parity for the whole EP0
function or its transitive queue/composite callbacks.

This is a static source comparison. It does not establish which control
requests the host issued during #103, the exact ConfigFS/FASTMETA route used
in that run, or runtime enumeration. No build or device operation was done.
