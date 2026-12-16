# ConfigFS ACM `acm_bind()` source comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Function: `acm_bind`, VA `0xffffff8008121c04`, Image offset `0x00a1c04`  
Next KALLSYMS function: `acm_set_alt`, VA `0xffffff8008121ec0`  
Raw listing: `acm-bind-stock-disassembly-20261202.s`

This is the ordinary ConfigFS ACM function used by the #103 candidate route.
The callback ABI is `int acm_bind(struct usb_configuration *c,
struct usb_function *f)` (`x0=c`, `x1=f`). The Image obtains `cdev` through
the configuration object and uses the same function-private `f_acm` object
fields represented by the active `function/f_acm.c`.

## Exact setup order and fields

1. Calls `usb_gstrings_attach(cdev, acm_strings, 4)`. On an error pointer it
   returns the encoded error. On success, it stores the resulting string IDs
   into the control-interface, data-interface and IAD descriptor fields.
2. Calls `usb_interface_id(c, f)` twice. The first ID populates
   `acm->ctrl_id`, the IAD first-interface field, the control-interface
   number and CDC union master. The second populates `acm->data_id`, the data
   interface number, CDC union slave and call-management data interface.
   A negative ID goes to the common error path.
3. Sets the endpoint-stage default error to `-ENODEV`, then autoconfigures
   full-speed IN, OUT and notify endpoints in that order using
   `usb_ep_autoconfig(gadget, descriptor)`. A missing endpoint takes the
   common error path; successful endpoint pointers are stored at the
   `gserial.in`, `gserial.out` and `notify` fields.
4. Allocates a 10-byte notification request with `gs_alloc_req(notify, 10,
   GFP_KERNEL)`. The Image stores `acm_cdc_notify_complete` as its completion
   pointer and the ACM object as `context`. The callback CFI entry at
   `0xffffff8009261f60` branches directly to the body at
   `0xffffff8008122444`; the adjacent type ID at `0xffffff8009261f58` is
   `void (usb_ep *, usb_request *)`, matching that completion ABI.
5. Copies full-speed endpoint addresses to the high-speed IN/OUT/notify
   descriptors and SuperSpeed IN/OUT descriptors, then calls
   `usb_assign_descriptors(f, fs, hs, ss, ss)`. The source's exact descriptor
   set and order match.
6. On success, emits the XLOG notice and the separate dynamic-debug message
   with port number, speed label, and endpoint names. Speed thresholds in the
   Image correspond to the source's `gadget_is_dualspeed()` and
   `gadget_is_superspeed()` selection.

On failure, if a notification request exists, the Image calls
`gs_free_req(notify, req)`, logs the bind error with function name/pointer and
status, and returns the saved status. The active common `fail:` path matches;
no additional descriptor or endpoint release occurs in this function.

## Resolved helper symbols

| Image VA | Image offset | Exact KALLSYMS symbol |
|---:|---:|---|
| `0xffffff8008cd14dc` | `0x00c50edc` | `usb_gstrings_attach` |
| `0xffffff8008cd0a64` | `0x00c50a64` | `usb_interface_id` |
| `0xffffff8008cd019c` | `0x00c5019c` | `usb_ep_autoconfig` |
| `0xffffff8008cde62c` | `0x00c5e62c` | `gs_alloc_req` |
| `0xffffff8008ccfdfc` | `0x00c4fdfc` | `usb_assign_descriptors` |
| `0xffffff8008cde694` | `0x00c5e694` | `gs_free_req` |

No order, field, callback, rollback, logging, or return mismatch was found in
this bounded `acm_bind()` comparison. This is not whole-object parity for
`f_acm.c` and does not establish the reset cause after #103's successful
enumeration.

No build, test, boot, flash, or device operation was performed.
