# Composite function wakeup/queue reconstruction review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image symbols:

| Function | VA | Image offset | End |
|---|---:|---:|---:|
| `usb_func_wakeup` | `0xffffff8008cd0a90` | `0x00c50a90` | `0xffffff8008cd0c90` |
| `usb_func_ep_queue` | `0xffffff8008cd0c90` | `0x00c50c90` | `0xffffff8008cd0e0c` |

Listings: `usb-func-wakeup-stock-disassembly-20261202.s` and
`usb-func-ep-queue-stock-disassembly-20261202.s`.

## Recovered `usb_function` members

`usb_func_ep_queue` loads `usb_function.config` at `func+0x38`; it later reads
the interface ID from `func+0x08`, passes both the gadget and ID to
`usb_gadget_func_wakeup`, and tests function-suspend bits in the byte at
`func+0xb8`. These offsets require the BL8000 `intf_id` integer immediately
after `name`, and the `func_is_suspended`, `func_wakeup_allowed`, and
`func_wakeup_pending` bits after `func_suspend`. Restored these fields in the
active `include/linux/usb/composite.h`.

## Function behavior restored

The active `drivers/usb/gadget/composite.c` previously lacked the two exported
Image functions. Restored `usb_func_wakeup()` and `usb_func_ep_queue()` with
the BL8000 source candidate's structure, after checking the bounded Image
control flow:

- `usb_func_wakeup()` rejects missing function/config/composite-device state,
  serializes against the composite-device lock, calls the shared wakeup path,
  consumes `-EAGAIN` as delayed success, and reports other errors except
  `-ENOTSUPP`.
- `usb_func_ep_queue()` validates function/config/cdev/gadget/endpoint/request;
  on the function-suspended path it attempts the gadget function-wakeup
  notification and returns that result. A suspended function without host
  wake permission returns `-ENOTSUPP`; the ordinary path calls `usb_ep_queue`.

## Suspend-state writer census

The exact Image's `composite_setup` path for USB `SET_FEATURE` and
`CLEAR_FEATURE` with `USB_INTRF_FUNC_SUSPEND` looks up the interface function
and calls its `func_suspend(func, w_index >> 8)` callback if present. Its
generic path handles a negative callback result and continues to the control
status response; it does not write the three common suspend/wakeup bits. The
bounded whole-function listing is
`composite-setup-stock-disassembly-20261202.s`.

A read-only source census of the BL8000 candidate finds no assignments to
`func_is_suspended`, `func_wakeup_allowed`, or `func_wakeup_pending` anywhere
in its C sources. The only source uses are the two restored readers in
`composite.c`; `func_wakeup_pending` has no C use. Therefore the reconstructed
in-tree sources do not explain a writer for these flags. They remain zero
from zero-initialized function allocation unless an out-of-tree consumer or
unlocated binary path writes them. This is a source-tree result, not proof
that every possible Image store site has been exhaustively classified.

The exact Image uses `usb_gadget_func_wakeup(gadget, func->intf_id)` in both
paths. It distinguishes `-ENOTSUPP` (`-524`) from the UDC's
`-EOPNOTSUPP` (`-95`). This is source recovery for the bounded wrapper paths;
full CFI/compiler parity, any out-of-tree flag writer, and the endpoint-
relative byte read at `ep+0x35` remain open. No build/test/device/
flash operation was performed.

## Primary-tree migration follow-up (2026-12-02)

The active reconstruction is `sources/linux-4.19.191-stock-reconstruction`;
the similarly named `sources/linux-4.19.191-kernel6` is a separate work copy
and must not be mistaken for a Linux 6 kernel. Rechecked the active tree and
found that its headers already contained the Image-derived `intf_id`, three
function suspend/wakeup bits, `usb_gadget_ops.func_wakeup`,
`usb_gadget.remote_wakeup` and four KABI reserves, and the two public
composite prototypes. The implementations were missing. Migrated
`usb_gadget_func_wakeup()` into `drivers/usb/gadget/udc/core.c` and
`usb_func_wakeup()`/`usb_func_ep_queue()` into `drivers/usb/gadget/composite.c`
using the bounded Image-reviewed control flow previously transcribed from the
BL8000 4.19 candidate. The donor body is still a source candidate: no compile,
disassembly comparison of the newly edited C, or runtime test was performed.
The suspend-flag write census, exact EP pointer semantics and broader
function-wakeup parity remain unresolved.

Follow-up: the byte load at `ep+0x35` occurs only on the `usb_func_ep_queue`
debug-log path. Earlier notes called it `usb_ep.address`; the instruction
establishes only the relative byte read, and the active header's source-level
member offset has not been reconciled with it. Treat that field attribution as
unproven. See `early-boot/usb-endpoint-gsi-abi-review-20261202.md`.
