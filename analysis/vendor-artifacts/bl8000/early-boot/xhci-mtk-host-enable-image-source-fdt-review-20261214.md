# BL8000 xHCI host-enable path — factory Image/source/FDT review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/host/xhci-mtk.c`
SHA-256 `46a7714e938b06022327b4aaec8f2fa1c2f26ad7f9209986c5ad616740b97fb0`;
`xhci-mtk.h` SHA-256
`3e74467d13ce0e7a3536f00e5c2b1ef2dd2dae8c296195b8e84ad9052826e062`.  
Authenticated merged factory FDT DTC SHA-256:
`46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`.

## Evidence and bounds

KALLSYMS identifies `xhci_mtk_host_enable` at
`0xffffff8008118458`; the next function is `xhci_testmode_write` at
`0xffffff800811861c`, so the bounded body is
`0xffffff8008118458..0xffffff800811861b`. The symbol boundary and nearby
callee names are recorded in `xhci-mtk-host-enable-kallsyms-20261214.txt`.
Read-only Ghidra 12.2 DEV export from the existing
`bl8000-vendor-4.19-corrected` project (no analysis pass) saved the bounded
raw instructions, pseudocode, and references beside this report. Body length
is 113 decoded instructions. The Ghidra function was unnamed in the database;
the KALLSYMS address establishes its identity. The reference manager records
calls from `xhci_mtk_resume` at `0xffffff8008118280` and `xhci_mtk_setup` at
`0xffffff8008118a20`, plus a data reference at `0xffffff8009286138`. Computed
or otherwise unrecorded references are not excluded. No table is used.

## Checked branch

Factory entry reads the `has_ippc` byte at structure offset `+0x20`. If zero,
it returns 0 immediately, before reading any IPPC register. The active
`struct xhci_hcd_mtk` has `has_ippc` at `+0x20`; its
`xhci_mtk_host_enable()` starts with the same `if (!mtk->has_ippc) return 0`
at `xhci-mtk.c:76-85`.

The authenticated factory FDT's enabled child `/usb0@11201000/xhci0@11200000`
has `reg-names = "mac"` only; it has no `ippc` resource name. Factory probe
and active source both treat the `ippc` resource as optional, setting
`has_ippc` false when `platform_get_resource_byname(..., "ippc")` returns
NULL. Therefore, for this captured factory FDT and the matching static probe
branch, both calls to `xhci_mtk_host_enable()` (from setup and resume) take the
early return and do not touch the host IPPC registers. This is a static path
deduction, not evidence that the xHCI child actually bound on a particular
boot or that the final LK FDT was identical.

The rest of the function was also compared at bounded source-semantic scope.
When IPPC exists, Image clears `CTRL1_IP_HOST_PDN`; iterates U3 ports, counting
disabled-mask entries and enabling the remaining ports; iterates and enables
U2 ports; then polls `ip_pw_sts1`. It requires bits `0xd01`, adding bit
`0x10000` when at least one U3 port remains enabled. The poll uses a 20 ms
timeout and 100 us maximum sleep interval (the emitted lower bound is 26 us);
timeout logs the last status and returns `-ETIMEDOUT`. Active
`xhci_mtk_host_enable()` at `xhci-mtk.c:76-128` implements those register masks,
loops, condition, diagnostic, and error result. No source discrepancy was
found.

## Conclusion and limits

This closes the Image/source comparison for the xHCI host-enable helper and
the no-IPPC branch selected by the authenticated factory child FDT. It does
not establish runtime child binding, actual IPPC resource creation, or the
final FDT of historical attempt #103. No source patch, build, test, config
generation, device operation, boot, or flash was performed.
