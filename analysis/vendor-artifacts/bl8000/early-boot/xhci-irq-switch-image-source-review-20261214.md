# Factory xHCI IRQ dispatch Image/source review

Date: 2026-12-14  
Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image VA base used by the retained exports: `0xffffff8008080000`  
Active source tree: `sources/linux-4.19.191-stock-reconstruction`

## Scope and evidence

This review covers one boot-relevant USB delivery edge: the factory HCD IRQ
slot into the generic IRQ wrapper, then xHCI interrupt and event-type dispatch.
It is a static Image/source comparison and does not establish that an IRQ or
any event occurred on the handset.

The saved Ghidra export `xhci-irq-ghidra-evidence-20261214.json` identifies the
factory body at `0xffffff8008cbe1d4` (`xhci_irq`). It contains raw instructions,
pseudocode and three recorded entry references. The computed event switch is
not recovered as a typed Ghidra jump table: its pseudocode reports zero table
entries and returns early at the computed branch. The Ghidra-defined body
ranges also omit several target blocks. The generic wrapper
`usb_hcd_irq` (`0xffffff8008c8a690`) has no Function object in that saved Ghidra
project; its bounded raw Ghidra instruction capture is
`usb-hcd-irq-raw-range-20261214.json` (`0xffffff8008c8a690–0xffffff8008c8a70c`).

The missing switch-target instruction bytes are preserved separately in
`xhci-irq-switch-targets-objdump-20261214.s`, decoded from the exact factory
Image with the repository's GNU AArch64 `objdump`. This is not a Ghidra
listing. The earlier saved Ghidra range capture
`xhci-irq-switch-targets-raw-range-20261214.json` contains Ghidra-defined
blocks only. Table bytes and address arithmetic are independently recorded in
`xhci-irq-switch-table-image-data-20261214.txt`; symbol lookup output is in
`xhci-irq-switch-symbols-kallsyms-20261214.txt`.

Factory xHCI IRQ callback evidence is in
`xhci-irq-callback-kallsyms-20261214.txt` and
`xhci-mtk-hc-driver-callback-table-image-bytes-20261214.txt`: the
`xhci_hc_driver.irq` slot at `0xffffff8009b149c8` contains CFI entry
`xhci_irq.cfi_jt` at `0xffffff8009253264`, which transfers to `xhci_irq` at
`0xffffff8008cbe1d4`. The adjacent factory wrapper target and exact symbol
addresses are recorded in the KALLSYMS lookup.

Active source SHA-256:

- `drivers/usb/core/hcd.c`: `70513370e94785e09fde53ee0952d267a463d1083ed8c1286c5d3c31963d320d`
- `drivers/usb/host/xhci-ring.c`: `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`

## Generic IRQ wrapper

Factory `usb_hcd_irq` raw instructions test the HCD state mask `0x41`; a dead
or hardware-inaccessible HCD returns IRQ_NONE. Otherwise it loads the driver's
IRQ callback from `usb_hcd->driver->irq`, performs the indirect-call CFI
sequence and returns IRQ_NONE only if that callback returns IRQ_NONE. This
matches active `drivers/usb/core/hcd.c:2509–2523` (`HCD_DEAD`,
`HCD_HW_ACCESSIBLE`, callback dispatch and IRQ result normalization).

## `xhci_irq` status and event loop

The retained factory Ghidra pseudocode and raw body show the following checked
branches, matching active `drivers/usb/host/xhci-ring.c:2741–2817`:

| Factory condition/path | Factory action | Active source |
|---|---|---|
| Operational status reads all ones | Call `xhci_hc_died`, return handled | `xhci-ring.c:2753–2757` |
| Event interrupt bit is clear | Return IRQ_NONE | `2760–2761` |
| Fatal status bit set | Warn, halt controller, return handled | `2763–2767` |
| Normal event interrupt | Clear status; set interrupter IP when MSI is disabled | `2770–2783` |
| xHCI state is dying/halted | Clear ERST event-handler-busy bit and return handled | `2785–2797` |
| Normal event-ring path | Drain events; update ERST dequeue every 0x80-loop threshold and once on exit; return handled | `2799–2816` |

The factory pseudocode shows a bounded event-loop counter with threshold
`0x80`, the same as `TRBS_PER_SEGMENT / 2` in the active source. This does not
prove the runtime register state, event-ring contents, or selected branch.

## Factory event switch table and branch mapping

Factory code computes an index from event flags as
`(((flags & 0xfc00) - 0x8000) >> 10)`, checks the unsigned index is below 7,
loads an unsigned byte from VA `0xffffff8009b14bbc`, multiplies that byte by
four, and branches relative to `0xffffff8008cbe4d0`. Raw Image bytes are
`00 56 32 4c 4c 4c 5a`. Exact targets and active-source cases:

| Index / TRB type | Table byte → target VA | Factory target evidence | Active source mapping |
|---|---|---|---|
| 0 / 32 transfer | `0x00` → `0xffffff8008cbe4d0` | Inlined transfer-event target; begins with `-EOPNOTSUPP` default and decodes slot/endpoint before transfer-ring handling | `xhci_handle_event()` type `TRB_TRANSFER` calls `handle_tx_event()` at `xhci-ring.c:2664–2668`; implementation `2260–2622` |
| 1 / 33 command completion | `0x56` → `0xffffff8008cbe628` | Direct call at `0xffffff8008cbe630` to KALLSYMS `handle_cmd_completion`, `0xffffff8008cc2a5c` | `TRB_COMPLETION` calls helper at `1366` and dispatch `2657–2659` |
| 2 / 34 port status | `0x32` → `0xffffff8008cbe598` | Inlined port-status target; checks completion status, extracts port ID and enters port validation/status work | `TRB_PORT_STATUS` calls `handle_port_status`; caller suppresses its generic dequeue increment at `2660–2663`, helper at `1558` |
| 3 / 35 unknown | `0x4c` → `0xffffff8008cbe600` | Shared unknown/vendor target; types 35–37 take `< 0xc000` branch to warning block `0xffffff8008cbe670` | `default` warns for non-vendor type at `2672–2679` |
| 4 / 36 unknown | `0x4c` → `0xffffff8008cbe600` | Same shared target and below-vendor warning branch | Same `default` branch |
| 5 / 37 unknown | `0x4c` → `0xffffff8008cbe600` | Same shared target and below-vendor warning branch | Same `default` branch |
| 6 / 38 device notification | `0x5a` → `0xffffff8008cbe638` | Inlined target checks slot/device and UDC pointer, then calls `0xffffff8008c7e324` for wake notification | `TRB_DEV_NOTE` calls `handle_device_notification()` at `2669–2671`, helper at `1509–1527` |

For event types 39–47, the computed index is outside the seven table entries;
the common target path classifies their masked value below `0xc000` and emits
the unknown-event warning. For types 48 and above it takes the vendor path.
Type 48 invokes command-completion handling only when the factory NEC-host
quirk bit is set. This matches active `handle_vendor_event()` at
`xhci-ring.c:1498–1507`. The factory Image contains a conditional vendor
message path and the same type-48/NEC condition before the call to
`0xffffff8008cc2a5c`.

The switch target disassembly was checked through
`0xffffff8008cbe680`; the long transfer and port-status case bodies continue
through additional discontiguous blocks included in the existing
`xhci_irq` raw export. This comparison maps the dispatch and its immediate
case behavior. It is not a complete instruction-by-instruction reconstruction
of every inlined transfer/port-status helper path or all called helpers.

## Finding and limits

No confirmed Image/source mismatch was found in the generic IRQ wrapper,
`xhci_irq` status/event-loop branches, or the seven-entry TRB event dispatch.
No kernel source patch was made. This closes only the reviewed static IRQ
dispatch slice; checklist row 66 remains Partial. Runtime IRQ delivery,
provider binding, event occurrence, USB response and LK-watchdog outcome are
not established. The exact final LK FDT/provider state is not needed to
establish this code's static table mapping, but is still required to attribute
runtime probe/IRQ outcomes.

## Ghidra facet follow-up

The installed REA/Ghidra skill advertises exact-address instruction/data
inspection. A REA Ghidra session on this 32,860,160-byte Image timed out during
startup at 390,000 ms; the remediation raised `ghidra.startup_timeout_ms` to
600,000 ms. A subsequent single-address call at
`0xffffff8008cbe4d0` ended with the client error `timed out awaiting
tools/call after 450s`, without REA Evidence. `binary_session` afterwards
reported the target open and `cleanup_pending=false`; that state does not
prove the timed-out call stopped. The unchanged REA request was not repeated.

To reuse the existing analysis instead of re-importing the Image, Ghidra 12.2
was then queried directly from saved project
`analysis/vendor-artifacts/bl8000/ghidra-project/bl8000-vendor-4.19-corrected.gpr`
with `-readOnly -noanalysis`. `xhci-irq-switch-targets-ghidra-window-20261214.txt`
records the existing instructions in `0xffffff8008cbe4d0..0xffffff8008cbe6ac`:
Ghidra has no containing function/instruction at the start target `e4d0`; it
does retain the common unknown/vendor instructions at `e600`, `e670`, and
`e6ac`. This confirms that the missing case-body instructions were not
available in the saved Ghidra Listing, rather than a failure to include an
existing Listing facet. `xhci-irq-switch-table-ghidra-data-20261214.txt`
records all seven table bytes read from the saved Program at
`0xffffff8009b14bbc`; they match both direct Image extraction and target
arithmetic. These two Ghidra outputs are narrow read-only project exports;
the undefined transfer/port/device case blocks remain sourced from the
exact-Image GNU AArch64 `objdump` listing.
