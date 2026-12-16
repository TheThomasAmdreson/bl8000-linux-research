# UDC bind handoff reconstruction review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
`udc_bind_to_driver`: VA `0xffffff8008cdd2b4`, Image offset `0x00c5d2b4`, end `0xffffff8008cdd3bb`  
`mtu3_gadget_start`: VA `0xffffff8008caa05c`, Image offset `0x00c2a05c`, end `0xffffff8008caa113`  
`mtu3_start`: VA `0xffffff8008ca5a14`, Image offset `0x00c25a14`, end `0xffffff8008ca5b67`  
Listings: `udc-bind-to-driver-stock-disassembly-20261202.s`,
`mtu3-gadget-start-stock-disassembly-20261202.s`,
`mtu3-start-stock-disassembly-20261202.s`.

## Generic UDC bind ordering

The Image body matches `drivers/usb/gadget/udc/core.c::udc_bind_to_driver()`:

1. Emit the registration debug call, then install the driver pointer in
   `udc->driver`, `udc->dev.driver`, and `udc->gadget->dev.driver`.
2. If the gadget ops `udc_set_speed` pointer at ops offset `+0x58` is
   present, clamp `driver->max_speed` against `gadget->max_speed`, CFI-check
   the callback, and call it.
3. CFI-check and invoke `driver->bind(gadget, driver)` at driver offset
   `+0x10`. On error, enter common cleanup.
4. CFI-check and invoke the gadget ops `udc_start` pointer at ops offset
   `+0x48`. If it fails, invoke `driver->unbind(gadget)` at driver offset
   `+0x18`, then enter common cleanup.
5. On success, perform UDC connect-control setup and emit `KOBJ_CHANGE`.
   Error cleanup suppresses the diagnostic only for `-EISNAM`, clears the
   three installed driver pointers, and returns the callback's error.

The control-flow order agrees with generic 4.19 `core.c`, including the fact
that a successful composite bind precedes the controller's `udc_start`
callback. However, the stock member offsets expose a BL8000 ABI extension:
the active upstream `usb_gadget_ops` layout had `set_selfpowered` at `+0x10`,
`udc_start` at `+0x40`, and `udc_set_speed` at `+0x50`, while the Image uses
`+0x18`, `+0x48`, and `+0x58`. Exact `mtu3_gadget_ops` pointer data confirms
the `func_wakeup` slot at `+0x10` and the shifted callbacks. The exact Image
body of `usb_gadget_func_wakeup` loads and calls this slot with the gadget and
interface ID, confirming its prototype; it is NULL in the MTU3 ops table. The
reconstruction header now restores `func_wakeup` and later members at their
stock ABI offsets. CFI
slowpath calls in the Image guard the speed, bind, start, and unbind indirect
calls.

The `__cfi_slowpath(type_id, target)` arguments recovered from the stock
instructions are:

| Callback | Object slot | CFI type ID | Stock MTU3 target |
|---|---:|---:|---|
| gadget `udc_set_speed` | `gadget->ops+0x58` | `0x7e6c5416141b323b` | `mtu3_gadget_set_speed` is absent from the saved MTU3 ops table; this null slot is skipped |
| gadget driver `bind` | `driver+0x10` | `0x3578eff59c317e34` | composite driver bind is the caller-supplied function |
| gadget ops `udc_start` | `gadget->ops+0x48` | `0x3578eff59c317e34` | `mtu3_gadget_start`, VA `0xffffff8008caa05c`; CFI thunk VA `0xffffff800925564c` |
| gadget driver `unbind` | `driver+0x18` | `0x858ac63540dd32ce` | composite driver unbind is the caller-supplied function |

`mtu3_gadget_ops` at VA `0xffffff8009b147b0` has 14 slots through `+0x68`:
`get_frame` at `+0`, `wakeup` at `+8`, null `func_wakeup` at `+0x10`,
`set_selfpowered` at `+0x18`, `pullup` at `+0x30`, `udc_start` at `+0x48`,
`udc_stop` at `+0x50`, null `udc_set_speed`/`match_ep` at `+0x58/+0x60`, and
null `restart` at `+0x68`. This matches the reconstruction after restoring
the vendor ABI fields. Because
`udc_set_speed` is null, the first row's slowpath/call is conditional and is
not taken for this controller. The CFI
entry `0xffffff800925564c` branches to the ordinary `mtu3_gadget_start`
body. The type IDs are direct immediates loaded at the corresponding stock
call sites; function-table slot interpretation follows `struct
usb_gadget_ops`/`usb_gadget_driver` offsets.

## MediaTek gadget start callback

The Image's `mtu3_gadget_start()` checks `mtu->gadget_driver` and returns
`-EBUSY` if already occupied. Otherwise, under `mtu->lock`, it resets
`softconnect`, stores the new driver, and calls `mtu3_start(mtu)` only when
`ssusb->dr_mode == USB_DR_MODE_PERIPHERAL`; it then releases the lock and
returns zero. The current `drivers/usb/mtu3/mtu3_gadget.c` follows this
ordering. Image structure arithmetic places the embedded `usb_gadget` at
`mtu+0xa0`, the saved gadget-driver pointer at `mtu+0x508`, and the state
halfword containing `softconnect` at `mtu+0x5ac`.

## `mtu3_start()` boundary

The saved function body performs device-control diagnostics, clears the
SSUSB device power-down state, calls `mtu3_regs_init()`, conditionally clears
HS enable for full-speed-only mode, enables default interrupts, marks the
controller active, and asserts the pullup only if `softconnect` was already
requested. This is the key handoff from generic UDC registration into the
controller's MAC/IPPPC programming. The matching source path exists in
`mtu3_core.c`; detailed parity for the transitive register helper,
interrupt-enable helper, SoC branch, and exact #103 route remains open.

This static comparison does not establish that the driver was bound in a
particular stock boot or that the MTU3 controller had reached peripheral
mode. No build, test, boot, flash, or device operation was performed.
