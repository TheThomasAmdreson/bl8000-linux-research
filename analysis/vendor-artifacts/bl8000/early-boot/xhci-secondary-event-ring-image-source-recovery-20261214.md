# BL8000 secondary xHCI event-ring source recovery

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Scope: static source reconstruction from retained factory Image exports. No
build, runtime or compiled-layout claim.

## Factory evidence and restored source

Reused the saved read-only Ghidra exports and paired allocation/free review in
`xhci-secondary-event-rings-image-source-review-20261214.md`. The factory
Image identifies these functions:

| Factory function | Image VA | Restored active source |
|---|---:|---|
| `xhci_event_ring_setup` | `0xffffff8008cbaee0` | `drivers/usb/host/xhci-mem.c:1840` |
| `xhci_sec_event_ring_setup` | `0xffffff8008cbb100` | `drivers/usb/host/xhci-mem.c:1899` |
| `xhci_event_ring_init` | `0xffffff8008cbb214` | `drivers/usb/host/xhci-mem.c:2044` |
| `xhci_sec_event_ring_cleanup` | `0xffffff8008cba594` | `drivers/usb/host/xhci-mem.c:1992` |
| `xhci_event_ring_cleanup` | `0xffffff8008cba874` | `drivers/usb/host/xhci-mem.c:2022` |
| `xhci_handle_sec_intr_events` | `0xffffff8008cba3dc` | `drivers/usb/host/xhci-mem.c:1931` |
| `xhci_get_sec_event_ring_phys_addr` | `0xffffff8008cb4c28` | `drivers/usb/host/xhci.c:5221` |

Added the three factory-backed fields: secondary register-set pointer array
beside `ir_set`, and secondary ring/ERST arrays beside the primary ring/ERST
in `drivers/usb/host/xhci.h`. `xhci_mem_init()` now calls
`xhci_event_ring_init(xhci, GFP_KERNEL)`; the factory callsite loads that
constant flag value. `xhci_mem_cleanup()` calls
`xhci_event_ring_cleanup()`. The xHCI callback table now fills setup, cleanup
and secondary phys-address slots `+0x168`, `+0x170`, and `+0x178`, before the
previously restored transfer-ring callback at `+0x180`. Factory `+0x188`
remains null and stop-endpoint is at `+0x190`.

## Branch and ownership mapping

- `xhci_event_ring_init` stores `HCS_MAX_INTRS(hcs_params1)`, selects
  interrupter 0, sets up the primary ring/ERST, then allocates `max_interrupters`
  entries for `sec_ir_set`, `sec_event_ring`, and `sec_erst`. The three arrays
  and their element sizes agree with the factory allocation expressions and
  paired cleanup. Failure returns `-ENOMEM` after any successful prefix,
  leaving cleanup to the enclosing `xhci_mem_init()` failure route.
- `xhci_event_ring_setup` allocates one event ring and ERST, programs ERST
  size/base and dequeue registers, clears EHB while preserving other selected
  bits, and returns allocation/setup status. The primary inline setup in the
  former active source was replaced with this shared helper; the helper's
  register path follows the saved factory setup listing. The prior source's
  TRB-math check remains immediately after the helper call.
- `xhci_sec_event_ring_setup` rejects halted state, absent arrays and
  `intr_num >= max_interrupters`, returns success for an already initialized
  ring, selects `run_regs->ir_set[intr_num]`, then invokes the common setup
  helper with `GFP_KERNEL`.
- `xhci_sec_event_ring_cleanup` rejects `intr_num >= max_interrupters`; when
  ERST entries exist it drains pending events, frees the coherent ERST and
  clears its entries pointer, then frees and clears the ring. The enclosing
  cleanup iterates `1..max_interrupters-1`, frees/clears all three arrays,
  then frees/clears primary ERST and ring.
- `xhci_handle_sec_intr_events` disables/acks the per-interrupter pending
  interrupt, reads ERDP, returns on zero dequeue, finds the corresponding
  TRB, scans cycle state through the ring, updates ERDP when the next software
  dequeue differs, and sets EHB on writeback. Its factory KALLSYMS identity,
  pseudocode and xrefs are retained in the named handler export files.
- `xhci_get_sec_event_ring_phys_addr` returns zero for `intr_num >
  max_interrupters`; otherwise, while not halted and with ring/first segment,
  it creates the 0x1000 SG table, returns segment DMA through the argument and
  the backing page physical address. This deliberately preserves the factory
  strict-`>` test even though setup/cleanup use `>=`; equality can pass the
  getter's guard. That is a factory boundary inconsistency, not a proposed
  correction.

## Dispatch evidence and limits

The saved callback table and CFI entries support the three xHCI callback
assignments. The read-only reference-manager query found data references to
the CFI entry, but no ordinary code caller for the CFI entry or pointer slots.
Computed/indirect references and external modules are not excluded. Thus the
source implementation and callback wiring are established from the Image;
whether a particular boot allocates or uses a secondary ring, which
interrupter index is passed, and whether an external consumer calls the API
remain unknown. Do not derive those runtime facts from attempt #103.

Xiaomi Ruby and the BL8000 sibling tree contain comparable API names and
algorithms and were used as source-shape cross-checks only. Branch/slot claims
above come from BL8000 factory exports and table bytes.

Active source SHA-256 after this restoration:

- `drivers/usb/host/xhci.c`:
  `f6550aa168f4c17d780be6e64ed3b8cde41cc6d046272c755855627eb4687d49`
- `drivers/usb/host/xhci-mem.c`:
  `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`
- `drivers/usb/host/xhci.h`:
  `296851de6cfcc4bc81fc7e54ddf014840553786df226647732eb51701db10bbf`

No build, test, config generation, device access, boot or flash was performed.
