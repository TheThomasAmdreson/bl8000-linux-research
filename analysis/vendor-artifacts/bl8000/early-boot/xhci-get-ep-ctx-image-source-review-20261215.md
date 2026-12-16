# Factory `xhci_get_ep_ctx()` versus active source

## Identity and evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- Exact factory KALLSYMS name/address: `xhci_get_ep_ctx`, `0xffffff8008cb8038`; body `0xffffff8008cb8038..0xffffff8008cb806f`.
- Saved-project Ghidra 12.2 DEV read-only/no-analysis export: `xhci-get-ep-ctx-ghidra-evidence-20261215.txt`, SHA-256 `e7db8f8578468dbaf51662e5608b8a512ff078b72fc9624e848a9dc7f88ad374`. It contains all 14 raw instructions, pseudocode, 22 incoming references (21 direct calls and one data reference), and no outgoing references.
- Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/host/xhci-mem.c:514–528`, SHA-256 `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`; related definitions are in `drivers/usb/host/xhci.h`, SHA-256 `296851de6cfcc4bc81fc7e54ddf014840553786df226647732eb51701db10bbf`.

## Compared behavior

The function advances `ep_index` once for the slot-context offset and once more only when `ctx->type == XHCI_CTX_TYPE_INPUT`. It then scales by the device-context entry size selected from `xhci->hcc_params` bit 2: 32 bytes when clear, 64 bytes when set, and adds the result to `ctx->bytes`.

The Image's `ldr`/`cmp #2`/`cinc` implements the conditional extra index; `tst #4` plus `csel` selects 32 or 64; `mul` and pointer addition implement the same byte offset. The observed `ctx` fields at offsets 0 and 8 correspond to `type` and `bytes` in the active `xhci_container_ctx` layout. This matches the active source formula at bounded control-flow and structure-layout scope. No confirmed discrepancy or source patch.

## Limits

This proves only the static address calculation for the supplied pointers and values. It does not establish that the context pointers are valid, the HCC bit value on the device, a successful xHCI probe/bind, or a runtime endpoint operation. Ghidra pseudocode has an undefined signature; register roles and branches were checked against raw instructions, KALLSYMS identity, and active source. ReferenceManager coverage excludes unresolved computed references.
