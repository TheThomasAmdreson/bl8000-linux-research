# Factory MTU3 `mtu3_start()` source/control-flow review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- Factory body entry: `0xffffff8008ca5a14`, Image offset `0x00c25a14`; end
  `0xffffff8008ca5b67`.
- Saved Ghidra project `bl8000-vendor-4.19-corrected`, Ghidra 12.2,
  read-only/no-analysis export: 85 Listing instructions, pseudocode, seven
  recorded entry references. Companion JSON, `.s`, `.c`, and xref TSV are
  adjacent to this report.
- Active source: `drivers/usb/mtu3/mtu3_core.c`, SHA-256
  `6cab94282cf13456593e9997fb8e3f80a41000deac8294a4f073a0adfc0d337d`.

## Checked branch

The saved pseudocode and raw instructions confirm the ordered body already
compared in `mtu3-start-source-instruction-review-20261201.md`: clear the
SSUSB IP device power-down bit; call `mtu3_regs_init()`; clear HS enable only
for full-speed-only mode; program the default interrupt masks; set
`mtu->is_active`; and call `mtu3_dev_on_off(mtu, 1)` only when the packed
`softconnect` flag was set on entry. The conditions, register addresses,
masks and helper calls match active `mtu3_core.c:271–289`, `mtu3_intr_enable()`
and `mtu3_regs_init()`. The latter helper's factory-backed missing bit-10
write is already restored and documented in the cited review. No new source
discrepancy was found.

The recorded references include the `udc_start` callback call from
`mtu3_gadget_start()` at `0xffffff8008caa0d4`; other direct references belong
to the role/start state paths. The callback `mtu3_gadget_start()` returns
`-EBUSY` only when a gadget driver is already stored. Its call to
`mtu3_start()` is a `void` call, and after it returns the callback returns
zero. Therefore register setup inside `mtu3_start()` has no error return that
could be propagated as a UDC-start failure in this source path. This is a
static source fact, not proof the callback ran.

## Boundary and limits

This is MTU3 peripheral/gadget startup. It is not `xhci_mtk_probe()` or the
MTU3 host-initialization path, so it does not explain an xHCI
`failed to initialize host` message or prove host-controller binding. Factory
FDT role mode and OTG role-switch reachability are separately documented in
`mtu3-gadget-start-image-source-review-20261214.md` and the role-switch
reviews. The seven Ghidra references are the recorded database set, not a
complete inventory of indirect callers. No runtime execution, ACM response,
build, test, config generation, device access, boot, or flash is claimed.
