# Factory `usb_add_gadget_udc_release()` registration and failure edges

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory entry: KALLSYMS-named `usb_add_gadget_udc_release`, VA
  `0xffffff8008cdcb34`, Image offset `0x00c5cb34`.
- Focused Ghidra export: saved project `bl8000-vendor-4.19-corrected`,
  Ghidra 12.2, read-only/no-analysis; 160 Listing instructions, pseudocode,
  three recorded references. Files with `-ghidra-evidence-20261215` and
  `-ghidra-xrefs-20261215` are adjacent to this report.
- Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/gadget/udc/core.c`,
  SHA-256 `b2c6ef16937b949be3d359f4bb113000a93be5938cd56e40c6da9668dc4386e6`.

## Verified branch and source mapping

Factory pseudocode at `0xffffff8008cdcb34` matches active
`usb_add_gadget_udc_release()` (`core.c:1198–1270`) and its inlined
`check_pending_gadget_drivers()` (`core.c:1169–1188`) for the reviewed paths.
It initializes the gadget device, allocates/initializes the UDC, names the UDC
device from its parent, adds the gadget and UDC devices, sets
`USB_STATE_NOTATTACHED` and `vbus = true`, then scans pending gadget drivers.
The saved call to `__pi_strcmp` (`0xffffff800808c72c`) is the `udc_name` versus
UDC-device-name match in the active helper.

The pending-driver branch has three important outcomes:

1. No pending driver matches: the loop ends and this function returns zero;
   this says nothing about a gadget driver being bound.
2. A matching driver binds successfully: its pending node is removed and the
   UDC registration returns zero.
3. The matching bind returns an error: all non-`-EPROBE_DEFER` errors remove
   the pending node; `-EPROBE_DEFER` retains it. Either error then deletes the
   newly added UDC/gadget devices and returns the error to the MTU3 caller.

Thus a child or pending-gadget error is only propagated as a UDC-registration
error when the corresponding checked branch returns it. This function is not
the xHCI host-initialization path, and its result cannot establish xHCI bind or
USB runtime success. Conversely, an xHCI child-device creation error does not
by itself identify this UDC pending-driver path or prove that the MTU3 host
initialization returned an error.

## Limits

The three recorded Ghidra refs are one direct call from the wrapper at
`0xffffff8008cdcecc`, a DATA reference at `0xffffff80092cf090`, and a CFI/jump
reference at `0xffffff800925e0b4`; the xref list is not a complete inventory of
indirect callers. This review does not prove which pending driver matched in
any boot, whether its bind or `udc_start` callback ran, or the runtime result
of gadget registration. No source discrepancy was found and no patch was
needed. Static analysis only; no build, test, config generation, device
access, boot, or flash.
