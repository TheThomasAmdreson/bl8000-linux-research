# ACM OUT request: QMU completion to TTY buffer

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- QMU RX completion: `mtu3-qmu-isr-stock-disassembly-20261202.s`,
  `mtu3-qmu-isr-source-review-20261202.md`.
- Request giveback: `mtu3-req-complete-stock-disassembly-20261202.s`,
  `usb-gadget-giveback-stock-disassembly-20261205.s` (giveback listing SHA-256
  `892b48f479b3fc197aa90fb0ee1c849cc8237275e064e7c439cca6c5e172144d`).
- Serial callback/tasklet: `gs-read-complete-stock-disassembly-20261202.s`,
  `gs-rx-push-stock-disassembly-20261202.s`,
  `gs-start-rx-stock-disassembly-20261202.s`.
- Active sources: MTU3 QMU/gadget code, `drivers/usb/gadget/udc/core.c`,
  `drivers/usb/gadget/function/u_serial.c`, and `drivers/tty/tty_buffer.c`.

## Static call and data flow

1. In `mtu3_qmu_isr` (`0xffffff8008cabbc8`), enabled RX-done bits are
   processed per endpoint. The inlined RX completion path obtains the OUT
   endpoint/request, calculates `request.actual` from the completed GPD, and
   calls `mtu3_req_complete(mep, req, 0)` at `0xffffff8008cac224`.
2. `mtu3_req_complete` removes the request from the endpoint queue, performs
   the non-control DMA unmap, releases the MTU3 lock, and calls
   `usb_gadget_giveback_request(&mep->ep, req)` at `0xffffff8008cdc764`.
3. Generic giveback reads `usb_request.complete` from request offset `+0x30`,
   checks the callback against the stock CFI range, then calls it with
   `(ep, req)` at `0xffffff8008cdc880`. The RX request allocator stores
   `gs_read_complete.cfi_jt` (`0xffffff8009261fe0`), and the entry resolves to
   `gs_read_complete` at `0xffffff8008cdf840`.
4. `gs_read_complete` gets `gs_port` through `ep->driver_data`, links the
   completed request to `read_queue` under `port_lock`, schedules the RX
   tasklet, and releases the lock. The completion callback queues the request;
   it does not copy its payload.
5. `gs_rx_push` drains that queue when the TTY is not throttled. It starts at
   `req->buf + port->n_read` and offers `req->actual - port->n_read` bytes to
   `tty_insert_flip_string_fixed_flag` at `0xffffff8008709be8`, with flag 0
   (`TTY_NORMAL`). Partial acceptance increments `n_read` and leaves the
   request queued. Full acceptance clears `n_read`, recycles the request and
   decrements `read_started`. If bytes were accepted it calls
   `tty_flip_buffer_push` at `0xffffff8008709fc8`; while still connected it
   then refills the OUT queue through `gs_start_rx` at
   `0xffffff8008cdf700`.

The active `u_serial.c` uses `tty_insert_flip_string()`, whose inline
definition in `include/linux/tty_flip.h` calls
`tty_insert_flip_string_fixed_flag(port, chars, TTY_NORMAL, size)`. Its
arguments therefore match the direct factory Image call (`w2=0`). This is a
header-level wrapper difference, not a behavior discrepancy. The RX callback,
queue state, partial-consumption accounting, TTY push and refill order match
the retained factory listings and active source.

## Conclusion and limits

This closes a bounded static ACM OUT/RX control/data path from QMU completion
through the registered gserial callback into the TTY flip buffer, and records
the request ownership/refill transitions. The downstream TTY/N_TTY chain is
documented in `acm-rx-tty-to-ntty-stock-review-20261205.md` and
`tty-userspace-read-stock-review-20261205.md`. The raw #103 terminal capture
records a command entered into the `ttyGS0` shell and its returned output at
uptime 25.52 s, proving bidirectional ACM userspace I/O in that session. It
does not trace individual USB packets/syscalls or prove continued I/O through
the later disconnect/reset; #103 ran the reconstructed candidate, not the
factory Image. No build, test, device operation, boot, reboot, or flash was
performed during this audit.
