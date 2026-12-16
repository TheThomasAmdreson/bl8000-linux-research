# ACM TX request: QMU completion to serial refill

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Stock giveback body begins at the exact direct call target
  `usb_gadget_giveback_request` `0xffffff8008cdc764`. The bounded listing
  `usb-gadget-giveback-stock-disassembly-20261205.s` ends at the next code
  entry `0xffffff8008cdc8d0`; SHA-256
  `892b48f479b3fc197aa90fb0ee1c849cc8237275e064e7c439cca6c5e172144d`.
- Source candidates: `drivers/usb/mtu3/mtu3_qmu.c`,
  `drivers/usb/mtu3/mtu3_gadget.c`, `drivers/usb/gadget/udc/core.c`, and
  `drivers/usb/gadget/function/u_serial.c`.

## Reconstructed call and pointer chain

1. `mtu3_irq` holds the controller lock and calls `mtu3_qmu_isr`
   (`0xffffff8008cabbc8`) for QMU causes. For an IN endpoint with a completed
   GPD, the TX completion loop advances `request.actual` and calls
   `mtu3_req_complete(mep, req, 0)` at `0xffffff8008ca91b4`.
2. `mtu3_req_complete` unmaps the non-EP0 DMA request, drops `mtu->lock`, and
   directly calls `usb_gadget_giveback_request(&mep->ep, req)` at
   `0xffffff8008cdc764`. It reacquires the lock after giveback returns.
3. In the stock giveback body, the callback pointer is loaded from
   `usb_request+0x30`. Image CFI checks the pointer against the valid callback
   range beginning at `0xffffff8009261f58` (exclusive offset limit `0x25`),
   then calls it indirectly as `(ep, req)` at `0xffffff8008cdc880`.
   The gserial request setup stores
   `gs_write_complete.cfi_jt = 0xffffff8009261fa8` in the IN request; its
   function body is `gs_write_complete` at `0xffffff8008cdf8e0`. The pointer
   is inside the Image-checked callback range.
4. `gs_write_complete(ep, req)` returns the completed request to `write_pool`
   and decrements `write_started`. Status zero restarts `gs_start_tx`
   (`0xffffff8008cdf99c`), which takes the next bytes from the TTY FIFO,
   fills an IN request and calls `usb_ep_queue` (`0xffffff8008cda778`). That
   dispatch reaches `mtu3_gadget_queue` and publishes the next QMU GPD.

The source and bounded Image reviews agree on the status, arguments, lock
handoff and callback route. The generic giveback implementation is
`req->complete(ep, req)` after the optional success LED and trace event; the
factory callback CFI gate and indirect-call arguments match that contract.
This closes a static cross-layer control-flow chain for a successful ACM IN
request and its refill. It does not show that a host opened the factory ACM
function or that this specific request/completion occurred during attempt
#103. It also does not establish exact source/compiler parity for all trace
and CFI instrumentation, the host's observed bytes, or the downstream LK
watchdog result. No build, test, device, boot, reboot, or flash operation was
performed.

## Existing evidence joined

- `mtu3-qmu-isr-source-review-20261202.md`
- `mtu3-request-completion-source-review-20261202.md`
- `gserial-data-path-source-review-20261202.md`
- `functionfs-to-mtu3-ep0-queue-dispatch-20261205.md` (same generic
  `usb_ep_queue` dispatch contract; this ACM IN route selects the non-EP0
  `mtu3_ep_ops` table)
