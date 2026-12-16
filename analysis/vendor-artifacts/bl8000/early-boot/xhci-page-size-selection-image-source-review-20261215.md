# Factory xHCI page-size selection — Image/source review

## Evidence identity

- Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- KALLSYMS symbol: `xhci_mem_init`, VA `0xffffff8008cbb31c`
- Checked Image range: `0xffffff8008cbb3b8..0xffffff8008cbb490`
- Retained raw instructions: `xhci-mem-init-stock-disassembly-20261214.s`, SHA-256 `9d5c2ac310f72d7da97862137ae0b6fbde9744dd79a50ce099eace3adef65e2c`
- Retained Ghidra pseudocode: `xhci-mem-init-ghidra-pseudocode-20261214.c`, SHA-256 `5ed2a9b5b760dfa6eb5ec112e805da5faf80adad5325e6769e4498ab3cd57617`
- Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/host/xhci-mem.c`, SHA-256 `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`

No new Ghidra export was needed: the saved listing and pseudocode cover this branch. Xrefs are not material to the bounded comparison because this is an in-function register read and decision.

## Checked branch

The Image reads the operational page-size register at `op_regs + 8` (`xhci_mem_init` VA `0xffffff8008cbb3b8`) and emits the trace value. It tests the least-significant set bit, scanning the supported-page-size bitmap through bit 15. If no bit is set, it emits the warning `WARN: no supported page size`; otherwise it computes and logs the controller-advertised page size. Regardless of that result, the Image then sets the HCD allocation page size to 4 KiB (`page_shift = 12`, `page_size = 0x1000`) and logs `HCD page size set to 4K` at `0xffffff8008cbb488..0xffffff8008cbb490`.

Active `xhci_mem_init()` at `drivers/usb/host/xhci-mem.c:2642–2659` performs the same register read, loops over 16 bitmap positions, warns if none is supported, reports the first set bit's page size, and unconditionally selects `xhci->page_shift = 12` / `xhci->page_size = 1 << 12`. This is a bounded semantic match; no discrepancy or source patch was found.

## Limits

This establishes only the page-size selection logic in the factory Image and active source. It does not show the value returned by hardware on a boot, prove any xHCI probe or allocation succeeded, or establish the DMA/IOMMU mapping behavior. It also does not close the larger MTU3/xHCI startup row. No build, test, generated config, device access, boot, or flash was performed.
