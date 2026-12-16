# Factory SSPM reserved-memory callback — Image/source/FDT review

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Embedded config SHA-256: `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`  
Merged factory base+overlay FDT source SHA-256: `46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`

## Evidence and identity

Factory KALLSYMS identifies `sspm_reserve_mem_of_init` at
`0xffffff8009c6b460..0xffffff8009c6b588`; retained exact-Image raw listing:
`sspm-reserved-memory-stock-disassembly-20261202.s`, SHA-256
`6d8f85852f11edca9757f58d958e2b05e81b3222b172405deec9e6a9e2ccd456`.
The saved listing includes the body and loop. No new Ghidra export was needed:
raw instructions suffice for the checked stores, conditional logging, loop
bound, stride and return. Pseudocode and complete xrefs are not required for
this bounded comparison.

Active source hashes:

- `sspm/v2/sspm_reservedmem.c`: `60e2152752e51b27d7590671571bc4e2ef1cf394a6bac97dcd7241d20a2ad5bf`
- `sspm/v2/sspm_reservedmem_define.h`: `0bad95c04dd083df1257f58d958e2b05e81b3222b172405deec9e6a9e2ccd456`

The exact embedded config has `MTK_TINYSYS_SSPM_SUPPORT=y` and
`MTK_TINYSYS_SSPM_V2=y`; `MTK_GMO_RAM_OPTIMIZE` and `MTK_MET_MEM_ALLOC` are
unset. The selected v2 definition therefore includes the MET row, giving nine
records and matching the factory Image loop bound.

## Callback comparison

The callback receives `struct reserved_mem *` in `x0`, loads base/size from
`+0x20/+0x28`, stores them to SSPM globals, and logs under the Image's debug
condition. It iterates exactly nine records with `0x20` stride. For each row
it stores `base + accumulated_size` to `start_phys`, adds the row's size to
the accumulator, and emits the corresponding range log only under the
debug-gated branches. It returns zero. Active
`sspm_reserve_mem_of_init()` at `sspm_reservedmem.c:48–74` and the selected
`sspm_reservedmem_define.h` match those field operations, iteration and
logging structure.

The nine Image/source record sizes are `0x100100, 0x300, 0xc00, 0x1800,
0x1000, 0x1800, 0x400000, 0x9000, 0x1000`, totaling `0x50f000`.

## FDT edge and boundary

The authenticated merged FDT contains enabled node
`/reserved-memory/reserve-memory-sspm_share` with exact compatible
`mediatek,reserve-memory-sspm_share`, `no-map`, `size=<0x510000>`,
`alignment=<0x10000>`, and allocation range `<0x40000000 0x60000000>`.
The compatible matches `RESERVEDMEM_OF_DECLARE` and the factory dispatch
table. The record total `0x50f000` is smaller than the requested pool size by
`0x1000`.

This establishes a statically matched callback/source/FDT path conditional on
the reserved-memory allocation succeeding. It does not prove that the
callback ran, that allocation succeeded, or what physical base was chosen.
Whole SSPM driver parity and transitive dependencies remain open. No source
patch, build, test, generated config, device access, boot or flash.
