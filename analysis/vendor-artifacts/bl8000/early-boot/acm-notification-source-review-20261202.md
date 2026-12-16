# ConfigFS ACM notification and line-coding completion comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Raw listing: `acm-notification-stock-disassembly-20261202.s`

## `acm_complete_set_line_coding()`

VA `0xffffff8008122360`, Image offset `0x00a2360`; body ends before
`acm_cdc_notify_complete()` at `0xffffff8008122444`. It gets `acm` from
`ep->driver_data`, then examines request status at `req+0x50`. Nonzero status
returns after the same conditional dynamic-debug diagnostic as source. For a
successful request, `req->actual` at `+0x54` must be 7; otherwise the Image
conditionally logs and calls `usb_ep_set_halt(ep)` before returning. With
exact length, it copies the seven-byte CDC line coding from `req->buf` into
`f_acm+0x138`, then emits the XLOG line with rate, stop, parity, and data
fields. This matches the active callback, including its short-response halt
and its no-update behavior on transfer error.

## `acm_cdc_notify_complete()`

VA `0xffffff8008122444`, Image offset `0x00a2444`; next function
`acm_notify_serial_state()` starts at `0xffffff80081224b0`. The callback gets
the ACM object from `req->context` (`req+0x38`), locks the ACM spinlock at
`f_acm+0x124`, and compares request status against `-ESHUTDOWN`. Only for a
different status does it copy `pending` (`f_acm+0x123`) into the local
`doit` flag. It restores `notify_req` (`f_acm+0x130`) to the completed request,
unlocks, and calls `acm_notify_serial_state()` only when `doit` is set. This
matches the source branch order and shutdown suppression. The two lock helper
call targets are `0xffffff8009242b58` and `0xffffff8009242cac`; their
spin-lock/unlock roles follow call order and the corresponding source
operations.

## `acm_cdc_notify()` and `acm_notify_serial_state()`

`acm_notify_serial_state()` at `0xffffff80081224b0` takes the same lock. If a
cached notification request exists, it emits the guarded debug message,
copies the 16-bit serial state, and enters the sender. If no request is
available, it sets `pending=1` and returns zero. This matches the source.

The sender's body is inlined into that function in this Image. With a cached
request it clears `notify_req` and `pending`, sets request length to 10, and
fills a CDC SerialState notification: request type `0xa1`, notification
`0x20`, value zero, interface index `ctrl_id` (`f_acm+0x120`), payload length
2, followed by the two-byte serial-state payload. It releases the lock before
`usb_ep_queue(notify, req, GFP_ATOMIC)` and reacquires it afterward, matching
the source's immediate-completion-safe lock choreography. On queue failure it
logs and restores the request pointer; on success ownership remains with the
endpoint. Its return status and the outer lock release match source.

Observed helper call addresses include `0xffffff8008cda778` for the
notification queue path and the lock targets above. These are recorded as
addresses; only the queue identity is assigned from its arguments/source
callsite, not an independently resolved KALLSYMS name in this report.

No field offset, CDC payload byte, status handling, pending-state transition,
lock ordering, queue result, or source return mismatch was found. This closes
the notification/line-coding completion source-flow slices, not the
translation-unit's exact compiler-byte parity or the full boot audit.

No build, test, boot, flash, or device operation was performed.
