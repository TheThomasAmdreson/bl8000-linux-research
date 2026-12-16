# Factory PICACHU reserved-memory callback — Image/source review

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Embedded config SHA-256: `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`  
Merged factory base+overlay FDT source SHA-256: `46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`

## Evidence used

Factory KALLSYMS and the retained exact-Image disassembly identify
`picachu_reserve_mem_of_init` at `0xffffff8009c628cc..0xffffff8009c6297c`;
its CFI table entry is `0xffffff80092625c8`. The raw listing is
`picachu-reserved-memory-stock-disassembly-20261202.s` (SHA-256
`2cd2801505190fef6ed539ac243874d38c20cfcf3c2a2cd9e2f77fcd80a66f8b`).
It is a 44-instruction leaf-to-helper body. No new Ghidra query was needed:
the raw instructions establish the checked stores, loop bound, stride, and
return. Pseudocode and a complete xref inventory were not needed for this
bounded comparison; saved incoming references are summarized in
`arm64-memory-handoff-review-20261201.md` and the callback table review.

Active source hashes:

- `eem_v2/mt6877/mtk_picachu.c`: `87dcf68da6bbc9ea1531d3a9866728c2153b9da2113d04923be9ddb9c27bc0fd`
- `eem_v2/mt6877/inc/mtk_picachu_reservedmem.h`: `695d76977a6c486c6097801bf0300c36c98b37cd6ec3b269ef95abafab7b81df`

The exact embedded config has `CONFIG_MACH_MT6877=y`, `CONFIG_MTK_BASE_POWER=y`,
and `CONFIG_MTK_PTPOD=y`; the active Kconfig/Kbuild selects the `eem_v2/mt6877`
implementation. This establishes the source variant used for comparison, not
compiled-object identity.

## Checked callback behavior

The AArch64 argument `x0` is the `struct reserved_mem *`. The Image loads the
base and size pair from `rmem+0x20/+0x28`, stores them to the two PICACHU pool
globals, logs the pool range, then initializes five records. The loop loads
each record's size, stores `pool_base + accumulated_size` to its physical-start
field, adds that size to the accumulator, advances the record cursor by
`0x20`, and stops when the index reaches 5. It returns integer zero. The
Image-derived records are sizes `0x40000, 0x10000, 0x10000, 0x10000, 0x10000`;
their addresses and state interpretation are documented in
`reserved-memory-state-symbols-20261202.md`.

The active callback at `mtk_picachu.c:351–378` performs the same base/size
stores, pool log, five-element prefix-sum initialization and success return.
The active header defines the same five IDs, `struct picachu_reserve_mblock`
layout and sizes. The header's `start_phys` member is at record offset `+8`,
consistent with the Image store at `cursor-0x10` when the cursor addresses the
record's `size` field. No confirmed source discrepancy or patch was found.

## FDT and limits

A bounded exact-string search of the authenticated merged base+overlay FDT
source found no `mediatek,PICACHU` compatible. Therefore this callback is
present in the factory Image and its active source counterpart matches, but
the captured FDT does not select it through the reviewed reserved-memory
dispatcher. This does not establish whether another LK-final FDT selects it,
or whether the callback ran on any boot.

This closes only the callback's static Image/source logic and selected source
variant. Whole EEM/base-power parity, transitive dependencies, final LK FDT
selection, allocation and callback runtime remain open. No build, test,
generated config, device access, boot or flash was performed.
