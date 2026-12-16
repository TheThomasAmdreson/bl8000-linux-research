# MTU3 EP0 TX_END completion review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- State dispatch uses `state-1`; the four-byte table at Image VA
  `0xffffff8009b146b2` is `00 2c 30 67`. With dispatch base
  `0xffffff8008ca7ad0`, state TX_END (4) selects `0xffffff8008ca7c6c`.
- Retained branch listing: `mtu3-ep0-tx-end-stock-disassembly-20261202.s`,
  `0xffffff8008ca7c6c..0x8ca7cd9`.
- Candidate: `drivers/usb/mtu3/mtu3_gadget_ep0.c`,
  `mtu3_ep0_isr()` state `MU3D_EP0_STATE_TX_END` case.
- Request completion call target: `mtu3_req_complete` at
  `0xffffff8008ca91b4`, separately source-compared in
  `mtu3-ep0-rx-state-source-review-20261202.md`.

## Branch behavior

The Image preserves EP0CSR's W1C-safe bits, ORs DATAEND (`BIT(19)`), and
writes EP0CSR. It checks the EP0 request list (`ep0+0x88`); when nonempty, it
converts the first request node (`mreq+0x60`) and calls
`mtu3_req_complete(ep0, &mreq->request, 0)`. Regardless of whether a request
was queued, it sets EP0 state to SETUP and returns IRQ_HANDLED. This matches
the candidate source. The state debug site is conditional instrumentation
after the state update.

No semantic mismatch was found in this branch. Whole-ISR compiler/trace
parity and attempt #103 state/request attribution remain open. No build or
device operation was performed.
