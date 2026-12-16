# Factory ION carveout reserved-memory callback — Image/source/FDT review

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Embedded config SHA-256: `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`  
Merged factory base+overlay FDT source SHA-256: `46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`

## Evidence and identity

Factory KALLSYMS identifies `ion_reserve_memory_to_camera` at
`0xffffff8009c843b8..0xffffff8009c8444c`; callback CFI thunk:
`0xffffff80092625c4`. Reused raw Image listing
`ion-carveout-reserved-memory-stock-disassembly-20261202.s`, SHA-256
`c46b8e10b0afd99da53c230a14e63925b3b4072ab98bfff513d2e8ddb58f6dc7`.
It covers the complete callback. No new Ghidra export was needed; raw
instructions suffice for the loop, descriptor predicate, stores and return.
Pseudocode and complete xrefs are not required for this bounded comparison.

Active source `drivers/staging/android/mtk_ion/mtk/ion_drv.c` SHA-256:
`6bde8d71bedc12b5a27c608da83c189e7caf7ea91e375a511f17f08bb2755739`.
The exact embedded config enables `STAGING`, `ANDROID`, `ION` and `MTK_ION`,
selecting the active staging ION path. This is config/source selection, not
compiled-object identity.

## Checked callback behavior

The Image reads heap count and descriptor-array pointer from globals. If the
count is below one, it skips the loop. Otherwise it walks `count` records with
`0x30` stride and tests the 32-bit ID at record `+0x04`. Only ID 2
(`ION_HEAP_TYPE_CARVEOUT`) is updated: `rmem->base` at `+0x20` is stored to
record `+0x10`, and `rmem->size` at `+0x28` to record `+0x18`. Other heap
records are left unchanged. It then logs the reserved-memory name/base/size
and returns zero.

Active `ion_reserve_memory_to_camera()` at `ion_drv.c:1163–1180` performs the
same count loop and ID test, assigns `mem->base` and `mem->size` only to the
carveout descriptor, logs and returns zero. The active platform descriptor
uses the same `id`, `base`, `size` fields; the source initializer sets
carveout ID 2 and a default size of `0xc000` outside FPGA configuration.
No Image/source discrepancy or source patch was found.

## FDT edge and boundary

The authenticated merged FDT contains `/reserved-memory/ion-carveout-heap`
with compatible `mediatek,ion-carveout-heap`, `no-map`, size `0xc000`,
alignment `0x1000`, and an allocation range. The compatible matches the
factory reserved-memory callback table and active `RESERVEDMEM_OF_DECLARE`.
The size-based allocation/callback coordinator invokes this callback only
after successful allocation; that condition is source-closed separately.

This establishes a statically matched Image/config/source/FDT route. It does
not establish that allocation succeeded, that the callback executed, or the
chosen physical base. Whole ION driver parity and remaining dependencies are
open. No build, test, generated config, device access, boot or flash was done.
