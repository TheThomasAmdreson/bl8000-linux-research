# Factory transfer event with missing `ep_seg`: isoch skip and spurious-success/error branches

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active `drivers/usb/host/xhci-ring.c` SHA-256: `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`

## Scope and evidence

This continues the `handle_tx_event()` path after `trb_in_td()` returns no
segment, covering source lines 2519–2545, the inline `skip_isoc_td()` body
(2165–2190), and its `xhci_handle_event()` caller result handling
(2664–2697). Factory code is inside `xhci_irq` at
`0xffffff8008cbe1d4`; `skip_isoc_td()` has no separate name in the extracted
168,096-symbol KALLSYMS. The observed inline sequence at
`0xffffff8008cbf8c4–f940` ends by calling the exact KALLSYMS function
`xhci_td_cleanup` at `0xffffff8008cc46d4`; the lookup is retained in
`xhci-irq-skip-isoc-helper-kallsyms-20261214.txt`.

The exact-Image GNU AArch64 instruction exports are:

- `xhci-irq-no-ep-seg-spurious-failure-objdump-20261214.s`
- `xhci-irq-no-ep-seg-isoc-spurious-error-tail-objdump-20261214.s`
- `xhci-irq-no-ep-seg-error-return-objdump-20261214.s`

These supply raw instructions for blocks absent from the saved Ghidra Listing;
they are not labeled Ghidra output. Factory error string bytes are retained in
`xhci-irq-no-ep-seg-error-string-image-data-20261214.txt`. The prior review
records the saved read-only Ghidra/REA timeout and the successful bounded
saved-project Listing query for the separate completion-switch range; no new
REA request was made for this edge.

## Checked branches

1. At `0xffffff8008cbf8c4`, factory code tests `ep->skip`; when clear, it
   branches to the non-isoc error/spurious-success path. If set, it reads the
   TD's endpoint descriptor transfer type and only takes the isochronous
   recovery path when the type is isoch (`source 2519–2521`).
2. The isoch path obtains the transfer ring through
   `xhci_dma_to_transfer_ring()` (`0xffffff8008cb8070`), reads
   `td->urb->hcpriv->num_tds_done`, addresses the corresponding ISO frame, and
   stores `actual_length = 0` plus `status = -EXDEV`. It advances the ring
   dequeue until it passes `td->last_trb`, then calls
   `xhci_td_cleanup(xhci, td, ep_ring, &status)` at
   `0xffffff8008cc46d4`. This matches `skip_isoc_td()` at source 2174–2190.
3. For non-isoc or `ep->skip == false`, the Image tests the
   `XHCI_SPURIOUS_SUCCESS` bit (source macro is `BIT_ULL(4)`) and
   `ep_ring->last_td_was_short`. Only when both are true does it clear
   `last_td_was_short` and join cleanup (`2522–2529`). Otherwise it emits the
   exact “ERROR Transfer event TRB DMA ptr not part of current TD ep_index %d
   comp_code %u” message, calls `trb_in_td(..., true)` at
   `0xffffff8008cbdfa8`, and returns `-ESHUTDOWN` (`2531–2540`).
4. The inlined caller leaves its event-pointer update behavior consistent with
   the negative return; `xhci_handle_event()` keeps `update_ptrs=1` for
   `ret < 0`, checks dying state, advances the event dequeue and returns 1
   (`2664–2697`). This does not claim that such an error occurred at runtime.

## Finding and limits

The missing-segment isoch recovery, spurious-success exception, and fatal
transfer-pointer error branches match the active source at this bounded scope.
No confirmed source discrepancy or patch. The internals of `trb_in_td()`,
remaining transfer processing, URB completion, and runtime event occurrence
remain open. Checklist row 66 remains Partial.
