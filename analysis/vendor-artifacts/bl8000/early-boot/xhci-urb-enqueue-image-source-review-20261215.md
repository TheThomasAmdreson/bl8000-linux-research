# Factory `xhci_urb_enqueue()` versus active source

## Artifacts and identity

- Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`
- Exact KALLSYMS identity: `xhci_urb_enqueue$31ad97f862c16bf5e3df9ee13bccaf0e.cfi_jt`; body entry `0xffffff8008cb11c0`, range `0xffffff8008cb11c0..0xffffff8008cb179b`.
- Ghidra export: `xhci-urb-enqueue-ghidra-evidence-20261215.txt`, SHA-256 `02639f773fd2a8173f6a4af3f09387eb88a41f6045c7f23b0be5fa4823b84ff9`. Contains raw instructions, ReferenceManager incoming/outgoing references and pseudocode. Two incoming references are recorded (data ref at `0xffffff80092ce200` and CFI thunk call at `0xffffff8009252c70`); this is not a census of computed/indirect references.
- Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/host/xhci.c`, SHA-256 `f6550aa168f4c17d780be6e64ed3b8cde41cc6d046272c755855627eb4687d49`, `xhci_urb_enqueue()` at approximately lines 1450–1563.
- Factory embedded config is retained at `factory-image-ikconfig-embedded-20261215.config`; it enables `CONFIG_USB_XHCI_HCD=y`, `CONFIG_USB_XHCI_MTK=y`, `CONFIG_PREEMPT=y`, and has `CONFIG_INIT_ON_ALLOC_DEFAULT_ON` unset. Those settings contextualize compiled source, but do not establish runtime values of Image globals.

## Compared control flow

The body begins with the primary/shared-HCD selection and `xhci_check_args()` validation. It derives slot and endpoint indices, rejects inaccessible HCD and `VDEV_PORT_ERROR`, then computes TD count: isochronous packet count, two TDs for qualifying bulk OUT zero-packet requests, otherwise one. It allocates zeroed `urb_priv`, stores it in `urb->hcpriv`, and emits the enqueue tracepoint.

For full-speed control endpoint maxpacket changes, the Image follows the evaluate-context path before taking `xhci->lock`, with allocation/error cleanup. Under the lock it checks `XHCI_STATE_DYING`, stream-transition bits and `EP_SOFT_CLEAR_TOGGLE`; then dispatches endpoint types to the matching control, bulk, interrupt or isochronous queue helper. Queue/helper errors free `urb_priv` and clear `urb->hcpriv`; success preserves it. Both success and failure leave through the lock-release path and return the helper/status value. These gates, ordering and cleanup match the active source function at bounded source/control-flow scope.

The Image's warning/debug calls are conditional logging branches. `kzalloc` also expands into allocator-side instrumentation in the Image (including a conditional callback-list/preemption sequence); that is below the `xhci.c` source call and does not by itself establish a source mismatch. It depends on Image state and is not attributed to an observed runtime execution.

## Result and limits

No confirmed source discrepancy was found in the compared function, so no source edit was justified. This closes only the static URB-enqueue control-flow comparison. It does not show that the xHCI driver bound, that an URB was submitted at runtime, that a queue helper succeeded, or that USB ACM worked. The Ghidra C pseudocode has an undefined signature and auto-generated names; branch conclusions were checked against raw instructions and active C source. Compiled-object parity and runtime allocator/debug-hook state remain outside this check.
