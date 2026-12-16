# Factory `udc_bind_to_driver()` callback and error ordering

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS entry: `udc_bind_to_driver`, VA `0xffffff8008cdd2b4`.
- Saved Ghidra project `bl8000-vendor-4.19-corrected`, Ghidra 12.2,
  read-only/no-analysis export: 123 Listing instructions, pseudocode and three
  recorded entry references. Companion JSON, `.s`, `.c`, and xref TSV are
  adjacent to this report.
- Active source: `drivers/usb/gadget/udc/core.c`, SHA-256
  `b2c6ef16937b949be3d359f4bb113000a93be5938cd56e40c6da9668dc4386e6`;
  `udc_bind_to_driver()` is at lines 1370–1407.

## Checked branch

The Image stores the driver pointer in `udc->driver`, `udc->dev.driver`, and
`gadget->dev.driver`; optionally calls `udc_set_speed`; invokes
`driver->bind(gadget, driver)`; and only after a zero `bind()` result invokes
the gadget's `udc_start(gadget, udc)`. A failed `udc_start()` calls
`driver->unbind(gadget)`. Either callback error clears all three installed
driver pointers. The error log is skipped only for `-EISNAM`. Success continues
to the connect-control setup and `KOBJ_CHANGE` notification. This order and
the compared cleanup path match active `core.c`.

At factory MTU3 gadget-ops slot `+0x48`, `udc_start` is `mtu3_gadget_start`
(entry `0xffffff8008caa05c`, CFI entry `0xffffff800925564c`); factory ops slot
`+0x58`, `udc_set_speed`, is NULL, so its optional speed callback is skipped
for this ops table. The callback targets and vendor ops layout are detailed in
`udc-bind-to-driver-source-review-20261202.md`.

## What this establishes

This verifies the static UDC driver-bind/start ordering and the error
propagation path. It explains how a gadget bind or UDC-start error can cause
the earlier `usb_add_gadget_udc_release()` path to unregister the UDC and
return that error. It does not show that either callback failed in a boot.
This code is not the xHCI host-init function, and its error result cannot be
used to claim that xHCI child creation caused `failed to initialize host` or
that xHCI successfully bound. Those conclusions require evidence from the
separate xHCI caller path.

No source mismatch or patch was found. Static audit only; no build, test,
config generation, device access, boot, or flash.
