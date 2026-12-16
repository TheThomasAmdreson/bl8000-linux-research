# Factory xHCI doorbell offset and event-ring init call — Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Factory symbol: `xhci_mem_init`, VA `0xffffff8008cbb31c`
- Checked range: `0xffffff8008cbb7c0..0xffffff8008cbb810`
- Retained raw listing SHA-256: `9d5c2ac310f72d7da97862137ae0b6fbde9744dd79a50ce099eace3adef65e2c`
- Retained pseudocode SHA-256: `5ed2a9b5b760dfa6eb5ec112e805da5faf80adad5325e6769e4498ab3cd57617`
- Active `drivers/usb/host/xhci-mem.c` SHA-256: `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`
- Active `drivers/usb/host/xhci.h` SHA-256: `296851de6cfcc4bc81fc7e54ddf014840553786df226647732eb51701db10bbf`
- Active `include/linux/gfp.h` SHA-256: `2ecd03d575e90a89a5c9781fd250be7a38b2a98c63cbd343b0cf46a9df4c2108`

Saved raw instructions and Ghidra pseudocode contain the checked operations; no new export was necessary.

## Checked branch

After reserving one command-ring TRB, factory `xhci_mem_init()` reads `db_off` from the capability-register block (`cap_regs + 0x14`), masks off reserved bits 0–1 with `0xfffffffc`, and stores `dba = cap_regs + masked_offset`. The source defines `DBOFF_MASK` as `~0x3` and computes the same pointer in `drivers/usb/host/xhci-mem.c:2750–2753`.

The Image then calls `xhci_event_ring_init()` at `0xffffff8008cbb80c` with flags `0x6000c0`; any nonzero return reaches the common `xhci_mem_init()` failure tail. Active source calls `xhci_event_ring_init(xhci, GFP_KERNEL)` at `xhci-mem.c:2755` and branches to `fail` on nonzero. Active `include/linux/gfp.h:197,297` defines `GFP_KERNEL` as `__GFP_RECLAIM | __GFP_IO | __GFP_FS`; the checked bit definitions sum to `0x6000c0`, matching the Image argument.

## Limits

This verifies static offset masking, pointer formation, the event-ring initializer argument, and nonzero-return handling. It does not show the hardware `db_off` value, successful event-ring setup, controller DMA behavior, or xHCI startup. No discrepancy/source patch; no build, test, generated config, device access, boot, or flash.
