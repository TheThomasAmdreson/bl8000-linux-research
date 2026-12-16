# MTU3 gadget dequeue/set-halt tracepoint placement review

## Evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Active source:
  `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_gadget.c`.
  SHA-256 after correction:
  `be3c72c36f38256bb6b346b77ff7f3da1d6aa271b11027c751292bb8db15f848`.
- Raw disassembly:
  `mtu3-dequeue-set-halt-stock-disassembly-20261205.s`.

## Exact Image locations and arguments

| Function/event | Factory VA / Image offset | ABI and trace location |
|---|---|---|
| `mtu3_gadget_dequeue` | `0xffffff8008caad8c` / `0xc2ad8c`–`0xc2afa8` | `x0=usb_ep *`, `x1=usb_request *`; validates all three pointers/ownership conditions before the event; emits dequeue event before taking `mtu->lock` |
| `mtu3_gadget_ep_set_halt` | `0xffffff8008caafa8` / `0xc2afa8`–`0xc2b1d8` | `x0=usb_ep *`, `w1=value`; NULL returns `-EINVAL`; emits set-halt event before debug logging and lock acquisition |
| `__tracepoint_mtu3_gadget_dequeue` | `0xffffff8009f62400` / `0x1ee2400` | Image tracepoint object |
| `__tracepoint_mtu3_gadget_ep_set_halt` | `0xffffff8009f62518` / `0x1ee2518` | Image tracepoint object |

The dequeue body first checks `ep` and `req` for NULL, then checks
`req->mep == mep`, and loads `mep->mtu`. It reaches the event static-key gate at
Image offset `0xc2add0`. When enabled, it walks the
tracepoint callback array associated with the dequeue event and dispatches the
dequeue payload. The event occurs before the diagnostic `dev_dbg`, request-list
scan, QMU flush, `mtu3_req_complete(..., -ECONNRESET)`, QMU restart and
IRQ-safe unlock. There is no set-halt trace dispatch at the common return tail
(`0xc2af2c..0xc2af50`).

The set-halt body checks NULL, loads `mep->mtu`, then reaches its own
static-key gate at `0xc2afc4`. When enabled, its callback dispatch occurs
before the debug message and spin-lock acquisition. This gate and callback
loop are distinct from the dequeue event. The entry and callback-table
addresses are within the exact symbol spans above; the full raw instructions
are retained in the `.s` artifact.

## Source discrepancy and correction

Before this review, active `mtu3_gadget_dequeue()` emitted the correct dequeue
event but ordered it after `dev_dbg`, and then emitted an extra
`trace_mtu3_gadget_ep_set_halt(mep)` after unlocking. It also loaded
`mep->mtu` before validating `ep`/`req`. Active `mtu3_gadget_ep_set_halt()`
emitted no set-halt event and loaded `mep->mtu` before its NULL check. The
Image instead validates first, loads the object pointer, then dispatches the
corresponding event before its debug/lock path.

Corrected the source accordingly: dequeue now validates before dereferencing
`mep->mtu` and emits its trace before debug logging; set-halt now validates the
endpoint, loads `mep->mtu`, and emits its trace before debug logging; the
misplaced tail event was removed. This restores invalid-input safety and
trace identity/order without changing valid endpoint/QMU transitions. The
tracepoint-enabled runtime behavior was not tested.

## Bounded state-flow cross-check

The remainder of `mtu3_gadget_dequeue` matches the Image: take the IRQ-safe
controller lock; search `mep->req_list` for this request; if absent, log and
return `-EINVAL`; if present, flush QMU, complete it with `-ECONNRESET`, restart
QMU, unlock and return zero. `mtu3_gadget_ep_set_halt` likewise matches: reject
isochronous endpoints with `-EINVAL`; when setting halt, reject a nonempty
request queue with `-EAGAIN`; when clearing halt, clear `wedged`; otherwise call
`mtu3_ep_stall_set(mep, value)`, unlock and return. This review is source-flow
level; it does not claim that every compiler-emitted helper instruction or
CFI detail was regenerated from the modified source.

## Limits

This closes one bounded trace-callsite discrepancy in the USB gadget source.
It does not prove compiler output parity, tracepoint configuration/runtime
activation, complete MTU3 callback parity, or the remaining boot audit. No
build, test, device operation, boot, reboot, or flash was performed.

Disassembly SHA-256: `1eff3033d5f3807de0cb2a3e6196674677a9495a9d9977cfb50a2cf7e2005dc3` (287 lines).
