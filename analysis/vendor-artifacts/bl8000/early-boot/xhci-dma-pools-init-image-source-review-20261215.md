# Factory xHCI DMA-pool initialization — Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Factory KALLSYMS symbol: `xhci_mem_init`, VA `0xffffff8008cbb31c`
- Checked Image range: `0xffffff8008cbb60c..0xffffff8008cbb69c`
- Retained raw listing SHA-256: `9d5c2ac310f72d7da97862137ae0b6fbde9744dd79a50ce099eace3adef65e2c`
- Retained Ghidra pseudocode SHA-256: `5ed2a9b5b760dfa6eb5ec112e805da5faf80adad5325e6769e4498ab3cd57617`
- Active `drivers/usb/host/xhci-mem.c` SHA-256: `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`
- Active `drivers/usb/host/xhci.h` SHA-256: `296851de6cfcc4bc81fc7e54ddf014840553786df226647732eb51701db10bbf`

Saved raw instructions and Ghidra pseudocode include all four calls and both failure checks; no new export was necessary.

## Checked branch

After DCBAA setup, factory `xhci_mem_init()` calls `dma_pool_create()` four times in this order:

1. `xHCI ring segments`: size `0x1000`, alignment `0x1000`, boundary `xhci->page_size`.
2. `xHCI input/output contexts`: size `0x840` (2112), alignment `0x40` (64), boundary `xhci->page_size`.
3. `xHCI 256 byte stream ctx arrays`: size `0x100` (256), alignment `0x10` (16), boundary 0.
4. `xHCI 1KB stream ctx arrays`: size `0x400` (1024), alignment `0x10` (16), boundary 0.

The Image stores each returned pool pointer, tests both first pools after calls 1–2 and both stream pools after calls 3–4, and branches to the common `xhci_mem_init()` failure tail if either pool in the respective pair is NULL. Thus all four creations occur before the stream-pool pair's failure test. The generic error tail is separately checked in `xhci-mem-init-failure-unwind-image-source-review-20261214.md`.

Active `xhci_mem_init()` at `drivers/usb/host/xhci-mem.c:2696–2718` has the same call order, dimensions, and pairwise NULL gates. `xhci.h:1504–1509` defines `TRB_SEGMENT_SIZE` as `TRBS_PER_SEGMENT * 16`; `TRBS_PER_SEGMENT` is 256, giving the Image's `0x1000`. The stream pool sizes are named `SMALL_STREAM_ARRAY_SIZE` and `MEDIUM_STREAM_ARRAY_SIZE` in `xhci.h:856–857` as 256 and 1024; the device-pool source constant is 2112. No call-argument, order, or failure-branch discrepancy was found.

## Limits

This compares the four pool-creation call sites and their local NULL handling. It does not prove that `dma_pool_create()` succeeded, what DMA backend/device constraints applied, that common cleanup executed, or that xHCI started. It does not establish compiled-object layout or runtime USB operation. No source patch; no build, test, generated config, device access, boot, or flash.
