# Factory MCUPM reserved-memory callback — Image/source review (2026-12-15)

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact KALLSYMS symbol `mcupm_reserve_mem_of_init` at
  `0xffffff8009c60d5c`; Ghidra body
  `0xffffff8009c60d5c..0xffffff8009c60e83`.
- The saved project `bl8000-vendor-4.19-corrected`, program
  `vendor-4.19.Image`, was queried with Ghidra 12.2 `-readOnly -noanalysis`;
  no import, reanalysis or project write was requested.
- Focused exports: `mcupm-reserved-memory-callback-image.s`, `.c`,
  `mcupm-reserved-memory-callback-image-xrefs.tsv`, and full transcript
  `mcupm-reserved-memory-callback-ghidra-console-20261215.log`. The earlier
  GNU AArch64 listing is `mcupm-reserved-memory-stock-disassembly-20261202.s`.
- Ghidra recorded an incoming unconditional call from `0xffffff80092625d0`
  (the callback CFI thunk) and a DATA reference from `0xffffff80093821c8`.
  These are direct recorded references, not a complete indirect-caller
  inventory.

## Factory Image branch and source comparison

The saved Image instructions and Ghidra pseudocode show the callback copying
`reserved_mem.base` and `.size` from record offsets `+0x20/+0x28` into globals
`0xffffff800a198488` and `0xffffff800a198490`, initializing the cumulative
offset to zero, iterating exactly four records, assigning each record's
`start_phys = base + cumulative_size`, and adding that record's size to the
cumulative offset. It returns zero. Conditional branches guard only
diagnostic calls; the four assignments and cumulative-size update execute
regardless of those flags. The retained table decode gives row sizes
`0x100100`, `0x400000`, `0x1000`, `0x1000` in that order.

The corresponding active source is the `v2` implementation at
`drivers/misc/mediatek/mcupm/v2/mcupm_driver.c:78–132`, with platform data
from `drivers/misc/mediatek/mcupm/mt6853/mcupm_driver.h`. Source SHA-256s are
`6db05f5a469c01b98db23d1526a1953ff135d22781a5f52b8234167ab4340724` and
`35b9fc5c43fe999bb7f233ef2f747bc15b4e41f8db61cfbced40fafadb20a8b5`.
The exact embedded factory config has `CONFIG_MTK_GMO_RAM_OPTIMIZE` and
`CONFIG_MTK_MET_MEM_ALLOC` unset. Under those conditions the v2 table has
four entries: logger (`0x100100`), MET (`0x400000`), EEMSN (`0x1000`) and
Brisket (`0x1000`), totaling `0x502100`. Its loop and stores match the Image
listing at bounded semantic scope. The similarly named `v1` callback is not
the right source comparison for this Image; its two-entry conditional table
does not explain the four-iteration bound.

The retained base+overlay FDT (SHA-256
`46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`) has
compatible
`mediatek,reserve-memory-mcupm_share`, `no-map`, and requested size
`0x610000` at `/reserved-memory/reserve-memory-mcupm_share`. The computed
sub-block total fits within that requested size by `0x10df00`; this is a
static arithmetic check, not evidence that LK allocated the range or that
the callback ran.

## Limits and next step

The source match is supported by saved-project Ghidra instructions, pseudocode
and recorded entry refs, table data, exact embedded config, active v2
source/header and retained FDT. It does not establish
the final LK-mutated allocation base, callback execution, MCUPM firmware
consumption, or runtime service. The callback's direct ReferenceManager refs
do not enumerate indirect callback consumers. No source discrepancy or patch
was found. Static only; no build, test, generated config, device access, boot
or flash.
