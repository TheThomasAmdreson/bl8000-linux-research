# Factory xHCI maximum-slot CONFIG update — Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Factory KALLSYMS symbol: `xhci_mem_init`, VA `0xffffff8008cbb31c`
- Checked Image range: `0xffffff8008cbb494..0xffffff8008cbb510`
- Retained raw listing: `xhci-mem-init-stock-disassembly-20261214.s`, SHA-256 `9d5c2ac310f72d7da97862137ae0b6fbde9744dd79a50ce099eace3adef65e2c`
- Retained pseudocode: `xhci-mem-init-ghidra-pseudocode-20261214.c`, SHA-256 `5ed2a9b5b760dfa6eb5ec112e805da5faf80adad5325e6769e4498ab3cd57617`
- Active source: `drivers/usb/host/xhci-mem.c`, SHA-256 `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`
- Active definitions: `drivers/usb/host/xhci.h`, SHA-256 `296851de6cfcc4bc81fc7e54ddf014840553786df226647732eb51701db10bbf`

## Checked branch

After page-size initialization, the Image reads `HCS_PARAMS1` at `cap_regs + 4`, takes its low byte as the controller's maximum device-slot count, and logs that value. It then reads the operational `CONFIG` register at `op_regs + 0x38`, preserves all bits except the low 8-bit slot-count field, inserts the value from `HCS_PARAMS1`, logs the resulting word, and writes it back. The register read is followed by the Image's `dsb LD`; the write has a `dsb ST` before it.

Active `xhci_mem_init()` at `drivers/usb/host/xhci-mem.c:2662–2671` uses `HCS_MAX_SLOTS(readl(&xhci->cap_regs->hcs_params1))`, reads `config_reg`, combines `val2 & ~HCS_SLOTS_MASK` with the slot count, and writes the result. In active `xhci.h:70–71`, `HCS_MAX_SLOTS` selects bits 0–7 and `HCS_SLOTS_MASK` is `0xff`, matching the Image's `& 0xff` and `& 0xffffff00`. This is bounded semantic/register-field parity; no mismatch or source patch was found.

## Limits

This verifies the Image's register update logic, not the hardware-returned slot count, controller response, later DMA allocation, xHCI probe success, or runtime USB operation. It does not close the broader MTU3/xHCI startup checklist segment. Existing saved Ghidra facets were sufficient; no new export was requested. No build, test, config generation, device access, boot, or flash was done.
