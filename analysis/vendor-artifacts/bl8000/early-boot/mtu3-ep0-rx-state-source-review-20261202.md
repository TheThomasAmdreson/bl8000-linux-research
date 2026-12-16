# MTU3 EP0 OUT data-stage and request giveback review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `ep0_rx_state()` is inlined into `mtu3_ep0_isr`; the bounded Image branch
  listing is `mtu3-ep0-rx-inline-stock-disassembly-20261202.s`,
  `0xffffff8008ca7b90..0x8ca7ebc`, within full ISR listing
  `mtu3-ep0-isr-stock-disassembly-20261202.s`.
- Giveback target `mtu3_req_complete` is KALLSYMS `0xffffff8008ca91b4`,
  bounded by `mtu3_nuke_all_ep` at `0xffffff8008ca9398`; its complete listing
  is `mtu3-req-complete-stock-disassembly-20261202.s`.
- Candidate sources: `drivers/usb/mtu3/mtu3_gadget_ep0.c`
  (`ep0_rx_state()`, `ep0_req_giveback()`) and `drivers/usb/mtu3/mtu3_gadget.c`
  (`mtu3_req_complete()`).

## RX state comparison

- Parent ISR enters the RX body only for EP0 state RX and RXPKTRDY set. It
  reads EP0CSR and keeps the W1C-safe bits. With no queued request it adds
  RXPKTRDY|SENDSTALL (`0x02010000`) and writes EP0CSR, matching the source's
  gadget-bug stall path.
- With a request, stock reads RXCOUNT0 (`mac_base+0x108`), computes remaining
  request length, and only when `count > remaining` stores `-EOVERFLOW` at
  `request.status` and clamps count. It copies from FIFO0 (`mac_base+0x300`)
  using 32-bit reads plus a `readl`/memcpy tail for 1–3 bytes, then adds the
  copied count to `request.actual`. This matches `ep0_read_fifo()` and source
  overflow logic; equality with remaining length is not an overflow.
- It sets EP0 state to SETUP and adds DATAEND if the received packet is short
  (`count < maxpacket`) or the request is complete. Otherwise it leaves the
  state RX and clears the local request pointer so the incomplete request is
  not given back. It always acknowledges RXPKTRDY in the final EP0CSR write.
  This matches source ordering and completion predicate.
- Completed requests are given back only after the CSR write. The RX call
  passes completion status 0; any previously set `-EOVERFLOW` is preserved.

## Request completion contract

The Image `mtu3_req_complete(mep, req, status)` deletes the request-list node,
updates `req.status` only if it was `-EINPROGRESS`, sets endpoint `busy`,
emits the trace event, skips DMA unmap for EP0 (`epnum==0`), emits the
completion debug event, unlocks `mtu->lock`, invokes the registered request
completion through a CFI-checked target with `(mep->ep, req)`, reacquires the
lock, and restores the previous busy state. The active source has the same
sequence and preserves the EP0 overflow error as described above.

No semantic mismatch was found in the reviewed RX/giveback path. Exact trace
registration/compiler parity and runtime proof that this branch ran in
attempt #103 remain open. No build or device operation was performed.
