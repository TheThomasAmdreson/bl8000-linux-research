# Factory SCP reserved-memory callback — Image/source review (2026-12-15)

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS identity: `scp_reserve_mem_of_init` at
  `0xffffff8008928bc8`; body `0xffffff8008928bc8..0xffffff8008928c1b`.
- Saved Ghidra project: `bl8000-vendor-4.19-corrected`, program
  `vendor-4.19.Image`; queried read-only/no-analysis for this one function.
- Retained raw, pseudocode and xrefs are in
  `scp-reserved-memory-callback-image-instructions-20261215.s`,
  `scp-reserved-memory-callback-image-pseudocode-20261215.c`, and
  `scp-reserved-memory-callback-image-xrefs-20261215.tsv`; full export log is
  `scp-reserved-memory-callback-ghidra-readonly-20261215.log`.
- Existing GNU AArch64 listing independently retained at
  `scp-reserved-memory-stock-disassembly-20261202.s`.

## Factory Image behavior

The callback receives one reserved-memory record in x0. It passes pointers to
record offsets `+0x20` and `+0x28` to the notice formatter, then loads those
same fields and stores them to two SCP globals at
`0xffffff800a19e7a8` and `0xffffff800a19e7b0`. It returns zero. The Ghidra
ReferenceManager records a direct call from CFI thunk
`0xffffff80092625a8` and a data reference at `0xffffff80092b8e88`; these are
saved refs, not a complete table-consumer inventory.

The exact factory base+overlay FDT text (SHA-256
`46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`)
contains `/reserved-memory/reserve-memory-scp_share`, compatible with
`mediatek,reserve-memory-scp_share`, with requested size `0x320000` and
`no-map`. This verifies the FDT callback key and request size for this
base+overlay artifact; it does not determine the final LK-mutated allocation
base.

## Active-source comparison

Active `drivers/misc/mediatek/scp/rv/scp_helper.c` (SHA-256
`5a33d499276123db160f4c15b5c18c6a5225ae89813d6417877f7f96e6e7bd94`) defines
`scp_reserve_mem_of_init()` at lines 1243–1250 under
`SCP_RESERVED_MEM && CONFIG_OF_RESERVED_MEM`. It logs `rmem->base` and
`rmem->size`, copies them to `scp_mem_base_phys` and `scp_mem_size`, and
returns 0. `RESERVEDMEM_OF_DECLARE` registers it for the same compatible
string at lines 1252–1253. Active `struct reserved_mem` places `base` and
`size` at `+0x20` and `+0x28`, matching the Image accesses. No source
discrepancy or patch was found.

## Limits and next step

This closes the callback's static field-copy and return behavior for the
factory Image/source/FDT inputs. It does not show that the node's allocation
was attempted or succeeded, that this callback ran, or what final physical
base LK supplied. Other vendor reserved-memory callbacks and dependencies
remain open. Continue with the next factory-backed callback or reservation
edge. Static only; no build, test, generated config, device access, boot or
flash.
