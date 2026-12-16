# Factory xHCI transfer-ring getter and stop-endpoint recovery

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Scope: static Image-to-source review of two xHCI callbacks. No runtime or
compiled-layout claim.

## Factory evidence retained

| Factory symbol | Image VA | Saved evidence |
|---|---:|---|
| `xhci_get_xfer_ring_phys_addr$31ad97f862c16bf5e3df9ee13bccaf0e` | `0xffffff8008cb4db8` | `xhci-get-xfer-ring-phys-addr-stock-disassembly-20261214.s`, `xhci-get-xfer-ring-phys-addr-xrefs-in-20261214.txt`, `xhci-get-xfer-ring-phys-addr-xrefs-out-20261214.txt` |
| `xhci_stop_endpoint$31ad97f862c16bf5e3df9ee13bccaf0e` | `0xffffff8008cb4f98` | `xhci_stop_endpoint-stock-disassembly-20261214.s`, `xhci_stop_endpoint-ghidra-pseudocode-20261214.c`, and the corresponding xrefs files |

The saved Ghidra program has no Function/pseudocode object for the transfer
ring getter; its raw listing and xrefs were retrieved read-only from the
defined instruction range. Its incoming references are the data pointer
`0xffffff80092ce298` and CFI entry `0xffffff8009253908`. The stop callback has
the corresponding data pointer `0xffffff80092ce2a0` and CFI entry
`0xffffff80092595e0`.

## Branches compared

The getter's factory instruction path first calls the shared-HCD selector,
chooses the primary HCD when appropriate, then calls the argument validator
with `(hcd, udev, ep, 1, true, __func__)`. A nonpositive result logs and
returns zero. The normal branch derives the endpoint index, reads the selected
slot's endpoint ring and first segment, and returns zero if either is absent.
When present, it builds an SG table for `TRB_SEGMENT_SIZE` (0x1000), stores the
segment DMA address through the output pointer, obtains the page physical
address, frees the SG table and returns that address. The saved raw branch
sequence is implemented by the restored function in active `xhci.c:5221–5256`.
Xiaomi Ruby and the BL8000 sibling source contain the same high-level sequence;
they were used only as semantic cross-checks, not as proof of the BL8000
implementation.

The factory stop callback pseudocode and control-flow listing show null
argument `-EINVAL`, shared-to-primary HCD selection, command allocation with
`GFP_NOIO`, then the xHCI lock and slot-device lookup. A missing virtual device
returns `-ENODEV`. If the selected endpoint has a ring and dequeue pointer,
Image queues Stop Endpoint, rings the command doorbell, releases the lock,
waits for completion, maps command-aborted/stopped status to `-ETIME`, and
frees the command. Queue failure follows the locked cleanup path. If the ring
or dequeue pointer is absent, the initialized zero return is preserved. These
branches match the restored active function at `xhci.c:5258–5311` and the
semantic-reference implementations.

## Source correction and limits

Before this change the active reconstruction had no definitions for either
callback and no xHCI initializer assignments. Both callbacks are present in
the factory callback table at offsets `+0x180` and `+0x190`; the intervening
`get_core_id` slot `+0x188` is zero. Added the two static function bodies and
the corresponding designated initializers in `drivers/usb/host/xhci.c`.
This is the bounded discrepancy addressed here. Existing source-tree changes
in the same file were preserved.

The getter's Ghidra pseudocode is unavailable, so its body match is a mapping
of saved raw instructions to the C operations, with semantic corroboration
from another device's source. This does not prove compiler-identical code,
all structure offsets, runtime callback invocation, DMA mapping success,
command completion, or behavior of the three secondary-event-ring callbacks.
Those callbacks remain a separate source gap. No build, test, config
generation, device access, boot, or flash was performed.

Active `drivers/usb/host/xhci.c` SHA-256 after this edit:
`544aa159bc16018ba83ce6f06f0ef442b56615ab256d014fbac742a63a522df2`.
