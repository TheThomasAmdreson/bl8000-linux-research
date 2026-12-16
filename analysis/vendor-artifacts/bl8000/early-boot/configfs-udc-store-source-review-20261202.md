# ConfigFS UDC store source comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Function: `gadget_dev_desc_UDC_store`, VA `0xffffff8008cd5d7c`, Image offset `0x00c55d7c`  
Raw listing: `configfs-udc-store-stock-disassembly-20261202.s`

## Input handling and object fields

The callback ABI is `(struct config_item *item, const char *page, size_t len)`.
The Image verifies `strlen(page) >= len`, duplicates `page` with
`GFP_KERNEL`, strips one final newline, and logs the resulting name. The
derived object is `gadget_info`; its mutex is at `gi+0x2a8`, its embedded
gadget-driver template at `gi+0x348`, `udc_name` at `gi+0x438`, and
`unbinding` at `gi+0x4f1`. These align with the active struct and source.

## Register and unregister branches

- Empty name or literal `none` selects unregister. If `udc_name` is NULL,
  return `-ENODEV`. Otherwise set `unbinding`, call
  `usb_gadget_unregister_driver(&gi->composite.gadget_driver)`, and on success
  clear `unbinding`, free `udc_name`, clear the field, free the input copy,
  unlock, and return `len`. On unregister error the Image leaves
  `unbinding` set, then frees the input copy, unlocks, and returns the error;
  this matches `unregister_gadget()` and the store error label.
- A nonempty name with an existing `udc_name` returns `-EBUSY` after freeing
  the new copy and unlocking.
- Otherwise the Image stores the copied name as `udc_name` and calls
  `usb_gadget_probe_driver(&gi->composite.gadget_driver)`. On failure it
  clears `udc_name`, frees the copy, unlocks, and returns the probe error.
  Success unlocks and returns `len`.

The callback calls `strlen` at `0xffffff800808c880`, `kstrdup` at
`0xffffff80083b6d88`, mutex lock/unlock at `0xffffff800923e594` /
`0xffffff800923e5e0`, unregister at `0xffffff8008cdd4a0`, and probe at
`0xffffff8008cdd138`. The argument role and result handling at this call
boundary match the source. The entry begins with a vendor warning preamble
(`__warn_printk` followed by `BRK #0x800`); 4.19 arm64 handles a WARN-class
BRK by skipping the instruction and continuing into the probe body. See
`usb-gadget-probe-driver-entry-anomaly-20261202.md`. The success-continuation
in the store reaches the one-shot `USB ready` bootprof log when
`CONFIG_MTPROF` is enabled, then returns the original write length.

## Shared one-shot byte observation

The Image gates both `USB ready` here and `USB configured` in `android_work`
on bit 0 at `0xffffff800a60cc44`, then sets that bit. This is shared
one-shot behavior, matching the source's single `configfs_bootprof_log()`
static state used by both callsites. Exact KALLSYMS labels this address
`gadgets_make.__key`; that label/alias relationship is retained as an
unresolved data-symbol naming detail rather than silently renamed. The
address value is direct Image evidence; it does not change the observed
one-shot semantics.

No input, branch, lock/unlock, state field, helper argument, error return, or
store success-return mismatch was found in the bounded callback. The
controller registration path is structurally reachable after the WARN
preamble; this static comparison does not prove that userspace wrote a UDC
name or that a controller bind succeeded in a particular boot.

No build, test, boot, flash, or device operation was performed.
