# `usb_gadget_probe_driver()` source reconstruction review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Function VA: `0xffffff8008cdd138`, Image offset `0x00c5d138`  
Ordinary control-flow body: `0xffffff8008cdd15c..0xffffff8008cdd2b3`  
Raw Image listing: `usb-gadget-probe-driver-stock-disassembly-20261202.s`

## Entry warning

The entry prefix calls `__warn_printk` with the literal
`usb_gadget_probe_driver`, then executes `BRK #0x800`. Factory Image
`__bug_table` record at offset `0x01f4f5e0` resolves to the BRK at
`0xffffff8008cdd158`; flags are `0x0901` (`BUGFLAG_WARNING`, taint field 9).
The matching 4.19 arm64 bug handler handles WARN by skipping the BRK, so
execution resumes at `0xffffff8008cdd15c`. This vendor warning must be
preserved in a reconstruction. Its original C macro/trigger remains unknown.

## Body correspondence with 4.19 `drivers/usb/gadget/udc/core.c`

The body follows `usb_gadget_probe_driver()` control flow:

- Check `driver`, `driver->bind` (`driver+0x10`) and `driver->setup`
  (`driver+0x20`); return `-EINVAL` on invalid input.
- Lock `udc_lock` (`0xffffff8009e9ec70`). With `driver->udc_name`
  (`driver+0xf0`), iterate `udc_list` (`0xffffff8009e9ec90`), compare against
  each UDC device name, return `-ENODEV` if absent and `-EBUSY` if already
  bound; otherwise bind the matching UDC.
- Without a requested UDC name, select the first unbound UDC. If none is
  available and `match_existing_only` (`driver+0x108`) is false, append
  `driver->pending` (`driver+0xf8`) to
  `gadget_driver_pending_list` (`0xffffff8009e9eca0`), log, and return 0.
  If matching existing UDCs only, return `-ENODEV`.
- On a selected UDC, call `udc_bind_to_driver(udc, driver)` at
  `0xffffff8008cdd2b4`, unlock, and return its result.

The Image's helper calls resolve to `mutex_lock` (`0xffffff800923e594`),
`strcmp` (`0xffffff800808c72c`), `printk` (`0xffffff80082a7870`),
`__list_add_valid` (`0xffffff8008663b9c`), `__cfi_slowpath`
(`0xffffff8008372bc8`) on the indirect UDC bind callback, and
`kobject_uevent_env` (`0xffffff800922e504`) after successful pending-list
insertion. Branches, error values, lock release, list insertion and bind
handoff agree with the active generic 4.19 source at this bounded function
level; the unconditional WARN preamble is the vendor-specific delta.

This is static control-flow/source comparison. It establishes that callers
can continue past the WARN under the factory handler, but does not establish
that a UDC was present or bound in a particular boot. `udc_bind_to_driver()`
and the MediaTek UDC controller path remain separate dependencies for the
USB handoff audit.

No build, test, boot, flash, or device operation was performed.
