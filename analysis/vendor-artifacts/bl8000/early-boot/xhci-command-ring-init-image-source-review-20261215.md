# Factory xHCI command-ring initialization — Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Factory KALLSYMS symbol: `xhci_mem_init`, VA `0xffffff8008cbb31c`
- Ring-allocation call/NULL gate: `0xffffff8008cbb6a0..0xffffff8008cbb6c0`
- CRCR read/compose/write: `0xffffff8008cbb704..0xffffff8008cbb798`
- Retained raw listing SHA-256: `9d5c2ac310f72d7da97862137ae0b6fbde9744dd79a50ce099eace3adef65e2c`
- Retained pseudocode SHA-256: `5ed2a9b5b760dfa6eb5ec112e805da5faf80adad5325e6769e4498ab3cd57617`
- Active `drivers/usb/host/xhci-mem.c` SHA-256: `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`
- Active `drivers/usb/host/xhci.h` SHA-256: `296851de6cfcc4bc81fc7e54ddf014840553786df226647732eb51701db10bbf`

The saved Ghidra export contains the callsite and surrounding register logic; no additional export was needed.

## Checked branches

At `0xffffff8008cbb6b8`, the Image calls exact KALLSYMS `xhci_ring_alloc` (`0xffffff8008cb75fc`) with `(xhci, 1, 1, 5, 0, flags)`. The active enum maps value 5 to `TYPE_COMMAND`; `xhci_mem_init()` calls `xhci_ring_alloc(xhci, 1, 1, TYPE_COMMAND, 0, flags)` at `drivers/usb/host/xhci-mem.c:2721–2722`. The returned pointer is stored as the command ring, and NULL goes to the shared failure tail (previously compared with active `fail:` at lines 2790 onward).

On success, the Image reads both dwords of the Command Ring Control Register at operational offsets `+0x18/+0x1c`, composes the new value from the first segment DMA address masked by `~0x3f`, preserves the old register's low six reserved/control bits, and ORs the command ring cycle state. It then writes low dword first and high dword second, with the observed load/store barriers. Active `xhci_mem_init()` at `drivers/usb/host/xhci-mem.c:2726–2737` performs the same read/compose/write sequence using `CMD_RING_RSVD_BITS` (`0x3f` at `xhci.h:277`), `first_seg->dma`, `cycle_state`, and `xhci_write_64()`. The active helper uses low-dword-then-high-dword accessors, matching the Image's ordering.

## Limits

This verifies the factory call arguments, NULL branch, and CRCR value composition at bounded source-semantic scope. It does not show that ring allocation succeeded at runtime, that the controller accepted CRCR, or that command processing started. No source discrepancy or patch. No build, test, generated config, device access, boot, or flash.
