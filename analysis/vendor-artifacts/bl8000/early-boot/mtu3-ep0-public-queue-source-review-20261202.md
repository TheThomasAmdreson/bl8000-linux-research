# MTU3 public EP0 queue callback review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS callback: `mtu3_ep0_queue` at Image `0xffffff8008ca8910`, ending
  at adjacent callback `mtu3_ep0_dequeue` (`0xffffff8008ca897c`).
- Listing: `mtu3-ep0-public-queue-stock-disassembly-20261202.s`.
- Candidate: `drivers/usb/mtu3/mtu3_gadget_ep0.c`, `mtu3_ep0_queue()`.

## Callback contract

The Image initializes the return to `-EINVAL`, returns it if either endpoint
or request is NULL, derives the `mtu3_ep` container and its `mtu` pointer,
saves IRQ state while locking `mtu->lock`, calls the internal EP0 queue helper
with `(mep, mreq)`, restores the IRQ state, and returns the helper result.
The lock calls resolve to `_raw_spin_lock_irqsave` at `0xffffff8009242ba8`
and `_raw_spin_unlock_irqrestore` at `0xffffff8009242cec`. The `gfp_t` third
argument is unused in the Image callback, matching the active source.

No semantic difference was found. Lock primitive internals and request
giveback remain separate audit items; the TX-state handler is reviewed in
`mtu3-ep0-tx-state-source-review-20261202.md`. No build or device operation
was performed.
