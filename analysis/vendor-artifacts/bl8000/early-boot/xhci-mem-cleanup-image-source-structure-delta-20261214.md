# `xhci_mem_cleanup`: factory Image structure and source comparison

Date: 2026-12-14  
Scope: Image/source static comparison of the cleanup routine called by the `xhci_mem_init` failure tail.

## Identity and evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS: `xhci_mem_cleanup` at `0xffffff8008cba930`, next symbol `xhci_event_ring_setup` at `0xffffff8008cbaee0`.
- Ghidra body ranges: `0xffffff8008cba930..0xffffff8008cbac8b`, `0xffffff8008cbac94..0xffffff8008cbae83`, `0xffffff8008cbae90..0xffffff8008cbae9f`, `0xffffff8008cbaea8..0xffffff8008cbaedf`.
- Ghidra 12.2 DEV read-only export is saved as `xhci-mem-cleanup-stock-disassembly-20261214.s`, `xhci-mem-cleanup-ghidra-pseudocode-20261214.c`, and `xhci-mem-cleanup-xrefs-{in,out}-20261214.txt`. The Image symbol/callee lookup is `xhci-mem-cleanup-kallsyms-targets-20261214.txt`.
- Source compared: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/host/xhci-mem.c`, `xhci_mem_cleanup()` at lines 1840 onward. Source SHA-256 at review: `1287023832b565b263ddbf68dcddf63dbb8c1ecca045d02c23bab0499aac738a`.

## Confirmed common cleanup operations

The factory body calls `__cancel_work_timer` at `0xffffff800824f7a4` (KALLSYMS identity), `xhci_event_ring_cleanup` at `0xffffff8008cba874`, `xhci_cleanup_command_queue` at `0xffffff8008cbd938`, `xhci_ring_free` at `0xffffff8008cb740c`, `xhci_free_virt_devices_depth_first` at `0xffffff8008cb8f00`, `dma_pool_destroy` at `0xffffff80083ec208`, `kfree` at `0xffffff80083eee54`, and `dma_release_from_dev_coherent` at `0xffffff80082c4c00`. The active source contains corresponding cancellation, command-queue, ring/device cleanup and DMA-pool teardown operations. The event-ring helper is compatible with source ERST cleanup, but this export alone does not establish a one-to-one semantic mapping for that helper.

## Unresolved factory-only state paths

The factory pseudocode also walks and releases state addressed relative to the HCD at `param_1[0x13c]` (byte offset `0x9e0`), including per-port/per-list loops and a final free; handles a separate allocation at `param_1[0x34]` (offset `0x1a0`) with coherent DMA release callbacks; and clears/frees additional fields including indices `0x28c`, `0x28d`, `0x291`, `0x296`, `0x298`, and `0x299`. The active source cleanup has no direct references at these binary offsets because its C structure layout and names do not prove correspondence to the factory layout. Some observed loops may implement source-level concepts such as bandwidth or scratchpad cleanup, but this mapping is not established by this function alone.

This is a confirmed reverse-engineering gap: the active source cannot yet be claimed equivalent to the factory cleanup behavior. It is not enough evidence to patch C fields by guessed offsets. Recover the factory `xhci_hcd` extension/layout by pairing allocations and frees in `xhci_mem_init`, resolving relevant call targets and inspecting neighboring struct accesses. Then make a field-level source correction supported by those artifacts.

## Limits and next step

This review does not identify a runtime failure, prove a particular allocation was freed on device, or explain attempt 103. Ghidra references are the recorded reference-manager results; computed references may be absent. Xiaomi sources may help name generic APIs but are not evidence for BL8000 structure layout. Next, inspect the allocation sites in factory `xhci_mem_init` that populate these cleanup fields and compare their sizes, initialization and callbacks with this cleanup routine. Static only; no build, test, config generation, device access, boot or flash.


## Paired-allocation reconciliation — 2026-12-14

The later paired `xhci_mem_init` and event-ring exports resolve the earlier raw offsets in this note: `xhci+0x9e0` is the factory `rh_bw` array (`max_ports * 0x2b0`, including 16 interval lists); `xhci+0x1460` is `hw_ports` (`max_ports * 0x20`); indices `0x28d/0x291` are the USB2/USB3 hubs; indices `0x296/0x297` are `ext_caps/num_ext_caps`; indices `0x298/0x299` are `port_caps/num_port_caps`; and `xhci+0x1a0` is the 0x18-byte `scratchpad` descriptor. Sizes and consumers agree with active 4.19 structure definitions. Therefore the port/bandwidth/capability/scratchpad cleanup is not by itself evidence of a source gap. The confirmed unresolved source gap is secondary event-ring support: see `xhci-secondary-event-rings-image-source-review-20261214.md`.

## Bounded cleanup parity recheck — 2026-12-14

Rechecked the complete saved factory pseudocode above against the current
`xhci_mem_cleanup()` at active `drivers/usb/host/xhci-mem.c:2079–2171`,
the paired field map, and the separately reviewed
`xhci_event_ring_cleanup()` implementation. The early conclusion that factory
offsets `0x9e0` and `0x1a0` were unresolved is superseded by the allocation/free
reconciliation above and by the secondary-event-ring source recovery report.

At the checked cleanup-order and state-reset scope, factory and source agree
on: timer/work cancellation; event-ring cleanup; optional LPM command and
command-ring release; command-queue cleanup; root-port bandwidth interval
unlinking; descending virtual-device cleanup; four DMA-pool destructions;
DCBAA and scratchpad release; TT bandwidth-entry cleanup; root-hub count and
active-endpoint resets; hub, hardware-port, bandwidth, capability and PSI
array release; and the reviewed page-size and bus-suspend resets. The factory
field map is used only to join allocations, consumers and frees; binary
offsets are not copied into C.

This closes the earlier alleged structure delta for the mapped allocations
and cleanup fields represented by active 4.19 structures. It does not prove a
failure cleanup ran on a device, validate compiled structure layout, or
resolve a runtime indirect caller of secondary-ring callbacks. No source
discrepancy or patch was found in this cleanup pass. Checklist row 66 remains
Partial for broader MTU3/xHCI startup and USB boot-path closure. Static only;
no build, test, config generation, device access, boot or flash.

Current source identity for the recheck:
`drivers/usb/host/xhci-mem.c` SHA-256
`7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`.
