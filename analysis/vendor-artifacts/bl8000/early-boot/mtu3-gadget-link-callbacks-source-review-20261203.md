# MTU3 gadget suspend, resume, disconnect and reset callbacks

## Evidence and symbol boundaries

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact KALLSYMS bodies use `x0=struct mtu3 *`:
  `mtu3_gadget_resume` `0xc29a6c..0xc29b24`,
  `mtu3_gadget_suspend` `0xc29b24..0xc29bdc`,
  `mtu3_gadget_disconnect` `0xc29bdc..0xc29cbc`, and
  `mtu3_gadget_reset` `0xc29cbc..0xc29d34` (Image offsets).
- Raw instructions: `mtu3-gadget-link-callbacks-stock-disassembly-20261203.s`.
- KALLSYMS extract and callback identities:
  `mtu3-gadget-link-callback-symbols-20261203.txt`.
- Candidate source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_gadget.c`.

## Callback contract and recovered fields

Each callback first checks the corresponding `dev_dbg` static key. The common
controller object offsets observed in the Image are `mtu->lock=+0`,
`mtu->dev=+0x10`, `gadget_driver=+0x508`, and `mtu->g=+0xa0`. The gadget
driver callback slots are `resume=driver+0x38`, `suspend=driver+0x30`, and
`disconnect=driver+0x28`. For each non-null driver/callback pair, the Image
releases the controller spinlock with `_raw_spin_unlock`, calls the callback
with `&mtu->g`, and reacquires with `_raw_spin_lock`. The CFI range check is
present before each indirect callback. This matches the source callback
guards and lock contract; the callback runs while still in the IRQ handler,
with the IRQ-disable state from the outer `mtu3_irq()` lock held.

`mtu3_gadget_disconnect()` then performs the inlined `mtu3_state_reset()`:
clears USB address, sets EP0 state to SETUP, clears remote-wakeup/U1/U2 enable,
delayed-status and test-mode state, then sets gadget state to
`USB_STATE_NOTATTACHED`. `mtu3_gadget_reset()` calls disconnect only when
`g.speed != USB_SPEED_UNKNOWN`; otherwise it performs only the controller
state reset. Thus a bus reset while already unknown does not issue a second
gadget disconnect/state notification. These fields and branch effects match
the active source.

## Scope limit

This closes the callback bodies invoked by the LTSSM and USB2 common ISR
branches, including callback lock/CFI handling and disconnect/reset state
effects. It does not prove that #103 asserted those interrupts, nor close the
entire inlined IRQ CFG, all gadget callback implementations, compiler-byte
parity, or USB host enumeration behavior. No build or device operation was
performed.
