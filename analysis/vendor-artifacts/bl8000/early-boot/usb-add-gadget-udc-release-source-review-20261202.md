# `usb_add_gadget_udc_release()` source comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Function: `usb_add_gadget_udc_release`, VA `0xffffff8008cdcb34`, Image offset `0x00c5cb34`, end `0xffffff8008cdcdb3`  
Raw listing: `usb-add-gadget-udc-release-stock-disassembly-20261202.s`

Arguments are `(parent, gadget, release)`: stock entry retains them in
`x23`, `x22`, `x20` respectively. The function body matches the active
`drivers/usb/gadget/udc/core.c` registration and unwind flow:

- Set embedded `gadget->dev` name to `gadget`, initialize its work item,
  assign its parent and selected release function, then initialize the device.
- Allocate a zeroed `struct usb_udc` of `0x3e0` bytes. Initialize embedded
  `udc->dev`, assign class/groups/release/parent, and set the UDC device name
  from `kobject_name(parent)`.
- Add `gadget->dev`; set `udc->gadget` and `gadget->udc`; lock `udc_lock`; add
  the UDC to `udc_list`; add `udc->dev`; set gadget state to
  `USB_STATE_NOTATTACHED`; set `udc->vbus = true`.
- Walk `gadget_driver_pending_list`. A driver without `udc_name`, or whose
  `udc_name` matches `dev_name(&udc->dev)`, is handed to
  `udc_bind_to_driver(udc, driver)`. A non-`-EPROBE_DEFER` result removes its
  pending-list node. Error unwinds the UDC device/list and gadget device;
  `-EPROBE_DEFER` preserves the pending driver while still unwinding this
  UDC registration attempt. No matching driver leaves registration
  successful and simply unlocks/returns 0.
- Failure labels release initialized UDC/gadget devices with `put_device`;
  allocation failure returns `-ENOMEM`.

Direct helper targets resolve from exact Image KALLSYMS: `dev_set_name`
(`0xffffff800887fa58`), `device_initialize` (`0xffffff800887f944`),
`kmem_cache_alloc_trace` (`0xffffff80083ecddc`), `device_add`
(`0xffffff800887fad0`), `mutex_lock/unlock`
(`0xffffff800923e594` / `0xffffff800923e5e0`), `__list_add_valid` /
`__list_del_entry_valid` (`0xffffff8008663b9c` / `0xffffff8008663c64`),
`queue_work_on` (`0xffffff800824e1b8`), `device_del`
(`0xffffff8008880714`), and `put_device` (`0xffffff800887efd8`). The queue
operation is the asynchronous gadget-state work after setting
`USB_STATE_NOTATTACHED`.

This closes the bounded generic UDC object-registration and pending-driver
handoff comparison at source-flow level. The MTU3 probe is separately
observed to rename its platform device to `node->name`; when that succeeds,
the UDC class device name is inherited from that parent name. For the
captured DT node `/usb0@11201000`, that suggests UDC name `usb0`, but the
static path alone does not prove the rename succeeded or a userspace UDC
write occurred in a particular boot. The generic USB gadget operations ABI
correction (`stock_abi_slot_10`) is documented in
`udc-bind-to-driver-source-review-20261202.md`.

No build, test, boot, flash, or device operation was performed.
