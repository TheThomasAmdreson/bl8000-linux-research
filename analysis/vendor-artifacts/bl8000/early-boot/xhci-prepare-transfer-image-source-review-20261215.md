# Factory `prepare_transfer()` versus active source

## Identity and retained evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- Exact KALLSYMS symbol: `prepare_transfer`, entry `0xffffff8008cc0e2c`, body `0xffffff8008cc0e2c..0xffffff8008cc0f93`.
- Ghidra export: `xhci-prepare-transfer-ghidra-evidence-20261215.txt`, SHA-256 `b6a8c998d4a9d0be65332e959ccea9b6eb755b61cda2038cf4c9d1db5d53b46c`; raw instructions, pseudocode and direct ReferenceManager refs are included. Five incoming references are recorded: four direct calls from the bulk/control/isoc queue paths and one data ref. Computed/indirect refs are not excluded.
- KALLSYMS callee mapping: `xhci-prepare-transfer-symbol-map-20261215.txt` maps the body calls to `xhci_get_ep_ctx` (`0xffffff8008cb8038`), `xhci_stream_id_to_ring` (`0xffffff8008cb80a4`), `prepare_ring` (`0xffffff8008cc1f2c`), `usb_hcd_link_urb_to_ep` (`0xffffff8008c879dc`) and `__list_add_valid` (`0xffffff8008663b9c`).
- The exact embedded factory IKCONFIG (`factory-image-ikconfig-embedded-20261215.config`, SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`) sets `CONFIG_DEBUG_LIST=y`. Active `include/linux/list.h:32–34,60–62,91–98` therefore expands `list_add_tail()` through `__list_add_valid()`; the Image's explicit validity call and conditional pointer stores correspond to that configured macro path.
- Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/host/xhci-ring.c`, SHA-256 `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`, `prepare_transfer()` at lines 2934–2981.

## Compared behavior

The Image obtains the endpoint context and resolves the stream ID to a transfer ring. A missing ring returns `-EINVAL`. It calls `prepare_ring()` with the endpoint state, requested TRB count and allocation flags; any nonzero result is returned unchanged. After ring preparation it selects `urb_priv->td[td_index]`, initializes both TD list heads, and for `td_index == 0` links the URB to the HCD endpoint. A link error returns before assigning the TD's URB or adding it to the ring list. On success it stores `td->urb`, links the TD at the endpoint-ring tail, and saves the enqueue segment and first TRB pointers.

These branches and the order of state mutations match active `prepare_transfer()` at bounded source/control-flow scope. In particular, a failed ring lookup, ring-room/state check or first-URB HCD link does not reach TD-to-ring insertion. The factory `CONFIG_DEBUG_LIST` setting explains why the Image calls `__list_add_valid()` before applying the `list_add_tail()` pointer stores. No confirmed source discrepancy was found; no source patch was justified.

## Limits

The comparison does not establish that the stream ring existed at runtime, `prepare_ring()` succeeded, HCD linking succeeded, or any queue function ran. Ghidra's C pseudocode has an undefined signature and auto-generated names; exact identity/call targets use factory KALLSYMS, while branch conclusions use raw instructions against active source. Lower helper behavior and actual transfer/DMA outcome remain separate questions.
