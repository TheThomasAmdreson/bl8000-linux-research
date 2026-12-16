# `xhci_alloc_segments_for_ring`: factory Image / source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

KALLSYMS resolves this helper at `0xffffff8008cb77d8`; the next symbol is `xhci_segment_alloc` at `0xffffff8008cbc98c`. Read-only Ghidra body is `0xffffff8008cb77d8..0xffffff8008cb796f`; raw listing, pseudocode, recorded refs and KALLSYMS call-targets are adjacent.

Factory allocates the first segment and returns `-ENOMEM` if absent, sets `*first`, then allocates remaining segments. On any later allocation failure it walks the already linked list, returns every DMA segment to `xhci->segment_pool`, frees bounce buffers and segment records, and returns `-ENOMEM`. For non-event rings it links the previous segment's Link TRB to the next DMA address, writes Link TRB type `0x1800`, and conditionally sets `TRB_CHAIN` (`0x10`) when factory quirk bit 0 is set or when ring type 1 (`TYPE_ISOC`) and quirk bit 9 are both set. It closes the circular list and stores `*last`.

Active `xhci-mem.c:318-353` has the same allocation order, NULL/error behavior, partial-list cleanup, circular-link construction and last-segment assignment. Source `xhci_link_segments()` encodes `TRB_LINK`; its chain condition is `xhci_link_trb_quirk(xhci)` or `TYPE_ISOC && XHCI_AMD_0x96_HOST`, matching Image values `1` and `0` for the enum/quirk bit and the `xhci.h` definitions (`XHCI_LINK_TRB_QUIRK` bit 0, `XHCI_AMD_0x96_HOST` bit 9). No source correction is supported for this helper.

Limits: `xhci_segment_alloc()` performs the underlying segment/DMA allocation and is not included in this report; no runtime ring type or quirk state is inferred. Next compare that direct callee with the source allocator. Static only; no build/test/config/device/boot/flash.
