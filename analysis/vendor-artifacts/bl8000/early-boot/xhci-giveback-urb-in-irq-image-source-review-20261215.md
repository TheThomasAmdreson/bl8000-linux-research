# Factory `xhci_giveback_urb_in_irq()` — HCD URB completion handoff

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Exact factory KALLSYMS identifies `xhci_giveback_urb_in_irq` at
`0xffffff8008cc2738..0xffffff8008cc28bb` (Image offset `0x00c42738`). Active
`drivers/usb/host/xhci-ring.c` SHA-256 is
`b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`.

## Evidence

One Ghidra 12.2 DEV saved-project export used `analyzeHeadless
-readOnly -noanalysis` on existing program `vendor-4.19.Image`. No import,
analysis pass, or project write was requested. The export has 97 instructions,
pseudocode and five entry refs. Companion files are
`xhci-giveback-urb-in-irq-ghidra-evidence-20261215.json`, `.s`, `.c`, and
`-xrefs-20261215.tsv`. Ghidra names the function
`FUN_ffffff8008cc2738`; Image KALLSYMS supplies the exact name. The exact
call-target lookup is retained in
`xhci-giveback-urb-in-irq-kallsyms-targets-20261215.txt`.

Recorded incoming refs include four direct calls and one DATA pointer. The
pointer's owner/consumer is not identified and the refs are not claimed as a
complete caller inventory. The address-specific export records outgoing
instructions; indirect tracepoint callback targets remain dynamic.

## Compared behavior

- Arguments map to `(xhci, td, status)`; `urb = td->urb`,
  `urb_priv = urb->hcpriv`, and the HCD controller device is derived from
  `urb->dev->bus`. Factory checks `usb_pipetype(urb->pipe) == 0` before
  decrementing `bandwidth_isoc_reqs`. Active USB definitions say
  `PIPE_ISOCHRONOUS == 0`, `usb_pipetype(pipe) == (pipe >> 30) & 3`; this
  confirms the isochronous condition matches. The decrement is followed by
  the last-isoc-request handling in active source. Factory Image-bundled
  config has `# CONFIG_PCI is not set`; active `USB_PCI` depends on PCI and
  `pci-quirks.h` supplies an empty inline `usb_amd_quirk_pll_enable()` when
  disabled. The resulting compile-time elimination of the nested AMD PLL
  quirk check explains its absence from this factory body. This is
  config/source correspondence, not general proof of the compiler pipeline.
- At `0xffffff8008cc278c`, factory calls exact KALLSYMS `kfree` with
  `urb_priv`. Active source calls `xhci_urb_free_priv()`, whose body in
  `xhci-mem.c` is `kfree(urb_priv)`. Behavior matches; whether the direct
  factory call arose from cross-unit optimization is not established.
- Factory then calls exact `usb_hcd_unlink_urb_from_ep` at
  `0xffffff8008c875f0` with `(hcd, urb)`, unlocks the xHCI lock, dispatches
  `trace_xhci_urb_giveback(urb)`, calls exact `usb_hcd_giveback_urb` at
  `0xffffff8008c87648` with `(hcd, urb, status)`, and reacquires the xHCI
  lock. This matches active `xhci-ring.c:631–652`. KALLSYMS also resolves the
  lock calls to `_raw_spin_unlock` and `_raw_spin_lock`. The Image callback
  path checks the tracepoint static key, walks its callback list and applies
  `__cfi_slowpath`; this is consistent with the source trace event at
  `xhci-trace.h:308` and the exact Image config's `CONFIG_TRACEPOINTS=y`.

No confirmed source mismatch or patch was found. A compiled tracepoint
listener, runtime callback execution, HCD giveback success, USB enumeration,
or ACM response is not inferred. Checklist row 66 remains Partial. No build,
test, config generation, device operation, boot, or flash was performed.
