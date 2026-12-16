# Factory xHCI TRB math check — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Ghidra project: `bl8000-vendor-4.19-corrected`, opened read-only with analysis
disabled. The target is the saved analyzed factory program
`vendor-4.19.Image`; its raw Image base is `0xffffff8008080000`.

## Exported factory functions and facets

The saved project previously had the inlined caller test loop in
`xhci_mem_init`, but its helper bodies were not indexed. Read-only exports now
cover the caller-selected helper and both direct callees:

| Factory symbol | Image VA / file offset | Body | Evidence |
|---|---|---|---|
| `xhci_test_trb_in_td` | `0xffffff8008cbcaa0` / `0x00c3caa0` | `0xffffff8008cbcaa0..0xffffff8008cbcbe7`, 82 instructions | `xhci-test-trb-in-td-image-instructions-20261214.s`, `xhci-test-trb-in-td-image-pseudocode-20261214.c`, `xhci-test-trb-in-td-image-xrefs-20261214.tsv` |
| `trb_in_td` | `0xffffff8008cbdfa8` / `0x00c3dfa8` | `0xffffff8008cbdfa8..0xffffff8008cbe143`, 103 instructions | `trb-in-td-image-instructions-20261214.s`, `trb-in-td-image-pseudocode-20261214.c`, `trb-in-td-image-xrefs-20261214.tsv` |
| `xhci_trb_virt_to_dma` | `0xffffff8008cbcf24` / `0x00c3cf24` | `0xffffff8008cbcf24..0xffffff8008cbcf6b`, 18 instructions | `xhci-trb-virt-to-dma-image-instructions-20261214.s`, `xhci-trb-virt-to-dma-image-pseudocode-20261214.c`, `xhci-trb-virt-to-dma-image-xrefs-20261214.tsv` |

Factory KALLSYMS resolves all three names at those entries; the exact-address
lookups and verified Image hash are retained in
`xhci-trb-math-kallsyms-lookup-20261214.txt`. The full initial test-helper
export is `xhci-test-trb-ghidra-readonly-export-20261214.log`; the two-callee
batch is `xhci-trb-math-callees-export-20261214.txt`; the complete
ReferenceManager body edges for those callees are
`xhci-trb-math-callee-xrefs-ghidra-readonly-20261214.txt`. There are two
recorded calls into `xhci_test_trb_in_td` from the inlined loop at
`0xffffff8008cbba18` and `0xffffff8008cbba5c`, plus its recorded data
reference. `trb_in_td` has three recorded code callers and a data reference;
`xhci_trb_virt_to_dma` has fourteen recorded code callers and a data reference.
These are saved-analysis references, not proof that indirect or computed
references do not exist. No standalone table is consumed by these helper
bodies; the test vectors are materialized on the `xhci_mem_init` stack.

## Checked branch and source mapping

The factory `xhci_mem_init` body at `0xffffff8008cbb31c` inlines the
`xhci_check_trb_in_td_math()` harness. It constructs eight simple test pairs
and eight complex pairs, calls `xhci_test_trb_in_td` for each, and jumps to
its common failure tail on a negative result. The simple values are the
invalid/null DMA value, one TRB before the event-ring segment, one byte before
it, the first TRB, the last TRB, one byte after the end, one TRB after the end,
and all-ones DMA. The expected result is NULL for invalid values and the first
segment for its first/last TRB. The complex cases cover foreign command-ring
addresses, start/end pointers from the other ring, before/after a TD, wrapped
TD ranges, and a foreign-ring address while the TD wraps. These match the
`simple_test_vector` and `complex_test_vector` in active
`drivers/usb/host/xhci-mem.c:2210–2329`; the compiler has inlined the harness
into factory `xhci_mem_init`.

The helper at `0xffffff8008cbcaa0` obtains the start/end DMA values through
`xhci_trb_virt_to_dma`, calls `trb_in_td(..., false)`, and compares the
returned segment pointer with the expected pointer. On mismatch it emits the
four warning records, repeats the lookup with debug enabled, and returns -1;
otherwise it returns 0. Active `xhci_test_trb_in_td()` at
`xhci-mem.c:2173–2206` has the same arguments, calls, diagnostics, debug retry,
and return branch.

The factory `xhci_trb_virt_to_dma` at `0xffffff8008cbcf24` returns zero for
NULL segment/TRB, a TRB below the segment start, or an element offset above
`0xff`; otherwise it returns the segment DMA base plus the byte offset. This
matches active `drivers/usb/host/xhci-ring.c:66–78` for the 256-TRB segment.

Factory `trb_in_td` at `0xffffff8008cbdfa8` converts the start TRB to DMA,
then walks the ring's linked segments until it returns to the start segment.
It computes the current segment's end DMA and the TD end DMA, handles both
non-wrapped and wrapped start/end orderings, includes the boundary addresses,
and returns the segment containing the suspect DMA or NULL. Its debug branch
reports those addresses. This matches active
`drivers/usb/host/xhci-ring.c:1737–1801`, including the zero-start guard,
segment wrap, and range comparisons. Consequently the 16 factory test cases
and both invoked helpers match the active-source harness and algorithms at
this bounded semantic scope.

Current active source SHA-256 values:

- `drivers/usb/host/xhci-mem.c` —
  `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`
- `drivers/usb/host/xhci-ring.c` —
  `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`
- `drivers/usb/host/xhci.h` —
  `296851de6cfcc4bc81fc7e54ddf014840553786df226647732eb51701db10bbf`

No source discrepancy was found and no patch was made.

## Limits

This verifies the static self-check implementation and its error edge, not
whether the vectors ran successfully on a boot. It does not establish runtime
DMA values, controller state, or an attempt-103 outcome. Ghidra xrefs are
ReferenceManager facts from the saved project; unresolved computed/indirect
references remain unknown. Compiled-object parity is not claimed. No build,
test, config generation, device access, boot, or flash was performed.
