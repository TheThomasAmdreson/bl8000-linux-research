# Factory FunctionFS EP0 read/event state machine — 2026-12-05

## Exact target

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
`ffs_ep0_read` is bounded by KALLSYMS at
`0xffffff8008cec984..0xffffff8008cece3c`; the exact listing is
`ffs-ep0-read-stock-disassembly-20261205.s`. The body inlines
`__ffs_ep0_read_events`; the wait/queue helper is a separate call to
`__ffs_ep0_queue_wait` at `0xffffff8008cee6dc`.

Source authority: active `drivers/usb/gadget/function/f_fs.c`,
`ffs_ep0_read()`, `__ffs_ep0_read_events()`, and
`__ffs_ep0_queue_wait()`.

## Event-read path

The Image uses `file.private_data` as `ffs`, rejects a canceled setup early
with `-EIDRM`, acquires `ffs->mutex` using blocking or nonblocking mode from
`file->f_flags`, and requires state `FFS_ACTIVE` (2), else `-EBADFD`. It takes
the event waitqueue spinlock with IRQs disabled and checks setup state:

- `FFS_SETUP_CANCELLED` returns `-EIDRM`.
- `FFS_NO_SETUP` reads queued events. Capacity is
  `len / sizeof(struct usb_functionfs_event)`; zero capacity is `-EINVAL`.
  Nonblocking reads with an empty queue return `-EAGAIN`; blocking reads use
  the exclusive interruptible waitqueue path and return `-EINTR` if interrupted.
- The inlined dequeue zeroes a stack event array, copies queued event types,
  attaches the saved setup packet to `FUNCTIONFS_SETUP`, and marks setup
  pending. It removes the consumed prefix, releases both locks, copies the
  array to userspace, and returns bytes copied or `-EFAULT`.

## Setup data stage through EP0

For `FFS_SETUP_PENDING`, an IN-direction request (`bRequestType & USB_DIR_IN`)
is stalled through `__ffs_ep0_stall()`; behavior depends on `can_stall`, with
`-EL2HLT` for a successful halt and `-ESRCH` for an unsupported/bogus stall.
For OUT-direction requests, requested read length is capped at setup `wLength`.
The Image releases the spinlock, allocates a GFP_KERNEL payload buffer when
length is nonzero, retakes the spinlock, and rechecks setup cancellation before
queueing. Cancellation returns `-EIDRM`; allocation failure returns
`-ENOMEM`.

`__ffs_ep0_queue_wait(ffs, data, len)` releases the spinlock, configures the
EP0 request buffer/length and short-packet `zero` flag, substitutes the
poison pointer `0xDEADBABE` for a NULL zero-length buffer, reinitializes
completion, queues EP0 using GFP_ATOMIC, then waits interruptibly. Queue errors
propagate; interrupted waits dequeue and return `-EINTR`. Completion clears
setup state and returns request status or actual byte count. The caller copies
positive payload bytes to userspace, frees the temporary buffer, releases the
mutex, and returns the resulting length/error.

This matches the active source's event/data-stage split and lock ownership at
the branch level. The exact stock function's ordinary read callback is the
consumer side of `FUNCTIONFS_SETUP`; the matching setup callback which saves
the packet, remaps `wIndex`, queues the event and signals eventfd is documented
in `functionfs-control-request-setup-review-20261205.md`.

## Limits

Static source/Image reconciliation does not demonstrate that a factory
userspace service consumed a particular setup event or replied to it. Factory
capture still records `sys.usb.config=adb` and FunctionFS mounts without a
ConfigFS link-tree snapshot. No build, test, flash, boot, reboot, or device
operation was performed.
