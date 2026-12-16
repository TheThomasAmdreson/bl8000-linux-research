# MTU3 QMU coherent allocation → ARM64 atomic DMA pool — Image review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Image identity and retained evidence

The saved Ghidra 12.2 project was opened with `-readOnly -noanalysis`; no
Image import or project write was requested. Factory KALLSYMS identifies
`dma_alloc_from_dev_coherent` at `0xffffff80082c4b04` and CFI thunk
`0xffffff800925a2a8`. The next call in `dma_pool_alloc()` uses its zero return
to continue through `dma_map_ops->alloc`.

The factory table `arm64_swiotlb_dma_ops` is at VA `0xffffff8009a073b0`
(Image offset `0x019873b0`). Its first qword at `+0x00` is CFI thunk
`0xffffff800925ab20`, which KALLSYMS maps to the `__dma_alloc` body at
`0xffffff8008220344`. Both KALLSYMS identities and the remaining allocator
call targets are retained in
`arm64-atomic-pool-call-targets-kallsyms-20261213.txt`; table bytes are in
`arm64-swiotlb-dma-ops-table-image-20261213.txt`.

Ghidra has no function object at the `__dma_alloc` KALLSYMS entry in this saved
project. To avoid changing/reanalyzing it, the bounded raw listing covers
`0xffffff8008220344..0xffffff80082207a0`, ending before the next KALLSYMS body
`__dma_free` at `0xffffff80082207a4`. The entry reference export records the
CFI thunk jump and one data reference. Raw SHA-256 is
`166432714445a4dd3d1b60ff3a5f4d15b81143d205f1eba0a4828749b5e9ae89`; entry
xref export SHA-256 is
`a0876a15b2c4e5d904dd6e5f0a2ec79f15767eb4e71614d80ab2ca5c3667b458`.
Thus raw instructions and entry xrefs are retained, but Ghidra pseudocode and
function-level xrefs are unavailable for this address in the saved project.

`atomic_pool_init` is an analyzed function at `0xffffff8009c2f9dc` (Image
offset `0x01baf9dc`): 121 instructions, three recorded entry references,
pseudocode and raw listing. Factory KALLSYMS confirms its name. JSON SHA-256:
`6665364719aa80ab5b4980b0173f03d99371c56f5d22680c549f6b997777f926`.
The retained `arm64-dma-iommu-source-gap-review-20261203.md` identifies its
caller `arm64_dma_init` at level-3 initcall and the caller's call to this
initializer.

## Checked allocation branch

The caller supplies a 0x1000 backing request with factory GFP value
`0x488020` (`GFP_ATOMIC | __GFP_ZERO`), from the QMU `0x900` element pool on
the captured 4-KiB-page config. The earlier factory `of_dma_configure` review
establishes `dma_coherent=false` for the authenticated merged USB FDT. In the
`__dma_alloc` raw branch, attrs are zero and the noncoherent state selects the
atomic-pool path. Its `tbnz w3,#0x15` tests `__GFP_DIRECT_RECLAIM` (bit 21);
the QMU flags have this bit clear, so control falls through to the global
`atomic_pool` pointer and factory `gen_pool_alloc()` at
`0xffffff800866482c` for the page-aligned size. A null/unavailable or
exhausted atomic pool yields no allocation; a successful result is converted
with `gen_pool_virt_to_phys()`, zeroed, and used to fill the DMA handle. The
GPD ring's `__GFP_ZERO` requirement is also handled by the caller-side
`dma_pool_alloc()` zeroing the requested 0x900 element. The flag test and
`gfpflags_allow_blocking()` mapping agree with active
`include/linux/gfp.h:40, 195, 330–333`.

The factory `atomic_pool_init()` body matches active
`arch/arm64/mm/dma-mapping.c:405–463` at bounded control-flow scope. It obtains
pages from the default CMA area when present, otherwise via the DMA32 page
allocator; zeroes and flushes the backing pages; creates a page-granularity
gen_pool; creates the noncached contiguous remap; adds the virtual/physical
range; and sets the first-fit/order-aligned algorithm. Each failure path
unwinds remap, pool, and pages as applicable and returns `-ENOMEM`. The
factory default pool-size object maps to `atomic_pool_size`; active source
defaults it to 256 KiB, with an early `coherent_pool=` override. Effective
factory command-line override, chosen CMA/page source, initcall success, pool
remaining capacity at MTU3 probe, and actual allocation address are not
established by Image code alone.

## Factory-input refinement for the 2026-11-25 stock-kernel capture

The retained post-LK FDT for the stock-kernel capture is
`diagnostics/alpine-stock-20261125/live.dtb`, SHA-256
`335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`. Its
`/chosen/bootargs` contains neither `cma=` nor `coherent_pool=`. The full tree
has no `linux,cma-default`; its reusable SSMR shared-DMA pool does not carry
that property, so the reviewed reserved-memory CMA callback does not set the
global default area from that node. The official base+DTBO merged FDT is also
authenticated to the factory package (SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`) and
has no `linux,cma-default` or `cma=` bootarg. This is input corroboration, not
the final LK FDT for every stock boot.

The captured stock autoconf artifact
`stock-config-exact-autoconf-20261205.h` (SHA-256
`905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`) has
`CONFIG_CMA=y`, `CONFIG_DMA_CMA=y`, `CONFIG_CMA_SIZE_SEL_MBYTES=y`, and
`CONFIG_CMA_SIZE_MBYTES=16`; the config capture is not cryptographically bound
to the Image. In the reviewed Image/source path,
`arm64_memblock_init()` scans reserved memory before `dma_contiguous_reserve()`.
With no FDT default CMA and no `cma=` token, the static default reserve branch
requests 16 MiB. If that reserve succeeds, `atomic_pool_init()` sees the
default CMA area and uses `dma_alloc_from_contiguous(NULL, 64, 6, 0)` for the
default 256-KiB atomic pool; if the CMA reservation leaves no default area,
the Image instead tries `alloc_pages(GFP_DMA32, 6)`. If a default area exists
but its 64-page allocation fails, `atomic_pool_init()` returns `-ENOMEM`; it
does not retry through DMA32. The lack of `coherent_pool=` leaves the source
default size 256 KiB for this captured command line. These are selected static
inputs/branches for this one stock-kernel capture; CMA reserve/activation,
page allocation, initcall result, and pool availability at MTU3 probe remain
runtime outcomes and are not claimed.

The previously reviewed QMU `attrs=0` branch semantics matched active
`__dma_alloc()` and `atomic_pool_init()` at the time of that bounded review
(`arch/arm64/mm/dma-mapping.c:67–86,104–123,405–463`); broader attribute
branches were checked later and the confirmed omissions were restored in the
full-function follow-up below. The pre-correction active source SHA-256 was
`4134371ca9768679b9d1e3c4ba52ce20249f897888eec49ae58bb6665707ab60`. The
GFP flag definitions' source SHA-256 is
`2ecd03d575e90a89a5c9781fd250be7a38b2a98c63cbd343b0cf46a9df4c2108`. No
source discrepancy or patch was found. This bounds the allocator route but
does not prove successful initcall or runtime USB allocation. The Ghidra
function boundary/pseudocode gap for `__dma_alloc` remains explicit. Static
only; no build, test, config generation, device operation, boot, or flash.

## Full `__dma_alloc` raw-Image branch comparison and source correction

Follow-up review of the complete saved raw range found branches outside the
QMU `attrs=0` path. Factory Image SHA-256 is
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`;
KALLSYMS names `__dma_alloc` at `0xffffff8008220344`, immediately followed by
`__dma_free` at `0xffffff80082207a4`. Ghidra has no function object here, so
the retained `0xffffff8008220344..0xffffff80082207a0` raw instructions and two
entry refs remain the evidence; there is no pseudocode or function-level xref
claim. Raw SHA-256 is
`166432714445a4dd3d1b60ff3a5f4d15b81143d205f1eba0a4828749b5e9ae89`, entry
refs SHA-256 is
`a0876a15b2c4e5d904dd6e5f0a2ec79f15767eb4e71614d80ab2ca5c3667b458`, and
the `arm64_swiotlb_dma_ops` table export SHA-256 is
`75f7b017dacd8114cb21282250eb56a3af81509685d057d82cc4d478a5450a72`.

The checked branches are:

- At Image `0xffffff8008220380..03a4`, attrs bit 15 forces coherent, bit 16
  forces noncoherent, otherwise the function reads `dev+0x2e8`. This matches
  `DMA_ATTR_FORCE_COHERENT`, `DMA_ATTR_FORCE_NON_COHERENT`, and the local
  BL8000 donor's `is_dma_coherent()` helper. Bit 15 has priority if both are
  set.
- At `0xffffff80082203c4..03fc`, attrs bit 10 selects noncached protection;
  otherwise noncoherent or write-combine selects write-combine protection.
  This is the active `DMA_ATTR_STRONGLY_ORDERED` branch in
  `__get_dma_pgprot()`.
- At `0xffffff8008220508..0678`, `DMA_ATTR_NO_KERNEL_MAPPING` clears the
  kernel alias through the page-table callback, flushes TLB state, and returns
  sentinel `0x2222`. `DMA_ATTR_STRONGLY_ORDERED` also clears the original
  alias before `dma_common_contiguous_remap()`; on remap failure the Image
  restores the direct kernel mapping before `swiotlb_free()`. The raw calls,
  callback selection, barriers/TLB invalidation and branch constants match
  the local BL8000 donor implementation and were restored in the active
  reconstruction.
- The nonblocking noncoherent atomic-pool branch at
  `0xffffff8008220454..04e0`, ordinary `swiotlb_alloc()` path, coherent direct
  return, cache flush, remap success, failure cleanup and NULL return remain
  as previously reviewed. QMU uses attrs 0 and takes the atomic-pool branch;
  its behavior is unchanged by the source correction.

The active reconstruction previously omitted these factory branches. The
minimal source correction is in `arch/arm64/mm/dma-mapping.c`: it adds the
coherency-attribute decision, strongly-ordered protection, no-kernel-mapping
sentinel/alias handling, and the PTE update/clear remap helpers. The existing
active DMA header already defines the corresponding attribute bits. No header
change was needed. This is a confirmed Image/source discrepancy, with the
Image—not the donor tree—establishing the behavior. Active source hash after
the correction is
`4d7a4230e964500057f0180b929933be39724de148fd17eba06bc49c7a4b022e`.
The saved Ghidra limitation means the comparison is raw-instruction based;
callee names for internal PTE callback paths are not claimed from KALLSYMS.
No build, test, config generation, device operation, boot, or flash was run.

## Factory initcall ordering for CMA and the atomic pool

The retained factory initcall descriptor inventory places
`cma_init_reserved_areas` at level 1 (`0x01cb8090`) and `arm64_dma_init` at
level 3 (`0x01cb8288`); see `initcall-descriptor-callbacks-20261201.md`. The
factory `arm64_dma_init` summary in
`arm64-dma-iommu-source-gap-review-20261203.md` confirms it calls
`atomic_pool_init()`. Active `mm/cma.c` registers the former with
`core_initcall`, and active `arch/arm64/mm/dma-mapping.c` registers the latter
caller with `arch_initcall`, matching the captured levels. Therefore CMA
activation is ordered before the ARM64 DMA initcall attempts atomic-pool
initialization. This proves ordering only: an earlier CMA activation error
does not establish which areas activated, and the level-3 function's return
does not prove atomic-pool initialization succeeded or that USB later obtained
a block.

## `__dma_free` raw-Image comparison and source correction

The paired free callback is factory `__dma_free` at
`0xffffff80082207a4`; KALLSYMS places the next function
`__swiotlb_mmap` at `0xffffff800822099c`. Ghidra has no function object at the
entry: the targeted function-evidence script returned `No function at
ffffff80082207a4`, so pseudocode was unavailable. A read-only/no-analysis pass
then exported only raw instructions through
`0xffffff8008220998` and two entry refs (the CFI jump at
`0xffffff8009260f24` and a data ref at `0xffffff8009289d10`). Factory Image
SHA-256 is unchanged. Raw export SHA-256:
`00702d9af85b56b05656e63c456d591d330a9770b75e876638d37932e6af4daf`;
entry-ref export SHA-256:
`7e21f8081a6137fc0c2fc465506d252d4b22387a4285b48cc4f83fa8aba77a82`;
KALLSYMS lookup SHA-256:
`a85f5f3af70d59d0e7f0ad0db8408f8be88f6acfdb357180dcfde74dddf7bd57`.

The checked branches in raw Image `0xffffff80082207f0..0950` match the
BL8000 donor and now-restored active source: force-coherent bit 15 skips the
noncoherent cleanup; force-noncoherent bit 16 overrides the device byte;
otherwise `dev+0x2e8` selects coherency. A freed virtual address inside the
atomic pool returns immediately after `gen_pool_free()`. Outside the pool,
`DMA_ATTR_NO_KERNEL_MAPPING` skips `vunmap()` of the `0x2222` sentinel;
otherwise noncoherent free unmaps `vaddr`. Either NO_KERNEL_MAPPING (bit 4) or
STRONGLY_ORDERED (bit 10) restores the direct kernel PTE alias to PAGE_KERNEL
before `swiotlb_free()`. The Image's test mask `0x410` confirms exactly these
two restore conditions. Active `__dma_free()` previously ignored force
coherency attributes, called `vunmap()` for the no-kernel-mapping sentinel,
and omitted alias restoration. Those differences are now corrected in the
same `arch/arm64/mm/dma-mapping.c` file using the already Image-checked
coherency/PTE helpers. Current active source SHA-256 is
`27d0501c972de8612806bf550f8ee0ce8806197f1dd107df58ee08d7943bb2ba`.

This comparison is bounded to the raw callback and its entry refs; Ghidra
pseudocode/function-level xrefs and lower helper bodies remain unavailable.
It closes the paired allocation/free attribute logic at bounded source
semantics, not all SWIOTLB operation parity or runtime free outcomes. No build,
test, config generation, device operation, boot, or flash was run.
