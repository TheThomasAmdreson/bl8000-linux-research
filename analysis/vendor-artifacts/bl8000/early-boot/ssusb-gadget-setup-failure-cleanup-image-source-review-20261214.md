# MTU3 UDC setup failure cleanup — factory Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Evidence inventory

- Factory function: `ssusb_gadget_init`, VA `0xffffff8008ca67dc`.
- Saved Ghidra export:
  `ssusb-gadget-init-ghidra-evidence-20261213.s`, SHA-256
  `a90437f9347c44f05b1fbf576770b4dfda8e7414ac567880e61c49608790a413`;
  pseudocode `ssusb-gadget-init-ghidra-evidence-20261213.c`, SHA-256
  `85a7416747623754cb76fc84f4a9c704ce8bf37ee5c7b67818e0f5359eec4ef7`.
  The companion JSON/xrefs and complete raw function are already indexed.
- Called factory function: `mtu3_gadget_setup`, VA
  `0xffffff8008ca986c`; its UDC registration result/error log is documented
  in `mtu3-gadget-setup-source-review-20261202.md`.
- Active source: `drivers/usb/mtu3/mtu3_core.c`, SHA-256
  `6cab94282cf13456593e9997fb8e3f80a41000deac8294a4f073a0adfc0d337d`.

Raw instructions, pseudocode and saved xrefs are present for the caller; the
interior call and branch targets are explicit in that function. No data table
is involved. No new Ghidra query was needed.

## Factory error branch

After the IRQ request succeeds, Image `ssusb_gadget_init` enables device
wakeup at `0xffffff8008ca6d38`, then calls `mtu3_gadget_setup(mtu)` at
`0xffffff8008ca6d40`. A zero result continues toward the OTG-specific
`mtu3_stop()` path. A nonzero result follows this order:

1. Preserve the setup errno in `w23` and log the gadget-init failure.
2. Call `device_init_wakeup(dev, false)` at `0xffffff8008ca6d68`.
3. Enter the inlined hardware cleanup at `0xffffff8008ca6d6c`: call
   `mtu3_device_disable`, destroy the QMU DMA pool, and free the endpoint
   array. These match active `mtu3_hw_exit()` → `mtu3_mem_free()`.
4. Clear the parent `ssusb->u3d` pointer, log the overall gadget-init
   failure, and return the original setup errno.

The saved `mtu3_gadget_setup()` body shows that UDC registration failure is
logged and returned to this caller. The failure does not proceed to OTG
`mtu3_stop()` or report successful gadget initialization. No runtime UDC
registration failure is inferred.

## Active-source comparison

Active `ssusb_gadget_init()` enables wakeup only after a successful managed
IRQ request, invokes `mtu3_gadget_setup()`, and on a nonzero result jumps to
`gadget_err`. That label disables wakeup and falls through `mtu3_hw_exit()`;
the common tail clears `ssusb->u3d`, logs failure and returns `ret`
(`mtu3_core.c:957–980`). The helper `mtu3_hw_exit()` performs
`mtu3_device_disable()` followed by `mtu3_mem_free()`; `mtu3_mem_free()` calls
`mtu3_qmu_exit()` then frees `ep_array` (`mtu3_core.c:564–568,851–855`).
This matches the factory order and original-error propagation. No source
discrepancy or patch is indicated.

## Limits

This closes only the UDC-setup failure branch inside `ssusb_gadget_init`.
It does not prove that `usb_add_gadget_udc()` failed on a boot, establish UDC
binding or ACM enumeration, or close the broader MTU3 probe/start audit.
Static only; no build, test, config generation, device access, boot, or flash
was performed.
