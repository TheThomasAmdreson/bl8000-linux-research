# `xhci_ring_free`: factory Image / source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

KALLSYMS resolves factory `xhci_ring_free` at `0xffffff8008cb740c`; body ranges are `0xffffff8008cb740c..0xffffff8008cb755b` and `0xffffff8008cb7560..0xffffff8008cb75fb`. Read-only raw, pseudocode and reference facets are adjacent.

The Image returns for a NULL ring, runs the conditional `xhci_ring_free` tracepoint, and for `TYPE_STREAM` removes each segment's DMA-page key from the radix tree. It then frees every segment's DMA-pool TRBs, bounce buffer and segment record, and finally frees the ring object.

Active `drivers/usb/host/xhci-mem.c:277-291` has the same NULL guard, tracepoint, stream-only mapping removal, segment-list cleanup and ring `kfree`. Source `TYPE_STREAM` is enum value 4, matching the factory branch. No source correction is supported.

Limit: stream mapping correctness depends on ring metadata and radix-tree helpers outside this body; no runtime ring type is inferred. This closes the primary ring teardown slice. The factory's additional secondary-event-ring cleanup remains a separate confirmed source gap. Continue with the next checkable boot-critical checklist edge; do not infer the final LK FDT/provider state from this helper. Static only; no build/test/config/device/boot/flash.
