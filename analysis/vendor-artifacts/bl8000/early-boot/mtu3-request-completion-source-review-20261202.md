# MTU3 request giveback source review

## Evidence and symbols

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `mtu3_req_complete`: `0xffffff8008ca91b4` (`0x00c291b4`), next symbol
  `mtu3_nuke_all_ep`/following boundary at `0xffffff8008ca9398`.
- ABI: `x0=mep` (`struct mtu3_ep *`), `x1=req` (`struct usb_request *`),
  `w2=status`.
- Exact listing: `mtu3-req-complete-stock-disassembly-20261202.s`.
- Candidate: `drivers/usb/mtu3/mtu3_gadget.c::mtu3_req_complete()`.

## Observed effects and ordering

The Image saves the previous `mep->busy` byte at `mep+0xd5`, converts the
request list node at `req+0x60` to its container, checks whether the node is
already self-linked, and removes it from the list when linked. It changes
`req->status` at `req+0x50` only when the old status equals `-EINPROGRESS`
(`-115`), using the caller's `status` argument. It then loads `mreq->mtu` at
`mreq+0x78`, sets `mep->busy=1`, and conditionally emits
`trace_mtu3_req_complete(mreq)`.

For non-control endpoints (`mep->epnum != 0`), it calls
`usb_gadget_unmap_request(&mtu->g, req, mep->is_in)` at
`0xffffff8009253cec`. EP0 bypasses DMA unmapping. Next it emits the guarded
completion diagnostic, unlocks `mtu->lock` with `_raw_spin_unlock` at
`0xffffff8009242cac`, invokes `usb_gadget_giveback_request(&mep->ep, req)`
at `0xffffff8008cdc764`, reacquires with `_raw_spin_lock` at
`0xffffff8009242b58`, and restores the saved busy byte. The status and list
updates precede `busy=1` and all callback-visible work.

The active reconstruction has the same list test/delete, conditional status
update, EP0 unmap exception, trace/debug placement, lock handoff, giveback
arguments and busy restoration. Exact field offsets and call targets match.
This confirms the caller contract used by QMU TX/RX completion: `actual` is
already set before entry, and the giveback may immediately queue or free the
request while the endpoint lock is dropped.

## Boundary

This compares the bounded giveback function and its direct calls. It does not
close the internals of generic request unmap/giveback, callback CFI dispatch,
or all callers of `mtu3_req_complete()`. No build, test, boot, flash, or
device operation was performed.
