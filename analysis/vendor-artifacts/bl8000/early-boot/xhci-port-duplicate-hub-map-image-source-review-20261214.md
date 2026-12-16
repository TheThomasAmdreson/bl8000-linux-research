# Factory xHCI duplicate-port hub mapping — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence scope

The checked code is an inlined `xhci_add_in_port()` branch in factory
`xhci_mem_init` at `0xffffff8008cbb31c`. The complete saved caller evidence is
`xhci-mem-init-stock-disassembly-20261214.s`,
`xhci-mem-init-ghidra-pseudocode-20261214.c`, and its indexed xrefs. The
relevant decompiler branch is around lines 798–827 of that pseudocode. The
static source helper is `drivers/usb/host/xhci-mem.c:2355–2490`; the active
`struct xhci_port` fields are in `drivers/usb/host/xhci.h:1716–1722`.

The Image branch processes each port covered by an Extended Protocol
Capability entry. If a hardware-port record has no hub assignment, it stores
the selected root-hub pointer and `port_cap` pointer and increments that hub's
port count. If the record is already assigned, it emits the duplicate-entry
diagnostics. When the old and new hub pointers differ and the record is not
already marked duplicate, it decrements the old hub's count and writes
`0xff` to `hcd_portnum`. A duplicate mapping to the same hub, or an entry
already marked `0xff`, does not decrement again.

This matches active `xhci_add_in_port()` exactly: first assignment at
`xhci-mem.c:2465–2488`; duplicate warnings and cross-hub de-duplication at
`2468–2483`; the marker definition is `DUPLICATE_ENTRY == (u8)-1` in
`xhci.h:406–407`. The previously reviewed factory
`xhci_create_rhub_port_array` at `0xffffff8008cbcbe8` skips `hcd_portnum ==
0xff` before assigning sequential HCD port numbers, so the two reviewed
branches compose consistently.

Active `drivers/usb/host/xhci-mem.c` SHA-256 at review time:
`7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`.

## Result and limits

The duplicate ownership/count branch and its connection to root-hub array
construction match the factory pseudocode at this bounded scope. No source
patch was made. This does not establish the controller's actual Extended
Capability list, port map, runtime duplicate behavior, or xHCI probe result.
It closes only this source slice; row 66 remains Partial for broader MTU3,
provider and probe/defer closure. No build, test, config generation, device
access, boot, or flash was performed.
