# `xhci_ring_alloc`: factory Image / source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

KALLSYMS resolves factory `xhci_ring_alloc` at `0xffffff8008cb75fc`, body ending immediately before `xhci_alloc_segments_for_ring` at `0xffffff8008cb77d8`. The read-only Ghidra export saved raw instructions, pseudocode and recorded refs in adjacent files.

Factory allocates a 0x68-byte ring object from the size-class cache, stores `num_segs`, max-packet bounce length and ring type, and initializes the TD list. With zero segments it returns the initialized object. Otherwise it calls `xhci_alloc_segments_for_ring`; on error it frees the ring object and returns NULL. For all non-event types (`TYPE_EVENT == 6`) it sets the final Link TRB toggle bit. It initializes enqueue/dequeue pointers, segment pointers, cycle state and free-TRB count, then enters `trace_xhci_ring_alloc`'s tracepoint callback path when enabled.

Active `drivers/usb/host/xhci-mem.c:362-400` has the same behavior: `kzalloc_node(sizeof(*ring))`, fields/list initialization, zero-segment early return, segment allocation and NULL unwind, non-event Link TRB toggle, ring-info initialization, and `trace_xhci_ring_alloc`. Active `struct xhci_ring` layout is 0x68 bytes by field sizes/alignment, matching the factory allocation size. Factory tracepoint dispatch data resolves to `__tracepoint_xhci_ring_alloc` at `0xffffff8009f62ae0`, matching the source trace macro. No source correction is supported for this helper.

Limits: the called segment allocator internals are not included in this report; trace callback execution is conditional on the tracepoint's runtime enabled state. Next compare factory `xhci_alloc_segments_for_ring` with the active static allocator in the same source file. Static only; no build/test/config/device/boot/flash.
