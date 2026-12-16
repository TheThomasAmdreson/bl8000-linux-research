# Factory `prepare_transfer()` endpoint-context callsite

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- Caller: KALLSYMS `prepare_transfer`, `0xffffff8008cc0e2c`; callee: KALLSYMS `xhci_get_ep_ctx`, `0xffffff8008cb8038`.
- Reused saved Ghidra export `xhci-prepare-transfer-ghidra-evidence-20261215.txt`, SHA-256 `b6a8c998d4a9d0be65332e959ccea9b6eb755b61cda2038cf4c9d1db5d53b46c`. No new Image export was needed.
- Active source: `drivers/usb/host/xhci-ring.c:2934–2952`; `struct xhci_virt_device` in `drivers/usb/host/xhci.h:995+`.

## Call argument recovery

At `0xffffff8008cc0e48`, the Image preserves the second incoming argument (`xdev`) in `x27`. At `0xffffff8008cc0e4c`, it loads the pointer at `xdev + 8` into `x1`; based on the active structure's first field (`udev`) followed by `out_ctx`, this is the `out_ctx` member. It preserves incoming `ep_index` from `w2` in `w19` and `xhci` from `x0` in `x25`, then calls `xhci_get_ep_ctx` at `0xffffff8008cc0e6c`. Thus the call arguments are `xhci`, `xdev->out_ctx`, and `ep_index`, matching the active source call exactly. The returned context pointer is saved in `x26` and used to read endpoint state for `prepare_ring()`.

Immediately after, the Image calls `xhci_stream_id_to_ring` with `xdev`, `ep_index`, and `stream_id`; a NULL result takes the `-EINVAL` return branch before ring preparation or TD insertion. That source order matches `prepare_transfer()`.

## Limits

This confirms the static caller/callee argument flow and source order only. The `xdev` and context values, endpoint state, stream ring, and any runtime transfer remain unknown. The struct-member interpretation is checked against the active source layout; this is not independent proof of runtime object contents. No source discrepancy or patch was found.
