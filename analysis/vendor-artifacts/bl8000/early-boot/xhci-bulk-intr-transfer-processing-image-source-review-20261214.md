# Factory xHCI bulk/interrupt transfer completion processing

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active `drivers/usb/host/xhci-ring.c` SHA-256: `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`

## Scope and evidence

This compares the bulk/interrupt arm of the inline `handle_tx_event()` in
factory `xhci_irq` (`0xffffff8008cbe1d4`), beginning at dispatch target
`0xffffff8008cbfc40`, with active `process_bulk_intr_td()` at
`drivers/usb/host/xhci-ring.c:2196–2252`. It includes the inner completion
table, byte-count calculation, overrun guard, and tail call to `finish_td()`.
It does not close control/isoc handlers or the behavior inside the common
`finish_td()` helper.

The saved Ghidra 12.2 project was queried once in `-readOnly -noanalysis`
mode. `xhci-bulk-intr-target-ghidra-instructions-20261214.json` records an
empty Listing instruction range at `0xffffff8008cbfc40–0xffffff8008cbfd23`;
this is an absent Ghidra Listing facet, not empty Image code. Ghidra's
read-only memory export at `0xffffff8009b14c0c` supplies the 28 table bytes.
`xhci-bulk-intr-table-ghidra-references-20261214.txt` records no incoming or
outgoing ReferenceManager edges at the table start. The dispatch uses a
computed indexed load, so that absence does not disprove the raw instruction's
table use. The outer `xhci_irq` JSON has pseudocode, but it does not render this
indirect handler arm; the exact arm pseudocode facet is unavailable.

The target blocks' raw instructions are retained in
`xhci-bulk-intr-transfer-processing-image-llvm-disassembly-20261214.s`, decoded
from exact Image bytes by LLVM 23.1.5 `llvm-objdump` using a minimal synthetic
ELF wrapper solely to assign the AArch64 address range. The Image VA base is
`0xffffff8008080000`; the retained byte range is file offsets
`0x00c3fc40–0x00c3ff8b` / VAs `0xffffff8008cbfc40–0xffffff8008cbff8b`.
No instruction is attributed to the Ghidra Listing for this range.

## Inner completion dispatch

At `0xffffff8008cbfc60–0xffffff8008cbfc88`, factory code computes
`completion_code - 1`, bounds the index to 0–27, loads an unsigned byte from
`0xffffff8009b14c0c`, scales it by four, and branches relative to
`0xffffff8008cbfc8c`. The table bytes map as follows:

| Completion code | Table byte | Factory target | Active source branch |
|---:|---:|---:|---|
| 1 (`COMP_SUCCESS`) | `0x00` | `0xffffff8008cbfc8c` | success warning predicate, then status 0 |
| 2–12 | `0x26` | `0xffffff8008cbfd24` | default length calculation |
| 13 (`COMP_SHORT_PACKET`) | `0x14` | `0xffffff8008cbfcdc` | status 0, then length calculation |
| 14–26, including `COMP_STOPPED` 26 | `0x26` | `0xffffff8008cbfd24` | default length calculation |
| 27 (`COMP_STOPPED_LENGTH_INVALID`) | `0x24` | `0xffffff8008cbfd1c` | zero event-TRB length and remaining, then length calculation |
| 28 (`COMP_STOPPED_SHORT_PACKET`) | `0x47` | `0xffffff8008cbfda8` | set actual length to remaining; common overrun guard |

The switch default for indices above 27 also goes to `0xffffff8008cbfd24`.
Completion-code values are confirmed by active `drivers/usb/host/xhci.h:1087,
1099,1112–1114`.

## Compared behavior

- Code 1 compares the event TRB with `td->last_trb` and checks `remaining`;
  either non-final TRB or nonzero remainder takes the warning/debug-log path.
  Both paths set `*status = 0`, matching source lines 2212–2221.
- Code 13 logs the transfer-length diagnostic when enabled, sets status to
  zero, and joins the common actual-length calculation, matching 2222–2227.
- Code 27 clears both `ep_trb_len` and `remaining`, then enters the common
  calculation, matching 2230–2233.
- Code 28 copies `remaining` to the URB actual-length field and goes directly
  to the shared `remaining > requested` check, matching 2228–2229 and
  2247–2250. If that check fires, the binary logs the bad length and clears
  actual length.
- The common path uses `requested - remaining` when the event TRB is the TD's
  last TRB. Otherwise it walks from ring dequeue toward the event TRB, ignores
  Link (`0x1800`) and No-op (`0x2000`) TRBs, sums preceding TRB lengths, adds
  the current TRB length, and subtracts `remaining`. This matches
  `sum_trb_lengths()` at lines 1961–1973 and `process_bulk_intr_td()` at
  2235–2246.
- The common tail passes `(xhci, td, event, ep, &status)` to the helper at
  `0xffffff8008cc4840`, consistent with the active `finish_td()` call at
  line 2252 and helper definition at lines 1914–1958. The factory address is identified as `finish_td` in the retained
  `xhci-irq-skip-isoc-helper-kallsyms-20261214.txt`; that helper's complete
  behavior is outside this comparison.

## Finding and limits

No confirmed discrepancy or source patch in this bounded bulk/interrupt
handler slice. This is static Image/source correspondence only; it does not
establish that a bulk/interrupt endpoint or any completion code occurred at
runtime. The completion table's Ghidra ReferenceManager xrefs are empty, and
the computed table dispatch prevents treating that as proof of no reference.
Control and isochronous handlers, full `finish_td()` factory-body comparison,
and wider USB provider/probe closure remain open. Checklist row 66 remains
Partial.
