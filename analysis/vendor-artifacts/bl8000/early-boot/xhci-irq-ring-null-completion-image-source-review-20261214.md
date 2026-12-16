# Factory transfer event with no endpoint ring

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active `drivers/usb/host/xhci-ring.c` SHA-256:
`b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`

## Evidence facets

Factory `xhci_irq` (`0xffffff8008cbe1d4`) contains the compiler-inlined
`handle_tx_event()` and its ring-null completion logic. The existing Ghidra
function export has pseudocode but not a decoded switch table. A saved-project
Ghidra 12.2 `-readOnly -noanalysis` pass inspected the narrow window
`0xffffff8008cbe780..0xffffff8008cbe8f0` and read 72 bytes from
`0xffffff8009b14bc4`; results are
`xhci-irq-ring-null-ghidra-window-20261214.txt` and
`xhci-irq-ring-null-table-ghidra-data-20261214.txt`. The Listing has no
pre-existing instructions at `e780..e8a8`; it does have the shared
`xhci_handle_event` continuation at `e8ac..e8d8`.

The ring-null branch's raw instructions are retained in
`xhci-irq-ring-null-objdump-20261214.s` and its default error target in
`xhci-irq-ring-null-error-target-objdump-20261214.s`, decoded from the exact
Image with GNU AArch64 `objdump`. This is not Ghidra output. Factory KALLSYMS
for calls at `0xffffff8008cba05c` and `0xffffff8008cc2178` are in
`xhci-irq-ring-null-branch-targets-kallsyms-20261214.txt`; the first resolves
to `xhci_alloc_command`, the second to `queue_command`. The exact
`unknown stream ring` log string is preserved in
`xhci-irq-ring-null-error-string-image-data-20261214.txt`.

Source comparison covers only the `ep_ring == NULL` branch in
`handle_tx_event()` (`xhci-ring.c:2302–2321`) and its shared error/dequeue
continuation (`2612–2622`, called from `xhci_handle_event()` at `2630–2697`).
It does not cover later common completion-code handling beginning at line
2330. The separate 72-byte data table at `0xffffff8009b14bc4` is reached by a
later common completion-code dispatch and is deliberately not treated as this
ring-null case table.

## Checked branch

After the preceding `xhci_irq` block obtains `ep_ring` via
`xhci_dma_to_transfer_ring()` (`0xffffff8008cb8070`), a null ring enters
`0xffffff8008cbe780`. Factory code compares the completion code, then tests
two bit masks:

| Completion codes | Factory path | Active source |
|---|---|---|
| 4 (`COMP_USB_TRANSACTION_ERROR`), 6 (`COMP_STALL_ERROR`), 10 (`COMP_INVALID_STREAM_TYPE_ERROR`), 34 (`COMP_INVALID_STREAM_ID_ERROR`) | Enter the endpoint-reset path: honor the port-error guard, allocate a command with atomic flags through `xhci_alloc_command`, set `EP_HALTED`, prepare/queue a soft reset through `xhci_queue_reset_ep`/`queue_command`, then ring the command doorbell when applicable. Allocation failure skips reset work and reaches cleanup. | `xhci_cleanup_halted_endpoint()` at source `1798–1826`, called at `2309–2311` with `EP_SOFT_RESET` |
| 14 (`COMP_RING_UNDERRUN`), 15 (`COMP_RING_OVERRUN`), 27 (`COMP_STOPPED_LENGTH_INVALID`) | Take the common cleanup continuation without endpoint reset. | `2302–2316` |
| Other codes, including values above 34 | Emit `ERROR Transfer event for unknown stream ring slot %u ep %u\n` and branch to the shared error tail. | `2317–2320`, then `err_out` at `2612–2621` |

The first mask in the Image is `0x0000000400000450`, whose set bits are
completion codes 4, 6, 10 and 34. The second mask is `0x0800c000`, selecting
codes 14, 15 and 27. The code-range gate accepts through `0x22` (34), with
larger values sent to the default error target at `0xffffff8008cbe8f0`.
That target loads the exact `unknown stream ring` string, passes slot and
endpoint values, and branches to the common error report at `e730`.

For negative `handle_tx_event()` results, the caller leaves `update_ptrs=1`;
unless the host is dying, the event handler advances the event ring dequeue
and returns 1 for another event (`xhci_handle_event():2664–2668, 2681–2697`).
The helper's `-ENODEV` therefore does not directly become the `xhci_irq()`
return value. This matches the factory common continuation at
`0xffffff8008cbe8ac`.

## Finding and limits

The checked ring-null completion-code handling and resulting source control
flow match. No confirmed source discrepancy or patch. No runtime completion
event, endpoint reset, allocation success or doorbell write is claimed. The
next adjacent open code begins the common completion-code switch at source
line 2330, whose factory dispatch uses the separately captured table at
`0xffffff8009b14bc4`.
