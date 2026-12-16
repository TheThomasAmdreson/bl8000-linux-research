# Factory xHCI scratchpad allocation — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS symbol: `xhci_mem_init`, VA `0xffffff8008cbb31c`; Image
offset `0x00c3b31c`. The scratchpad allocation is inlined in this function;
the next symbol is `xhci_segment_alloc` at `0xffffff8008cbc98c`.

## Evidence reused

No new Ghidra operation was needed. Reused the complete saved raw listing
`xhci-mem-init-stock-disassembly-20261214.s`, pseudocode
`xhci-mem-init-ghidra-pseudocode-20261214.c`, KALLSYMS target list
`xhci-mem-init-kallsyms-targets-20261214.txt`, and the paired cleanup field
map in `xhci-mem-cleanup-image-source-structure-delta-20261214.md`. The
relevant factory raw range is `0xffffff8008cbbb10..0xffffff8008cbbd80`:
the count-zero branch at `0xffffff8008cbbb18` skips allocation to
`0xffffff8008cbbd6c`; nonzero count takes the 0x18-byte descriptor allocation
at `0xffffff8008cbbb40`, and per-buffer allocation/unwind spans
`0xffffff8008cbbc98..0xffffff8008cbbd6c`. Active source compared:
`drivers/usb/host/xhci-mem.c`, `scratchpad_alloc()` lines 1649–1708 and its
caller in `xhci_mem_init()` line 2774. Current active file SHA-256:
`7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`.

## Factory branch and source comparison

The Image derives the scratchpad-buffer count from HCS parameters and emits
the allocation trace. Count zero bypasses scratchpad allocation. For a
nonzero count, the saved pseudocode shows this sequence:

1. Allocate and zero the 0x18-byte scratchpad descriptor.
2. Allocate the coherent DMA-address array sized `count * 8` and save its DMA
   address.
3. Allocate a zeroed CPU-pointer array sized `count * 8`.
4. For each buffer, allocate a zeroed coherent region of the HCD page size,
   then store both its CPU pointer and DMA address in the respective arrays.
5. On a per-buffer failure, free already-created buffers in reverse order,
   then free the pointer array, coherent DMA-address array and descriptor;
   return `-ENOMEM` to the `xhci_mem_init` common failure path.

The source `scratchpad_alloc()` has the same zero-count behavior, descriptor →
coherent-address-array → zeroed pointer-array → per-buffer allocation order,
stores the scratchpad DMA address in `dcbaa->dev_context_ptrs[0]`, and uses a
reverse-prefix unwind before returning `-ENOMEM`. Factory direct allocator
and DMA callback lowering is consistent with the source APIs `kzalloc_node()`,
`dma_alloc_coherent()`, `kcalloc_node()`, and
`dma_zalloc_coherent()`; the paired descriptor/array sizes and scratchpad
fields are corroborated by the cleanup export and field map. `xhci_mem_init`
funnels a nonzero scratchpad allocator result to its already reviewed
`xhci_halt()` → `xhci_reset()` → `xhci_mem_cleanup()` → `-ENOMEM` tail.

No source discrepancy was found in this bounded allocation/unwind branch, so
no source patch was made.

## Limits

This establishes static Image/source control-flow and allocation-order
parity. It does not establish the live HCS scratchpad count, DMA API runtime
choice/result, whether this branch ran on a boot, or USB enumeration. The
observed allocator lowering does not authenticate the exact factory NUMA
configuration, and the cleanup field joins do not claim compiled C structure
layout parity. Checklist row 66 remains Partial for broader MTU3/xHCI startup
and boot-path closure. No build, test, config generation, device access, boot
or flash was performed.
