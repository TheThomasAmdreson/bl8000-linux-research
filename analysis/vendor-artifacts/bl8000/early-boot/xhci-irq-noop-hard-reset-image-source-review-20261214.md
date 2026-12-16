# Factory transfer event No-op TRB and halted-endpoint hard-reset branch

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active `drivers/usb/host/xhci-ring.c` SHA-256: `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`

## Scope and evidence

This checks the non-NULL `ep_seg` path after the TD membership check, limited to
source lines 2546–2579: `last_td_was_short` update, clearing `ep->skip`, No-op
TRB detection, and the optional `EP_HARD_RESET` path. Factory code is inlined
in `xhci_irq` at `0xffffff8008cbe1d4`. Exact-Image GNU AArch64 instruction
exports are in `xhci-irq-no-ep-seg-spurious-failure-objdump-20261214.s` and
`xhci-irq-noop-halt-cleanup-objdump-20261214.s`. The direct call target
`0xffffff8008caffc4` resolves from factory KALLSYMS to
`xhci_cleanup_stalled_ring`; see `xhci-irq-noop-halt-cleanup-kallsyms-20261214.txt`.
The allocator and command queue targets are already recorded as
`xhci_alloc_command` at `0xffffff8008cba05c` and `queue_command` at
`0xffffff8008cc2178` in the ring-null branch evidence. This report does not
label objdump as Ghidra output.

## Checked branches

- Factory compares `(ep_trb->generic.field[3] & 0xfc00)` with `0x2000`, the
  No-op transfer TRB type, matching `trb_is_noop()` (`xhci-ring.c:80–83`)
  and the call site at 2571.
- Before this test it writes the `COMP_SHORT_PACKET` comparison result into
  `ep_ring->last_td_was_short`; if `ep->skip` was set, it clears the flag and
  uses the matching “Found td. Clear skip flag…” debug path. These correspond
  to source 2546–2556.
- For a No-op TRB, factory code enters hard-reset work for completion code 6
  (`COMP_STALL_ERROR`) unconditionally. For codes 3, 4 and 36 it reads
  `ep_ctx` state and enters reset only when the state is `EP_STATE_HALTED`.
  Other completion codes proceed directly to cleanup. This matches the
  source's `COMP_STALL_ERROR || xhci_requires_manual_halt_cleanup()` condition
  at 2571–2579 and helper at 1834–1852, whose additional codes are babble (3),
  USB transaction (4), and split transaction (36), gated on halted endpoint
  context.
- The inlined `xhci_cleanup_halted_endpoint(..., EP_HARD_RESET)` path checks
  the device port-error condition, allocates a command with non-sleeping flags,
  marks `EP_HALTED`, builds/queues the Reset Endpoint command, sets
  `EP_HARD_CLEAR_TOGGLE`, calls the KALLSYMS-resolved
  `xhci_cleanup_stalled_ring(xhci, ep_index, stream_id, td)` at
  `0xffffff8008caffc4`, and reaches the command-doorbell path. This matches
  source `xhci-ring.c:1798–1825`, including its hard-reset-only branch.

## Finding and limits

The No-op recognition and hard-reset decision/action match active source at
this bounded static scope. No confirmed source discrepancy or patch. No
runtime No-op TRB, reset command, stalled-ring cleanup, allocation result or
doorbell write is claimed. Transfer processing after this branch and the
control/isochronous/bulk handlers remain open. Checklist row 66 remains Partial.
