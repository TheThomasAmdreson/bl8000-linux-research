# Factory xHCI transfer completion-code switch — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active `drivers/usb/host/xhci-ring.c` SHA-256: `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`

## Scope and evidence

This closes one bounded branch in factory `xhci_irq` at VA
`0xffffff8008cbe1d4`, where `handle_tx_event()` is inlined: the common
completion-code switch after the `ep_ring == NULL` branch. Active source is
`drivers/usb/host/xhci-ring.c:2329–2459`, with constants in `xhci.h:1087–1121`.
The post-switch TD-list processing beginning at source line 2461 is not closed
by this report.

The factory code at `0xffffff8008cbe834–0xffffff8008cbe858` subtracts one from
the completion code, bounds the result through 35, loads a 16-bit table entry,
scales it by four and branches relative to `0xffffff8008cbe85c`. The 72 table
bytes at `0xffffff8009b14bc4` were read from the saved Ghidra project in
read-only/no-analysis mode (`xhci-irq-ring-null-table-ghidra-data-20261214.txt`).
The adjacent Ghidra Listing window
`xhci-irq-completion-switch-ghidra-window-20261214.txt` contains only the
shared event-loop continuation at `0xffffff8008cbe8ac`; it has no pre-existing
instructions or Function at the jump-table targets. Missing target bytes below
are therefore labeled exact-Image GNU AArch64 `objdump` output, not Ghidra
output:

- `xhci-irq-completion-switch-targets-objdump-20261214.s`
- `xhci-irq-completion-default-target-objdump-20261214.s`
- `xhci-irq-completion-common-target-objdump-20261214.s`
- `xhci-irq-completion-log-targets-objdump-20261214.s`

The live REA/Ghidra exact-instruction request for the first target returned no
Evidence and hit the client `timed out awaiting tools/call after 450s` error.
The REA session reports open with cleanup not pending. It was not retried. The
bounded local Ghidra 12.2 project query above completed read-only; the raw
instruction gaps were decoded from the verified Image using GNU objdump.

## Decoded table and source comparison

The table is indexed by `completion_code - 1`; listed targets are computed as
`0xffffff8008cbe85c + (uint16_entry * 4)`. Codes 0 and values above 36 take
the table's range/default path. Target addresses below are factory Image VAs.

| Completion code(s) | Factory target | Active source behavior | Result |
|---|---:|---|---|
| 1 `COMP_SUCCESS` | `0xffffff8008cbeb1c` | Zero transfer length goes to shared TD processing; a short successful transfer follows the `XHCI_TRUST_TX_LENGTH` / `last_td_was_short` handling, with rate-limited warning and short-packet continuation as needed (`2334–2345`). | Match |
| 2 `COMP_DATA_BUFFER_ERROR` | `0xffffff8008cbeb40` | Warn, set `-ENOSR`, continue (`2387–2392`). | Match |
| 3 `COMP_BABBLE_DETECTED_ERROR` | `0xffffff8008cbeb68` | Debug message, set `-EOVERFLOW` (`2374–2378`). | Match |
| 4 `COMP_USB_TRANSACTION_ERROR`, 36 `COMP_SPLIT_TRANSACTION_ERROR` | `0xffffff8008cbe85c` | Shared debug message “Transfer error…”, set `-EPROTO` (`2368–2373`). | Match |
| 5 `COMP_TRB_ERROR` | `0xffffff8008cbeb7c` | Warn, set `-EILSEQ` (`2380–2385`). | Match |
| 6 `COMP_STALL_ERROR` | `0xffffff8008cbeba4` | Debug message, set `EP_HALTED`, status `-EPIPE` (`2362–2367`). | Match |
| 7–12, 16–17, 19, 21, 24–25, 29–30, 32–35 | `0xffffff8008cbebcc` | Common default: codes 224–255 are vendor informational codes and become success; other codes warn “Unknown event condition…” and go to cleanup (`2450–2459`; helper at `1854–1865`). | Match |
| 13 `COMP_SHORT_PACKET` | `0xffffff8008cbf698` | Enter shared TD-list processing (`2344–2345`, `2461+`). | Match at switch boundary |
| 14 `COMP_RING_UNDERRUN` | `0xffffff8008cbebf8` | Debug message, conditionally report queued TDs, go to cleanup (`2403–2415`). | Match |
| 15 `COMP_RING_OVERRUN` | `0xffffff8008cbec40` | Debug message, conditionally report queued TDs, go to cleanup (`2416–2423`). | Match |
| 18 `COMP_BANDWIDTH_OVERRUN_ERROR` | `0xffffff8008cbec88` | Warn and continue (`2393–2397`). | Match |
| 20 `COMP_NO_PING_RESPONSE_ERROR` | `0xffffff8008cbec98` | Set `ep->skip`, debug message, go to cleanup (`2436–2441`). | Match |
| 22 `COMP_INCOMPATIBLE_DEVICE_ERROR` | `0xffffff8008cbecc8` | Warn, set `-EPROTO`, continue (`2443–2449`). | Match |
| 23 `COMP_MISSED_SERVICE_ERROR` | `0xffffff8008cbecf4` | Set `ep->skip`, debug message, go to cleanup (`2424–2435`). | Match |
| 26 `COMP_STOPPED` | `0xffffff8008cbed24` | Debug message, continue (`2347–2350`). | Match |
| 27 `COMP_STOPPED_LENGTH_INVALID` | `0xffffff8008cbed4c` | Debug message, continue (`2351–2355`). | Match |
| 28 `COMP_STOPPED_SHORT_PACKET` | `0xffffff8008cbed74` | Debug message, continue (`2356–2360`). | Match |
| 31 `COMP_ISOCH_BUFFER_OVERRUN` | `0xffffff8008cbedac` | Warn and continue (`2398–2402`). | Match |


The default target's high-bit test separates codes 224–255 from lower values;
its two dynamic-debug message paths and zero status agree with
`xhci_is_vendor_info_code()`. The non-vendor arm reaches the exact Image string
`ERROR Unknown event condition %u for slot %u ep %u , HC probably busted` and
the common cleanup continuation. Status immediates in the Image match
`-ENOSR`, `-EOVERFLOW`, `-EPROTO`, `-EILSEQ`, and `-EPIPE` for the mapped cases.
The target blocks for codes 14/15, 20/23, and 26–28 follow the source's cleanup,
skip-flag and shared TD-processing branches respectively.

The full factory Image SHA-256 was checked before analysis; source hash above
was recomputed during this review. The table entries, dispatch arithmetic,
representative log strings and branch targets are retained in the evidence
files. No config-dependent runtime logging state or completion-event execution
is inferred.

## Finding and limits

The common completion-code dispatch and its bounded per-code actions match the
active source. No confirmed source discrepancy and no source patch. This is
static control-flow parity only; it does not establish that any code occurred
on the phone. The subsequent TD queue lookup, skipped-TD loop, TRB membership,
completion processing and caller cleanup remain open. Checklist row 66 stays
Partial.
