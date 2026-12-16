# Factory transfer-event validation and error path review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active source SHA-256 (`drivers/usb/host/xhci-ring.c`):
`b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`

## Evidence and bounds

This continues the factory xHCI interrupt dispatch review at
`xhci_irq`, VA `0xffffff8008cbe1d4`. The saved Ghidra function export contains
the surrounding pseudocode and discontiguous body, but the transfer/port
target blocks are not defined in its Listing. The direct read-only/noanalysis
Ghidra 12.2 Listing query
`xhci-irq-transfer-error-ghidra-window-20261214.txt` confirms that the saved
Program has no Function/instructions at most of the selected target addresses;
it retains only the common instruction at `0xffffff8008cbe6ac` in this range.
Missing target blocks below therefore use the exact-Image GNU AArch64
disassembly in `xhci-irq-switch-targets-objdump-20261214.s` and
`xhci-irq-transfer-error-targets-objdump-20261214.s`, not Ghidra raw
instructions. The string pointers are validated against factory Image bytes
in `xhci-irq-transfer-error-strings-image-data-20261214.txt`; helper addresses
are resolved in `xhci-irq-transfer-entry-targets-kallsyms-20261214.txt`.

Reviewed active source: `drivers/usb/host/xhci-ring.c`,
`handle_tx_event()` lines 2260–2622 and `xhci_handle_event()` lines 2630–2698.
This comparison is limited to transfer-event field decode, missing-slot and
disabled-endpoint rejection, and the shared error/dequeue continuation. It
does not claim full parity for completion-code, ring-null, TD lookup, transfer
completion or success processing.

## Checked factory branches

| Factory Image VA | Observation from raw bytes | Active source correspondence |
|---|---|---|
| `0xffffff8008cbe4d0–0xffffff8008cbe4e4` | Initialize status to `-EINPROGRESS`; take slot ID from bits 24–31 of event flags; null device-array entry branches to `0xffffff8008cbe684`. | `handle_tx_event()` initializes status at line 2272, decodes `slot_id` at 2279, loads `xhci->devs[slot_id]`, and rejects a null device at 2284–2289. |
| `0xffffff8008cbe684–0xffffff8008cbe698` | Load exact `ERROR Transfer event pointed to bad slot %u\n` string, call factory `_dev_err` at `0xffffff8008882708`, then branch to common transfer-error handling at `0xffffff8008cbe73c`. | `xhci_err()` and `goto err_out` at 2285–2288. |
| `0xffffff8008cbe4e8–0xffffff8008cbe538` | Decode endpoint ID, subtract one for endpoint index, form endpoint slot, call `xhci_dma_to_transfer_ring` (`0xffffff8008cb8070`) and `xhci_get_ep_ctx` (`0xffffff8008cb8038`). | Source decodes endpoint index, calls `xhci_dma_to_transfer_ring()` and obtains the endpoint context at 2291–2293. |
| `0xffffff8008cbe538–0xffffff8008cbe544` | Mask endpoint-context state bits; disabled state branches to `0xffffff8008cbe718`. | `GET_EP_CTX_STATE(ep_ctx) == EP_STATE_DISABLED` at source lines 2295–2300. |
| `0xffffff8008cbe718–0xffffff8008cbe738` | Emit exact disabled-endpoint error with slot and endpoint IDs, then join the common error tail. | Source logs `ERROR Transfer event for disabled endpoint slot %u ep %u\n` and goes to `err_out` at 2295–2300. |
| `0xffffff8008cbe73c–0xffffff8008cbe8a8` | Inline the event-ring dequeue TRB-to-DMA calculation, format `@%016llx %08x %08x %08x %08x\n` with event buffer/transfer fields, and call `_dev_err`. | `err_out` at source lines 2612–2621 reports `xhci_trb_virt_to_dma(event_ring->deq_seg, event_ring->dequeue)`, event buffer, transfer length and flags, then returns `-ENODEV`. |
| `0xffffff8008cbe8ac–0xffffff8008cbe8d8` | Continue through the shared `xhci_handle_event()` path; dying-state check precedes conditional dequeue advance, then the event handler indicates more work. | For negative `handle_tx_event()` result, source does not clear `update_ptrs`; unless dying, it calls `inc_deq()` and returns 1 at 2664–2668 and 2681–2697. Thus the helper's `-ENODEV` is not returned directly from `xhci_irq`; the event is dequeued and the outer loop may inspect the next entry. |

## Finding

The checked slot-validation and disabled-endpoint error branches, diagnostic
strings/arguments, common `err_out` content and caller-side dequeue behavior
match active source at this bounded scope. No confirmed source discrepancy or
patch. The runtime existence of a malformed event, controller health, event
ring contents and subsequent IRQ handling remain unknown. The remaining
`handle_tx_event()` completion/ring/TD branches are still open for separate
static checks.
