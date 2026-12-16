# Factory `xhci_zero_64b_regs()` — Image/source review

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Image
`xhci_zero_64b_regs` is at `0xffffff8008cafb60..0xffffff8008cafe37`; the next
symbol is `xhci_init` at `0xffffff8008cafe38`. Active source is
`drivers/usb/host/xhci.c::xhci_zero_64b_regs()`, SHA-256
`4312e211dafc4c4566f029576243261e7e69d4467b35d2b7c499a17874c3dbb8`.

The saved Ghidra 12.2 DEV read-only export contains 182 instructions,
pseudocode and reference lists. It reused the existing project without
re-import or reanalysis. See adjacent `.s`, `.c`, refs, KALLSYMS and
`ExportXhciZero64Regs.java`. No table is referenced.

## Checked branches

The Image returns immediately unless the xHCI quirk bit is set and the system
device has an IOMMU group. This matches the source guard
`!(xhci->quirks & XHCI_ZERO_64B_REGS) || !dev->iommu_group`.

When enabled, the Image logs, clears HSEIE, sets the fatal status bit, and
zeros the upper-address-containing 64-bit registers: DCBAA, command ring, and
ERST base/dequeue for each bounded interrupt set. The loop bound is the HCS
interrupt count capped by the interrupt-register array size. Active source
uses the corresponding `xhci_read_64()`/`xhci_write_64()` checks and the same
cap.

Finally, the Image polls for the fatal status bit for `32,000,000` ns (32 ms),
using the same delay loop, then logs “Fault detected” only on success. Active
source passes `XHCI_MAX_HALT_USEC` (32,000 us) to `xhci_handshake()` and logs
on a zero result. This independently confirms that the shared 32 ms macro
remains correct, while the separate 64 ms value is limited to `xhci_halt()`.

## Conclusion and limits

The guard, register-zeroing order/coverage, bounded interrupt loop and
32 ms fatal-status poll match active source at bounded scope. No source
discrepancy was found. This does not establish that the quirk/IOMMU branch is
taken on BL8000 at runtime, nor does it close the inner DMA/register helpers.
No build, test, config generation, device access, boot, or flash was performed.
