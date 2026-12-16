# MTU3 EP0 IN data-stage source review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- EP0 queue and TX-state dispatch resolve to `0xffffff8008ca86a0`; the
  bounded listing through the return/log cold blocks is
  `mtu3-ep0-tx-state-stock-disassembly-20261202.s` (`..0x8ca8900`).
- Candidate source: `drivers/usb/mtu3/mtu3_gadget_ep0.c`, `ep0_tx_state()`
  and `ep0_write_fifo()`.

## Source comparison

- Reads the first queued EP0 request; an empty queue returns without touching
  FIFO or EP0CSR. For a request, the Image reads EP0 maxpacket, request
  `actual` and `length`, then computes `count=min(maxpacket,length-actual)`.
- The source pointer is `request.buf + request.actual`. The FIFO target is
  `mac_base+0x300`. The inlined writer emits aligned 32-bit words followed by
  a 16-bit tail when present and a final byte when present, matching
  `ep0_write_fifo()`.
- Adds count to `request.actual`. It transitions to TX_END when the packet is
  short (`count < maxpacket`), or when the request is complete and `zero` is
  false. The Image's `maxpacket`/remaining comparisons and final request
  flag test match these source conditions.
- Reads EP0CSR, preserves the W1C mask, sets TXPKTRDY (`0x40000`), and writes
  the register to start the packet. This matches source ordering.

No semantic mismatch was found in the bounded data-stage path. Dynamic-debug
and trace expansion parity, the full TX_END ISR route, and the complete EP0
callback path remain open. `mtu3_req_complete()` itself is separately
reviewed in `mtu3-ep0-rx-state-source-review-20261202.md`. No build or device
operation was performed.
