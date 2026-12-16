# Primary xHCI event-ring setup: factory Image / source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

Factory symbol `xhci_event_ring_setup` is at `0xffffff8008cbaee0`; its read-only export is saved as `xhci-event-ring-setup-{stock-disassembly,ghidra-pseudocode,xrefs-in,xrefs-out}-20261214.*`. Its direct callees are KALLSYMS-confirmed `xhci_ring_alloc`, `xhci_alloc_erst`, and `xhci_trb_virt_to_dma`.

The factory helper allocates a one-segment, cycle-state-1 `TYPE_EVENT` ring, allocates its ERST, programs ERST size while preserving upper bits and selecting one entry, programs ERST base while preserving the low reserved bits, computes the event dequeue DMA from the event ring's current dequeue segment/TRB, and writes the ERDP while preserving bits 0..2 and clearing EHB (the write-one-to-clear bit). Allocation failures propagate through the helper.

The corresponding primary path in active `drivers/usb/host/xhci-mem.c:2524-2563` creates the event ring with `xhci_ring_alloc(xhci, ERST_NUM_SEGS, 1, TYPE_EVENT, 0, flags)`, allocates the ERST, masks/preserves the ERST size/base fields and calls `xhci_set_hc_event_deq()`. The event-ring helper's `num_segs=1`, type value 6, ERST entry size `0x100` TRBs and register masks agree with the source constants (`ERST_NUM_SEGS=1`, `TYPE_EVENT=6`, `TRBS_PER_SEGMENT=256`, ERST size/base masks). `xhci_set_hc_event_deq()` preserves ERDP bits 0..2 and clears EHB in the matching source sequence.

This closes the primary event-ring register setup at bounded scope. It does not close the factory secondary-interrupter setup/dispatch; that distinct path is absent from active source and remains Partial in `xhci-secondary-event-rings-image-source-review-20261214.md`. No source patch for the primary setup slice.

Limits: no claim about runtime interrupter count, event delivery, final LK FDT, or attempt 103. Ghidra refs reflect the imported database. Continue by checking the factory primary cleanup/ERST-free helper against `xhci_free_erst()`. Static only; no build/test/config/device/boot/flash.
