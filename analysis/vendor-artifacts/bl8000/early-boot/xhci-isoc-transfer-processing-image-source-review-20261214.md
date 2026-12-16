# Factory xHCI isochronous transfer completion processing

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active `drivers/usb/host/xhci-ring.c` SHA-256: `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`

## Scope and evidence

This compares the isochronous arm reached after the endpoint-type selection
at `0xffffff8008cbfac8` in factory `xhci_irq`
(`0xffffff8008cbe1d4`) with active `process_isoc_td()` at
`drivers/usb/host/xhci-ring.c:2081–2163`. The scope includes per-frame
selection, completion-code switch, short-frame status, length selection,
transaction-error early return, URB length accumulation, and the common
`finish_td()` tail. It does not compare the complete factory `finish_td()`
body or all later giveback/URB cleanup.

The saved Ghidra 12.2 project was queried read-only with `-noanalysis` for
the 62-byte completion table at `0xffffff8009b14c28`.
`xhci-isoc-completion-table-ghidra-evidence-20261214.txt` records the bytes and
no incoming/outgoing ReferenceManager edges at the table start. Since the
switch is computed, this is not a complete xref inventory. The instruction
dispatch at `0xffffff8008cbfb24–fb44` is already retained in
`xhci-irq-noop-halt-cleanup-objdump-20261214.s`; its completion-arm bytes are
retained across that export and
`xhci-control-handler-image-llvm-disassembly-20261214.s` /
`xhci-bulk-intr-transfer-processing-image-llvm-disassembly-20261214.s`.
These are exact-Image disassemblies; LLVM 23.1.5 was used for the latter
exports with a minimal synthetic ELF wrapper only to assign VMAs. The saved
outer Ghidra pseudocode does not render this computed isoch arm, and the
Ghidra Listing does not contain its instruction objects. Exact-arm
pseudocode/xrefs are therefore unavailable; raw instructions and Ghidra table
bytes are the evidence used here.

## Completion table

At `0xffffff8008cbfaec–fb44`, the factory subtracts one from completion code,
bounds the index to 0–30, loads a halfword from `0xffffff8009b14c28`, scales
it by four, then branches relative to `0xffffff8008cbfb48`. The saved bytes
are `c7 00 d1 00 00 00 d4 00 d1 00 a3 00 d1 00 d1 00 d1 00 d1 00 d1 00 d1 00 dd 00 d1 00 d1 00 d1 00 d1 00 01 01 d1 00 d1 00 d1 00 a3 00 d1 00 d1 00 d1 00 df 00 05 01 12 01 d1 00 d1 00 00 00`.
This is 31 little-endian halfword entries. The meaningful destinations are:

| Completion code | Factory target | Active source behavior |
|---:|---:|---|
| 1 (`COMP_SUCCESS`) | `0xffffff8008cbfe64` | status 0 for no residue; otherwise short-frame status, sum only with `XHCI_TRUST_TX_LENGTH` |
| 2, 5, 7–12, 14–17, 19–21, 23–25, 29–30 | `0xffffff8008cbfe8c` | default status `-1`, sum prior/current TRB lengths |
| 3 (`COMP_BABBLE_DETECTED_ERROR`), 31 (`COMP_ISOCH_BUFFER_OVERRUN`) | `0xffffff8008cbfb48` | status `-EOVERFLOW`, actual length=requested |
| 4 (`COMP_USB_TRANSACTION_ERROR`) | `0xffffff8008cbfe98` | status `-EPROTO`; return 0 early if event TRB is not TD last TRB |
| 6 (`COMP_STALL_ERROR`), 22 (`COMP_INCOMPATIBLE_DEVICE_ERROR`) | `0xffffff8008cbfdd4` | status `-EPROTO`, actual length=requested |
| 13 (`COMP_SHORT_PACKET`) | `0xffffff8008cbfebc` | short-frame status, always sum TRB lengths |
| 18 (`COMP_BANDWIDTH_OVERRUN_ERROR`) | `0xffffff8008cbff4c` | status `-ECOMM`, actual length=requested |
| 26 (`COMP_STOPPED`) | `0xffffff8008cbfec4` | sum TRB lengths |
| 27 (`COMP_STOPPED_LENGTH_INVALID`) | `0xffffff8008cbff5c` | actual length 0; leave frame status untouched |
| 28 (`COMP_STOPPED_SHORT_PACKET`) | `0xffffff8008cbff90` | short-frame status, actual length=remaining |

Completion-code values are confirmed by active `drivers/usb/host/xhci.h:1087–
1116`.

## Compared field and length behavior

The entry path resolves the transfer ring, reads the event completion code and
residue, selects the current ISO frame via `urb_priv->num_tds_done`, reads that
frame's requested length and derives short-frame status from
`URB_SHORT_NOT_OK`; these correspond to source lines 2094–2103.

The table arms match the source switch at lines 2105–2152:

- Success with no residue stores status 0 and uses requested length. Success
  with residue stores short-frame status, and uses the summed TRB calculation
  only when `XHCI_TRUST_TX_LENGTH` is set.
- Short packet stores short-frame status and always uses the summed TRB length.
- Babble/isoch-overrun, incompatible/stall, and bandwidth-overrun store
  `-EOVERFLOW`, `-EPROTO`, and `-ECOMM`, respectively, and use requested
  length.
- USB transaction error stores `-EPROTO`; a non-final event TRB returns 0
  immediately, otherwise it uses the normal requested-length path.
- Stopped sums the TRB lengths; stopped-short stores short-frame status and
  uses residue as actual length; stopped-length-invalid uses zero length and
  preserves frame status.
- The default uses status `-1` and summed TRB length.

The common calculation uses `sum_trb_lengths()`, adds `ep_trb_len`, subtracts
`remaining`, stores the frame length and adds it to `urb->actual_length`, then
calls `finish_td()`. This matches lines 2154–2162 and the helper at
`xhci-ring.c:1961–1973`. The factory common tail calls `0xffffff8008cc4840`,
identified as `finish_td` in `xhci-irq-skip-isoc-helper-kallsyms-20261214.txt`;
its body is outside this review.

## Finding and limits

No confirmed discrepancy or source patch in this bounded isochronous-handler
slice. This static match does not establish a runtime isochronous endpoint or
completion. The computed table's ReferenceManager xrefs are empty and
incomplete for indirect control flow. Full factory `finish_td()` behavior and
remaining USB/provider/probe closure are still open; checklist row 66 remains
Partial.
