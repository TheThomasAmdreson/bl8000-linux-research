# Factory `finish_td()` transfer-ring cleanup

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active `drivers/usb/host/xhci-ring.c` SHA-256: `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`

## Scope and evidence

Factory KALLSYMS identifies `finish_td` at VA `0xffffff8008cc4840`. One
read-only/no-analysis export from the saved Ghidra 12.2 project captured the
complete Ghidra body range `0xffffff8008cc4840–0xffffff8008cc4a33`: 125
instructions, decompiler output, and one entry ReferenceManager reference.
The original JSON is `xhci-finish-td-ghidra-evidence-20261214.json`; split
instruction, pseudocode and xref files are retained beside it. The source
comparison target is active `drivers/usb/host/xhci-ring.c:1914–1958`.

Ghidra names the function generically `FUN_ffffff8008cc4840`; the exact symbol
identity comes from
`xhci-irq-skip-isoc-helper-kallsyms-20261214.txt`. The Ghidra pseudocode has an
`undefined8` argument model and renders the function as `void`; source returns
`int`. This is not sufficient evidence of a source mismatch: on the checked
direct `xhci_irq` call at `0xffffff8008cbff88`, the returned value is ignored,
and the active caller also ignores each `process_*_td()` result
(`xhci-ring.c:2582–2589`). The function's early stopped-event return path does
not establish a meaningful return value in the factory ABI. A separate data
reference to `0xffffff80092ce5f8` contains the pointer `0xffffff8008cc4840`;
its context remains unknown, and it is not classified as a call site.

## Compared branches

- The function extracts slot and endpoint IDs from event flags, resolves the
  device, transfer ring and endpoint context, then reads the event completion
  code. This matches the setup in active `finish_td()` at lines 1925–1930.
- Completion codes 26 (`COMP_STOPPED`), 27
  (`COMP_STOPPED_LENGTH_INVALID`) and 28 (`COMP_STOPPED_SHORT_PACKET`) return
  before dequeue advancement or TD cleanup. The factory bit mask is
  `0x1c000000`, exactly bits 26–28; this matches lines 1932–1939.
- Code 6 (`COMP_STALL_ERROR`) takes the halted-endpoint reset path. Codes 3,
  4 and 36 (`COMP_BABBLE_DETECTED_ERROR`,
  `COMP_USB_TRANSACTION_ERROR`, `COMP_SPLIT_TRANSACTION_ERROR`) take it only
  when the endpoint context state equals `EP_STATE_HALTED` (2). The binary
  mask is `0x1000000018`; this matches
  `xhci_requires_manual_halt_cleanup()` at lines 1834–1851 and its use at
  1941–1950.
- The hard-reset block checks the device's port-error state, allocates a
  command with the non-sleeping `GFP_ATOMIC` flag, marks the endpoint halted,
  queues Reset Endpoint, sets hard-clear-toggle, calls
  `xhci_cleanup_stalled_ring`, and rings the command doorbell. The branch and
  helper actions match `xhci_cleanup_halted_endpoint()` at lines 1798–1825;
  the inlined hard-reset behavior was also checked in
  `xhci-irq-noop-hard-reset-image-source-review-20261214.md`.
- For all non-reset, non-stopped cases, the binary advances dequeue until
  `td->last_trb`, advances once more, then calls `xhci_td_cleanup()`. This
  matches lines 1951–1958. The reset path skips that direct dequeue loop but
  still reaches `xhci_td_cleanup()`, as does the active source after the
  helper returns.
- `xhci_td_cleanup()` is called at factory VA `0xffffff8008cc46d4`, resolved
  as `xhci_td_cleanup` by retained KALLSYMS. This report verifies the call and
  its arguments, not the callee's entire factory body.

The one Ghidra incoming ReferenceManager entry is a DATA ref from
`0xffffff80092ce5f8`. A read-only memory export confirms that address stores
the `finish_td` pointer. Adjacent words point to other xHCI functions, but the
surrounding table's role and any runtime consumer are not established. The
direct `BL` call from the inlined `xhci_irq` arm is preserved in exact-Image
disassembly; Ghidra did not record it as an incoming function reference.

## Finding and limits

No confirmed source discrepancy or patch in the checked `finish_td()` branch
logic. The completion-code gates, hard-reset and normal dequeue/cleanup paths
match active source at this scope. The helper's return-value representation is
not claimed equivalent at every machine-code call boundary; the identified
`xhci_irq` call ignores it, while the separate data pointer's use is unknown.
Factory `xhci_td_cleanup()` internals and wider USB/provider/probe closure
remain open. Checklist row 66 remains Partial.
