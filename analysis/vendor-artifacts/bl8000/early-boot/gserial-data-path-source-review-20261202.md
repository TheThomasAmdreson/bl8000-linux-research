# BL8000 ACM `gserial` data-path entry review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Symbols, ABI and evidence

| Image symbol | VA / Image offset | ABI |
|---|---|---|
| `gserial_connect` | `0xffffff8008cdeb50` / `0x00c5eb50` | `x0 = struct gserial *`, `w1 = port_num` |
| `gs_start_io` | `0xffffff8008cdece4` / `0x00c5ece4` | `x0 = struct gs_port *` |
| `gs_read_complete` | `0xffffff8008cdf840` / `0x00c5f840` | CFI callback `(usb_ep *, usb_request *)` |
| `gs_write_complete` | `0xffffff8008cdf8e0` / `0x00c5f8e0` | CFI callback `(usb_ep *, usb_request *)` |

Exact KALLSYMS-derived boundaries are retained in the corresponding
`*-stock-disassembly-20261202.s` files. Callback CFI entries are
`gs_read_complete.cfi_jt=0xffffff8009261fe0` and
`gs_write_complete.cfi_jt=0xffffff8009261fa8`; the Image stores these callback
entries in the endpoint request objects. The active source is
`drivers/usb/gadget/function/u_serial.c`.

## `gserial_connect()` and `gs_start_io()`

The Image first rejects port numbers at or above 8, then rejects an
unallocated port or one already associated with a USB function. It enables
the IN endpoint before OUT; OUT-enable failure disables IN and returns the
original error. On success it writes the `gs_port *` into both endpoint
`driver_data` fields, takes `port_lock`, links `gser->ioport` and
`port->port_usb`, and copies line-coding state. If the TTY is already open,
it calls `gs_start_io()` and then the optional protocol `connect` callback;
otherwise it invokes the optional `disconnect` callback. It returns the
`gs_console_connect()` result. The Image does not branch on the return value
of `gs_start_io()`, matching the active C source.

`gs_start_io()` builds read requests from `port_usb->out` and write requests
from `port_usb->in`, up to `QUEUE_SIZE` (16) each. The request length is the
endpoint's `maxpacket`; allocation uses `GFP_ATOMIC`, and the Image installs
the respective CFI completion entries. A partially filled pool is accepted
if it contains at least one request; an empty allocation returns `-ENOMEM`.
If write-pool allocation fails, it frees the read pool. Otherwise it zeros
`n_read` and invokes `gs_start_rx()`. A zero started count frees both pools
and returns `-EIO`. On success it starts queued TX work and calls
`tty_wakeup()` for pending buffered writes. These branches and rollback order
match the current 4.19 source.

Direct helper symbols resolved from the Image are `usb_ep_alloc_request`
(`0xffffff8008cda494`), `usb_ep_free_request`
(`0xffffff8008cda608`), and `gs_start_rx` (`0xffffff8008cdf700`); the
`gs_start_tx` target is `0xffffff8008cdf99c`. The allocation/list-building
loop is emitted inline in `gs_start_io`, rather than as a standalone stock
`gs_alloc_requests` symbol.

## Completion callbacks

`gs_read_complete(ep, req)` obtains its port from `ep->driver_data`, takes
`port_lock`, appends the request to `read_queue`, schedules the `push`
tasklet, and unlocks. This queues host-received bytes for later delivery to
the TTY side; the callback does not itself copy payload bytes.

`gs_write_complete(ep, req)` returns the request to `write_pool`, decrements
`write_started`, and branches on `req->status`. Status 0 calls
`gs_start_tx()`. `-ESHUTDOWN` is treated as disconnect and does not restart
TX. Other statuses emit the warning and fall through to `gs_start_tx()`. Lock
and callback ordering match the active source.

## RX/TX queue and TTY data transfer

The adjacent stock bodies `gs_start_rx` (`0xffffff8008cdf700`),
`gs_rx_push` (`0xffffff8008cdf464`), `gs_start_tx`
(`0xffffff8008cdf99c`), and `gs_write` (`0xffffff8008ce00e8`) were also
compared with the active C source. Their exact KALLSYMS-bounded listings are
`gs-start-rx-stock-disassembly-20261202.s`,
`gs-rx-push-stock-disassembly-20261202.s`,
`gs-start-tx-stock-disassembly-20261202.s`, and
`gs-write-stock-disassembly-20261202.s`.

- `gs_start_rx()` stops when the TTY is closed or 16 reads are outstanding.
  It removes a request from `read_pool`, sets length to OUT `maxpacket`, drops
  `port_lock` while calling `usb_ep_queue(out, req, GFP_ATOMIC)`, then
  reacquires it. Queue failure logs and returns the request to the pool;
  success increments `read_started`, then checks for disconnect.
- `gs_rx_push()` drains `read_queue` under the port lock unless the TTY is
  throttled. `-ESHUTDOWN` marks disconnect; other unexpected statuses warn
  and continue through the normal path. Received bytes are passed to
  `tty_insert_flip_string_fixed_flag`; partial insertion is tracked in
  `n_read` and leaves the request queued. Fully consumed requests return to
  `read_pool` and decrement `read_started`. Pushed TTY data triggers
  `tty_flip_buffer_push()`. If still connected, the tasklet refills RX via
  `gs_start_rx()`.
- `gs_start_tx()` stops if USB is disconnected, a write is in progress, the
  request pool is empty, or 16 writes are outstanding. It removes up to IN
  `maxpacket` bytes from the TTY circular FIFO, marks `req->zero` when the
  FIFO empties, then drops the lock around `usb_ep_queue(in, req, GFP_ATOMIC)`.
  A queue error restores the request to `write_pool`; success increments
  `write_started`. It wakes the TTY after queuing data.
- `gs_write(tty, buf, count)` locks the port, copies bytes into the circular
  FIFO with `__kfifo_in`, starts TX when connected, and returns the number
  accepted. This matches the Image's call to `__kfifo_in`, port USB guard and
  `gs_start_tx` dispatch.

Exact direct callees include `usb_ep_queue=0xffffff8008cda778`,
`__kfifo_in=0xffffff8008659b70`,
`tty_insert_flip_string_fixed_flag=0xffffff8008709be8`,
`tty_flip_buffer_push=0xffffff8008709fc8`, and
`__tasklet_schedule=0xffffff80082345a4`. No semantic mismatch was found in
these bounded callbacks and queue routines.

At the time of this review, the MTU3 QMU request completion and IRQ dispatch
were listed as open. Their bounded source/Image reviews were completed
separately afterward. The exact cross-layer ACM IN completion/refill join is
recorded in `acm-qmu-tx-giveback-chain-20261205.md`; it remains static evidence
and does not prove which endpoint or host bytes were active in attempt #103.
Remaining USB gaps include endpoint/probe supplier and full config/DT
parity, trace/compiler parity, and exact #103 runtime attribution. No build,
test, boot, flash, or device operation was performed.
