# `xhci_alloc_erst`: factory Image / source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

KALLSYMS identifies `xhci_alloc_erst` at `0xffffff8008cba11c`. Ghidra's read-only body has two ranges, `0xffffff8008cba11c..0xffffff8008cba187` and `0xffffff8008cba18c..0xffffff8008cba2cf`. The raw instructions, recorded refs, pseudocode and KALLSYMS boundary are saved in adjacent files.

The factory body allocates `evt_ring->num_segs * 16` bytes through the device-coherent DMA path, returns `-ENOMEM` if the allocation fails, records `num_entries`, then walks each segment and fills every ERST entry with the segment DMA address, `0x100` TRBs per segment, and zero reserved word. In this caller path `xhci_event_ring_setup` passes a one-segment event ring.

Active source `sources/linux-4.19.191-stock-reconstruction/drivers/usb/host/xhci-mem.c:1797-1825` performs the same size calculation (`sizeof(struct xhci_erst_entry)`), coherent zeroed allocation, error return, entry count assignment, and per-segment address/size/reserved writes. `sizeof(struct xhci_erst_entry)` is 16 bytes in the active source. The factory's DMA wrapper/CFI path is its kernel's coherent-DMA dispatch; this comparison does not infer a runtime allocator implementation or success result. No source correction is supported for this helper.

Scope is the bounded helper body and source-level ERST contents. The called DMA provider internals and actual device DMA mapping are outside this review. Continue to `xhci_ring_alloc`, the other direct allocator used by factory `xhci_event_ring_setup`. Static only; no build/test/config/device/boot/flash.
