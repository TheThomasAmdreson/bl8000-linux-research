# BL8000 arm64 DMA-CMA fixup and page-table overlap review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
KALLSYMS: `dma_contiguous_early_fixup=0xffffff8009c303c0`,
`dma_mmu_remap_num=0xffffff800a0e1afc`,
`dma_mmu_remap=0xffffff800a0e1b00`  
Evidence: `dma-contiguous-early-fixup-stock-disassembly-20261202.s`,
`dma-contiguous-reserve-stock-disassembly-20261202.s`,
`cma-page-table-dma-overlap-stock-disassembly-20261202.s`,
`cma-symbol-lookup-20261202.txt`

## Factory behavior

`dma_contiguous_reserve(limit)` receives the arm64 physical DMA limit in `x0`.
The Image compares the `size_cmdline` global with `-1`. When unset, it uses
the compiled literal `0x01000000` (16 MiB), base zero and the caller limit;
the BL8000 reconstruction defconfig's `CMA_SIZE_SEL_MBYTES` and
`CMA_SIZE_MBYTES=16` agree with this selected branch. When `cma=` supplied a
size, the Image instead uses its parsed size/base, combines the parsed limit
with the caller limit via min-not-zero behavior, and marks the request fixed
when `base + size == limit_cmdline`. A zero selected size returns. It also
returns without reserving when `dma_contiguous_default_area` is already
non-null, which can be set by a `linux,cma-default` reserved-memory callback.
Otherwise it calls `dma_contiguous_reserve_area(size,base,limit,&area,fixed)`;
the wrapper ignores that helper's return value, matching its `void` source
contract.

`dma_contiguous_reserve_area` calls
`cma_declare_contiguous(base,size,limit,0,0,fixed,"reserved",res_cma)` and
returns that error without registering a fixup. On success it extracts
`base_pfn` and `count` from the returned CMA object, shifts both by PAGE_SHIFT
to byte units, and calls the early fixup hook. This confirms the recorded
pair is the successful CMA region, rather than the original request when
allocation moved it.

The stock `dma_contiguous_early_fixup(base,size)` body reads a 32-bit count,
checks it against 8, writes the two 64-bit arguments to
`dma_mmu_remap + count * 16`, and increments the count. At count 8 it logs
`ARM64: Not enough slots for DMA fixup reserved regions!` and returns without
writing. KALLSYMS shows the array extent as `0x80` bytes, confirming eight
16-byte `{base,size}` records. The 16-byte stride and cap are direct Image
evidence.

The exact Image `dma_contiguous_reserve_area` callsite invokes this hook only
after successful `cma_declare_contiguous`; the shared-dma-pool CMA callback
also invokes it after successful `cma_init_reserved_mem`. Failed CMA creation
does not register a range.

Inside Image `__create_pgd_mapping` the same count/table are read at two
block-mapping candidates. For a 1-GiB-aligned candidate, instructions at
`0x1a3194..0x1a31dc` scan records and detect half-open intersection. For a
2-MiB candidate, the corresponding scan is at
`0x1a3394..0x1a33dc`. An intersecting range rejects that block mapping and
falls through to smaller page-table mappings. The predicates match the BL8000
donor `dma_overlap(start,end)`: `dma_base < end && dma_end > start`.

## Reconstruction correction

The active reconstruction previously selected the generic arm64 Kbuild
header, whose `dma_contiguous_early_fixup` is an empty inline stub. That did
not match this factory Image. The active tree now has the explicit arm64
declaration and restores the Image-backed table, bounded registration hook,
overlap predicate, and both block-mapping guards in
`arch/arm64/mm/mmu.c`. These implementations are also present in the local
BL8000 donor `sources/bl8000-linux-4.19/arch/arm64/mm/mmu.c`; donor code was
used as a source candidate and decisive behavior, limits, and call paths were
checked against the factory Image. The generic stub remains for other
architectures.

`bl8000_initramfs_defconfig` selects `CONFIG_DMA_CMA=y` and
`CONFIG_CMA_AREAS=7`, which makes `MAX_CMA_AREAS` 8 in this reconstruction,
matching the Image table. No generated `.config` was produced. This repair is
source-only; no build has been run.

## Scope limits

The CMA-reserve wrapper selects an Image-embedded default size of 16 MiB when
there is no `cma=` command-line override, but it skips allocation if the DT
reserved-memory path already set `dma_contiguous_default_area`. The exact
#103 final DT/cmdline and whether this global reserve ran remain unknown.
`cma_declare_contiguous` allocation/error flow and the later core-initcall
activation are separately reviewed in `cma-declare-contiguous-review-20261202.md`
and `cma-activate-area-review-20261202.md`. Transitive helper/compiler parity
and downstream runtime attribution remain under audit. No device operation
was performed.
