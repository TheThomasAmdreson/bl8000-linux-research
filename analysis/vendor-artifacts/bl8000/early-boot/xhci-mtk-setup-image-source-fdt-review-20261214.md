# BL8000 xHCI setup callback — factory Image/source/FDT review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active source: `drivers/usb/host/xhci-mtk.c`, SHA-256
`46a7714e938b06022327b4aaec8f2fa1c2f26ad7f9209986c5ad616740b97fb0`; header
`drivers/usb/host/xhci-mtk.h`, SHA-256
`3e74467d13ce0e7a3536f00e5c2b1ef2dd2dae8c296195b8e84ad9052826e062`.  
Authenticated merged factory FDT DTC SHA-256:
`46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`.

## Evidence

Image KALLSYMS gives `xhci_mtk_setup` at `0xffffff8008118950`; the next symbol
is `xhci_mtk_quirks` at `0xffffff8008118a8c`. The body is
`0xffffff8008118950..0xffffff8008118a8b` inclusive. A focused Ghidra 12.2 DEV
read-only query against the existing `bl8000-vendor-4.19-corrected` project
exported the body (79 instructions), pseudocode and direct instruction refs;
no reanalysis/import was performed. See adjacent `.s`, `.c`, refs, KALLSYMS,
and `ExportXhciMtkSetup.java`. No table is referenced by this slice. The
database had no recorded incoming entry refs; that does not exclude indirect
callback refs.

Key factory callsites:

- `0xffffff8008118a20`: `xhci_mtk_host_enable`;
- `0xffffff8008118a34`: `xhci_gen_setup`;
- `0xffffff8008118a40`: `usb_hcd_is_primary_hcd`;
- `0xffffff8008118a4c`: `xhci_mtk_sch_init`.

The host-enable call edge also appears in
`xhci-mtk-host-enable-image-source-fdt-review-20261214.md`.

## Checked branches and source correspondence

The factory callback obtains the MTK controller from the HCD's device driver
data. It calls the primary-HCD predicate before the inlined SSUSB-IP setup.
For a primary HCD, that block checks `has_ippc`; only when true does it reset
the IP, power down the device IP, read U2/U3 port counts, optionally emit the
debug message, and call `xhci_mtk_host_enable`. A nonzero host-enable result
returns directly. This matches `xhci_mtk_setup()` and its
`xhci_mtk_ssusb_config()` helper in active `xhci-mtk.c:177-207,403-423`.

The callback next calls `xhci_gen_setup(hcd, xhci_mtk_quirks)` and returns
its nonzero error unchanged. On success it calls `usb_hcd_is_primary_hcd`
again; a primary HCD then calls `xhci_mtk_sch_init(mtk)` and propagates that
error. A secondary HCD skips the scheduler-init call and returns zero. Active
source has the same branch and error order at `xhci-mtk.c:403-423`.

The factory child `/usb0@11201000/xhci0@11200000` names only `mac`, not
`ippc`. The separately reviewed probe branch therefore sets `has_ippc=false`
for the captured factory FDT. Under that input, the primary-HCD SSUSB-IP block
returns without IPPC register operations; setup proceeds to generic xHCI
setup and, for the primary HCD, scheduler initialization. Whether the
callback was invoked for a primary HCD on a particular boot is not established
by this static comparison.

## Conclusion and limits

The factory callback's primary/secondary branches, optional IPPC setup,
host-enable error propagation, generic setup return, and scheduler-init
return match the active source at bounded scope. No source discrepancy or
patch was found. This does not establish runtime HCD callback invocation,
successful xHCI binding, or the final LK FDT for historical attempt #103. No
build, test, config generation, device access, boot, or flash was performed.
