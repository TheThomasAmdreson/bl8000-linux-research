# Factory `__reserved_mem_init_node()` return edge — Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS symbol `__reserved_mem_init_node`, VA `0xffffff8009c84208`, Image offset `0x01c04208`; body ends at `0xffffff8009c8428f`.
- Existing bounded raw listing: `reserved-memory-alloc-stock-disassembly-20261202.s`, SHA-256 `0984894bd4c12cc97a678b129a969e7122fe18248c49c256a045aa773f75847d`.
- Missing facets were exported from the saved corrected Ghidra project in read-only/no-analysis mode. JSON: `reserved-mem-init-node-image-evidence-20261214.json`, SHA-256 `c362480012967f1588f639d80baa722ba293657763307aedb61e8971a918b0e3`; split instructions, pseudocode, and entry refs are in the matching `.s`, `.c`, and `-xrefs.tsv` files.
- The data-reference target at `0xffffff80093832f0` contains two little-endian function pointers in `reserved-mem-init-node-xref-data-20261214.txt`, SHA-256 `0ce2bd73df66b739cfa519524154d53acab01b251fe1428c0341b769b657bd17`. A saved-project incoming-reference query for both slots is retained in `reserved-mem-init-node-data-slots-xrefs-20261214.txt`, SHA-256 `51667636601410c5e25b115a15753b3fe0bb5952880e3012a0551a7ec1653792`; it reports no incoming refs in the saved analysis.
- Active `drivers/of/of_reserved_mem.c` SHA-256: `5806645187142b3f716395dc46b55d8a0892e03ae4ffdfd028b275ee662c7a68`.
- Active `drivers/of/fdt.c` SHA-256: `5dbecb0a36166d109b28aef8cfb0e0b735f7e5d8900f4239ce8fc7800ebea635`.

## Image control flow and return-value boundary

The saved Ghidra function object spans 34 instructions. It iterates 0xc8-byte `of_device_id` records from `0xffffff8009d35798` to the sentinel at `0xffffff8009d36287`, compares each `compatible` string against `rmem->fdt_node`, and calls the record callback with `x0 = rmem` only on a match. A zero callback result reaches the success log and returns; nonzero callback results advance to the next record. This dispatch/table order and the CMA/DMA callbacks were already reviewed in `reserved-memory-cma-dma-callback-review-20261202.md` and `arm64-memory-handoff-review-20261201.md`; this report isolates the previously undocumented return edge.

The Image has no explicit `-ENOENT` assignment on table exhaustion. The saved decompiler renders the function as `void`; the raw epilogue at `0xffffff8009c84280` restores registers and returns with the current `w0`. The active C declares `static int __reserved_mem_init_node(...)` and returns `-ENOENT` after the loop (`drivers/of/of_reserved_mem.c:183–205`). The Image's direct call from `fdt_init_reserved_mem()` at `0xffffff8009c83dec` is followed by the record-count increment, not a test of `w0`; the active caller likewise ignores this helper's result (`drivers/of/of_reserved_mem.c:257–283`). Therefore the differing exhaustion result is not observable on the checked caller path and does not justify changing the source return contract. The exact compiler/LTO reason for the Image's unused return behavior is not established.

Ghidra records two references to the entry: the direct caller at `0xffffff8009c83dec` and a data reference at `0xffffff80093832f0`. The 16-byte saved data slice decodes as pointers to this function and `__rmem_cmp`; focused incoming-reference queries to those two data slots returned no additional refs in the saved analysis. The purpose of that data pair is unresolved, so this review does not claim whole-program call-graph closure.

## Result and limits

The dispatch body, compatible iteration, callback argument, continue-on-error and success exit agree with the existing bounded review. The return-value difference is recorded as an unobservable-on-caller-path machine detail; no source patch is made. The vendor callback modules, full reservation consumers, compiled-object parity, and final-FDT/runtime outcomes remain open. No build, test, config generation, device access, boot, or flash was performed.
