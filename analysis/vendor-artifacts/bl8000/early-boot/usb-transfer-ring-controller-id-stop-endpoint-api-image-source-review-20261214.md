# Factory USB transfer-ring, controller-id, and stop-endpoint APIs

Date: 2026-12-14  
Scope: static Image-to-source review of the adjacent exported USB APIs and
`hc_driver` callback slots. No runtime or build claim.

## Artifact identity and Ghidra evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Read-only exports from the saved `bl8000-vendor-4.19-corrected` project,
analysis disabled, are split into per-function raw instruction, pseudocode,
and xref files in this directory for the following functions:

| Factory function | Address |
|---|---:|
| `usb_get_xfer_ring_phys_addr` | `0xffffff8008c7dec8` |
| `usb_hcd_get_xfer_ring_phys_addr` | `0xffffff8008c89e1c` |
| `usb_get_controller_id` | `0xffffff8008c7def0` |
| `usb_hcd_get_controller_id` | `0xffffff8008c89ea8` |
| `usb_stop_endpoint` | `0xffffff8008c7df18` |
| `usb_hcd_stop_endpoint` | `0xffffff8008c89f1c` |
| `xhci_stop_endpoint` | `0xffffff8008cb4f98` |

KALLSYMS additionally identifies `xhci_get_xfer_ring_phys_addr` at
`0xffffff8008cb4db8`. The saved Ghidra program has no Function object at that
entry, so a separate read-only listing query exported the raw instructions
through `0xffffff8008cb4f97` and recorded its incoming data/CFI references.
It did not create a function or alter the saved project. Pseudocode remains
unavailable for that address in this project; the sibling source is only a
comparison aid.

## Factory callback-table evidence

The factory `xhci_hc_driver` object begins at `0xffffff8009b149b0`.
Instructions and KALLSYMS resolve its adjacent tail slots:

| Driver-relative slot | Factory target |
|---:|---|
| `+0x168` | `xhci_sec_event_ring_setup` CFI entry |
| `+0x170` | `xhci_sec_event_ring_cleanup` CFI entry |
| `+0x178` | `xhci_get_sec_event_ring_phys_addr` CFI entry |
| `+0x180` | `xhci_get_xfer_ring_phys_addr` CFI entry `0xffffff8009253908` |
| `+0x188` | zero |
| `+0x190` | `xhci_stop_endpoint` CFI entry `0xffffff80092595e0` |

The raw bytes for `+0x180..+0x198` and the matching KALLSYMS lookups are
retained beside this report. These establish the table contents, not a
runtime call. `usb_get_controller_id` is an exported generic API, while the
xHCI table's `get_core_id` slot is null; whether any caller invokes that API
for this HCD is not established.

## Checked API control flow

- `usb_get_xfer_ring_phys_addr` returns zero for `USB_STATE_NOTATTACHED`,
  otherwise calls `usb_hcd_get_xfer_ring_phys_addr`. The HCD helper returns
  zero unless `HCD_RH_RUNNING(hcd)`, then forwards HCD, device, endpoint, and
  DMA-output pointer through callback slot `+0x180`.
- `usb_get_controller_id` returns `-EINVAL` for `USB_STATE_NOTATTACHED` and
  otherwise calls the HCD helper. That helper returns `-EINVAL` unless the
  root hub is running, then calls the callback at slot `+0x188`.
- `usb_stop_endpoint` directly calls `usb_hcd_stop_endpoint`; that helper
  forwards HCD, device, and endpoint through callback slot `+0x190`, without
  an additional `HCD_RH_RUNNING` gate.
- `xhci_get_xfer_ring_phys_addr` raw instructions show the shared-HCD to
  primary-HCD selection, `xhci_check_args(..., 1, true, __func__)` gate,
  endpoint-index/slot selection, transfer-ring and first-segment null checks,
  0x1000-byte DMA SG-table operation, first-segment DMA output, page-to-
  physical conversion, SG-table release, and stack-canary check. Its raw
  branch sequence agrees with Xiaomi Ruby `xhci.c:5273-5310`; factory
  instructions, not that comparison, define BL8000 behavior.
- `xhci_stop_endpoint` raw/pseudocode confirms argument null checks, primary
  HCD selection, command allocation, endpoint/slot validation, stop-command
  queueing and completion wait/timeout handling. Full behavioral parity with
  source is not claimed in this bounded API review.

## Active reconstruction gap and correction

The active generic USB core initially lacked the transfer-ring, controller-id,
and stop-endpoint declarations, wrappers, helper dispatches, exports, and
tail members. Those confirmed generic gaps were restored in `usb.c`, `hcd.c`,
`usb.h`, and `hcd.h`. The xHCI transfer-ring getter and stop-endpoint bodies
and their `xhci_hc_driver` assignments have since been restored from the
bounded review in `xhci-transfer-ring-stop-endpoint-image-source-review-20261214.md`.
The three secondary-event-ring xHCI implementations and table assignments
remain open.

The `+0x188` zero qword means the BL8000 xHCI object has no `get_core_id`
callback, even though the generic API/helper exist. Do not invent an xHCI
implementation or infer external-module use from the export alone. No build,
test, config generation, device access, boot, or flash was performed.
