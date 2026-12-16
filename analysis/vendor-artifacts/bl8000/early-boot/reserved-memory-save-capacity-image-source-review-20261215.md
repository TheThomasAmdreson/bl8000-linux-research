# Factory reserved-memory save-table capacity — Image/source review (2026-12-15)

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS identity: `fdt_reserved_mem_save_node` at
  `0xffffff8009c83c5c`.
- Saved Ghidra project: `bl8000-vendor-4.19-corrected`, program
  `vendor-4.19.Image`; queried read-only/no-analysis for this one function.
- Body range: `0xffffff8009c83c5c..0xffffff8009c83cab`.
- Raw instructions:
  `fdt-reserved-mem-save-node-image-instructions-20261215.s`.
- Pseudocode:
  `fdt-reserved-mem-save-node-image-pseudocode-20261215.c`.
- Recorded incoming refs:
  `fdt-reserved-mem-save-node-image-xrefs-20261215.tsv`.
- Full export log:
  `fdt-reserved-mem-save-node-ghidra-readonly-20261215.log`.

## Factory Image behavior

The function reads `reserved_mem_count` at VA `0xffffff800a865190` and
compares it with `0x40` (64) at `0xffffff8009c83c6c`. If equal, it logs the
"not enough space all defined regions" diagnostic and returns without
incrementing the count. Otherwise it indexes the saved-record array at
`0xffffff800a864390` using a `0x38` (56-byte) stride, stores the incoming
`uname`, node, base and size, increments the count by one, and returns.
Recorded call references into the body include
`0xffffff8009c81f80` and `0xffffff8009c83114`; a data reference to the entry
is at `0xffffff80093832d0`. No assumption is made here about which optional
device-specific reserved-memory initializers later succeed.

## Active-source comparison

Active `drivers/of/of_reserved_mem.c` (SHA-256
`5806645187142b3f716395dc46b55d8a0892e03ae4ffdfd028b275ee662c7a68`)
defines `MAX_RESERVED_REGIONS 64` at line 24 and uses the same equality gate,
warning, return, record stores and count increment in
`fdt_reserved_mem_save_node()` at lines 64–80. Active
`include/linux/of_reserved_mem.h` (SHA-256
`d41cdcf1cad11ff6086d88ac77033348dfd3f2f5e377adf323ff6391634ff662`)
defines seven 64-bit record fields, giving the Image-observed `0x38` stride.
No source mismatch or patch was found.

## FDT count boundary

The retained same-run 2026-11-25 final `live.dtb` (SHA-256
`335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`) and
inventory report (SHA-256
`7731477cc9bdc1db2c2f8f6a95e8290142c4355bb8c9ea7090d786165ea047f5`) record
44 children under `/reserved-memory`, of which 43 have `reg` or `size` and
enter this save routine; one empty `zone-movable-cma-memory` placeholder is
skipped by the save-node scan. The companion same-run LK/FDT report (SHA-256
`3df6af03fe145d1d4a9a8f521fcc4e0f13a519521a39c5944529ca0000533907`) joins
all 32 fixed `mblock` records and lists 11 size-based records. For that
captured FDT, 43 records fit in the Image's 64 slots, leaving 21 unused. The
inventory and join are specific to their retained capture; this arithmetic
is not generalized to a different final LK-mutated FDT.

This bounded check establishes that the factory Image uses a 64-entry table
and that active source matches it. It does not infer a runtime overflow,
dynamic allocation success, exact memory placement, or the inventory of an
unretained FDT. The 2026-11-25 live-DTB inventory is not used as evidence about
any other boot attempt.

## Limits and next step

No source patch was needed. Wider reserved-memory callback/dependency and
final-FDT resource closure remain open in the checklist. Next continue one
factory-backed open reservation callback or another boot-critical static
source branch, using only the FDT variant whose provenance supports that
claim. No build, test, generated config, device access, boot or flash.
