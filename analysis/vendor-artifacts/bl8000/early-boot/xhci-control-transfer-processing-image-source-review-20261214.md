# Factory xHCI control-transfer completion processing

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active `drivers/usb/host/xhci-ring.c` SHA-256: `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`

## Scope and evidence

This compares the control-transfer arm in factory `xhci_irq`
(`0xffffff8008cbe1d4`), entered at `0xffffff8008cbfb9c`, with active
`process_ctrl_td()` at `drivers/usb/host/xhci-ring.c:1979–2076`. The checked
scope includes completion-code dispatch, the nested stopped-event TRB-type
table, control stage/status and actual-length decisions, and the common
`finish_td()` call. It does not audit the complete factory `finish_td()` body,
the isochronous arm, or later URB cleanup.

The saved Ghidra 12.2 project was queried read-only with `-noanalysis`.
`xhci-control-handler-ghidra-window-20261214.txt` records no instruction
objects from `0xffffff8008cbfb9c` through `0xffffff8008cbfc3c`. The same saved
project supplies 72 bytes at completion table VA `0xffffff8009b14c66` and four
bytes at nested TRB-type table VA `0xffffff8009b14cae`, with empty
ReferenceManager incoming/outgoing lists at both table starts. The computed
indexed dispatch means these empty lists do not establish that the tables are
unreferenced. `xhci_irq-ghidra-evidence-20261214.json` has outer pseudocode,
but it does not render this computed control-handler arm. This arm's
pseudocode and Ghidra Listing instruction facets are therefore missing.

Raw instructions are in
`xhci-control-handler-image-llvm-disassembly-20261214.s`, decoded from exact
Image bytes with LLVM 23.1.5 `llvm-objdump` using a minimal synthetic ELF
wrapper solely to assign the AArch64 VMA. Factory Image VA base is
`0xffffff8008080000`; the retained range is file offsets
`0x00c3fb9c–0x00c4009f` / VAs `0xffffff8008cbfb9c–0xffffff8008cc009f`.
The saved Ghidra project is not credited with these raw instructions.

## Completion-code switch

At `0xffffff8008cbfbe0–0xffffff8008cbfc08`, factory code extracts completion
code from the event, computes code minus one, bounds the index to 0–35, loads a
halfword from `0xffffff8009b14c66`, scales it by four, and branches relative
to `0xffffff8008cbfc0c`. Decoding all 36 halfwords gives these meaningful
routes (all unlisted in-range codes share the default target
`0xffffff8008cbffdc`; code values outside 1–36 also take that default):

| Completion code | Factory target | Active source behavior |
|---:|---:|---|
| 1 (`COMP_SUCCESS`) | `0xffffff8008cbfdf4` | require `TRB_STATUS` for success; otherwise warn and set `-ESHUTDOWN` |
| 3, 4, 36 | `0xffffff8008cbfc0c` | check halted endpoint before the manual-halt/stall path |
| 6 (`COMP_STALL_ERROR`) | `0xffffff8008cbfc28` | stall-error path |
| 13 (`COMP_SHORT_PACKET`) | `0xffffff8008cbfe08` | status 0, then common control-stage/length handling |
| 26 (`COMP_STOPPED`) | `0xffffff8008cbfe10` | nested TRB-type dispatch |
| 27 (`COMP_STOPPED_LENGTH_INVALID`) | `0xffffff8008cc009c` | go to `finish_td()` without changing actual length here |
| 28 (`COMP_STOPPED_SHORT_PACKET`) | `0xffffff8008cbfe48` | use remaining length for DATA/NORMAL; warn for SETUP/STATUS |

The completion constants are active `drivers/usb/host/xhci.h:1087–1121`.
The default/error arm at `0xffffff8008cbfc0c` checks the endpoint state. Its
state-2 (`EP_STATE_HALTED`) route joins the stall handling, while the other
states continue through the ordinary default path. This matches
`xhci_requires_manual_halt_cleanup()` at `xhci-ring.c:1834–1851` and the
default-to-STALL fallthrough in `process_ctrl_td()` at lines 2038–2051 for
codes 3, 4 and 36.

## Stopped-event TRB-type switch and stage handling

For code 26, instructions at `0xffffff8008cbfe10–0xffffff8008cbfe34` index
four byte offsets from table `0xffffff8009b14cae`, relative to base
`0xffffff8008cbfe38`. Table bytes are `00 94 00 97`:

| TRB type | Factory target | Active source behavior |
|---|---|---|
| 1 (`TRB_NORMAL`) | `0xffffff8008cbfe38` | `requested - remaining` |
| 2 (`TRB_SETUP`) | `0xffffff8008cc0088` | actual length 0 |
| 3 (`TRB_DATA`) | `0xffffff8008cbfe38` | `requested - remaining` |
| 4 (`TRB_STATUS`) | `0xffffff8008cc0094` | actual length `requested` |

TRB type constants are active `xhci.h:1346–1352`. Out-of-range types take
the warning path at `0xffffff8008cc0068`. These destinations match the nested
`COMP_STOPPED` switch at `xhci-ring.c:2019–2035`.

The remaining control cases also agree with `process_ctrl_td()`:

- Success code 1 branches on `TRB_STATUS`; the status-stage branch sets
  status 0 and preserves an already-set URB length, otherwise loads requested
  length. Non-status success logs and sets `-ESHUTDOWN`.
- Short packet code 13 sets status 0, then routes SETUP to finish, DATA/NORMAL
  through `requested - remaining` and `urb_length_set`, or STATUS through the
  requested-length rule.
- Stopped-short code 28 stores `remaining` for DATA/NORMAL; other control
  stages take the warning route and then finish.
- Stopped-length-invalid code 27 goes directly to the shared finish call.
- Stall code 6 and the halted manual-cleanup cases set actual length to
  `requested - remaining` for DATA/NORMAL, or zero when no URB length was
  already recorded; the ordinary path preserves SETUP/status-stage rules.
- The common finish call at `0xffffff8008cbff74–ff8c` passes xHCI, TD, event,
  endpoint and status-pointer arguments to `0xffffff8008cc4840`, identified as
  `finish_td` in `xhci-irq-skip-isoc-helper-kallsyms-20261214.txt`; the helper
  body itself is outside this review.

## Finding and limits

No confirmed discrepancy or source patch in this bounded control-handler
slice. Static Image/source correspondence does not establish a runtime control
transfer or completion code. The exact table-start Ghidra xrefs are empty and
the computed jumps are not covered by a complete xref inventory. The
isochronous handler and full factory `finish_td()` comparison remain open;
checklist row 66 remains Partial.

## Ghidra bounded-range addendum — 2026-12-15

To fill the missing Listing facet only, the saved project was copied to a
temporary project under `/tmp`; the archived project was left untouched. A
bounded Ghidra script decoded `0xffffff8008cbfb9c–0xffffff8008cbfc3c` in that
copy. The export `xhci-control-transfer-target-ghidra-range-20261215.txt`
(SHA-256 `c73c6cee44931b55d28600ca1dbac402d6e3b3f4360df2d7920f522ce8a89f8f`)
contains 19 instructions from the control arm's initial completion-code and
ring lookup setup through its computed jump-table branch at
`0xffffff8008cbfc08`. Its decoded bytes and branch agree with the exact-Image
LLVM listing already compared above. This does not export the computed case
targets, so the complete handler comparison continues to rely on the
separately labeled LLVM disassembly and Ghidra table-byte exports; the outer
`xhci_irq` pseudocode still does not render this inline arm. No source change
or runtime transfer claim.
