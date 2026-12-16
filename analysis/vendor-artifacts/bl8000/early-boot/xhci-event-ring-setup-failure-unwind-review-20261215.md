# Factory `xhci_event_ring_setup()` allocation failure and unwind

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`. Saved Ghidra pseudocode SHA-256: `44caf1bdc7b669a62b4e1957dbbaa47fc5745b9005620044d130dd7927069e5e`. Active `drivers/usb/host/xhci-mem.c` SHA-256: `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`.

The saved factory body at `xhci_event_ring_setup` first allocates the event ring and returns `-ENOMEM` if that fails. It then invokes ERST allocation. If ERST allocation fails, the helper returns that error without locally freeing the event ring. `xhci_event_ring_init()` propagates this return for the primary ring. During `xhci_mem_init()`, a nonzero result reaches the common failure tail, which calls `xhci_mem_cleanup()` and `xhci_event_ring_cleanup()` to release the partially initialized ring/ERST state.

The active source follows the same sequence: `xhci_ring_alloc()`, `xhci_alloc_erst()`, immediate error return, then caller-level cleanup through the `xhci_mem_init()` failure path. This is bounded ownership and error-flow parity. It does not establish allocator failure or cleanup execution at runtime, nor compiled object identity. No source patch. Static only.
