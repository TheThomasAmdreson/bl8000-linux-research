# Factory CCCI reserved-memory callback — Image/source review

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Embedded config SHA-256: `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`  
Merged factory base+overlay FDT source SHA-256: `46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`

## Evidence and identity

Factory KALLSYMS identifies `ccci_reserve_mem_of_init` at
`0xffffff800893c130..0xffffff800893c26c`; the reserved-memory CFI thunk is
`0xffffff80092625bc`. Reused raw Image listing:
`ccci-reserved-memory-stock-disassembly-20261202.s`, SHA-256
`cec2a2f5792aee48516a90529b3b1dca88c7af64944ed1b758e8af4305f63dad`.
It covers the complete bounded callback, including all four key-selection
branches and the common return. No new Ghidra export was needed; pseudocode
and a complete xref inventory are not needed for this branch comparison.

Active source `drivers/misc/mediatek/ccci_util/ccci_util_lib_fo.c` SHA-256 is
`cb688810f2bed6c150877924334d3494dec30d4a8345e2c2043b98590b1a0790`. The
Image-embedded config selects `MTK_CCCI_DEVICES=y`, `MTK_ECCCI_DRIVER=y`,
`MTK_ECCCI_CLDMA=y`, `MTK_MD1_SUPPORT=25`, and `MTK_MD3_SUPPORT=0`; this
supports the active CCCI/eCCCI source path but does not prove a linked object
matches the Image.

## Checked branch correspondence

The callback receives `struct reserved_mem *` in `x0`. The Image reads the
node name from `+0`, base from `+0x20`, and the low 32 bits of size from
`+0x28`. It tests the name against, in order, the MD1, MD2 and MD3-CCIF keys;
those matches select IDs 0, 1 and 2. A match stores the base in the
ID-scaled 64-bit address array, the size in the ID-scaled 32-bit size array,
and ORs the corresponding bit into the usage mask. If none match, the shared
key stores only the shared base. An unknown name logs unsupported and returns
zero. Every path returns zero.

The active `ccci_reserve_mem_of_init()` at `ccci_util_lib_fo.c:1668–1705`
uses the same key order, ID mapping, base/size widths, arrays, usage-mask
update, shared-base path, unknown-name log and success returns. Image-derived
state addresses and the four callback-compatible rows are recorded in
`reserved-memory-state-symbols-20261202.md`.

One source-level assignment does not appear as a surviving Image store:
the active shared-key branch assigns `resv_smem_size`, while the Image stores
the shared base only. The variable is `static`; a bounded source search found
no read of it in the active CCCI source, so the assignment is dead state and
does not justify adding a store or changing behavior to imitate it. No source
patch was made.

## FDT selection and limits

A bounded exact-string search of the authenticated merged factory FDT found
none of the four callback compatibles
(`mediatek,reserve-memory-ccci_md1`, `...ccci_md2`, `...ccci_md3_ccif`, or
`...ccci_share`). Thus the callback is present in the Image and matching
active source, but this captured FDT does not select it through the reviewed
reserved-memory dispatcher. This does not establish another LK-final FDT or
runtime callback execution.

This closes only callback control flow and the selected active source at
bounded static scope. Full CCCI/eCCCI parity, transitive platform dependencies,
final LK FDT selection and runtime allocation remain open. No build, test,
generated config, device access, boot or flash was performed.
