# ConfigFS composite bind source comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Function: `configfs_composite_bind`, VA `0xffffff8008cd72bc`, Image offset `0x00c572bc`  
Bound ends before `configfs_composite_unbind` at `0xffffff8008cd7638`  
Raw listing: `configfs-composite-bind-stock-disassembly-20261202.s`

## ABI and recovered base pointers

ABI is `int configfs_composite_bind(struct usb_gadget *gadget,
struct usb_gadget_driver *gdriver)`: `gadget=x0`, `gdriver=x1`. The Image
derives `composite=gdriver-0x48`, `cdev=gdriver+0x110`, and
`gadget_info=gdriver-0x348`. These relative pointers agree with the active
`to_cdriver()`, `container_of()` and `gi->cdev` layout. The function's CFI
entry is `0xffffff8009255654` (`configfs_composite_bind...cfi_jt`).

## Main success path

The Image performs the same setup order as active `configfs.c`:

1. Clear `gi->unbind` (`gi+0x508`), store the gadget in `cdev->gadget`,
   install `cdev` as gadget data, then call `composite_dev_prepare(composite,
   cdev)` at `0xffffff8008cd39b4`. A nonzero prepare result returns directly,
   without running the later cleanup label.
2. Set the default post-prepare result to `-EINVAL`. Reject an empty
   `gi->cdev.configs` list; then walk every configuration and reject an empty
   `cfg->func_list`. Both checks reach `composite_dev_cleanup(cdev)` and
   return the saved status.
3. If device strings exist, walk and link their string tables, set
   manufacturer/product/serial source pointers, NULL-terminate the table
   vector, and call `usb_gstrings_attach(cdev, gi->gstrings, 3)` at
   `0xffffff8008cd14dc`. On error it returns that encoded status after
   composite cleanup. On success it writes the three returned IDs to the
   corresponding device descriptor fields.
4. For OS descriptors, set `cdev->use_os_string`, copy the vendor code and
   14-byte signature into the composite device. The active source uses the
   same `OS_STRING_QW_SIGN_LEN` copy.
5. If the gadget is OTG and global `otg_desc[0]` is NULL, allocate and
   initialize the OTG descriptor, then store the descriptor and NULL
   terminator. Allocation failure becomes `-ENOMEM` and takes composite
   cleanup.
6. Walk configurations. For OTG, assign the shared OTG descriptors. If a
   config has strings, link its config-string records, NULL-terminate the
   table, attach one string, and store its ID as `iConfiguration`; attach
   errors reach composite cleanup.
7. Move each function out of `cfg->func_list`, call `usb_add_function(c,f)`
   at `0xffffff8008cd05fc`, and restore the current list node if the call
   fails. Then purge already-added functions and clean up the composite.
   After each successful configuration, reset endpoint autoconfiguration at
   `0xffffff8008cd01c0`.
8. If `cdev->use_os_string` is set, call
   `composite_os_desc_req_prepare(cdev, gadget->ep0)` at
   `0xffffff8008cd3ab4`; its error path purges functions before composite
   cleanup. Otherwise proceed directly to the final endpoint reset and
   return zero.

The C branches, list transformations, helper arguments, descriptor/string
updates, cleanup labels and status propagation match the active source. The
Image helper addresses also include `composite_dev_prepare=0xffffff8008cd39b4`,
`purge_configs_funcs=0xffffff8008cd79dc`, and
`composite_dev_cleanup=0xffffff8008cd3b5c`. Names are assigned from exact
Image pseudocode/KALLSYMS and the corresponding source callsites.

## Boundary

No control-flow or error-unwind mismatch was found in this bounded
`configfs_composite_bind()` comparison. This does not prove instruction-byte
parity for every transitive helper (`usb_add_function`, composite core,
string management) or close the complete `configfs.c`/kernel boot audit.

No build, test, boot, flash, or device operation was performed.
