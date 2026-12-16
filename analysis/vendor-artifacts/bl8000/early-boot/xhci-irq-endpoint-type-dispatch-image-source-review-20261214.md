# Factory transfer-event endpoint-type dispatch

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active `drivers/usb/host/xhci-ring.c` SHA-256: `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`

## Scope and evidence

This closes only the transfer-type dispatch at `handle_tx_event()` source
2582–2589, after the No-op TRB branch. The factory byte is loaded from the URB
endpoint descriptor's `bmAttributes` (`0xffffff8008cbfab4–fac4`) and masked
with `0x3`. Raw instructions are retained in
`xhci-irq-noop-halt-cleanup-objdump-20261214.s`,
`xhci-irq-no-ep-seg-spurious-failure-objdump-20261214.s`,
`xhci-irq-no-ep-seg-isoc-spurious-error-tail-objdump-20261214.s`,
and `xhci-irq-endpoint-type-bulkintr-target-objdump-20261214.s`. Missing target
instructions come from exact-Image GNU AArch64 objdump; no Ghidra Listing
instructions are claimed for them.

## Checked dispatch

- Descriptor `bmAttributes & 3 == 0` branches to the control-transfer body at
  `0xffffff8008cbfb9c`.
- Value `1` continues through the isochronous path, beginning with the
  endpoint ring lookup at `0xffffff8008cbfac8`.
- Values `2` and `3` branch to the bulk/interrupt body at
  `0xffffff8008cbfc40`.

The active USB endpoint constants define CONTROL=0, ISOC=1, BULK=2, INT=3
(`include/uapi/linux/usb/ch9.h:429–432`), which matches the source predicates
and ordering at `xhci-ring.c:2582–2589`. The bulk/interrupt target begins its
own completion-code dispatch; the inner control/isoc/bulk-intr handler logic
and its additional jump tables are not part of this bounded review.

## Finding and limits

The endpoint-type read, mask, branch order and three destination classes match
active source. No source patch. No runtime URB type or transfer was observed.
Checklist row 66 remains Partial; the three handler bodies and transfer
completion/URB cleanup remain open.
