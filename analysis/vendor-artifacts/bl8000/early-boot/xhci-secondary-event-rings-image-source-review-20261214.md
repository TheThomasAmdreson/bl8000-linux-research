# BL8000 xHCI primary and secondary event-ring path

Date: 2026-12-14  
Scope: factory Image startup allocation, event-ring setup/cleanup helpers, and active-source parity. Static only.

## Artifact identity

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Relevant KALLSYMS symbols and Image addresses:

| Symbol | VA | Checked role |
|---|---:|---|
| `xhci_event_ring_init` | `0xffffff8008cbb214` | Primary setup plus secondary-interrupter allocations; called by `xhci_mem_init` at `0xffffff8008cbb80c` |
| `xhci_event_ring_cleanup` | `0xffffff8008cba874` | Cleans secondary rings, arrays, primary ERST/ring |
| `xhci_sec_event_ring_cleanup` | `0xffffff8008cba594` | Per-interrupter cleanup; includes handler drain and DMA release |
| `xhci_event_ring_setup` | `0xffffff8008cbaee0` | Allocates ring/ERST and programs one interrupter register set |
| `xhci_sec_event_ring_setup` | `0xffffff8008cbb100` | Conditional per-interrupter setup wrapper calling `xhci_event_ring_setup` |

The boundary lookup is in `xhci-secondary-event-ring-kallsyms-boundaries-20261214.txt`. Read-only Ghidra raw listings, pseudocode and reference lists for all five symbols are adjacent under `xhci-event-ring-*` and `xhci-sec-event-ring-*`. One batched export pass used the existing project; the project was opened read-only with analysis disabled.

## Factory behavior established from the Image

`xhci_event_ring_init` reads the interrupter count from the high-capability register at HCD-relative byte `+0x44`, stores the count byte at `+0x61`, initializes the primary event ring through `xhci_event_ring_setup`, then allocates secondary-interrupter arrays sized from that count: two pointer arrays of `count * 8` and one descriptor array of `count * 0x20`. The helper returns the primary setup error, or `-ENOMEM` for failed secondary-array allocations.

`xhci_event_ring_setup` creates a one-segment event ring using `xhci_ring_alloc`, creates the ERST using `xhci_alloc_erst`, writes ERST size/base and dequeue pointer to the supplied interrupter register set, and returns the allocation/setup status. `xhci_sec_event_ring_setup` first resolves the primary HCD when called for the shared HCD; it checks a controller-state bit, array availability, and `index < count`, chooses the per-interrupter register set and metadata, then calls the common setup helper. Its CFI entry at `0xffffff80092546e4` is an unconditional branch to this body; neighboring entry `0xffffff80092546e0` branches to `xhci_sec_event_ring_cleanup`. A 64-byte pointer region beginning at `0xffffff80092ce438` contains the contiguous KALLSYMS-resolved targets `xhci_sec_event_ring_cleanup`, a trace helper, `xhci_event_ring_cleanup`, `xhci_mem_cleanup`, `xhci_event_ring_setup`, `xhci_sec_event_ring_setup`, `xhci_event_ring_init`, and `xhci_mem_init`; the sec-setup pointer is at `0xffffff80092ce460`. This confirms a function-pointer table and the CFI entry, but not the runtime caller or index selection.

`xhci_event_ring_cleanup` iterates indices `1..count-1` through `xhci_sec_event_ring_cleanup`, frees its three secondary arrays, frees the primary ERST, and frees/clears the primary event ring. The per-index cleanup validates the index, invokes `xhci_handle_sec_intr_events`, releases the corresponding secondary ERST through the device DMA callback, frees the ring, and clears its pointer. Factory KALLSYMS resolves that handler as `xhci_handle_sec_intr_events` at `0xffffff8008cba3dc`. Its saved body masks the interrupter event-dequeue pointer, scans the selected software ring for the next cycle-state transition, and writes the new ERDP value for that interrupter. It returns immediately for a zero dequeue pointer and warns if the resulting software ring lookup fails.

## Paired factory allocation/free field map

The adjacent `xhci_mem_init` and `xhci_mem_cleanup` exports resolve the previously raw fields by matching allocation sizes, initialization patterns, consumers, and active 4.19 structure definitions:

| Factory expression | Factory allocation/use evidence | Active-source semantic member | Confidence |
|---|---|---|---|
| `xhci + 0x9e0` (`param_1[0x13c]`) | `max_ports * 0x2b0`; initializes 16 endpoint-list heads per port; cleanup iterates the same dimensions | `rh_bw`; source has 16 `XHCI_MAX_INTERVAL` entries and `sizeof(struct xhci_root_port_bw_info) == 0x2b0` from field sizes/alignment | High |
| `param_1[0x28c]` (byte offset `0x1460`) | `max_ports * 0x20`; each entry gets port-register address and hardware port number; cleanup frees it | `hw_ports`; `struct xhci_port` is 0x20 bytes | High |
| `param_1[0x28d]`, `param_1[0x291]` | passed to the USB2/USB3 root-port-array builders; adjacent fields count ports; cleanup frees arrays and zeroes counts | `usb2_rhub`, `usb3_rhub` | High |
| `param_1[0x296]`, `param_1[0x297]` | count of protocol entries; backing allocation uses 4 bytes per entry and stores capability words | `ext_caps`, `num_ext_caps` | High |
| `param_1[0x298]`, `param_1[0x299]` | one 0x10-byte record per protocol entry; per-record PSI arrays are later released | `port_caps`, `num_port_caps` | High |
| `param_1[0x34]` (byte offset `0x1a0`) | 0x18-byte cache allocation; contains DMA address array, buffer pointer array and scratchpad count | `scratchpad` (`sp_array`, `sp_dma`, `sp_buffers`) | High |
| `param_1[0x13d..0x140]` | Image strings and `dma_pool_destroy` calls distinguish input/device, ring-segment and two stream pools | `device_pool`, `segment_pool`, `small_streams_pool`, `medium_streams_pool` | High |

This map shows that the factory cleanup's port-bandwidth, port, capability, hub and scratchpad operations have active-source semantic counterparts. Their numeric offsets must not be copied into C; the source compiler lays out its structure independently. The detailed offsets and allocation-size reasoning are recorded in the accompanying `xhci-mem-cleanup-image-source-structure-delta-20261214.md` reconciliation addendum.

## Confirmed source gap and correction status

Active `drivers/usb/host/xhci-mem.c::xhci_mem_init()` allocates only `xhci->event_ring` and one ERST. It has no secondary interrupter count field, arrays, per-interrupter setup/cleanup path or `xhci_handle_sec_intr_events` implementation; `xhci.h` likewise has no corresponding secondary-event-ring members, and these names are absent from the active xHCI source search. The Image's `xhci_event_ring_init` is an unconditional call from `xhci_mem_init`, although the number of secondary rings and later per-index setup are hardware/state dependent. Thus factory support is present; whether a secondary ring was active on a particular boot cannot be concluded from this static review.

This was a confirmed behavior gap. It has now been restored in the active
reconstruction using the retained factory listings/pseudocode for setup,
cleanup, initialization, the handler and the physical-address callback, plus
the factory callback-table slots. The implementation adds the three
secondary arrays with the factory count, routes primary setup through the
shared helper, performs the captured cleanup order, and preserves the factory
getter's `intr_num > max_interrupters` check. The strict-greater-than check
admits equality while setup/cleanup reject equality. This boundary
inconsistency is factory behavior and remains deliberate. See
`xhci-secondary-event-ring-image-source-recovery-20261214.md` for branch
mapping and source hashes.

The saved references still do not identify a normal in-image indirect caller
or runtime interrupter index. That limits claims about use on a particular
boot, but does not erase the exported generic API/callback implementation
present in the factory Image. Xiaomi sources guided source/API names and were
not treated as proof of BL8000 runtime use.

## Limits and next step

The CFI entry and pointer table are statically identified, but the dynamically
selected caller and argument/index flow remain open. Do not infer the runtime
index, provider/interrupter count, or attempt-103 behavior from this. The
source implementation is restored; continue with another independently
checkable boot-critical edge. No build, test, config generation, device
access, boot or flash was performed.


## Additional static dispatch query — 2026-12-14

A read-only Ghidra reference-manager query checked every 8-byte pointer slot in `0xffffff80092ce438..0xffffff80092ce470` and the CFI entry `0xffffff80092546e4`. It found no recorded references to those eight pointer slots. The CFI entry has two DATA references (`0xffffff80092f9d20`, `0xffffff8009b14b18`) and no recorded code caller. This does not exclude computed/indirect references or calls absent from the imported reference database. The result is retained in `xhci-secondary-event-table-references-20261214.txt`; the raw Ghidra log is adjacent. The dynamic caller and index flow remain unresolved.
