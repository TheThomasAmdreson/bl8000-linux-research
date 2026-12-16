# Factory xHCI DCBAA coherent allocation — Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Factory KALLSYMS symbol: `xhci_mem_init`, VA `0xffffff8008cbb31c`
- Checked Image range: `0xffffff8008cbb510..0xffffff8008cbb5e8`
- Retained raw listing SHA-256: `9d5c2ac310f72d7da97862137ae0b6fbde9744dd79a50ce099eace3adef65e2c`
- Retained Ghidra pseudocode SHA-256: `5ed2a9b5b760dfa6eb5ec112e805da5faf80adad5325e6769e4498ab3cd57617`
- Active `drivers/usb/host/xhci-mem.c` SHA-256: `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`
- Active `include/linux/dma-mapping.h` SHA-256: `8bb5a7826e921f5fb29d4c09c79dd521e9361c4b29a50fde8993d30def9218ee`

The saved Ghidra raw listing and pseudocode already contain the needed branch; no new export was requested.

## Checked branch

Factory `xhci_mem_init()` requests `0x808` bytes for the Device Context Base Address Array (DCBAA). It first calls exact KALLSYMS `dma_alloc_from_dev_coherent()` at `0xffffff80082c4b04`, passing the system device and output pointers. If the device coherent region handles the request, its CPU address is used; a NULL result reaches the common `xhci_mem_init()` failure tail. If not handled, the Image selects the device DMA ops or default ops, checks the coherent-DMA mask, loads the `alloc` callback, removes GFP bits `0x7`, and dispatches with size `0x808` and attrs zero. Missing allocator or NULL allocation also reaches the common failure tail.

On success, the Image zeroes all `0x808` bytes, stores the returned DMA handle at DCBAA offset `+0x800`, and writes that address into the controller's DCBAA pointer registers at operational offsets `+0x30/+0x34`, with the observed store barriers. Active `xhci_mem_init()` at `drivers/usb/host/xhci-mem.c:2674–2685` calls `dma_alloc_coherent()`, fails if the returned pointer is NULL, zeroes the structure, records `dcbaa->dma`, then calls `xhci_write_64()` for `dcbaa_ptr`. Active `include/linux/dma-mapping.h:522–577` implements the matching device-coherent-pool first path, GFP mask, optional architecture gate, missing-ops allocator return and `ops->alloc` fallback (with attrs zero through `dma_alloc_coherent()`). The branch order and error ownership match at bounded source-semantic scope.

## Limits

The comparison does not establish which DMA backend or device-coherent pool applies at runtime, allocation success, returned DMA address, hardware acceptance, or xHCI probe success. It does not prove compiled-object ABI parity or close the broader MTU3/xHCI startup row. No discrepancy/source patch; no build, test, config generation, device access, boot, or flash.
