# FASTMETA `android_setup()` stock-image review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Function: `android_setup`, VA `0xffffff8008cd8b28`, Image offset `0x00c58b28`  
Next symbol: `acm_function_init`, VA `0xffffff8008cd8c98`  
Listing: `fastmeta-android-setup-stock-disassembly-20261202.s`
Related FASTMETA configuration callbacks are bounded in
`fastmeta-enabled-function-dispatch-stock-disassembly-20261202.s`.

The saved decompiler export labels this function “FUNCTION NOT FOUND”; this
review therefore uses the complete KALLSYMS-bounded raw Image body.

## Recovered callback path

The callback ABI is `android_setup(struct usb_gadget *gadget,
const struct usb_ctrlrequest *ctrl)` (`x0=gadget`, `x1=ctrl`). It obtains the
composite device from gadget data, obtains `cdev->req`, and prepares the
request before dispatch: `req->length=0`, clears the `zero` bit in the request
flags word, and stores `cdev` in `gadget->ep0->driver_data`. These stores match
the 4.19 `struct usb_request` bitfield layout and active source.

It iterates `android_dev.enabled_functions`. For each function with a non-NULL
`.ctrlrequest` callback (function object offset `+0x68`), the Image calls it
with `(f, cdev, ctrl)` in `x0..x2`; the function pointer is guarded by the
matching CFI type check. A nonnegative result ends the scan. If every callback
returns a negative result or no callback exists, it invokes the saved
`composite_setup_func(gadget, ctrl)` through a separate CFI-checked pointer.
This matches the current C callback dispatch and fallback.

After dispatch, it takes `cdev->lock` with IRQ-save semantics. On the first
request (`dev->connected == 0`) it sets the flag and schedules `dev->work`.
Otherwise it schedules work only when `ctrl->bRequest == 9`
(`USB_REQ_SET_CONFIGURATION`) and `cdev->config` is non-NULL. It then restores
the lock/interrupt state and returns the callback/fallback result unchanged.
The state transition, request test, configuration test and work item address
match active `android_setup()`.

The successful `meta_usb_init()` probe tail saves the original composite setup
callback from `android_usb_driver.gadget_driver.setup` at
`0xffffff8009e9e878` into `composite_setup_func` at
`0xffffff800a60cee0`, then installs the FASTMETA callback's CFI entry
`0xffffff80092614bc`. Thus the fallback called by this body is the original
composite handler, while the installed entry is the wrapper under review.

No mismatch was found in this bounded function. This establishes the static
FASTMETA control-request path compiled into the Image; it does not identify
the request stream or mode used by attempt #103. The standard configfs
`android_setup()` at `0xffffff8008cd76e4` is a separate callback and is not
being conflated with this FASTMETA function.

## Configuration callback dispatchers

The adjacent `android_bind_enabled_functions()` Image body at
`0xffffff8008cd8768` iterates `enabled_functions`, obtains the enclosing
function object from the list node, and calls its `.bind_config(f, config)`
pointer at `f+0x58` (`node+0x30`). A nonzero return logs the function name and
returns that error immediately; an empty/completed list returns zero. The
indirect call is checked against the corresponding CFI type family. This
matches the active source.

`android_unbind_config()` at `0xffffff8008cd884c` iterates the same list and
calls `.unbind_config(f, config)` at `f+0x60` (`node+0x38`) only when non-NULL.
The Image uses the CFI thunk equality check before the indirect call and
returns void. This matches `android_unbind_enabled_functions()` and the
composite driver's unbind callback.

`android_setup_config()` at `0xffffff8008cd88e4` accepts only standard
requests (`bRequestType & 0x60 == 0`) addressed to the device (`recipient ==
0`). For CLEAR_FEATURE (`bRequest=1`) or SET_FEATURE (`bRequest=3`), it
recognizes `wValue=0x30` (U1 enable) and `0x31` (U2 enable), emits the
corresponding stock diagnostic, and returns 1. Other requests return
`-EINVAL`. The active switch statement implements the same cases and results.

No build, test, boot, flash, or device operation was performed.
