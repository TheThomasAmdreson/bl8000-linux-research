# `xhci_free_erst`: factory Image / source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

KALLSYMS resolves factory `xhci_free_erst` at `0xffffff8008cba2d0`; the body is split at an error branch: `0xffffff8008cba2d0..0xffffff8008cba3ab` and `0xffffff8008cba3b8..0xffffff8008cba3db`. Read-only raw/pseudocode/refs are adjacent.

The Image checks `erst->entries`; when non-NULL it computes `num_entries * 16`, calls the coherent-DMA release path with the recorded DMA address, then clears only the entries pointer. A null entries pointer performs no free; count/address fields are left unchanged.

Active `xhci-mem.c:1827-1838` does the same size calculation (`sizeof(struct xhci_erst_entry) == 16`), conditional `dma_free_coherent()` and `erst->entries = NULL`. No source correction is supported.

Limit: underlying device DMA release callbacks are not proven to succeed at runtime. This closes only ERST freeing; factory `xhci_event_ring_cleanup` also handles secondary rings and remains part of the separately documented secondary-event-ring source gap. Static only; no build/test/config/device/boot/flash.
