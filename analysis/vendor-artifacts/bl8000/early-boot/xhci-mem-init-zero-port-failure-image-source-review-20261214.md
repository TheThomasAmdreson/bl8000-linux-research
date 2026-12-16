# Factory xHCI zero-root-hub-port failure branch — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Checked branch

Within factory `xhci_mem_init` at VA `0xffffff8008cbb31c`, the saved
Ghidra pseudocode reaches label `LAB_ffffff8008cbc7f8` after scanning the
protocol-capability entries. It tests whether either root hub has a nonzero
port count. When both counts are zero, it emits the factory
`"No ports on the roothubs?"` diagnostic and jumps to
`LAB_ffffff8008cbbb84`, the shared failure tail. That tail calls
`xhci_halt`, `xhci_reset`, and `xhci_mem_cleanup` in order and returns
`-ENOMEM`; the addresses and active-source mapping are recorded in
`xhci-mem-init-failure-unwind-image-source-review-20261214.md`.

The corresponding active source is `xhci_setup_port_arrays()` in
`drivers/usb/host/xhci-mem.c:2592–2595`: when both
`usb2_rhub.num_ports` and `usb3_rhub.num_ports` are zero it warns and returns
`-ENODEV`. Its caller at `xhci-mem.c:2776–2777` sends any nonzero setup result
to the common `fail:` tail at `2790–2794`, which performs the same halt/reset/
cleanup call sequence and normalizes the final return to `-ENOMEM`. Thus the
observable caller-level error and failure-tail ordering agree for this
zero-port branch; the helper's intermediate `-ENODEV` is not returned by
`xhci_mem_init`.

The branch uses the saved full factory raw and pseudocode listings for
`xhci_mem_init`, indexed under the function VA and factory Image hash. No new
Ghidra export was needed. No separate table is used for the zero-count gate.

## Limits

This comparison does not establish why a controller would expose zero
recognized ports, the actual factory port-capability list, or runtime
execution. It compares the caller-level error path only. The internals of
factory `xhci_mem_cleanup` still have unresolved structure/layout differences
documented in `xhci-mem-cleanup-image-source-structure-delta-20261214.md`;
therefore cleanup side effects are not claimed to match. No source patch was
made. Row 66 remains Partial. No build, test, config generation, device
access, boot, or flash was performed.
