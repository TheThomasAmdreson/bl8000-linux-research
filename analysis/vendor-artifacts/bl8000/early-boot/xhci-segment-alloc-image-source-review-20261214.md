# `xhci_segment_alloc`: factory Image / source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

KALLSYMS resolves factory `xhci_segment_alloc` at `0xffffff8008cbc98c`, body `0xffffff8008cbc98c..0xffffff8008cbca9f`. Read-only raw listing, pseudocode, recorded refs and KALLSYMS call targets are adjacent.

Factory allocates a 0x30-byte segment record with allocation flags ORed with `0x8000`, allocates TRBs from the segment DMA pool with the same flags, and optionally allocates a bounce buffer with those flags. It unwinds partial allocations in reverse order. When cycle state is zero, it sets the cycle bit in each 16-byte TRB at offsets `0x0c..0x100b` (256 TRBs), then stores DMA address and clears `next`.

Active `xhci-mem.c:28-66` matches: `kzalloc_node(sizeof(*seg))`, `dma_pool_zalloc`, optional `kzalloc_node(max_packet)`, matching failure unwind, cycle-bit initialization, DMA and next-field stores. Active `include/linux/gfp.h` defines `___GFP_ZERO` as `0x8000`; `dma_pool_zalloc()` adds `__GFP_ZERO` before calling `dma_pool_alloc`, and `want_init_on_alloc()` treats that flag as zero initialization in `mm/dmapool.c`. Thus the Image's direct `dma_pool_alloc` and `__kmalloc` call targets receive zeroing flags; the apparent call-name difference does not establish a behavioral mismatch. No source correction is supported.

Limits: this compares the helper and generic source API semantics, not the concrete DMA backend or allocator result on the device. The ring allocation chain (`ring_alloc` → segment-list builder → segment allocator) matches active source at the reviewed bounded scope. Next continue with the adjacent event-ring setup register programming and its call context, then return to the still-open MTU3 provider/defer edge when static evidence permits. No build/test/config/device/boot/flash.
