# Factory xHCI no-protocol-capability error branch — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Checked branch

The saved read-only Ghidra export for factory `xhci_mem_init` at
`0xffffff8008cbb31c` contains the exact error-string reference for
`"No Extended Capability registers, unable to set up roothub"` at Image
VA `0xffffff8009937a0a`. The focused string-xref export
`xhci-no-extcap-error-string-xrefs-20261214.tsv` records the reference from
`0xffffff8008cbc51c` inside `xhci_mem_init`. The matching full raw instructions
at `0xffffff8008cbc514..0xffffff8008cbc528` load the controller device and
message, call factory `_dev_err` at `0xffffff8008882708`, then unconditionally
branch to the common failure tail at `0xffffff8008cbbb84`.

In active `drivers/usb/host/xhci-mem.c:2558–2562`,
`xhci_find_next_ext_cap(base, 0, XHCI_EXT_CAPS_PROTOCOL)` returns zero when
there is no protocol capability; `xhci_setup_port_arrays()` logs the same
message and returns `-ENODEV`. The active caller at `xhci-mem.c:2776–2777`
sends any nonzero setup result to `fail:`, which calls
`xhci_halt()` → `xhci_reset()` → `xhci_mem_cleanup()` and returns `-ENOMEM`
(`2790–2794`). The Image's direct branch reaches that same ordered tail and
return value. This closes the missing-protocol-capability caller-level error
edge; it does not claim matching internal cleanup side effects.

Saved evidence used: `xhci-mem-init-stock-disassembly-20261214.s`,
`xhci-mem-init-ghidra-pseudocode-20261214.c`,
`xhci-mem-init-xrefs-out-20261214.txt`, and the focused string xref/log files.
No new whole-function export was needed. No function-specific static table is
used by this branch.

## Limits

This verifies the static no-protocol-capability failure edge and exact error
message only. It does not show that the BL8000 controller's live MMIO list is
empty, or that the branch executes at runtime. The internal implementation
and side effects of `xhci_mem_cleanup()` remain outside this comparison. No
source discrepancy or patch was found. Row 66 remains Partial. No build,
test, config generation, device access, boot, or flash was performed.
