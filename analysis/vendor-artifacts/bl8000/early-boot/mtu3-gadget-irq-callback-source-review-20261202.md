# MTU3 gadget IRQ callback review

## Evidence and scope

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Image interval: `0xffffff8008ca9a6c..0xffffff8008ca9d34`.
- Bounded disassembly: `mtu3-gadget-callbacks-stock-disassembly-20261202.s`.
- Candidate: `drivers/usb/mtu3/mtu3_gadget.c`, `mtu3_gadget_resume()`, `mtu3_gadget_suspend()`, `mtu3_gadget_disconnect()`, `mtu3_gadget_reset()`, and inline `mtu3_state_reset()`.

## Callback ABI and lock behavior

All four functions receive `struct mtu3 *` in `x0`. The stock layout accesses `mtu->gadget_driver` at `mtu+0x508`; callback fields are `usb_gadget_driver.disconnect +0x28`, `suspend +0x30`, and `resume +0x38`. The callback argument is `&mtu->g`, at `mtu+0xa0`.

For each optional callback, stock tests both `gadget_driver` and the callback pointer for NULL. It unlocks `mtu->lock` through `_raw_spin_unlock` (`0xffffff8009242cac`) before the callback, then reacquires with `_raw_spin_lock` (`0xffffff8009242b58`). These are plain lock operations: in IRQ context the interrupt-disable state established by `mtu3_irq()`'s outer `spin_lock_irqsave()` remains in force. The indirect call is preceded by the stock CFI range/hash validation; failure enters the CFI diagnostic path. The current source has the same callback guard, argument, unlock/call/relock ordering. Debug callsites are dynamically guarded and do not alter the callback result or state path.

## Resume and suspend

- `mtu3_gadget_resume`: Image `0xc29a6c`; callback `resume` at driver `+0x38`; no driver state reset.
- `mtu3_gadget_suspend`: Image `0xc29b24`; callback `suspend` at driver `+0x30`; no driver state reset.

These callback and lock edges agree with the active source. In the LTSSM ISR they are reached from EXIT_U3 and ENTER_U3 respectively; in the U2 common ISR they are reached from RESUME and SUSPEND causes. This says nothing about whether either cause occurred during attempt #103.

## Disconnect and reset

`mtu3_gadget_disconnect` at Image `0xc29bdc` invokes optional `disconnect` at driver `+0x28`, then resets UDC state and calls `usb_gadget_set_state(&mtu->g, USB_STATE_NOTATTACHED)` (`0xffffff8008cdca54`). The `mtu3_gadget_reset` function at `0xc29cbc` tests `mtu->g.speed` at `+0xf8`: nonzero speed calls disconnect; zero speed runs the state-reset body directly without notifying the gadget driver. This matches the source control flow.

The called `usb_gadget_set_state()` body is separately bounded at `0xffffff8008cdca54..0x8cdca78`: it stores the state argument at `gadget+0x60` and calls `queue_work_on(8, system_wq, &gadget->work)` at `0xffffff800824e1b8`. Argument 0 is `WORK_CPU_UNBOUND`; the queue pointer load is from Image global address `0xffffff8009d731d0`. The candidate `usb_gadget_set_state()` assigns `gadget->state` then invokes `schedule_work(&gadget->work)`, which uses `system_wq` and expands to this unbound workqueue route. Listing: `usb-gadget-set-state-stock-disassembly-20261202.s`.

The stock inlined reset body sets `mtu->ep0_state` at `mtu+0x98` to `MU3D_EP0_STATE_SETUP` (1), clears byte `mtu+0x5ae`, and ANDs the halfword at `mtu+0x5ac` with `0xfe95`. The SET_ADDRESS case independently proves that `mtu+0x5ae` is the address byte: it stores `wValue & 0x7f` there and reads it back for the device-address register and ADDRESS/DEFAULT state choice. The halfword mask clears bits 1, 3, 5, 6, and 8 while preserving the other bits. These are exactly the current layout's `may_wakeup`, `test_mode`, `u1_enable`, `u2_enable`, and `delayed_status` bitfields; `mtu3_gadget_disconnect()` additionally clears gadget state via `usb_gadget_set_state(..., NOTATTACHED)`. Thus the byte and packed-bit effects match `mtu3_state_reset()` and the current source bitfield order.

## Result and audit boundary

Callback offsets, arguments, optional-pointer checks, lock transitions, CFI edge, callback ordering, reset-vs-disconnect branch, and state-reset field mapping agree with the reconstructed functions. The SET_ADDRESS access at `0xffffff8008ca8230..0x8ca82e8` independently anchors `address` at `mtu+0x5ae`; the reset mask maps to the named packed fields. No semantic mismatch was found in this bounded slice. No build, boot, flash, or device operation was performed.
