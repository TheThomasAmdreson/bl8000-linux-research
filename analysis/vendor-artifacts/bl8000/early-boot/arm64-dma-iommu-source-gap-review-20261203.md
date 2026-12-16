# ARM64 DMA/IOMMU factory Image source-gap review — 2026-12-03

**Source-provenance note:** references below to the local “donor” or
`sources/bl8000-linux-4.19` describe Xiaomi `ruby-s-oss` comparison code, not
Blackview source. The worktree README records that provenance, and imported
pseudo-M4U/SMI/MMDVFS/CMDQ/MMP/IOMMU files were verified byte-identical to the
Xiaomi checkout. Donor similarity is supporting context only; factory Image
disassembly is authoritative, and only bounded function/ABI/layout matches
count as reconstruction evidence.

## ARMv7S split-block unmap: factory zero-PA behavior

The exact Image listing `early-boot/armv7s-unmap-stock-disassembly-20261203.s`
(SHA-256 `2bcd7bc40f0ae4986a8cbaa0dfffe1537ac2fa86511fa66236b803dc877501f5`)
covers `__arm_v7s_unmap` at `0xffffff8008732638` through `0xffffff8008733130`.
In its L1 block-split path, the Image allocates an L2 table by calling
`__arm_v7s_alloc_table(level=2, GFP_ATOMIC, data)` at offset `0x6b29d4`,
derives protection attributes from the old block PTE, then calls
`arm_v7s_prot_to_pte(prot, level=2, cfg, paddr=0)` at `0x6b2a44`.
The helper's fourth AArch64 argument is explicitly zeroed (`x3=xzr`).

The resulting entry word is optionally transformed to the contiguous format,
then the Image fills the new table at `0x6b2ab0..0x6b2b60`, advancing the
entry word by the unmapped `size` and skipping the selected range. In this
path there is no addition or OR of the old block's physical base to those
generated entries. The old PTE is used for attributes; this path therefore
appears to recreate the still-mapped portions from physical address zero.
This is a factory behavior/likely defect, not a claim that such mappings are
valid. Preserve it when matching the Image unless later evidence reveals an
implicit PA contribution; do not silently repair it in the reconstruction.
The other unmap branches are not covered by this zero-PA conclusion.

### Contiguous-entry break before unmap

The same `__arm_v7s_unmap` listing confirms the separate contiguous-entry
break path at `0x6b2748..0x6b290c`. It takes the page-table `split_lock` stored
at `data+0x90`, re-reads the target PTE under the lock, and abandons the
conversion if another caller already cleared the contiguous marker. For a
still-contiguous group it removes the level-specific hint encoding and
materializes all 16 entries as ordinary descriptors, incrementing the base
descriptor by one block size per entry. It syncs the full 16-entry range
through `__arm_v7s_pte_sync(ptep,16,cfg)`, submits a full-group TLB flush and
sync through the pgtable TLB-gather callbacks, then releases the lock and
continues the requested unmap. This matches the structure of active
`arm_v7s_split_cont`. This is distinct from the L1 block-to-L2-table path
above, which passes a zero PA to the attribute helper.

The marker transforms are Image-matched. At level 1, the factory tests and
clears bit 18 for the contiguous-section hint, then advances the ordinary
section descriptor by `i << 20`. At level 2, the contiguous-page form is
recognized by its type bits; the factory restores XN from bit 15 to bit 0,
TEX from bits 12..14 to bits 6..8, changes type `01` to page type `10`, and
advances each ordinary page descriptor by `i << 12`. These are the operations
represented by active `arm_v7s_cont_to_pte()` and its 16-entry loop. The
extension PA bits at 9/4/5 remain untouched during the attribute transforms.
This closes marker arithmetic parity for this path.

### L1 block-split install race and allocation failure

The remainder of the split path confirms the active reconstruction's
compare-exchange handling. If L2 allocation fails, the factory returns zero
bytes unmapped. If allocation succeeds, it fills and DMA-syncs the new table,
then publishes its descriptor only if the parent still contains the original
block PTE. A losing caller frees its own L2 table; if the observed parent is
now a table descriptor, it decodes that table pointer and retries
`__arm_v7s_unmap` there. If the parent is not a table descriptor, it returns
zero. A successful compare-exchange performs the requested-range TLB gather
flush and returns `size`. These outcomes match active
`arm_v7s_split_blk_unmap()` and `arm_v7s_install_table()` control flow; no
additional source change was needed.

The active reconstruction's `arm_v7s_split_blk_unmap` currently passes zero
as the PA argument and increments that PTE by `size`, matching the observed
path. The explanatory comment at that call site is now evidence-backed. The
split-block fill, install race, allocation failure, and contiguous marker
arithmetic are covered. Other unmap cases remain open. No compilation, tests,
device access, or flashing was performed.

### Restored factory unmap diagnostics

The Image's `__arm_v7s_unmap` includes MediaTek page-table diagnostics that
were absent from the active reconstruction. The saved listing confirms
`pr_notice` argument line values 812 at `0x6b2aec` (each generated L2 entry),
827 at `0x6b3060` (compare-exchange lost to an installed table), and 865 at
`0x6b2c04` (invalid PTE). The invalid-PTE branch also invokes the pgtable
`iova_to_phys` op with the failing IOVA before returning zero. Restored these
three messages and the diagnostic translation call in active
`drivers/iommu/io-pgtable-arm-v7s.c`; line numbers are explicit constants so
they retain factory values despite the reconstructed file's different line
layout. Other debug output across the wider driver has not yet been audited,
so full logging parity is not established.

### Remaining unmap traversal branches

Static control-flow comparison across the full saved function now covers the
ordinary clear/free and recursive cases as well. The Image rejects `lvl >= 3`
with its warning/trap path and zero return; reads the target descriptors and,
on an invalid descriptor, emits the line-865 notice, calls
`iova_to_phys(failing_iova)`, then returns zero. For `num_entries > 0`, it
clears and syncs the selected descriptor range, then walks the saved old PTEs:
table descriptors receive a partial-walk TLB flush at the next-level
granule, a TLB sync, and child-table free; leaf descriptors receive a leaf
flush at the current granule. It advances IOVA by one block per entry and
returns the requested `size`. If no entry fits at the current level, level 1
block leaves enter the split path; all other descriptors are dereferenced
(including the factory 34-bit high-address decode) and the function recurses
to the next level. This matches the active `__arm_v7s_unmap` branch structure
and table cleanup order. This is static Image/source matching only; it does
not establish runtime reachability or prove the surrounding provider's TLB
callback behavior.

## Evidence and bounds

- Exact factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- ARM64 Image base: `0xffffff8008080000`.
- KALLSYMS was decoded from the verified Image with
  `analysis/scripts/extract_bl8000_kallsyms.py`; the 168,096-symbol table and
  marker offsets validate.
- Raw instruction listings were emitted from a byte-identical ELF wrapper of
  the Image and are retained beside this report. No source-tree compile or
  device operation was performed.

## Exact Image symbols, callback ABI, and observed flow

| Symbol | Image VA / file offset | ABI / exact static evidence |
|---|---|---|
| `arch_setup_dma_ops` | `0xffffff8008220054` / `0x001a0054` | `x0=dev`, `x1=dma_base`, `x2=size`, `x3=iommu_ops`, `w4=coherent`. The Image initializes `dev->dma_ops` at `dev+0x288` if null, selecting the removed-memory DMA ops when the device field at `+0x2d8` is non-null; writes coherent at `+0x2e8`; and enters IOMMU setup when `dev->iommu_group` at `+0x360` exists. It reads `qcom,iommu-group` and `qcom,iommu-dma-addr-pool`, validates address/size cells, obtains the group domain, accepts DMA-domain type 3 or `iommu-debug-test`, then queries domain attributes 14 and 17. Exact branch behavior is detailed below; the earlier interpretation of attr 17 as a fast-SMMU setup call was incorrect. |
| `arm64_dma_remap` | `0xffffff8008221074` / `0x001a1074` | `x0=dev`, `x1=cpu_addr`, `x2=dma_handle`, `x3=size`, `x4=attrs`. Exact Image has the named CFI entry `0xffffff8009256988`; body creates the page-aligned remap for the DMA handle with attribute/coherency-derived protection, returns the remapped address including the original page offset, and returns null after map failure/cleanup. |
| `arm64_dma_unremap` | `0xffffff80082211dc` / `0x001a11dc` | `x0=dev`, `x1=remapped_addr`, `x2=size`. Exact Image has CFI entry `0xffffff8009268804`; body page-aligns the region, finds and unmaps its VM area, then performs TLB invalidation. The `>4 MiB` path uses a full local TLB invalidation; smaller regions invalidate page by page. |
| `arm64_dma_init` | `0xffffff8009c2f92c` / `0x01baf92c` | No arguments; core initcall descriptor at `0xffffff8009d38288` (level 3), callback CFI thunk `0xffffff8009272208`. It enables SWIOTLB when forced or when `max_pfn` exceeds `arm64_dma_phys_limit`, checks cache-line alignment against `CTR_EL0`, then calls `atomic_pool_init`. |
| `__iommu_dma_init` | `0xffffff8009c2f9c8` / `0x01baf9c8` | No arguments; core initcall descriptor at `0xffffff8009d38290` (level 3), callback CFI thunk `0xffffff8009271b6c`. Calls `iommu_dma_init`. |

The `arm64_swiotlb_dma_ops` data table at `0xffffff8009a073b0` has the
factory CFI pointer `0xffffff8009256988` in slot `+0x90` and
`0xffffff8009268804` in `+0x98`; KALLSYMS names these remap and unremap
callbacks. `iommu_dma_ops` is present at `0xffffff8009a07470`
(`0x01987470`). Exact function/listing and table inventory is in
`arm64-dma-iommu-symbols-20261203.txt`.

Direct calls within `arch_setup_dma_ops` resolve to exact KALLSYMS functions:
`of_parse_phandle` (`0xffffff8008e70d94`), `of_get_property`
(`0xffffff8008e6f594`), `of_n_addr_cells`/`of_n_size_cells`
(`0xffffff8008e6f11c`/`0xffffff8008e6f1a8`),
`iommu_get_domain_for_dev` (`0xffffff800872b678`),
`iommu_domain_get_attr` (`0xffffff800872c680`), `iommu_get_dma_cookie`
(`0xffffff800872edf4`), `iommu_dma_init_domain`
(`0xffffff800872efa4`), `iommu_put_dma_cookie` (`0xffffff800872eef0`),
and mutex lock/unlock (`0xffffff800923e594`/`0xffffff800923e5e0`).
These resolved call targets establish the listed Image calls; they do not
prove every inlined helper or compiler transformation. In particular, the
Image does not contain the donor's direct `fast_smmu_init_mapping()` call in
this function body.

## Active-source gap and donor candidate

At initial review, the active `stock-reconstruction` tree had generic
`CONFIG_IOMMU_DMA` handling and the upstream `arch_setup_dma_ops`, but lacked
the factory-specific ARM64 selector, mapping layout and vendor setup path.
Since then, the `ARM64_DMA_USE_IOMMU` / `ARM64_DMA_IOMMU_ALIGNMENT` Kconfig
symbols, conditional `archdata.mapping` field/accessor, and ARM64
remap/unremap callback bodies/ops assignments have been restored. The donor's
public ARM mapping structure/API is not factory-proven and its relevance to
the active boot path is now in doubt (see scope correction below); the device
layout field remains an ABI question. The qcom
`arm_iommu_setup_dma_ops`/DMA-window/domain-cookie source path has now been
reconstructed in active source from the bounded Image flow and donor helper
shapes, with attr-17 behavior changed to match the Image. No kernel build has
validated these changes.

The local donor contains candidate implementations at:

- `sources/bl8000-linux-4.19/arch/arm64/Kconfig:866` and following;
- `sources/bl8000-linux-4.19/arch/arm64/mm/dma-mapping.c:403` and `:991`;
- `sources/bl8000-linux-4.19/arch/arm64/include/asm/dma-iommu.h`;
- `sources/bl8000-linux-4.19/arch/arm64/include/asm/device.h`;
- `sources/bl8000-linux-4.19/drivers/iommu/iova.c` (alignment use).

## Source/config restoration progress

The active tree now has the `arm64_dma_remap()` / `arm64_dma_unremap()` bodies
and SWIOTLB ops assignments, plus `<linux/mm.h>` and `<asm/tlbflush.h>`;
the exact change is at `sources/linux-4.19.191-stock-reconstruction/arch/arm64/mm/dma-mapping.c:326`.
It also now defines `CONFIG_ARM64_DMA_USE_IOMMU`,
`CONFIG_ARM64_DMA_IOMMU_ALIGNMENT` (range 4..9, default 9), conditionally adds
`dev_archdata.mapping`, and selects those values in
`bl8000_initramfs_defconfig`. These Kconfig/layout pieces are a reconstruction
candidate informed by the saved stock config and donor; the exact Image proves
the required code path exists but does not embed `.config` text.

Temporary `ARCH=arm64` defconfig resolution succeeded under
`/tmp/bl8000-dma-config-audit`; it resolves `ARM64_DMA_USE_IOMMU=y`, alignment
9 and `IOMMU_DMA=y`. The resulting temporary `.config` SHA-256 is
`ed76d17f642e9e11fa0b7344dac62dfbc2999a2ac14a8d5843b69932fb0f4040`.
This was Kconfig resolution only, not a kernel compile or test. The mapping
structure definition, attr-enum semantic mapping beyond donor labels, and
whole vendor/module dependency closure remain open; do not treat this
configuration candidate as a complete build profile. The factory MTK
provider's null `domain_get_attr`/`domain_set_attr` slots are now confirmed
from its exact ops object.

The active source now also has the Image-derived vendor setup path at
`arch/arm64/mm/dma-mapping.c:951` (`iommu_init_mapping`), `:979`
(`arm_iommu_get_dma_window`), and `:1016` (`arm_iommu_setup_dma_ops`). The
factory Image KALLSYMS has `arch_setup_dma_ops` at `0xffffff8008220054`, its
CFI thunk at `0xffffff8009253afc`, and `__ksymtab_arch_setup_dma_ops` at
`0xffffff8009bb66e8` with name string at `0xffffff8009bd645d`; the GPL export
is now restored at active `:1096`. The function ignores its `iommu` argument
on the vendor-config path, matching the Image body. It restores the
removed-memory ops fallback, coherent flag and vendor setup call. Vendor IOMMU
attribute enum values were restored in `include/linux/iommu.h`: the donor
ordering places `DOMAIN_ATTR_S1_BYPASS` at 14 and `DOMAIN_ATTR_FAST` at 17,
matching the exact Image numeric queries. The attr-17 source reconstruction
returns `-EINVAL` locally so the observed error log/fallback occurs without a
fast-SMMU call; this internal return value is not directly observable in the
Image. The need for a donor-style public `struct dma_iommu_mapping` API,
attr-enum semantic mapping beyond donor labels, and cross-driver dependency
closure remain open. No compile or runtime verification was performed.

Exact strings, field offsets, domain type, attribute IDs, helper calls and CFI
evidence support parts of the donor's architectural shape. However, the
factory `arch_setup_dma_ops` attr-17 branch diverges from the donor: the
factory does not call the donor's `fast_smmu_init_mapping()` and leaves the
existing DMA ops installed after logging `Failed to get dma cookie`. The
donor's fast-SMMU path is therefore not a valid source reconstruction for
this branch. Do not copy the donor subtree wholesale; continue bounded Image
comparison and restore only matched source/config/header paths.

## #103 boundary

The factory Image proves these functions and both level-3 initcall descriptors
were compiled into the stock kernel. It does not show whether #103's final FDT
exposed an IOMMU group/domain, whether a DMA window property was present, or
which path ran for MTU3/other devices. The #103 numeric FDT and final provider
state remain unresolved; `of_dma_configure()` source-flow review alone does
not supply those runtime values.

## Retained listings

- `arch-setup-dma-ops-stock-disassembly-20261203.s` — SHA-256
  `3077efaa6f69a44d7ef08972a71c7c1a10b4bdb0b9ceeac1bc6b1cc981b79bcc`.
- `arm64-dma-remap-stock-disassembly-20261203.s` — SHA-256
  `94823955b78d1a52502bd4006671ef5ca9789f82dd9220a654185c08329c9833`.
- `arm64-iommu-init-stock-disassembly-20261203.s` — SHA-256
  `6098bcede08aa213c968c765503a8bf70bf1bfb7bbc355eb548067f4911ad4c7`.

## Follow-up: remap callback and layout comparison

The local donor's `arm64_dma_remap()` (`sources/bl8000-linux-4.19/arch/arm64/mm/dma-mapping.c:403`)
has the same high-level sequence visible in the Image: derive a page from the
DMA handle, compute protection, preserve the handle's page offset, allocate a
`VM_USERMAP` area, map pages, and return `area + offset`; map failure calls
`vunmap` and returns NULL. Exact Image disassembly also proves these details:

- `x0+0x2a8` is read as `dev->dma_pfn_offset`, not an IOMMU mapping pointer:
  the Image adds it to the DMA handle shifted by 12 before page mapping. This
  matches `dma_to_phys()`'s `dma_pfn_offset << PAGE_SHIFT` conversion in the
  active and donor `include/linux/dma-direct.h`. `x0+0x2e8` is the
  `dev->archdata.dma_coherent` byte. The donor's conditional
  `dev_archdata.mapping` is a separate field; the remap body does not load it.
  Image accesses to `dev+0x2f8` as `of_node`, together with donor
  `dev_archdata` field order, place the conditional mapping pointer at
  `dev+0x2f0` when `CONFIG_ARM64_DMA_USE_IOMMU=y`; this last offset is a
  layout inference, not a direct load in this callback.
- `handle & 0xfff` is added to requested size before page alignment; returned
  VA adds the same offset back. The allocated `vm_struct` receives the
  translated physical base and the Image calls the page-range mapper with the
  derived protection. CFI callback target is the entry at Image VA
  `0xffffff8009256988`.
- `arm64_dma_unremap()` finds the VM area from the page-aligned returned
  address, unmaps it, and rounds size up. Its stock TLB logic uses a full local
  invalidation for aligned sizes above `0x400000`; at or below 4 MiB it loops
  over page VAIs, with the required `dsb ishst` / `dsb ish` / `isb` ordering.
  The donor expresses this via `flush_tlb_kernel_range()`, so matching the C
  call alone is insufficient to establish generated-code parity.
- The callback table's `.remap`/`.unremap` slots are at byte offsets `+0x90`
  and `+0x98` in `arm64_swiotlb_dma_ops`; both contain CFI pointers in the
  factory Image. The active `struct dma_map_ops` already has these fields and
  generic remap/unremap dispatch wrappers (restored previously with the
  removed-DMA ABI work). The ARM64 callback bodies and initializer assignments
  have now been restored in the active tree, so the source path is present;
  generated-code parity and runtime behavior remain unverified. The original
  active-branch gap was implementation/initializer wiring, not generic struct
  ABI.

The active callback bodies have been restored at
`sources/linux-4.19.191-stock-reconstruction/arch/arm64/mm/dma-mapping.c:326`
and wired into `arm64_swiotlb_dma_ops` at line 393. Their bodies match the
donor's bounded candidate; the active file adds `<linux/mm.h>` and
`<asm/tlbflush.h>` for declarations. Image evidence and `dma-direct.h` source
confirm the `dma_pfn_offset` conversion and coherency/protection path. The C
body remains uncompiled; exact compiler parity, VM-area metadata effects, and
whole ops-struct layout are still open. The donor's separate fast-SMMU
implementation is not matched to a factory Image path. No build was run; the
boot audit and build gate remain open.

## Follow-up: DMA initcall bodies

The donor and active-tree `arm64_dma_init()` C bodies are textually identical.
The Image body at `0xffffff8009c2f92c` follows the same two SWIOTLB-enable
conditions, then reads `CTR_EL0.CWG`; if the line size exceeds the architecture
minimum, it emits the stock warning path and continues to `atomic_pool_init()`.
The level-3 initcall descriptor points through a CFI thunk. This validates
the function's control flow and initcall placement against the shared ARM64
candidate, but not the compile-time values (`ARCH_DMA_MINALIGN`, force mode,
pool size) or all callees.

The donor and active-tree `__iommu_dma_init()` wrappers are also textually
identical: one call to `iommu_dma_init()` and return its status. The factory
Image wrapper at `0xffffff8009c2f9c8` has that call-and-return shape and its
level-3 descriptor uses a CFI thunk. The target call at Image offset
`0x01baf9d0` resolves to the generic IOMMU DMA initializer; detailed internal
parity of that initializer remains unreviewed. These matches narrow the
remaining DMA source gap to the vendor-specific setup path, mapping callbacks,
their supporting structures/configuration, and implementations behind the
factory DMA-op tables. No source was copied and no build was run.

## Correction: exact IOMMU attribute branches

Re-reading the full retained `arch_setup_dma_ops` listing resolves the branch
without relying on donor names. After `iommu_domain_get_attr(domain, 14,
&value14)` and `iommu_domain_get_attr(domain, 17, &value17)`:

1. `value14 != 0` selects `arm64_swiotlb_dma_ops` at Image data VA
   `0xffffff8009a073b0`; after unlocking, the Image stores it into
   `dev->dma_ops` at `dev+0x288`.
2. If `value14 == 0` and `value17 != 0`, the Image sets no ops pointer, skips
   cookie/domain initialization, unlocks, emits the log string
   `Failed to get dma cookie`, and retains the previously installed DMA ops.
   This edge contains no direct call to `fast_smmu_init_mapping()` and does
   not install `iommu_dma_ops`.
3. If both values are zero, the Image checks `domain+0x40` (`iova_cookie`). If
   absent it calls `iommu_get_dma_cookie(domain)`; then calls
   `iommu_dma_init_domain(domain, dma_base, size_aligned_down_to_page, dev)`.
   On success it installs the same `iommu_dma_ops` table. On failure it logs,
   releases the cookie only when that path created it, and retains fallback
   DMA ops.

The labels `DOMAIN_ATTR_S1_BYPASS` and `DOMAIN_ATTR_FAST` for IDs 14/17 are
present in the donor candidate, but the factory's attr-17 behavior does not
match the donor's `is_fast -> fast_smmu_init_mapping()` logic. The exact
factory `mtk_iommu_ops` object now resolves the provider side: with the
factory's vendor-specific `struct iommu_ops` layout (which includes
`map_sg` and `iova_to_phys_hard`), the `domain_get_attr` and
`domain_set_attr` slots at object offsets `+0x80` and `+0x88` are both null.
The non-null callbacks through `device_group` map to the `mtk_iommu_*`
CFI thunks; the observed layout is consistent with the local donor initializer,
which likewise does not initialize either attr callback. Therefore the stock
provider does not implement these two queries. The caller-side attr IDs and
branch actions remain exact Image evidence; semantic label mapping comes from
the donor enum and must not be mistaken for provider support. The earlier
claim that attr 17 installs `iommu_dma_ops` is superseded. This is a concrete
source-parity mismatch, not a reason to import the donor fast-SMMU code.

Evidence: `mtk_iommu_ops` is at Image VA `0xffffff8009e1bcf8` (file offset
`0x1d9bcf8`) in Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Its qword slots `+0x80/+0x88` are zero. CFI name resolution of the preceding
provider callbacks and the vendor header field order explains the extra
`map_sg` and `iova_to_phys_hard` slots; interpreting this table with upstream
4.19's shorter `struct iommu_ops` would misidentify `remove_device` as
`domain_get_attr`. The current active `include/linux/iommu.h` contains the
vendor `map_sg` and `iova_to_phys_hard` slots at the matching offsets, so this
part of the provider ABI is represented in the active source. The v2 Kconfig
option and architecture/framework selectors have since been restored; the
provider implementation and Makefile object wiring remain open.

Resolved populated `mtk_iommu_ops` slots (object offsets and CFI target
addresses/names from exact Image; zero means a null slot):

| Offset | Callback | Stored value / target |
|---:|---|---|
| `+0x00` | `capable` | null |
| `+0x08` / `+0x10` | `domain_alloc` / `domain_free` | MTK CFI thunks `0xffffff8009251c38` / `0xffffff800925f718` |
| `+0x18` / `+0x20` | `attach_dev` / `detach_dev` | MTK CFI thunks `0xffffff800925b55c` / `0xffffff8009255ca8` |
| `+0x28` / `+0x30` | `map` / `unmap` | MTK CFI thunks `0xffffff8009255d34` / `0xffffff8009258dec` |
| `+0x38` | `map_sg` | `0xffffff8009255738` `default_iommu_map_sg` CFI thunk |
| `+0x40` / `+0x48` / `+0x50` | flush / range-add / sync | MTK CFI thunks `0xffffff800925f724` / `0xffffff8009259fa4` / `0xffffff800925f720` |
| `+0x58` / `+0x60` | `iova_to_phys` / vendor `iova_to_phys_hard` | `0xffffff8009253fbc` MTK CFI thunk / null |
| `+0x68` / `+0x70` / `+0x78` | add / remove / group | MTK CFI thunks `0xffffff800927296c` / `0xffffff800926b288` / `0xffffff800925d13c` |
| `+0x80` / `+0x88` | `domain_get_attr` / `domain_set_attr` | null / null |
| `+0x90` / `+0x98` | reserved-region get / put | MTK CFI thunks `0xffffff8009258430` / `0xffffff800925842c` |
| `+0xf0` | `of_xlate` | `0xffffff8009255bb8` `mtk_iommu_of_xlate` CFI thunk |

Exact `mtk_iommu_probe` instructions store the pointer to this ops object
(`0xffffff8009e1bcf8`) in the per-IOMMU device state at offset `+0x2e8` from
the probe's state base. Listing:
`mtk-iommu-probe-ops-binding-stock-disassembly-20261203.s`, SHA-256
`31e6766a82817b1ddf255b511aa306a1cfa32af1d3eda60cf956d94d17efba19`.
This ties the null attr slots to the MTK provider implementation; the
effective device-to-domain association for each DMA-setup call remains open.

## Scope correction: factory uses generic IOMMU-DMA symbols

The complete 168,096-entry factory KALLSYMS decode contains the generic
`iommu_dma_ops` table and `iommu_dma_init_domain`, cookie, and DMA mapping
helpers, but no symbol containing `arm_iommu` and no named
`arm_iommu_create_mapping`, `arm_iommu_attach_device`, or
`arm_iommu_release_mapping` API. The factory `arch_setup_dma_ops` path directly
manages the domain cookie and installs `iommu_dma_ops`; do not add the donor's
separate public ARM mapping API to the boot path without new exact-Image
evidence.

The callbacks themselves do not load `dev_archdata.mapping`, but the factory
device offsets give stronger layout evidence. `arch_setup_dma_ops` writes
`dma_coherent` at `dev+0x2e8` and reads `of_node` at `dev+0x2f8`; in the active
candidate layout, `CONFIG_IOMMU_API` places `dev_archdata.iommu` at `+0x2e0`,
the coherent byte at `+0x2e8`, and `CONFIG_ARM64_DMA_USE_IOMMU` places an
8-byte pointer at `+0x2f0`, which puts `of_node` at `+0x2f8`. Thus an extra
pointer-sized slot at `+0x2f0` is required by the observed layout. Naming it
`mapping` is strongly supported by the donor layout and Kconfig relationship,
but its exact type and consumers are not proven by these callbacks. Keep the
donor's public mapping API out of claimed factory behavior; the pointer slot
and its implementation-side users still need source/layout closure.

## Correction: attr query output storage is not zero-initialized

Do not infer that the Image takes the both-zero path merely because the MTK
provider's attr callbacks are null. Exact `iommu_domain_get_attr` at VA
`0xffffff800872c680` (`0x6ac680`) handles ordinary attributes 14 and 17 via
the provider callback at `domain->ops+0x80`. When that slot is null it returns
`-EINVAL` without writing to the caller's output pointer (see
`iommu-domain-get-attr-stock-disassembly-20261203.s`, SHA-256
`53bc296dde1d518903d59e3111f8039036cd546dbda1845c93cbc55a90fd0612`).

In `arch_setup_dma_ops`, attr 14's output pointer is `sp+4`. Earlier in the
same function, that exact stack word receives the length of
`qcom,iommu-dma-addr-pool`, divided by four at `0x1a0108-0x1a010c`; it is then
used to validate and iterate the address/size cells. No zero store to
`sp+4` occurs before the attr-14 query at `0x1a0220-0x1a0228`. In contrast,
attr 17 uses `sp`, which is explicitly zeroed immediately beforehand at
`0x1a0214`. Thus if the stock `mtk_iommu_ops` object is the domain provider
and the `qcom,iommu-dma-addr-pool` property path succeeds, attr 14's query
leaves the property cell-count value in place; attr 17's failed query leaves
zero. A nonzero retained count then selects `arm64_swiotlb_dma_ops`. This is
stack-slot reuse / unchecked callback error behavior inferred directly from
exact stores and calls, not a clean semantic attribute result. The captured
LK main DTB and overlay do not contain `qcom,iommu-dma-addr-pool` or
`qcom,iommu-group` strings, so the property-absent branch must also be
considered for this device.

The earlier control-flow sketch remains accurate only as a conditional
branch graph; it is not evidence that both output values are zero at runtime.
The active source now leaves attr 14 uninitialized and attr 17 zero, matching
the Image's lack of a store to the attr-14 output slot. It still parses the
window through a separate helper, so whether the selected compiler reuses the
exact same stack slot as the factory remains unverified. Compiler-aware source
and frame-layout parity remain open; do not build this tree before the broader
audit gate is cleared. The
property-absent branch skips the length load and leaves `sp+4` untouched
before it becomes attr14's output pointer; its value is stack residue that
this listing cannot determine. The saved `dtbo_a.img` DTBO header declares
one entry at offset `0x40`; its 51,860-byte blob SHA-256 is
`046273401cb1e9b3fc7a824dd154149bdfda290ad359f198b1cf8c1da2ffb26c` and matches
`lk-dtbo-a-entry0-20261130.dtbo`. `dtbo_b.img` is empty. Applying the single
A overlay to the LK main DTB with `fdtoverlay` produces a 226,429-byte result
byte-identical to `lk-main-dtb-overlay0-20261130.fdt` (SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`).
The merged tree still has 39 `iommus` properties and neither qcom property
name. Captured inputs checked were
`lk-main-dtb-embedded-20261130.fdt` (SHA-256
`f98edb3ae5b5d973550e7736da13ade7b8dbbaa841d84e51dbd89c49f3b85882`) and
`lk-main-dtb-overlay0-20261130.fdt` (SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`),
decompiled with `dtc`; the merged effective tree also lacks those properties.
Phandle `0x7e` resolves to `compatible = "mediatek,iommu_v0"`. This strongly
supports the no-property/MTK-provider path for the saved boot DTB, but the
exact runtime stack residue and attr14 branch remain unavailable from static
analysis; do not replace the observed slot lifetime with a guessed value.

## Exact `iommu_dma_init_domain` behavior

The exact helper is at Image VA `0xffffff800872efa4` / file offset
`0x6aefa4`, ABI `x0=domain`, `x1=base`, `x2=size`, `x3=dev`; retained function
range ends at `iommu_dma_reserve_iova` (`0x6af1f8`). Listing:
`iommu-dma-cookie-init-stock-disassembly-20261203.s`, SHA-256
`0a67d69cc144ce423a94c1ebc0691eb1c17d8f160b66f3d4329ede619795fac1`.

Image-derived steps:

1. Read `domain->iova_cookie` at `+0x40`; null cookie or cookie type not DMA
   returns `-EINVAL`.
2. Derive `order=__ffs(domain->pgsize_bitmap)` from `+0x10`; compute
   `base_pfn=max(1, base >> order)` and `end_pfn=(base+size-1)>>order`.
3. If `geometry.force_aperture` at `domain+0x38` is set, only raise
   `base_pfn` to at least `geometry.aperture_start >> order` (`+0x28`). The
   Image does not read `geometry.aperture_end` (`+0x30`) or check that the
   requested range intersects/fits the aperture.
4. If the IOVA domain already has `start_pfn`, require both granule equality
   and the same base PFN; mismatch prints `Incompatible range for DMA domain`
   and returns `-EFAULT`, match returns success.
5. Otherwise store `end_pfn`, call `init_iova_domain(granule, base_pfn)`, then
   call the reserved-region path when `dev` is non-null.

This differs from active upstream `drivers/iommu/dma-iommu.c`, which rejects
out-of-aperture ranges with `specified DMA range outside IOMMU capability`
before raising `base_pfn`. That diagnostic string is absent from the exact
Image; its retained warning at `0xffffff80098208e2` is
`Incompatible range for DMA domain`. The donor candidate has an additional
`CONFIG_MTK_IOMMU_V2` fallback that replaces `base`/`size` with the full
aperture on disjoint ranges; the exact Image does neither that replacement
nor the upstream rejection. The active source was adjusted to match the
Image's observed operations by removing only the disjoint-range rejection
and preserving the lower-bound PFN adjustment. No compile was run.

## Generic IOMMU domain layout and initialization

Exact `iommu_domain_alloc` at VA `0xffffff800872b1fc` initializes the vendor
tail after calling `ops->domain_alloc`: `type` at `+0x00`, `ops` at `+0x08`,
`pgsize_bitmap` at `+0x10`, `is_debug_domain` at `+0x48`, and a 32-byte
`name` beginning at `+0x49`. Zero stores span `+0x48..+0x68`. The factory
`struct iommu_domain` is 0x70 bytes, aligned to 8:

| Offset | Field |
|---:|---|
| `+0x00` | `type` |
| `+0x08` | `ops` |
| `+0x10` | `pgsize_bitmap` |
| `+0x18` | `handler` |
| `+0x20` | `handler_token` |
| `+0x28` | `geometry.aperture_start` |
| `+0x30` | `geometry.aperture_end` |
| `+0x38` | `geometry.force_aperture` |
| `+0x40` | `iova_cookie` |
| `+0x48` | `is_debug_domain` |
| `+0x49..+0x68` | `name[32]` |

The active tree previously ended the structure at `iova_cookie` (size 0x48),
omitting the factory debug/name metadata. Exact MTK domain allocation returns
the embedded domain at `list_entry - 0x88`; combined with the donor-confirmed
MTK container tail (`group`, `pgtable`, `data`, then list head), this implies
the embedded domain starts at object `+0x08` and has size `0x70`. The donor
corroborates the field names; the allocator's exact stores and container
offsets are factory evidence.

Restored `IOMMU_DOMAIN_NAME_LEN`, `is_debug_domain`, `name[32]`, and the
allocator clear in active `include/linux/iommu.h` and `drivers/iommu/iommu.c`.
Exact listings: `iommu-domain-alloc-stock-disassembly-20261203.s` (SHA-256
`1cd2a42491a1fd43b212412372ce174648ddfaef6dbbf199825665eb97f65029`) and
`mtk-iommu-domain-alloc-stock-disassembly-20261203.s` (SHA-256
`1339a18dfa5588a4e11d6dffd4617bbc0f460f838a8f6db7699e6caa178e9f96`). No
compile was run.

The exact `__iommu_attach_device` at VA `0xffffff800872a7cc` also confirms
the name consumer: after a successful provider `attach_dev`, it checks
`strnlen(domain->name, 32)` and, when empty, copies `dev_name(dev)` into the
32-byte field. Active `drivers/iommu/iommu.c` previously omitted this behavior;
it is now restored after `trace_attach_device_to_domain`. Listing:
`iommu-attach-device-core-stock-disassembly-20261203.s`, SHA-256
`47c0441119952c7081e89ee51b1d1926d1a3a9d37b505897acd37cea4eba57b2`. No
compile was run.

Image-derived control-flow sketch (names are descriptive, except the quoted
strings/symbols and numeric values):

```c
if (!dev->dma_ops)
	dev->dma_ops = dev->removed_mem ? removed_dma_ops : arm64_swiotlb_dma_ops;
dev->archdata.dma_coherent = coherent;
if (!dev->iommu_group)
	return;

/* Resolve qcom DMA window, get domain, validate type 3 or debug-test. */
mutex_lock(&iommu_dma_init_mutex);
iommu_domain_get_attr(domain, 14, &attr14);
iommu_domain_get_attr(domain, 17, &attr17);
if (attr14) {
	ops = arm64_swiotlb_dma_ops;
	install_ops = true;
} else if (attr17) {
	ops = NULL;
	install_ops = false;
	log("Failed to get dma cookie");
} else {
	created_cookie = !domain->iova_cookie;
	if (created_cookie && iommu_get_dma_cookie(domain))
		goto cookie_error;
	if (iommu_dma_init_domain(domain, dma_base,
				  size & PAGE_MASK, dev)) {
		if (created_cookie)
			iommu_put_dma_cookie(domain);
		goto cookie_error;
	}
	ops = iommu_dma_ops;
	install_ops = true;
}
mutex_unlock(&iommu_dma_init_mutex);
if (install_ops)
	dev->dma_ops = ops;
```

The sketch omits exact OF-property error messages and common epilogue details;
use the retained disassembly as authority. `attr17` is a numeric observation,
not a confirmed semantic name. The helper's result is not inferred from donor
source when it is not visible in the Image control flow.

As an additional static check, the exact Image has no raw occurrences of the
donor fast-SMMU implementation's diagnostic strings `Iova end address too
large` or `Couldn't get page table info`, nor its `MAPPED_OVER_STALE_TLB` /
`fast_smmu` identifiers. This is consistent with that donor implementation
not being linked under those exact names/messages; it is supporting negative
evidence only, not proof that no equivalent inlined/renamed implementation
exists elsewhere in the Image.

## MTK IOMMU provider is the v2 domain allocator (2026-12-03)

The exact factory symbol `mtk_iommu_domain_alloc` is at VA
`0xffffff800873b9a0` (`0x6bb9a0` from the Image base); its retained listing is
`mtk-iommu-domain-alloc-stock-disassembly-20261203.s`. The function loads the
global page-table pointer, returns NULL if absent, accepts only domain type 3
(`IOMMU_DOMAIN_DMA`), reads `init_domain_id` at page-table offset `+0x78`,
walks the domain list whose head is at `+0x60`, compares each embedded domain
ID at container offset `-0x90`, and returns the embedded `iommu_domain` at
container offset `+0x08` (`container = list_entry - 0x88`). Missing page table
and wrong type take separate notice/log paths before returning NULL. These
offsets also agree with the independently recovered `iommu_domain` layout
and MTK container arithmetic recorded above.

The first two instructions load the global pointer from VA
`0xffffff800a186240` (Image offset `0x1e86240`) rather than obtaining a
per-device `data->pgtable`; the subsequent structure accesses use the shared
page-table form. This is direct evidence that the factory's selected path
uses a global/shared page table for domain allocation. The donor's
`MTK_IOMMU_PAGE_TABLE_SHARE` branch implements exactly such a global
`m4u_pgtable`, while its private-table branch resolves through per-IOMMU data.
This matches the allocator, but does not by itself establish all provider
translation units' compile-time options or complete donor parity.

This instruction flow matches the local donor's
`sources/bl8000-linux-4.19/drivers/iommu/mtk_iommu_v2.c` allocator at lines
2047-2077, including ARM64's DMA-domain restriction and initial-domain list
lookup. The factory config capture has `CONFIG_MTK_IOMMU_V2=y`
(`stock-config-missing-kconfig-symbols-20261203.tsv`, row 240), and the exact
`mtk_iommu_ops` callbacks/layout are consistent with the donor v2 ops table.
Together this is strong source identification for the MTK v2 provider, beyond
the config bit alone.

The active reconstruction remains incomplete here: its IOMMU Kconfig now has
the `MTK_IOMMU_V2` option, but the Makefile has no v2 object rule and the tree
has no `mtk_iommu_v2.c` or `mtk_iommu_ext.c`; it also contains the
upstream-style `mtk_iommu.c` and `mtk_iommu_v1.c` for other configurations.
The donor v2 C file cannot be copied in as a completed restoration on this
evidence alone: surrounding probe, page-table setup, callbacks, and register
logic still need Image-to-source comparison. Correction after re-reading the
current active header: its `struct iommu_ops` already has the vendor
`map_sg`/`iova_to_phys_hard` slots at `+0x38`/`+0x60`, and its callback order
through `of_xlate` matches the factory table offsets, including
`domain_get_attr`/`domain_set_attr` at `+0x80`/`+0x88`. The earlier statement
above that the active tree lacked these vendor fields is stale and incorrect.
The structure-level ABI gap and Kconfig option/selectors are represented in
the current tree; provider source and object wiring are still missing, so the
boot-critical restoration is not complete.

## Factory `mtk_iommu_probe` audit (2026-12-03)

Recovered the complete probe body directly from the Image wrapper without
relying on the timed-out REA decompiler request. Exact function range is
`0xffffff8008739d24..0xffffff800873a994` (Image offsets
`0x6b9d24..0x6ba994`), ABI `x0 = struct platform_device *pdev`. The retained
listing `mtk-iommu-probe-stock-disassembly-20261203.s` is SHA-256
`f905a7f299cbf8e1c81eec759eba57df8403852438a5bb77670c7bffa83bc5bb`; the
wrapper's `.data` bytes are the exact Image payload. The narrower earlier
ops-binding listing is a slice of this function.
The factory initcall descriptor places `mtk_iommu_init` at level 4, callback
VA `0xffffff80092723d4` (see `initcall-descriptor-callbacks-20261201.md`, row
for descriptor offset `0x01cb84d0`); that driver-registration callback is the
entry point that makes the probe reachable during boot.

The prologue emits the probe entry diagnostic (line marker 4419), reads
`cell-index` from `pdev->dev.of_node` into a local `id`, and bounds both this
ID and the global discovered-controller count against 2. When either is out
of range, it logs and returns 0. Otherwise it allocates `0x320` bytes with
`devm_kzalloc(..., GFP_KERNEL)`, stores the device pointer at data `+0x30`,
platform match data at `+0x300`, and the cell index at `+0x318`. It allocates
the translation-fault protection memory and derives the aligned physical
base, computes the >4-GiB DRAM flag, initializes the register lock, obtains
MMIO resource and IRQ, and conditionally processes the SMI larb dependency.
The error paths preserve their distinct negative returns and notice/log
branches; the complete instructions are in the retained listing.

The latter half installs drvdata, gets clocks, powers the unit for probe,
runs hardware initialization, registers IOMMU sysfs/device state, and appends
the per-controller list node. Exact ops binding stores factory
`mtk_iommu_ops` at data `+0x2e8`; the fwnode pointer is stored at `+0x2f0`.
The embedded `iommu_device` therefore begins at `+0x2d8`, agreeing with the
header field arithmetic. The global controller count is at
`0xffffff800a186254`; after list insertion it is incremented, and bus IOMMU
registration is attempted only when the count reaches 2 and the bus does not
already have an IOMMU. The tail initializes the ISR pause timer, runs the
per-slave/per-MAU monitor setup, takes the optional low-power path, emits the
exit diagnostic, and returns the observed status. The driver's exact v2
provider ops pointer is therefore tied to the active device-registration path,
not only to a detached static ops table.

This Image flow matches the major structure of the local donor's
`mtk_iommu_v2.c::mtk_iommu_probe()` (around lines 4409-4570), including
two-controller bound, `0x320` state allocation, `iommu_device` ops/fwnode
registration, shared controller list/count, conditional bus registration,
timer/MAU setup, and power flow. That cross-check identifies the donor source
candidate; it does not close every helper, register, compile-time branch, or
error-unwind instruction in the provider.

Recovered source-level flow sketch for navigation (helper internals remain
open unless separately audited):

```c
mtk_iommu_probe(pdev):                 // x0 = pdev
    dev = &pdev->dev                  // pdev + 0x10
    id = 0
    ret = of_property_read_u32(dev->of_node, "cell-index", &id)
    if (ret) log_read_error(ret)
    if (total_iommu_cnt >= 2 || id >= 2) {
        log_invalid_id(id)
        return 0
    }
    data = devm_kzalloc(dev, 0x320, GFP_KERNEL)
    if (!data) return -ENOMEM
    data->m4uid = id
    data->dev = dev
    data->plat_data = of_device_get_match_data(dev)
    allocate_and_align_translation_fault_protection(data)
    data->enable_4GB = max_pfn > (1ULL << (32 - PAGE_SHIFT))
    initialize_reg_lock(data)
    acquire_resource_irq_optional_larbs(data)
    platform_set_drvdata(pdev, data)
    get_clocks_and_power_on(data)
    hw_init(data)
    register_iommu_device_sysfs_ops_fwnode(data)
    append_to_m4ulist(data)
    total_iommu_cnt++
    if (!iommu_present(platform_bus) && total_iommu_cnt == 2)
        bus_set_iommu(platform_bus, &mtk_iommu_ops)
    initialize_isr_timer_and_mau_monitors(data)
    optional_low_power_registration_and_power_off(data)
    return ret
```

This is a navigation aid; the exact listing controls conditional branches,
error codes, logging, and cleanup.

## Factory MTK hardware-init slice inside probe (2026-12-03)

The `mtk_iommu_hw_init(data)` call is emitted inline in the probe body by the
factory Image. The bounded sequence at `0xffffff800873a560..0xffffff800873a698`
matches the donor's `mtk_iommu_hw_init()` register/IRQ/backup-allocation
sequence (donor lines 4080-4160); the subsequent inlined bank setup is at
`0xffffff800873a764..0xffffff800873a948`. These are ranges in the retained
full `mtk-iommu-probe-stock-disassembly-20261203.s` listing.

Observed base-register effects from `data->base` (`data + 0x00`):

| Register offset | Exact observed effect |
|---:|---|
| `+0x110` | RMW ORs bit 1; matches monitor enable with the zero-valued PFH-disable, monitor-clear and interrupt-freeze fields |
| `+0x48` | sets bit 0; programs bit 1 from `data->m4uid != 0`; repeats the fields at bits 16/17 for MMU1 |
| `+0x54` | clears throttle-disable bits 5 and 21 for MMU0/MMU1 |
| `+0x120` | writes `0x6f` |
| `+0x124` | writes `0xffffffff` |
| `+0x114` | writes protection PA masked to bits `[31:7]`, with PA bits `[34:32]` placed in low bits |
| `+0x50` | writes `0x100` |

The repeated masks establish two MMU lanes in the selected image. `data->base`
is at data `+0x00`, `irq` at `+0x08`, `dev` at `+0x30`, `protect_base` at
`+0x40`, and `m4uid` at `+0x318`. The RMW pair on `+0x48/+0x54` agrees with
the donor loop over MMUs 0 and 1, including `CONFIG_MTK_SMI_EXT`'s in-order
write field; the nonzero in-order field is controlled by the controller ID in
the observed code.

**Predicate review (same-day follow-up):** the candidate's
`APU_IOMMU_INDEX` condition was initially misread because its transitive
binding include was missed. `mach/mt_iommu.h` reaches
`mt6877-larb-port.h`, which defines `APU_IOMMU_INDEX=1`; the active MT6853
header also reaches this binding. Since the accepted controller IDs are 0
and 1, that source condition is equivalent to the Image's `m4uid != 0`
predicate. The temporary ternary edit has been reverted. Details and the
corrected reasoning are in `mtk-iommu-inorder-write-predicate-review-20261203.md`.
The distinct captured-config selectors remain as recorded in
`platform-selector-provenance-20261203.md`.

The IRQ request call receives the device, IRQ, handler, zero flags, device
name and `data` cookie. On failure, the Image clears the page-table-base
register at `base+0`, logs the failure and returns `-ENODEV`. On success it
executes `dsb st`, allocates a zeroed 400-byte register-backup block and stores
it in the per-controller global pointer array at
`0xffffff800a186258 + 8*m4uid`; allocation failure returns `-ENOMEM`.
The candidate's `wmb()` at `mtk_iommu_v2.c:4142` is consistent with this
instruction: this tree's `arch/arm64/include/asm/barrier.h` defines `wmb()` as
`dsb(st)`. This resolves that apparent donor/Image difference at the macro
expansion level; it does not establish full function parity.

After the main IRQ and backup allocation, the Image looks up the secure-bank
compatible string for `m4uid`, maps its registers, parses/maps its IRQ, stores
the secure base at `data+0x10` and IRQ in a per-controller global array, then
requests the secure IRQ. Absence of the secure node logs and returns success
from this helper path; secure IRQ request failure returns `-ENODEV`.

If the secure node exists and its IRQ request succeeds, the subsequent loop
walks exactly three bank-compatible entries per controller. It performs
compatible-node lookup, `of_iomap(node, 0)`, IRQ parsing/mapping,
`request_irq`, then initializes each successfully requested bank with the
same `0x6f`, `0xffffffff`, and protection-PA writes. A missing bank node is
logged and skipped; a failed bank IRQ request is logged and the loop
continues. This matches the donor's `MTK_M4U_SECURE_IRQ_SUPPORT` and
`MTK_IOMMU_BANK_IRQ_SUPPORT` branches and its
`MTK_IOMMU_BANK_NODE_COUNT == 3`; the Image therefore confirms both
compile-time paths are present. The secure/bank callbacks and all called
helper internals still need their own source parity reviews. No runtime
success of any request is inferred.

The IRQ branches further fix these fields: `data->base_sec` at `+0x10`,
`data->base_bank[3]` beginning at `+0x18` with 8-byte pointer stride, the
secure-compatible pointer array at `0xffffff8009e1bb08`, the bank-compatible
pointer matrix at `0xffffff8009e1bb18`, the global secure-IRQ array at
`0xffffff800a18624c`, and global `mtk_irq_bank[2][3]` at
`0xffffff800a186268` (controller stride `0x0c`, bank stride `4`). These
offsets agree with the candidate header and are direct address calculations
from the instructions' base/index arithmetic.

## Factory IOMMU clock/power initialization (2026-12-03)

The probe's `mtk_iommu_clks_get(data)` body is inlined in the factory Image at
`0xffffff800873a138..0xffffff800873a364` (see the full probe listing). It
checks `data->dev` at `+0x30` and an existing clock-state pointer at `+0x78`,
sets the byte `data->poweron` at `+0x84` false, allocates a 48-byte zeroed
clock-state object, and reads the OF `clock-names` string count. Counts >= 5
take the over-limit error path (`-ENXIO`); at most four names are accepted.
The loop acquires each named clock and separates the literal `"power"` into
the power array; other names go into the clock array. Successful parsing
stores the state pointer at `data+0x78` and sets the global power-support flag
at `0xffffff800a186248` to 1. Error paths preserve the `devm_clk_get`
failure value, release the entries already recorded in the arrays, free the
state object, and skip startup power switching.

State layout recovered from the stores/loads and confirmed against the local
candidate header:

| Object offset | Field | Use |
|---:|---|---|
| `data + 0x78` | `m4u_clks` pointer | probe and switch helper |
| `data + 0x84` | `poweron` byte | gates register initialization |
| `m4u_clks + 0x00` | `nr_clks` | clock loop limit |
| `m4u_clks + 0x08` | `clks[2]` | clock handles |
| `m4u_clks + 0x18` | `nr_powers` | power loop limit and early gate |
| `m4u_clks + 0x20` | `powers[2]` | power handles |
| `0xffffff800a186248` | `g_iommu_power_support` | set to 1 after successful parse |

The exact factory `mtk_iommu_power_switch` entry is
`0xffffff8008736df0`, ABI `(data, enable, master)`. Its first branch returns
0 without switching either class when `nr_powers == 0`. Otherwise it calls
`mtk_iommu_hw_clock_power_switch` at `0xffffff8008736ac4` twice: first with
`is_clk = !enable`, then with `is_clk = enable`. For enable, that means powers
on before clocks; for disable, clocks off before powers. The helper selects
`nr_powers/powers[]` or `nr_clks/clks[]` using `is_clk`, iterates in array
order, and on enable errors disables every earlier handle in that same
selected array before returning the error. Probe's start path invokes
`mtk_iommu_power_switch(data, true, "iommu_probe")`; after success it sets
`data->poweron` only if the parsed power count is nonzero. Thus the stock
`hw_init` register body is skipped when there is no power handle even though
the probe can continue to IOMMU device registration. The shutdown path passes
`false` and uses clock-before-power order.

The focused power/helper listing is
`mtk-iommu-clock-power-stock-disassembly-20261203.s`, SHA-256
`399dd0d03b32ae52a830141d19f8d55723a8b8e5606547391429b98665904747`.
Its switch loops and error cleanup agree with the local v2 candidate's
`mtk_iommu_power_switch()` / `mtk_iommu_hw_clock_power_switch()` bodies, and
the inline clock parser agrees with `mtk_iommu_clks_get()` at donor lines
4224-4314. Clock framework callees, runtime DT clock-name values, and the
actual probe-time outcome of each error branch remain unverified. The active
reconstruction still lacks this provider code.

The active reconstruction's `drivers/iommu/mtk_iommu.c::mtk_iommu_probe()`
is materially different: it allocates the upstream structure without
`cell-index`/two-controller handling, uses the single `bclk` path, lacks the
observed v2 `m4u_clks`/power/register setup and controller-count gate, and
ends by unconditionally attempting component-master registration. Its
driver match table is MT2712/MT8173, while the factory source candidate is the
MT6877-family v2 path. Therefore the active generic probe cannot stand in for
the factory probe. Restoring v2 requires bringing in/reconstructing the
provider family, not applying a local tweak to this upstream function.

## Factory probe return and unwind audit (2026-12-03)

The full retained listing `mtk-iommu-probe-stock-disassembly-20261203.s`
has now been traced through its shared epilogue. The probe ABI is
`(platform_device *pdev)` in `x0`; the `device` is `pdev+0x308`, and the
per-controller object is zero-allocated with its `dev` at `data+0x30`.
The Image reads `cell-index` into a zero-initialized ID. A failed property
read is logged but does not itself abort; an ID/count outside the supported
controller range returns 0. Resource absence returns `-EINVAL`, mapping
errors return `PTR_ERR(base)`, and a negative platform IRQ is returned
unchanged. Optional larb acquisition, clock parsing, initial power-on,
hardware init, sysfs creation, and IOMMU registration each preserve their
helper error as the probe result. These branches converge on the common
stack-canary/return epilogue at `0xffffff800873a0dc..a110`.

After the provider clock/power path succeeds, the Image has no visible
matching compensating power-off on the `hw_init`, sysfs-add, or IOMMU-register
error edges: each stores/retains the helper result and returns. This agrees
with the v2 candidate's direct returns at `mtk_iommu_v2.c:4517-4537`; it is
therefore documented as observed factory behavior, not “fixed” by adding a
cleanup that would diverge from the reference. Probe lifetime uses managed
allocation/mapping and the factory main IRQ request is `devm_request_irq`,
but secure/bank IRQ requests and `of_iomap` mappings are manual. Their
partial-failure cleanup requires separate callback/helper review; the probe
listing shows a secure-IRQ failure returns `-ENODEV`, whereas absent secure
compatible data returns success before the three-bank loop. The bank loop
continues after a request failure. The candidate `hw_init` has the same
shape, including no explicit release of already requested IRQs on the
secure-request error branch.

On the successful path, the listing increments the global controller count
only after `iommu_device_register`, adds the controller to `m4ulist`, installs
the bus IOMMU only when the configured controller count is reached, then
initializes the pause timer and MAU monitors. Under the low-power selector,
the final power-off error is logged but the already registered provider
remains installed and the function returns that error. The source candidate
has the same ordering. This creates an important failure boundary: a late
power-off failure can make platform probe report failure after global IOMMU
registration and list insertion; runtime consequence is not known from this
static audit.

The candidate-to-Image control-flow review is bounded to probe-level branches
and the shared epilogue. It does not prove cleanup inside the called power,
clock, IOMMU-core, IRQ, or component helpers, nor which error branch the
factory DT takes. Raw listing SHA-256:
`f905a7f299cbf8e1c81eec759eba57df8403852438a5bb77670c7bffa83bc5bb`.
Static only; no build, test, or phone operation.

## Factory device-association callbacks and active build gate (2026-12-03)

The ops table above proves that factory device association is routed through
non-null `add_device`, `remove_device`, `device_group`, and `of_xlate` slots at
`+0x68`, `+0x70`, `+0x78`, and `+0xf0`. The exact KALLSYMS names/addresses are
`mtk_iommu_add_device` `0xffffff8008729f7c`,
`mtk_iommu_remove_device` `0xffffff800872a010`,
`mtk_iommu_device_group` `0xffffff800872a068`, and
`mtk_iommu_of_xlate` `0xffffff800872a7d8`; the corresponding CFI entries are
also present. The focused Image range is retained as
`mtk-iommu-device-association-stock-disassembly-20261203.s`, SHA-256
`8ac154a55babb27bc01347ebecb39a3be1e6bb7f10298a2a34e280bb5a17cf10`.

This range contains compiler-shared/inlined generic IOMMU group and fwspec
machinery as well as provider callback bodies. The literal KALLSYMS addresses
do not all coincide with obvious function prologues; CFI thunk branch targets
are needed to isolate an implementation.

**`of_xlate` is now closed at the direct callback target.** Its ops slot
`+0xf0` contains CFI thunk `0xffffff8009255bb8`, whose first branch reaches
the Image body at `0xffffff800873c740` (Image file offset `0x006bc740`). The
ABI is `(dev, args)`; exact instructions establish:

```c
if (args->args_count != 1)
        return -EINVAL;
fwspec = *(void **)(dev + 0x368);
if (!fwspec->iommu_priv) {
        pdev = of_find_device_by_node(args->np);
        if (!pdev)
                /* Image warning/trap path; runtime consequence open */
                ...;
        fwspec->iommu_priv = platform_get_drvdata(pdev); /* pdev + 0xc8 */
}
return iommu_fwspec_add_ids(dev, args->args, 1);
```

The `args_count` load is `args+0x8`, `args->np` is loaded at `args+0`, and
the single ID begins at `args+0xc`. The exact device fwspec pointer is loaded
from `dev+0x368`; its `iommu_priv` pointer is at `+0x10`. When that pointer
is already non-null the platform-device lookup/store is skipped. When the
lookup succeeds the provider's platform drvdata at `pdev+0xc8` becomes the
client fwspec private pointer. This confirms the donor's principal `of_xlate`
data flow, while leaving the null-lookup warning/trap behavior and how many
clients hit this callback during boot unresolved. Focused instructions are in
`mtk-iommu-of-xlate-stock-disassembly-20261203.s`, SHA-256
`2f84d2a068d390089737ae64c4390c2278488ed4543ce06b40750e2ab1b5001d`.

**The `device_group` callback body is now bounded and partly mapped.** Its
slot `+0x78` CFI thunk `0xffffff800925d13c` branches to
`0xffffff800873bfd0` (Image offset `0x006bbfd0`). It reads the client's
fwspec from `dev+0x368`, then its provider-private pointer at `fwspec+0x10`;
the controller ID at `data+0x318` is copied into a global word at
`0xffffff800a186290` (the donor names this `init_data_id`). It reads the
controller's pgtable pointer at `data+0x70` and consults the shared pgtable
global at `0xffffff800a186240` when resolving the domain path. The request ID
at `fwspec+0x1c` is split into bits `[9:5]` and `[4:0]`, and those components
are passed to helper `0xffffff8008739bb4`; this matches the donor's port/larb
decoding shape. The callback then walks a provider list, allocates and
initializes group/domain-related state, attaches an IOVA domain, and has
distinct no-pgtable/invalid-port/allocation-error branches. Exact field names,
all error cleanup, and whether every branch matches donor C still need
instruction-by-instruction closure. Listing:
`mtk-iommu-device-group-stock-disassembly-20261203.s`, SHA-256
`6969d0a60b41f019755dd049e4a0b3e1de9d203f5e97b0d62f6e7a2c20597804`.

The next factory call targets are separately named in the exact 168,096-entry
Image KALLSYMS: `arm_v7s_alloc_pgtable` at `0xffffff8008730fc8`,
`arm_v7s_free_pgtable` at `0xffffff800873126c`, `arm_v7s_map` at
`0xffffff8008731444`, `arm_v7s_unmap` at `0xffffff8008731638`, and
`arm_v7s_iova_to_phys` at `0xffffff8008731684`. The allocator directly reads
IAS/OAS from cfg+`0x10`; the Image accepts IAS through 34 and OAS through 35
(rejects IAS `>0x22` and OAS `>=0x24`). It validates the quirks word and
rejects ARM_MTK_4GB unless NO_PERMS is also set. The `map` body takes the
standard `(ops, iova, paddr, size, prot)` ABI, rejects protection without
READ/WRITE bits, validates IOVA/PA widths using cfg IAS/OAS, then invokes the
34-bit `__arm_v7s_map`; its barrier and optional gather callback are controlled
by cfg quirks. `unmap` and `iova_to_phys` also contain explicit 34-bit upper
address reconstruction. Active `io-pgtable-arm-v7s.c` now has a
`CONFIG_MTK_IOMMU_PGTABLE_EXT=34` branch with the 14-bit L1 index, 8-bit L2
index, 64-KiB root table and 34/35-bit cfg bounds. It also encodes PA bits
32/33/34 at descriptor bits 9/4/5 and reverses those bits in
`iova_to_phys` when ARM_MTK_4GB is enabled. The BL8000 defconfig now selects
the stock value 34, and active Kconfig has the corresponding V2/extension
symbols. This closes the previously identified source gap at the broad
address-format level. Exact parity remains unproven for split/contiguous
entries, address edge cases, failure/log paths, and generated code; retained
Image listing is `armv7s-io-pgtable-stock-disassembly-20261203.s` (SHA-256
`effeab1eaabd82137e10d575688995635277638a1f3f9da65a4ff668d6b32b09`).

### ARMv7S callback entries and additional Image/source matches

Factory KALLSYMS and data identify `io_pgtable_arm_v7s_init_fns` at
`0xffffff8009e1ba00`. Its alloc/free function-pointer qwords resolve to CFI
thunks `0xffffff80092558b8` and `0xffffff8009259d04`, respectively; those
thunks target the bodies at `0xffffff8008730fc8` and `0xffffff800873126c`.
The `arm_v7s_io_pgtable` ops initializer's named CFI entries are map
`0xffffff8009251b80` -> `0xffffff8008731444`, unmap `0xffffff8009253cf4` ->
`0xffffff8008731638`, iova-to-phys `0xffffff8009256e58` ->
`0xffffff8008731684`, and vendor `switch_acp`
`0xffffff8009251ef4` -> `0xffffff800873179c`. The switch-acp member is part of
the MTK-v2 extension in the donor `io_pgtable_ops`; the factory MTK provider
also has an exported `mtk_iommu_switch_acp` path, but its boot-time caller
reachability is not established here.

The stock allocator's direct checks and writes agree with the donor's custom
34-bit candidate at the behavior level: `ias<=34`, `oas<=35`; unsupported
quirk bits rejected; ARM_MTK_4GB requires NO_PERMS; cfg is copied into the
allocator object before `pgsize_bitmap` is masked with `0x01111000`; then the
L2 slab cache, root table, and ARMv7S register fields are initialized. In the
factory map body, no READ/WRITE protection logs and returns 0; otherwise IOVA
and PA are checked against cfg IAS/OAS, aligned to the configured widths, and
passed to `__arm_v7s_map`. With TLBI_ON_MAP set, the body invokes gather
add-flush and sync callbacks. The factory `mtk_iommu_gather_ops` identified
above makes both callbacks no-ops; without that quirk the map path executes
`dsb st`. Thus this source's map ordering is explicitly tied to the recovered
dummy-gather table. The stock unmap bounds IOVA by cfg IAS before descending
the page tables; stock translation reconstructs high PA bits from the MTK
descriptor extension when ARM_MTK_4GB is set. These facts corroborate the
donor 34-bit logic, but do not establish byte-for-byte/compiler parity. The
active reconstruction remains 32-bit and must not be treated as equivalent.

The factory `__arm_v7s_map` body at `0xffffff8008731e10` confirms the donor's
non-contiguous MTK PA descriptor encoding directly. Under the ARM_MTK_4GB
quirk it sets PTE bit 9 (`0x200`) for PA bit 32, PTE bit 4 (`0x10`) for PA
bit 33, and PTE bit 5 (`0x20`) for PA bit 34. The translation body performs
the inverse extraction. These are the donor's
`ARM_V7S_ATTR_MTK_PA_BIT32/33/34` definitions verbatim in bit position, so
the donor-specific representation is strongly corroborated by the Image.
Factory map-helper listing `armv7s-map-helper-stock-disassembly-20261203.s`,
SHA-256 `2da7537b986b728afa1ab4f44fb591c2a0dc48ed14d4b4a8cb21294539aed4e7`.

### ARMv7S table allocation DMA path

The factory `__arm_v7s_alloc_table` at `0xffffff8008731b50` computes table
size as `4 * 2^(20 - 6*level)`: 64 KiB for the level-1 root and 1 KiB for
level-2 tables. Level 1 uses zeroed page allocation with the DMA zone; level
2 uses the 1-KiB cache created by `arm_v7s_alloc_pgtable`, with zeroing/DMA
allocation flags. It translates the returned pointer to PA. Correction to the
earlier summary: only an L1 root PA above 32 bits is rejected. Exact control
flow at `0x6b1bf0..0x6b1c18` routes a high L1 PA to failure cleanup, while the
level-2 path continues to DMA mapping and accepts an identity-mapped L2 table
above 4 GiB. With the ARM_MTK_4GB quirk set, `__arm_v7s_map` records the L2
table PA high bits in its parent descriptor at bits 9, 4, and 5; page-table
walks must restore those bits before dereferencing the table. For either level
and when quirk NO_DMA is absent, the allocator DMA-maps the table
`DMA_TO_DEVICE`; mapping errors fail allocation, and the DMA address must
equal the physical address. A different DMA address triggers
`dma_unmap_single` and frees the allocation. On success it calls
`kmemleak_ignore`. The table-free helper performs matching DMA unmap before
returning pages to the page allocator or L2 slab cache.

Factory quirks `7/15` omit NO_DMA, so both variants take the DMA-map path.
This means the stock ARMv7S page-table allocator depends on the IOMMU
controller device having usable DMA ops that preserve identity for its table
memory. That dependency follows directly from the config and callback guards;
whether every callback succeeds at the relevant probe point still depends on
runtime probe/clock state. Donor `__arm_v7s_alloc_table()` control flow agrees
with these Image checks. Saved raw listing
`armv7s-table-alloc-stock-disassembly-20261203.s`, SHA-256
`7b2ce542dd64dec455c4fe58a0009d62bb567d12108e8bd633b610bc148408b9`.

### ARMv7S PTE DMA synchronization and cache-tracking helper

The factory `__arm_v7s_pte_sync` helper is at Image offset `0x6b24cc`
(`0xffffff80087324cc`), with ABI `(ptep, num_entries, cfg)`. It returns
immediately when cfg quirks byte bit 4 (`IO_PGTABLE_QUIRK_NO_DMA`) is set.
Otherwise it derives the DMA address from the PTE pointer, reads
`cfg->iommu_dev` at cfg+`0x20`, and calls the device DMA `sync_single_for_device`
operation with byte length `num_entries * 4` and direction `DMA_TO_DEVICE`
(numeric 1). This is the same DMA visibility contract used when tables are
initially mapped. The helper is reached by PTE writes; for example, the map
body calls it after installing an existing nonzero PTE and after initializing
a new PTE. Runtime callback selection/success still depends on the device DMA
ops state.

The Image has an additional one-shot consistency tracker around PTE updates.
At Image-relative offsets `0x2106210`, `0x2106218`, `0x2106220`, and
`0x2106228` it stores expected DMA target, entry count, IOVA, and level.
`__arm_v7s_map` and `__arm_v7s_unmap` compare the pending target with the
current PTE address, populate these fields before the PTE update, and the sync
helper checks the target after DMA sync, emits a mismatch warning and
`WARN_ON(1)` if different, then clears all four fields. The field meanings
are corroborated by the donor names and log formatting; these globals are not
exported symbols. This diagnostic is not evidence that a mismatch occurred
at runtime.

The active reconstruction previously had only the DMA sync call. It now also
contains the tracker globals and the map/unmap set-and-compare blocks,
matching the factory diagnostic sequence and donor implementation. Relevant
active source is `drivers/iommu/io-pgtable-arm-v7s.c`. No compile or runtime
verification was performed. Raw instructions are retained in
`armv7s-map-helper-stock-disassembly-20261203.s`, SHA-256
`2da7537b986b728afa1ab4f44fb591c2a0dc48ed14d4b4a8cb21294539aed4e7`.

The source/config path, explicit 64-KiB root-PA alignment check, and high-PA
L2 descriptor walk are now present, but Kconfig has not been resolved and the
source has not been compiled. The saved stock-config inventory establishes
`MTK_IOMMU_V2=y` and `MTK_IOMMU_PGTABLE_EXT=34`; the active declarations use
the donor's Kconfig dependency shape and the active V2 option selects the
existing `MTK_IOMMU` object. This wiring remains a reconstruction candidate
until generated-config and object-selection evidence is available.

The allocator also confirms the 34-bit root-table setup rather than only the
input limits. It creates the L2 slab cache with size/alignment `0x400`, copies
the input cfg before narrowing the bitmap, and writes ARMv7S register config
values TCR `0x20`, NMRR `0x40004000`, PRRR `0x800b8204`. Those values expand
from the donor macros (`PD1`, WBWA inner/outer, and TEX remap) without
device-specific substitutions. For the root table, Image checks physical
address low 16 bits are zero, then writes TTBR0 as `low32 | 0x6a` and TTBR1
as `phys >> 32`. At IAS 34 the root has 16,384 32-bit entries (64 KiB), so
the 64-KiB alignment check matches the donor's
`SZ_16K * (1 << (CONFIG_MTK_IOMMU_PGTABLE_EXT - 32))`. The `0x6a` TTBR flags
match donor `S|NOS|IRGN(WBWA)|ORGN(WBWA)`. Image instructions at offset
`0x6b11c4` explicitly test the allocated root PA's low 16 bits before writing
TTBR0/TTBR1; misalignment takes a log-and-free path. The active allocator now
performs the same `SZ_64K` check and frees/unmaps the root table before the
common allocation cleanup. This closes the static root-alignment failure
condition at the source level; exact message text and generated-code parity
remain unverified.

The `add_device` and `remove_device` bodies are also now confirmed through
their CFI thunks. `add_device` thunk `0xffffff800927296c` reaches
`0xffffff800873bee4`: it rejects a null fwspec or an ops pointer unequal to
the factory `mtk_iommu_ops` table with `-ENODEV`, reads `iommu_priv`, links
the provider `iommu_device` at `data+0x2d8` to the client, calls
`iommu_group_get_for_dev()`, propagates an error pointer's errno, and drops
the returned group reference on success. `remove_device` thunk
`0xffffff800926b288` reaches `0xffffff800873bf78`: it repeats the fwspec/ops
guard, calls `iommu_device_unlink(data+0x2d8, dev)`,
`iommu_group_remove_device(dev)`, then `iommu_fwspec_free(dev)`. Both flows
match the donor ARM64 candidates at the observed branch/order level. Narrow
listing: `mtk-iommu-add-remove-device-stock-disassembly-20261203.s`, SHA-256
`9ab0ed9637f97308f2929aee6305fa424f24d1154b13bc38839933913d35a3e9`.

**Domain ID selection used by `device_group` is now exact.**
`__mtk_iommu_get_domain_id` is at `0xffffff8008739bb4`. It accepts
`(larbid, portid)`, rejects `larbid > 0x17` with sentinel 10, then checks
the port bit against ten domain-mask records at `0xffffff8009a68f80`, each
`0xe0` bytes apart. It returns the first matching ID 0 through 9, or 10 if
no record contains the bit. The factory `device_group` extracts larb from
request-ID bits `[9:5]` and port from `[4:0]`, calls this helper, then uses
that result for group/domain lookup. This matches the donor's mask scan and
`MTK_IOVA_DOMAIN_COUNT=10`; the table's exact values and per-device runtime
matches still need to be evaluated against the effective DTB. Listing:
`mtk-iommu-domain-id-stock-disassembly-20261203.s`, SHA-256
`d50bb5cb61a193e24f972db69597186c3298a27768a953bf88096ae175708413`.

The `device_group` creation body shows a 0xa0-byte zeroed domain allocation,
`iommu_group_alloc()`, a lookup/return path for an existing domain group,
domain ID validation, group/domain linkage, DMA-cookie acquisition, and
recorded IOVA bounds/ownership from the selected domain-table record. The
observed domain stores include `id +0x00`, owner `+0x04`, IOVA bounds at
`+0x30/+0x38`, a byte flag at `+0x40`, group pointer `+0x78`, page-table
pointer `+0x80`, and list head `+0x90`. These offsets agree with the local
candidate struct's field order at the top, but exact field naming for every
observed slot and the runtime selected record remain under review. The
`iommu_group_alloc()` and `iommu_get_dma_cookie()` calls resolve directly in
exact Image KALLSYMS at `0xffffff8008729edc` and `0xffffff800872edf4`.

The allocation/error cleanup is now bounded: after assigning the domain ID,
the Image locks pgtable state at `pgtable+0x70`, reads `domain_count` at
`+0x74`, enforces `< 10`, then writes the incremented count and
`init_domain_id` at `+0x74/+0x78`. It inserts the domain's list node at
`domain+0x90` into the pgtable list whose head begins at `pgtable+0x60`, then
calls `iommu_get_dma_cookie()`. If cookie allocation returns nonzero, the
Image frees only the group and domain allocations; the observed branch does
not remove the already-linked list node or decrement `domain_count`. The
subsequent invalid IOVA-bound/boundary branch also frees group/domain after
the cookie call, with no visible cookie release, list removal or count
rollback in this function. This matches the donor's simple `free_group` /
`free_dom` labels but preserves a likely incomplete unwind in stock behavior;
do not silently “fix” it in a parity reconstruction without separate proof.

The `of_xlate` pointer write and `add/remove_device` paths are now bounded.
The `device_group` body has mapped group creation, domain selection, and the
main unwind branches. It first reuses an existing domain's group (takes a
group reference and returns it); if none exists it allocates the domain and
group, links the domain into the shared pgtable list, obtains the DMA cookie,
and sets geometry/owner from the selected record. The no-cookie and invalid
boundary paths free the group/domain without visible list/count/cookie
rollback, as described above. These are exact Image control-flow facts; the
runtime result for each device and its effect on `arch_setup_dma_ops()` still
depend on caller and probe outcomes.

### Factory page-table allocator arguments

The no-existing-pgtable branch in the same callback provides direct
`alloc_io_pgtable_ops` arguments at Image VA `0xffffff800873c3b4` (target
`0xffffff8008730c9c`): format argument `4`, config pointer `pgtable+0x08`, and
cookie pointer to the controller data. In the 4.19 `io_pgtable_fmt` enum,
value 4 is `ARM_V7S`; the preserved factory config also has
`CONFIG_IOMMU_IO_PGTABLE_ARMV7S=y`. The factory config fields populated in this
branch are: quirks `7`, or `15` when the byte at controller-data+`0x2d0` is
nonzero; `pgsize_bitmap=0x01111000` loaded from Image VA
`0xffffff8009e1be00`; `ias=34` and `oas=35` packed as `0x0000002300000022`;
the TLB-callback pointer literal `0xffffff8009a69b58`; and the device pointer
loaded from controller-data+`0x30`. The ARMv7S TTBR/TCR/NMRR/PRRR slots are
zeroed before allocator entry. The pointed-to `mtk_iommu_gather_ops` is
identified by factory KALLSYMS at that exact VA. Its three qwords are CFI
thunks `0xffffff800926234c` (`mtk_iommu_tlb_flush_all_dummy`),
`0xffffff8009252eb0` (`mtk_iommu_tlb_add_flush_nosync_dummy`), and
`0xffffff800926217c` (`mtk_iommu_tlb_sync_dummy`); their implementation
addresses are respectively `0xffffff800873701c`, `0xffffff800873c7cc`, and
`0xffffff800873c7d0`. This proves the factory config uses the dummy gather
callbacks (and is consistent with the donor's
`MTK_IOMMU_PERFORMANCE_IMPROVEMENT` initializer). It does not disable the
separate provider `flush_iotlb_all` callback at `0xffffff800873bdd8`, which
has the real controller-list MMIO path described above. The donor header
defines quirks 7 as ARM_NS|NO_PERMS|TLBI_ON_MAP and bit 3 (15) as adding
ARM_MTK_4GB; that names the bit meanings, while exact values and the
conditional byte test come from the Image. The probe listing shows the byte
at data+`0x2d0` is set from `dram_size > 4 GiB`: it compares the DRAM-size
global with `0x100000 << 12`, uses `cset hi`, and stores at `+0x290` after
advancing the data base to `+0x40`. Thus the config bit is the factory
`enable_4GB` flag, corroborated by the embedded `iommu_device` at
`data+0x2d8` and donor field order. This is direct Image field-use evidence,
not just a layout inference. Probe slice
`mtk-iommu-probe-stock-disassembly-20261203.s`, SHA-256
`f905a7f299cbf8e1c81eec759eba57df8403852438a5bb77670c7bffa83bc5bb`.
Listing:
`mtk-iommu-device-group-stock-disassembly-20261203.s`, SHA-256
`6969d0a60b41f019755dd049e4a0b3e1de9d203f5e97b0d62f6e7a2c20597804`.

## Domain selection against saved effective LK tree (2026-12-03)

The saved effective LK tree at
`analysis/vendor-artifacts/bl8000/lk-main-dtb-overlay0-20261130.fdt` was
decompiled to `/tmp/bl8000-effective-lk-tree.dts`. It has factory providers
at phandles `0x7e`/`0x88`, `cell-index` 0/1, `#iommu-cells = 1`, and
`clock-names = {"disp-iommu-ck", "power"}` / `{"power"}`. Thus both
controllers describe at least one power handle; if clock acquisition
succeeds, the exact probe path takes the power-on and hardware-register-init
branch for both. The tree alone does not prove `devm_clk_get()` succeeded or
that this exact tree was the pointer used by attempt #103.

Applied the exact Image port masks to the **first** request ID on each saved
tree `iommus` property, matching the exact `device_group` load from
`fwspec->ids[0]`. All 39 provider-backed device specs map to a domain; no
first-ID lookup returns sentinel 10. Counts are controller 0: domain 0=12,
1=6, 2=13, 3=1, 4=1; controller 1: domain 5=1, 6=3, 7=2. No clients in
this tree select domains 8 or 9. The full 39-row node/ID/domain mapping is
`mtk-iommu-effective-dtb-domain-map-20261203.tsv`, SHA-256
`9fe1d359e1d27f5600363091447de700f451a3d2f0c438c2bc1345cf73fc282a`.
This statically closes first-ID domain lookup for the saved effective tree;
it does not establish each driver's probe timing, successful `add_device`,
or attempt #103's final DTB.

There is direct config evidence for the provider path: the preserved stock
config `build/stock-config-audit/.config` has `CONFIG_MTK_IOMMU_V2=y` at line
4409 and `CONFIG_MTK_IOMMU` unset. At the time of this audit pass, the active
tree lacked the `MTK_IOMMU_V2` Kconfig symbol; a later correction added the
symbol and factory framework selectors, documented below. The object rules
and v2 provider translation units remain absent. The donor's v2 Kconfig selects
`IOMMU_API`, `IOMMU_DMA`, ARMv7S page tables, `MEMORY`, and `MTK_SMI`, and
builds both `mtk_iommu_v2.o` and `mtk_iommu_ext.o`. Each dependency and source
file still needs exact Image/config closure before migration. No source,
defconfig, build, or device change was made in this callback pass.

Object field observations from this probe slice, to retain for later
decompilation:

| Address/offset | Observed role | Evidence |
|---|---|---|
| `pdev + 0x10` | embedded `struct device` (`&pdev->dev`) | devm/resource calls use `pdev + 0x10` |
| `pdev + 0x308` | `pdev->dev.of_node` (`device + 0x2f8`) | `cell-index` property lookup |
| `data + 0x30` | device pointer | direct store during initialization |
| `data + 0x2d8` | embedded `struct iommu_device` start | ops pointer at `+0x2e8`, fwnode at `+0x2f0` |
| `data + 0x2e8` | `iommu_device.ops` | exact store of ops VA `0xffffff8009e1bcf8` |
| `data + 0x2f0` | `iommu_device.fwnode` | node fwnode pointer store |
| `data + 0x300` | OF match/platform data pointer | direct store from match-data helper |
| `data + 0x308` | list node | inserted into global `m4ulist` |
| `data + 0x318` | controller ID / `m4uid` | cell-index store and later index use |
| `0xffffff800a186254` | global `total_iommu_cnt` | read for bound; increment after list insertion |

The `pdev + 0x308` offset is relative to the `struct platform_device` base
and resolves to `of_node`; it must not be confused with `&pdev->dev` at
`pdev + 0x10` or with the separately allocated MTK state. Similar numeric
offsets belong to distinct base objects.

## Domain allocation and client attach callbacks (2026-12-03)

Factory `domain_alloc` is at Image VA `0xffffff800873b9a0` (ops CFI thunk
`0xffffff8009251c38`). It reads the shared pgtable pointer from global
`0xffffff800a186240`; absent pgtable returns NULL. It accepts only type 3
(`IOMMU_DOMAIN_DMA`), reads the desired ID from `pgtable+0x78`, walks the
domain list at `pgtable+0x60`, compares each container's `id` at list-node
offset `-0x90`, and returns the embedded `iommu_domain` at container `+8`
(node `-0x88`). No allocation occurs in this callback. The ARM64 donor body
has the same lookup and return shape. Narrow factory listing:
`mtk-iommu-domain-alloc-stock-disassembly-20261203.s`.

Factory `attach_dev`/`detach_dev` bodies begin at Image VAs
`0xffffff800873bad4` / `0xffffff800873bbac`. Both take `(domain, dev)`;
`domain` is not dereferenced. They load `dev->iommu_fwspec` at `dev+0x368`,
then provider data at `fwspec+0x10`. Attach returns `-ENODEV` if that data is
null; detach simply returns. Zero IDs are a successful no-op. For every
`fwspec->ids[i]` at `+0x1c+4*i`, both split larb `[9:5]` and port `[4:0]`.
The bit-2 check at `0xffffff8009f708ba` is a dynamic-debug gate: when set, the
callback calls `__dynamic_dev_dbg` at `0xffffff800867405c` with the device,
format string, larb and port. The call rejoins the normal path; attach always
ORs `1<<port` into provider data `data + larb*16 + 0xd8`, and detach always
clears that bit, independent of debug state. The nearby KALLSYMS descriptor
`mtk_iommu_config.descriptor` at `0xffffff8009f70898` supports identifying
this as the `dev_dbg()` site; the byte at `+0x22` is not proven to be a named
global variable. Attach returns 0 after processing all IDs. The saved factory
`.config` sets `CONFIG_MTK_SMI_EXT=y` (line 1676), matching the donor's
`mtk_iommu_config()` implementation under that option. The descriptor/key
data layout remains unresolved.
Saved narrow
listing `mtk-iommu-attach-detach-stock-disassembly-20261203.s`, SHA-256
`a63b85cf2a65cb2d2acb7b1978420171db00d5e30f12dbb8fee0a17b20392be4`.

These callbacks describe client-to-controller port-mask registration. They
do not yet prove that each framework attach is reached on the saved effective
tree or on attempt #103. Runtime device ordering, exact flag semantics, and
the broader MTK provider dependency/source closure remain open. No source was
migrated, and no build, test, boot, or flash was performed.

## Domain free callback (2026-12-03)

Factory `domain_free` body at Image VA `0xffffff800873ba40` receives the
embedded domain pointer. It reads `dom->pgtable` from domain+`0x78` (container
`+0x80`), logs `domain_count` at pgtable+`0x74` and ID at domain-`0x8`, calls
`iommu_put_dma_cookie(domain)` (`0xffffff800872eef0`), then frees the domain
container. It next locks the pgtable domain lock at `+0x70`, decrements
`domain_count` and unlocks. If the new count is nonzero it returns; if zero,
it frees `pgtable->iop` at `+0x58` and then the pgtable. This matches the
donor ARM64 code's cleanup order and condition. Neither Image nor donor
body visibly removes `dom->list` from the pgtable list before freeing the
container; when the count remains nonzero, the list head survives with a
freed entry. Record this as observed source behavior, not a proven runtime
failure: the callback's actual caller/lifetime ordering still needs tracing.
Listing `mtk-iommu-domain-free-stock-disassembly-20261203.s`, SHA-256
`bc60e9bd3087957189fbdc0c0bf716b9dc2b6ff1d8aec6abca07aa7fc0d19a4f`.

## IOVA operations and IOTLB callbacks (2026-12-03)

The factory `iova_to_phys`, `map`, and `unmap` bodies are at
`0xffffff800873b90c`, `0xffffff800873bc78`, and `0xffffff800873bd34`.
Each gets the pgtable from embedded domain+`0x78`, takes the pgtable lock at
`+0x70`, calls the `io_pgtable_ops` callback through the ops pointer at
pgtable+`0x58`, and unlocks. Callback slots are `+0x10` (`iova_to_phys`),
`+0` (`map`), and `+8` (`unmap`). The Image checks each callback's CFI type
before the indirect call; mismatch enters `__cfi_slowpath` and retries the
indirect call. Return values pass through unchanged. This matches the donor
ARM64 source shape, including locking and use of the ARMv7S `io_pgtable` ops;
the generic ARMv7S callback implementation and its exact generated-code
parity remain separate audit work.

`iotlb_flush_all` at `0xffffff800873bdd8` traverses the factory MTK controller
list rooted at Image VA `0xffffff8009e1bc08` (Image-relative data offset
`0x1d9bc08`). For each list node it computes controller base as `node-0x308`
and register-lock address as `node-0x288`, then calls the IRQ-saving lock
helper at `0xffffff80091c2ba8`; the matching unlock helper is
`0xffffff80091c2cec`. The raw instructions are at Image-relative offsets
`0x6bbe58..0x6bbea4`. It loads the MMIO base pointer from controller+`0`; null and error pointers are
skipped. For a valid base, the byte at controller+`0x24` is tested. If zero,
no MMIO invalidation is issued. If nonzero, it writes `3` to `base+0x2c`, then
`2` to `base+0x20`, and executes `dsb st` before unlocking. The list traversal
is bounded by the global count at Image VA `0xffffff800a106254` and also stops
at the list head. The register offsets/value sequence is consistent with the
donor's full-TLB invalidate selection and invalidate-all command definitions
(MT6885/MT6853-family headers), but that comparison is supporting evidence
only; the exact Image fact is the writes and values above. Do not assign the
controller+`0x24` byte a donor C field name: the donor structure layout does not
match these factory offsets. Its semantic name remains unresolved pending
factory structure reconstruction. `iotlb_range_add` at
`0xffffff800873bec4`
is a thin wrapper around `iommu_iotlb_gather_add_page` at
`0xffffff8008737558`, passing the provided IOVA and size. `iotlb_sync` at
`0xffffff800873bee0` is a no-op return. These are the exact ops callbacks
registered in the factory table; whether each is reached on the boot-critical
client path still depends on DMA/IOMMU caller flow.

Combined raw listing:
`mtk-iommu-domain-map-iotlb-stock-disassembly-20261203.s`, SHA-256
`8fcd7ed8431ccf2f1b1e8352593fbf4991ad0e531cd924359b9fdaecb802e509`.

## Reserved IOVA regions (2026-12-03)

Factory `get_resv_regions` at `0xffffff800873c4cc` selects the first fwspec
ID, maps it through the same ten-domain port-mask helper, then searches the
selected pgtable's domain list for that domain. A null `dev`, invalid domain
ID, or missing matching domain reaches a warning and `brk #0x800`; the body
does not null-check `dev->iommu_fwspec` before dereferencing it. The provider
configuration's `resv_type` at
record+`0x78` selects behavior. Type 1 (`IOVA_REGION_REMOVE`) emits each
nonzero `[resv_start[i], resv_start[i]+resv_size[i])` as
`IOMMU_RESV_RESERVED`. Type 2 (`IOVA_REGION_STAY`) emits the complement of
each configured allowed interval within the 32-bit address space. The exact
Image domain table is ten records, stride `0xe0`, base
`0xffffff8009a68f80`; start array is record+`0x18`, size array +`0x48`,
and type +`0x78`. Factory config has `CONFIG_MTK_CAM_SECURITY_SUPPORT=y`
and `CONFIG_MTK_IOMMU_PGTABLE_EXT=34`.

Raw Image data gives type 1 and five nonzero reservations: domain 2 reserves
CCU0 (`0x0240000000`, `0x0004000000`) and CCU1 (`0x0244000000`, same size);
domain 5 reserves APU_DATA (`0x0310000000`, `0x0010000000`), APU_CODE
(`0x0370000000`, `0x0012600000`), and APU_VLM (`0x0308000000`,
`0x0002000000`). These names are corroborated by donor MT6877 header macros,
while the values and active domains are read from the factory Image. In the
saved effective-tree inventory, domains 2 and 5 serve 13 and 6 clients
respectively; these ranges are returned for their provider-backed clients.
The six
rows are retained in `mtk-iommu-reserved-iova-stock-20261203.tsv`.

The callback `put_resv_regions` at `0xffffff800873c704` walks the supplied
list and frees each region. Generic DMA-domain initialization and group-add
callers both release their temporary lists. Exact callback raw instructions
are included in
`mtk-iommu-device-association-stock-disassembly-20261203.s`.

### Factory DMA IOVA reservation caller

The generic factory `iommu_dma_init_domain` body at `0xffffff800872efa4`
calls its reserved-region path only after initializing the IOVA domain and
when its `dev` argument is non-null. The retained Image listing shows it calls
`iommu_get_resv_regions` at `0xffffff8008729df4`, iterates the resulting list,
skips only type 3 (`IOMMU_RESV_SW_MSI`), converts each remaining interval to
IOVA PFNs at the allocator granule, calls `reserve_iova` at
`0xffffff8008734b38`, and calls `iommu_put_resv_regions` at
`0xffffff8008729e68` before returning, including after a region-processing
error. The MTK callback's type-1 regions therefore are reserved in the DMA
IOVA allocator and their temporary list objects are freed in this path.
This closes the DMA-cookie caller/lifetime for the stock `iommu_dma_init_domain`
path. The direct-mapping/group-add caller is also Image-matched below.

The Image wrappers load the provider's `get_resv_regions` callback from
`bus->iommu_ops+0x90` and `put_resv_regions` from `+0x98`, validate CFI type,
then call indirectly. Raw instructions for the DMA setup/reservation interval
are saved in `iommu-dma-reserved-iova-factory-flow-20261203.s`, SHA-256
`e22fa4623bf72418e98c8863a6400efea5e4903ebfab4ce41c5828fe9fa7ab62`.

### Factory group-add direct mappings

Factory `iommu_group_add_device` at `0xffffff800872a1c8` (end
`0xffffff800872a7c8`) has the same reserved-region flow as the active 4.19
`iommu_group_create_direct_mappings()` helper, inlined by the compiler. It
requires a default domain with type 3 and nonzero `pgsize_bitmap`; initializes
a temporary list; calls device-bus `iommu_ops->get_resv_regions` at slot
`+0x90` if non-null; and iterates the returned entries. For each entry it
conditionally calls `domain->ops->apply_resv_region` at slot `+0xa0`, aligns
the interval to the smallest supported page size, and maps only type 0
(`IOMMU_RESV_DIRECT`) 1:1. Existing IOVA mappings are checked through the
`iova_to_phys` op at domain-ops slot `+0x58`; missing mappings are sent to
generic `iommu_map`. It invokes `flush_tlb_all` (domain-ops slot `+0x40`)
after iteration, then calls device-bus `put_resv_regions` at slot `+0x98`.
CFI checks guard each optional callback.

The exact factory MTK `iommu_ops` object has `get_resv_regions`/`put_resv_regions`
CFI thunks at `+0x90/+0x98`; its `apply_resv_region` slot at `+0xa0` is zero.
All active MTK Image table regions are type 1 (`IOMMU_RESV_RESERVED`), so
this group-add path does not create 1:1 mappings for the CCU/APU reserved
intervals; those are instead excluded from DMA IOVA allocation by the
previous `iommu_dma_init_domain` path. Group-add still makes and frees the
reserved-region list and executes its conditional flush callback. Raw Image
listing `iommu-group-add-device-reserved-regions-stock-disassembly-20261203.s`,
SHA-256 `541e05d887281dd144b2c631b485812c24d370844d7d78c2ba63b52757560309`.
This closes the reserved-region control flow; full group-add error unwind,
notifier and attach/detach runtime ordering remain separate audit items.

## MTK IOMMU v2 build-graph correction (2026-12-03)

Rechecked the live reconstruction against `build/stock-config-audit/.config`.
Factory configuration enables `CONFIG_MTK_IOMMU_V2=y` while leaving
`CONFIG_MTK_IOMMU` unset; it also enables `IOMMU_API`, `IOMMU_DMA`,
`IOMMU_IO_PGTABLE_ARMV7S`, `MEMORY`, and `MTK_SMI`. The active reconstruction
had added `MTK_IOMMU_V2` but incorrectly made it select upstream
`MTK_IOMMU`, which would enable the materially different `mtk_iommu.o`
provider. Removed that select and made the v2 option select the stock-enabled
framework components listed above.

This fixes the Kconfig relationship. Subsequent source-graph restoration
copied candidate `mtk_iommu_v2.c` and `mtk_iommu_ext.c` into the active tree,
added their V2 object rule, and restored the provider include paths. The
active `mtk_iommu.h` remains the separate Image-offset reconstruction and was
not overwritten by the donor header. These imported C files are still
candidate source: their complete functions, data accesses, callbacks, init
order and object selection have not been instruction-compared with the
factory Image. The stock-config `MMPROFILE=y` dependency was also restored by
importing the candidate `mmp/` tree and Kconfig/Kbuild entries because
`mtk_iommu_ext.c` includes `<mmprofile.h>`. This is source-graph progress, not
provider equivalence. No Kconfig resolution or build was run.

### Shared pgtable structure correction and active type restoration

Correction to the earlier domain-allocator paragraph: its `+0x18` was a
misread of an access relative to the already-advanced list-head pointer. At
`0xffffff800873b9cc`, the Image first adds `0x60` to the shared pgtable base,
then loads at `+0x18`; the absolute field is `init_domain_id` at pgtable
`+0x78`. Combined with the exact `device_group`, map/free and domain-free
accesses, the shared object layout is: `cfg +0x08`, `iop +0x58`, domain-list
head `+0x60`, `domain_lock +0x70`, `domain_count +0x74`,
`init_domain_id +0x78`. Active `mtk_iommu.h` now defines the v2 pgtable and
domain structures with the observed offsets; the domain has `group +0x78`,
`pgtable +0x80`, provider data `+0x88`, and list node `+0x90`. Kconfig also
prevents simultaneously enabling the upstream provider and v2 provider, which
would create incompatible duplicate `mtk_iommu_domain` definitions. Static
layout evidence only; no compile/layout probe was run. This correction
supersedes the prior `+0x18` statement.

### Factory DMA/IOMMU Kconfig selector correction

The saved stock `.config` has `CONFIG_ARM64_DMA_USE_IOMMU=y` in addition to
`CONFIG_MTK_IOMMU_V2=y`. The active v2 option selected IOMMU DMA and its
page-table/framework prerequisites, but did not select the architecture DMA
integration. Added conditional selectors for `ARM_DMA_USE_IOMMU` on ARM and
`ARM64_DMA_USE_IOMMU` on ARM64, matching the donor's 32-bit selector while
preserving the factory ARM64 setting. Also corrected the Kconfig comment:
v2 is the selected MediaTek provider here, while generic `MTK_IOMMU` is
disabled; it should not be described as an enabled provider layered on top
of it. This updates Kconfig intent only; no Kconfig resolution or build was
run, and the v2 provider translation units remain absent.

## MTK IOMMU provider-state layout follow-up

The factory `mtk_iommu_device_group` reads a byte at provider state
`data+0x2d0` (listing `mtk-iommu-device-group-stock-disassembly-20261203.s`,
VA `0xffffff800873c3a0`); the value controls the 4-GiB DMA-mask path and is
identified as `enable_4GB`. Probe passes `data+0x2d8` to
`iommu_device_register`, fixing the embedded `struct iommu_device` at `+0x2d8`.
The same probe accesses `plat_data +0x300`, list +0x308 and `m4uid +0x318`.

The donor SMI header defines `MTK_LARB_NR_MAX=32`; the reconstruction header
had 16. The factory offsets are consistent with 32 entries (each larb record
is 16 bytes), whereas 16 cannot account for the observed downstream offsets.
Changed the reconstruction's SMI maximum to 32. With the inferred v2 provider
fields, the SMI object ends at `data+0x2bc`; added an explicitly opaque 0x14-
byte slot before the proven `enable_4GB+0x2d0`. Its internal meaning remains
unknown and must not be presented as decoded C fields. The alignment then
yields the observed `iommu+0x2d8`, `plat_data+0x300`, `list+0x308`, and
`m4uid+0x318`.

This is a layout reconstruction from factory accesses, not proof of the
opaque slot's source-level purpose. No build or test was run.

## MTK v2 `mtk_iommu_domain_free` control-flow comparison

Compared factory listing `mtk-iommu-domain-free-stock-disassembly-20261203.s`
with donor candidate `mtk_iommu_v2.c::mtk_iommu_domain_free`. The callback
receives the embedded `iommu_domain` pointer (`dom+0x08`); its load at
callback argument `+0x78` is therefore `dom->pgtable` at container offset
`+0x80`. It reads `domain_count` at pgtable `+0x74` for the diagnostic, passes
the embedded `iommu_domain` to
`iommu_put_dma_cookie`, frees the containing `mtk_iommu_domain`, then locks
`pgtable+0x70`, decrements count and unlocks. A nonzero count returns; zero
frees `pgtable->iop` at `+0x58` and then frees the shared pgtable. This matches
the donor's ARM64 branch and its ordering. The non-ARM64 mapping-release path
is not applicable to this ARM64 factory Image. This is a confirmed candidate
function, not restoration of the absent provider translation unit. No build
or test was run.

## MTK v2 ARM64 `device_group` candidate control-flow comparison

The previously mapped factory body for `mtk_iommu_device_group` was checked
against donor `mtk_iommu_device_group()` plus its inlined
`mtk_iommu_create_iova_space()` ARM64 branch. The factory performs the same
sequence: obtain provider data and controller ID; get/create the shared
pgtable; derive the domain ID from the first fwspec request ID; reuse an
existing domain group with a reference when present; otherwise allocate the
0xa0-byte domain and group; reject IDs outside 0..9; update the shared count
and initial domain ID under the pgtable lock; initialize domain geometry,
cookie and owner; then return the group. The examined allocation and boundary
failure edges correspond to donor `free_dom`/`free_group`, including the
factory-observed lack of count/list/cookie rollback after those later failures.
The active factory setting is shared-page-table mode, so the donor's
`!MTK_IOMMU_PAGE_TABLE_SHARE` assignment to `dom->data` is not part of this
Image path. This closes source-candidate control-flow comparison for the
ARM64 callback; the intentionally retained stock unwind behavior still needs
runtime/caller lifetime context, and no provider source has yet been restored
to the active tree. No build or test was run.

## MTK v2 `of_xlate` candidate parity

The exact callback at `0xffffff800873c740` accepts only one IOMMU cell and
returns `-EINVAL` after the diagnostic otherwise. If `dev->iommu_fwspec`'
private pointer (`fwspec+0x10`) is null, it calls
`of_find_device_by_node(args->np)`. A missing platform device takes the
factory warning/trap path and returns `-EINVAL`; success copies
`platform_get_drvdata(pdev)` from `pdev+0xc8` into `fwspec+0x10`. It then
passes the single cell (`args+0x0c`) to `iommu_fwspec_add_ids(dev, ..., 1)`
and returns that result. This matches donor `mtk_iommu_of_xlate`. The donor's
following `of_node_put(args->np)` is not a missing factory operation:
`CONFIG_OF_DYNAMIC` is absent from the saved factory config, so this 4.19
header compiles `of_node_put()` to a no-op. The null-node warning's runtime
recovery is not assumed because the Image executes `brk #0x800`. No build or
test was run.

## MTK v2 platform-driver remove callback

Saved the exact `mtk_iommu_remove` body at Image-relative
`0x6ba998..0x6baa58` as
`mtk-iommu-remove-stock-disassembly-20261203.s`, SHA-256
`4052be0e8520c85e582acf76bc63899fafb8b95d251902289eea7b5222c3df82`.
It loads platform drvdata from `pdev+0xc8`; null data is logged and returns
0. Otherwise the Image logs `m4uid`, removes sysfs state and unregisters the
embedded IOMMU device at `data+0x2d8`, then clears the platform-bus IOMMU ops
only when `iommu_present()` is true. If the clock-state pointer at `data+0x78`
has a nonzero power-handle count at `+0x18`, it releases the controller IRQ
using `(pdev->dev, data->irq, data)`. Finally it calls
`component_master_del(&pdev->dev, &mtk_iommu_com_ops)` and returns 0. This
matches the donor's ARM64 remove path and ordering. It confirms teardown code,
not that the remove callback executes during normal boot; shutdown calls it
separately. No build or test was run.

## MTK v2 ARM64 add/remove-device callbacks

The adjacent factory callbacks in `mtk-iommu-add-remove-device-stock-disassembly-20261203.s`
match the donor's `CONFIG_ARM64` branches. `mtk_iommu_add_device(dev)` checks
`dev->iommu_fwspec` (`dev+0x368`) and its ops pointer against the stock
`mtk_iommu_ops`; mismatch returns `-ENODEV`. On a match it loads provider
private data from fwspec `+0x10`, links the embedded `iommu_device` at
`data+0x2d8`, then calls `iommu_group_get_for_dev(dev)`. An error pointer is
reported and returned via `PTR_ERR`; success is put and returns zero.
`mtk_iommu_remove_device(dev)` performs the same fwspec/ops guard, unlinks the
device from `data->iommu`, then calls generic group removal and
`iommu_fwspec_free`. This closes these two ARM64 callback bodies against the
candidate; it does not establish when each callback runs during boot or
restore the absent v2 translation unit. No build or test was run.

## MTK v2 reserved-region callbacks

Saved exact Image-relative disassembly for `mtk_iommu_get_resv_region`
(`0x6bc4cc`) and `mtk_iommu_put_resv_region` (`0x6bc704`) in
`mtk-iommu-reserved-region-stock-disassembly-20261203.s`, SHA-256
`39b9514cc269021819f9231365a919c7881aa87dd5b54336d6b8670ce46b5b14`.
The getter derives the client's domain through fwspec/provider state and the
selected domain ID, then reads that record from the factory table at
`0xffffff8009e8ff80` with `0xe0` stride. The record's six `resv_start` qwords
are at `+0x18`, six `resv_size` qwords at `+0x48`, and type at `+0x78`.
Factory branches match donor values REMOVE=1 and STAY=2. REMOVE emits each
nonzero `(start,size)` as `IOMMU_RESV_RESERVED`. STAY emits `[0,start)` when
start is nonzero, then emits `[start+size, 2^32-(start+size))`; zero-sized
slots are skipped. Each interval is allocated with `iommu_alloc_resv_region`
and appended to the supplied list. The put callback walks that list safely
and frees every region. This closes source-candidate parity for both reserved
region callbacks, including the six-slot loop; table contents and actual
device/domain selection were reviewed separately. No build or test was run.

## MTK IOMMU initcall registration

Saved the factory `mtk_iommu_init` body at Image-relative
`0x1bde10c..0x1bde154` in
`mtk-iommu-init-stock-disassembly-20261203.s`, SHA-256
`8d860a33109eb4d9761158f309963e164464278717aaa577e7ecebf1c8600efd`.
It calls `platform_driver_register` with the driver object at
`0xffffff8009e1bc18`. On nonzero return it prints the registration failure;
on success it calls `mtk_iommu_debug_init` at
`0xffffff800873e29c`. The initcall table symbol
`__initcall_105_4777_mtk_iommu_init4` places registration at the
`subsys_initcall` level, matching the donor's active `mtk_iommu_init()` branch
(not its disabled `IOMMU_OF_DECLARE` alternative). This establishes when the
platform driver is registered relative to later initcall levels, but not the
individual platform-device probe timing. No build or test was run.

## Factory provider symbol index

Generated a focused index from the complete 168,096-entry factory KALLSYMS
using `analysis/scripts/extract_bl8000_kallsyms.py` against the preserved
Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The filtered artifact is
`early-boot/mtk-iommu-stock-symbol-index-20261203.txt` (121 entries,
SHA-256 `f54812a93764360f730d3237899a25aafaf5eef5450bac8cde1e595a8a35f9ed`).
It records the provider's named bodies, CFI thunks, ops/driver objects,
initcall, and selected globals. This is a navigation index, not a coverage
claim; each body still needs a source comparison or an explicit reason it is
outside the boot-critical path.

## MTK v2 page-table base-address helpers

Expanded the focused listing to include factory
`__mtk_iommu_get_pgtable_base_addr` (`0x6b7350`) and
`mtk_iommu_get_pgtable_base_addr` (`0x6b73e0`):
`mtk-iommu-get-pgtable-base-stock-disassembly-20261203.s`, SHA-256
`5f9dc2f16cb21c974d12d2a9868117fa23f6c23631178de4b360c9a6c846c74e`.
The helper accepts `(pgtable, u32 *out)`; null pgtable resolves the shared
global at `0xffffff800a186240`. Missing table logs and returns `-1`. It reads
ARMv7S `ttbr[0]/ttbr[1]` at pgtable `+0x30/+0x34`, masks the low base with
`0xffffff80`, and accepts high word values 0..3 (consistent with 34-bit
IOVA extension); values above 3 log both words and return `-2`. The public
helper returns the 64-bit base `(ttbr[1] << 32) | (ttbr[0] & 0xffffff80)` and
preserves the same `-1/-2` errors. This matches the donor implementation and
the factory's 64-KiB root-table address mask. No build or test was run.

## Shared-pgtable and client-ID APIs

The adjacent factory API slice is saved in
`mtk-iommu-shared-table-client-api-stock-disassembly-20261203.s`, SHA-256
`dcf9c979892b5b1715a41b972bbc731bbc0209906770a9ca08e5e92a4ca058bd`.
`mtk_iommu_set_pgtable(data, id, value)` stores `value` in the global shared
pgtable pointer at `0xffffff800a186240` and returns 0; `data` and `id` are
unused in this compiled path. This independently confirms the factory's
shared-page-table mode.

`mtk_iommu_get_port_id(dev)` returns `-ENODEV` for null `dev`; if fwspec is
absent or its provider-private pointer is null it returns GPU pseudo-port
1023 (`MTK_M4U_ID(31,31)`); otherwise it returns `fwspec->ids[0]` unchanged.
This agrees with the donor C fallback.

`mtk_iommu_get_boundary_id(dev)` reads the first fwspec ID without a null
guard, splits larb `[9:5]` and port `[4:0]`, scans the ten factory domain
records for the first matching per-larb port bit, then returns that record's
boundary only when it is below 4; invalid larb, no match, or boundary >=4
returns `-1`. The table record stride is `0xe0` and the boundary field is
`+0x78`; each per-larb mask is at `+0x7c+4*larb`. The Image contains an
additional dynamic-debug gated message on the matching path, consistent
with the donor's debug statement under the stock dynamic-debug config. These
API bodies match the donor logic and factory constants. They do not prove
whether any specific client invokes them during attempt #103. No build or test
was run.

## Factory pseudo-M4U initcall and missing active source

The saved factory config enables `CONFIG_MTK_PSEUDO_M4U=y` (line 1616 of
`build/stock-config-audit/.config`). The active reconstruction has no
`drivers/misc/mediatek/pseudo_m4u/` source tree and no `MTK_PSEUDO_M4U`
Kconfig definition, although active MTK ION code has compile-time branches
for this option. The donor candidate is
`sources/bl8000-linux-4.19/drivers/misc/mediatek/pseudo_m4u/pseudo_m4u_v2.c`.

Factory `mtk_pseudo_init` at Image-relative
`0x1bf4dfc..0x1bf4f1c` is saved as
`pseudo-m4u-init-stock-disassembly-20261203.s`, SHA-256
`11bd70c7fbe1192057e92feef636d27f6c30efcf7fb8f206cbb0e5c4aa9d63bc`.
The initcall table entry `__initcall_140_3831_mtk_pseudo_init6` establishes
device-initcall level 6. The body first registers `pseudo_port_driver` at
`0xffffff8009e843b8`. If that fails, it emits the factory debug/error path,
calls `platform_driver_unregister` on `pseudo_driver` at
`0xffffff8009e842d8`, and returns `-ENODEV`. If the first registration
succeeds, it registers `pseudo_driver`; failure emits its message and returns
`-ENODEV` without unregistering the already registered pseudo-port driver.
Success returns 0. This matches donor `mtk_pseudo_init` ordering and error
behavior, including the asymmetric unwind. Dynamic-debug-gated message paths
are visible in the Image. Device matching/probe bodies and their actual
boot-time binding are not audited here. This is a separate enabled source
gap beyond the MTK IOMMU v2 provider; no build or test was run.

## Factory pseudo-M4U probe and pseudo-port probe

The factory probe bodies are retained in two focused listings:

- `pseudo-m4u-probe-remove-stock-disassembly-20261203.s`, SHA-256
  `4c152d6d1e79596a49d2e20580d89c9bb5de97c1f6efbfee2311081182723b82`,
  Image offsets `0xb159d0..0xb1608c`.
- `pseudo-m4u-port-probe-remove-stock-disassembly-20261203.s`, SHA-256
  `2bfc7fc21054c15055d0f0b0138e2b53afa1efce920ec2ebeac56b90379d0202`,
  Image offsets `0xb16a38..0xb16d08`.

The factory `pseudo_probe(pdev)` starts at `0xffffff8008b959d0`. Static
control-flow agrees with the donor's SMI-ext startup gate and pseudo-LARB
readiness loop: it defers (`-EPROBE_DEFER`, -517) until SMI is ready, then
walks 21 LARB slots and defers for a missing device except slots named
`m4u_none`. It allocates an `m4u_device`, creates proc entry
`m4u` with mode 0000, initializes pseudo debug state, looks up/maps IOMMU-v0
and LARB register ranges, enables each LARB clock while applying port/domain
register setup, then requests the ION M4U client and initializes the list
spinlock. The allocation call is `kmem_cache_alloc_trace(cache, 0x060080c0,
0x10)` (16-byte request); the donor's `sizeof(struct m4u_device)` source shape
is consistent with this allocation class, but the factory argument tuple is
the evidence. Visible errors include `-ENOMEM` for allocation/client creation
and `-ENODEV` for proc-entry creation. On proc-entry failure the Image has no
visible free of the allocated `m4u_device`; preserve that factory cleanup
behavior in a faithful reconstruction. Missing IOMMU-v0 node is logged but
the body proceeds to its mapping call. Donor source has the same high-level
sequence; exact inlined MMIO helper bodies and all config-guarded TEE or
framebuffer branches are not fully reconstructed by this comparison.

The factory `pseudo_port_probe(pdev)` starts at `0xffffff8008b96a38`. It
allocates `device_dma_parameters` (16 bytes), sets `max_segment_size` to
`0x10000000` (256 MiB), and stores `dev->dma_parms` at `dev+0x2c0`. In the
extended-pgtable branch it writes `DMA_BIT_MASK(35)` through `dev->dma_mask`
and sets `coherent_dma_mask` at `dev+0x2a8`. It reads `mediatek,larbid` from
the device node. The real-LARB array has 21 entries of stride `0x98`; each
entry stores device pointer at `+0`, larbid at `+8`, name at `+0x10`, and
tests a byte at `+0x0c` before deciding whether to return immediately.
Out-of-range IDs are matched against six fake-LARB entries; no match returns
`-ENOMEM` after freeing the allocated DMA parameters. Successful paths retain
the parameters. These operations and constants agree with the donor
candidate. Factory `pseudo_port_remove` is an exact no-op returning 0;
Factory `pseudo_remove` starts at `0xffffff8008b9608c`; its separate listing
`pseudo-m4u-remove-stock-disassembly-20261203.s` has SHA-256
`79521e8499cf0b845f78f8947945fd29404cb1d039ba23af6234fa23ba08be6f`.
It conditionally removes the proc entry, calls the exact KALLSYMS target
`pseudo_put_m4u_client` (`0xffffff8008b90574`), logs the ION M4U client's
`count` field at `client+0x38`, then calls `pseudo_destroy_client`
(`0xffffff8008b911c4`) and returns 0. This matches donor order and operations.

This closes static body comparison for the principal pseudo-M4U probe,
pseudo-port probe, and trivial pseudo-port remove. It does not establish
that either driver bound during attempt #103; that still requires the final
#103 FDT's compatible nodes, probe ordering, and runtime driver/probe records.

**Current-tree correction (2026-12-03):** the following earlier statements in
this review are stale: that the active tree lacks the pseudo-M4U implementation,
`MTK_SMI_EXT`, `smi_public.h`, MT6877 pseudo-M4U headers, Kconfig/Kbuild
wiring, or corresponding defconfig selectors. Those pieces have since been
imported and wired as a candidate restoration. Current files include
`drivers/misc/mediatek/pseudo_m4u/pseudo_m4u_v2.c`, its Kconfig/Makefile,
`drivers/misc/mediatek/smi/{smi_drv.c,smi_public.h}`, and the selected MT6877
headers; the freshly resolved active defconfig has `MTK_PSEUDO_M4U=y` and
`MTK_SMI_EXT=y`. The exact map and provenance are in
`pseudo-m4u-source-restore-status-20261203.md`, and Kconfig resolution is
captured in `active-bl8000-defconfig-resolved-20261203.config`.

This plumbing correction does not turn the imported Xiaomi `ruby-s-oss` code
into factory source. The active pseudo-M4U/SMI/MMDVFS trees remain comparison
scaffolding; only bounded functions are Image-reviewed. Full helper/MMIO,
headers and structure parity, conditional TEE/display/debug branches,
remaining mapping API callers, and runtime probe reachability remain open.
The principal `pseudo_probe` visible failure/unwind body and main ION-client
ownership edges have later bounded Image comparisons; those do not prove
whole-directory equivalence or #103-specific binding.

### Runtime cross-check from the saved stock-kernel control

`diagnostics/pstore-after-stockkernel-dtbo-control.txt` is a saved runtime
capture from the stock-kernel + recovery-ramdisk + corrected-DTBO control
(image provenance and outcome are recorded in `SESSION_CONTEXT.md` around
line 543 and `diagnostics/bringup-4.19-usb.md` around line 190); its SHA-256
is `29c52e46471c8c1b7530ec6e17d0269c4ab786abaa1816ece52c9e61393eb2be`.
Despite an earlier unrelated LVTS warning and stack trace in that log, later records at
0.747–0.756 s show pseudo-port probe success for larb IDs
`0,1,2,4,7,9,11,13,14,16,17,18,19,20,22,23,24,25,26,27`, followed by
`pseudo_probe done`. This is direct runtime proof that the factory driver
code and pseudo nodes bind successfully under that control DT and proceed
through the pseudo probe. It is not proof of the exact #103 DT or its probe
execution. Therefore the earlier broad statement that runtime binding is
unestablished is narrowed: stock-control binding is proven; #103-specific
binding remains unknown. No new device operation was performed.
No build, test, phone access, or flashing was performed.

## Factory pseudo-M4U ION client lifecycle

Two bounded listings close the client helpers directly used by
`pseudo_probe` and `pseudo_remove`:

- `pseudo-m4u-client-create-get-put-stock-disassembly-20261203.s`, SHA-256
  `9eb2bb9d2340d15b7d0f12fe089f718890ff4692fa3eedaf4b946b1f67527c12`,
  Image offsets `0xb103d0..0xb1069c`.
- `pseudo-m4u-destroy-client-stock-disassembly-20261203.s`, SHA-256
  `13061cbe0177d443352b407867b1786b2626472ae9f28b21bf9c5c22cb876896`,
  Image offsets `0xb111c4..0xb11400`.

`pseudo_create_client()` (`0xffffff8008b903d0`, no args) requests a 0x40-byte
client allocation using allocator flags `0x00480020`, initializes the mutex,
stores current PID/TGID at client offsets `+0x20/+0x24`, and initializes the
list head at `+0x28/+0x30`; allocation failure returns NULL. This matches the
donor's `GFP_ATOMIC` creation and `struct m4u_client_t` fields.
`pseudo_get_m4u_client()` (`0xffffff8008b90454`, no args) reuses the global
client if present; otherwise it creates one, rejects NULL/error pointers,
publishes it, and increments `count` at `+0x38`. The count increment is not
under the client mutex in this body, matching the donor source.
`pseudo_put_m4u_client()` (`0xffffff8008b90574`, no args) rejects a null/error
global client or nonpositive count, otherwise decrements `+0x38`; it does not
free the client.

`pseudo_destroy_client(client)` (`0xffffff8008b911c4`, ABI `x0=client`)
walks the client list under its mutex, takes the first mapping record, drops
the mutex, calls `pseudo_dealloc_mva(client, port, mva)`, and repeats until
the list is empty. It then unlocks, frees the client, emits the completion
message and returns 0. The caller in factory `pseudo_remove` does not test
this return value. Donor source has the same loop/order. Dynamic-debug paths
and helpers outside these function boundaries are not claimed as fully
audited. The bounded `pseudo_dealloc_mva` and `__pseudo_dealloc_mva` paths
and their principal ownership branches are reviewed below; this does not
close every ION API caller or source/build/runtime coverage.

### Factory pseudo-M4U deallocation path (partial source comparison)

Saved Image listing `pseudo-m4u-dealloc-path-stock-disassembly-20261203.s`
has SHA-256
`004001018048fe60bbe8dff92fb2a05d63f1f8874c0ebf0ee4afaab4dc7f178f` and
covers offsets `0xb10918..0xb10f28`. The wrapper has its own listing,
`pseudo-m4u-dealloc-wrapper-stock-disassembly-20261203.s`, SHA-256
`0bb8680a97379872808a00ca24a355dba2d844a1e0e1c8a7def67f19d8fc5f4f`,
covering offsets `0xb1105c..0xb11118`.

The factory wrapper at `0xffffff8008b9105c` (`pseudo_dealloc_mva`, inferred
from call graph and donor symbol) receives `(client, port, mva)`. It searches
the client list for the record whose MVA is at record `+0x18`, removes the
record under `client->dataMutex`, aligns the stored VA/size to 4 KiB, adjusts
the stored MVA by the returned offset, and calls the common deallocator with
`(client, port, aligned_va, aligned_size, requested_mva, NULL)`. It frees the
detached record only on success; on error it returns with the record already
removed and not visibly freed. This matches the donor's high-level ordering
and error behavior. The buffer-record fields are mapped in the allocation
success section below; the called `m4u_va_align` body is separately verified
at `0xb0c9dc` to preserve the low 12-bit offset while rounding VA/size to
4 KiB.

The common factory deallocator starts at `0xffffff8008b90918`. Its entry
arguments are `(client, port, buffer_address, size, mva, sg_table)`. It looks
up the port's device, aligns MVA/size, optionally removes the tracked SG
table, checks the first backing page against the supplied SG table when one
is supplied, emits the IOMMU trace, and unmaps with
`dma_unmap_sg_attrs(dev, sgl, orig_nents, DMA_BIDIRECTIONAL,
DMA_ATTR_SKIP_CPU_SYNC)`. Missing device or SG table returns `-EINVAL`. On
success, when `buffer_address` is nonzero, below `PAGE_OFFSET`, and outside
the VMALLOC interval, it releases pinned pages; then it frees the SG table
and returns 0. The relevant port lookup, alignment, SG registry, and page
release helpers are reviewed in their bounded sections below. Combined
success and mismatch/missing-table ownership paths are cross-checked below;
runtime behavior and remaining config-dependent diagnostics are not claimed.

The Image function at `0xffffff8008b90e28` is the list lookup/delete helper
used by this path: ABI inputs include client in `x0` and MVA in `x1`; it
locks the client, walks the list at `client+0x28`, compares MVA at record
`+0x18`, unlinks a match, unlocks, and returns the record or NULL. The donor
candidate is `pseudo_client_find_buf`; its `(client,mva,del)` semantics and
the call with `del=1` match the bounded body.

REA `search_procedures("pseudo_dealloc_mva")` against the opened Image did
not return before the host's 450-second tool-call deadline and was not
retried unchanged. The local KALLSYMS view names the surrounding RSC wrapper
symbols rather than these C bodies, so source-level names remain call-graph
inferences; bounded Image code and donor prototypes supply the function
identification. A fresh REA `procedure_info(0xffffff8008b10918)` request also
hit the host deadline after 450 seconds without Evidence. A subsequent
read-only session check reported the Image still open, `cleanup_pending=false`,
and no observed analysis activity. The identical Ghidra query is not being
repeated; bounded saved disassembly remains the evidence for this pass.
Caller inventory/runtime reachability remains open. No build, test, phone
access, or flashing was performed.

### Factory pseudo-M4U port-to-device lookup

The function called from the common deallocator at Image offset `0xb0c3f4`
(`0xffffff8008b8c3f4`) is the donor candidate `pseudo_get_larbdev(portid)`.
Exact listing `pseudo-m4u-get-larbdev-stock-disassembly-20261203.s` has
SHA-256 `e68624aeebb3eee154c541126efcb7c0f532525fad478064f25128f631c13954`
and ends at offset `0xb0c62c`, the next exact KALLSYMS function start.
The Image extracts larb ID from `portid[9:5]`
and local port from `portid[4:0]`, rejects larb IDs >= 27 and local ports
>= 32, and uses the primary `pseudo_dev_larb` array for larb IDs 0..20. For
IDs 21..26 it scans six fake entries, each with a 32-port table, at
0x98-byte intervals and selects the matching entry. It returns that entry's
device pointer if non-NULL; otherwise it returns NULL after the error path.
The compile-time fallback
for a 32-bit extended pgtable selects the OVL debug fake port; this factory
config is 34-bit, so that fallback branch is absent. These bounds and array
strides align with the donor's `SMI_LARB_NR=21`, six fake devices and port
mapping logic. The Image's `ubfx`/`and` bit operations match donor
`MTK_IOMMU_TO_LARB(portid) = (portid >> 5) & 0x1f` and
`MTK_IOMMU_TO_PORT(portid) = portid & 0x1f`. The helper/mapping callback is
closed at this boundary; caller-specific handling of a NULL result remains a
separate condition. No source was changed, no build/test/device operation
was performed.

### Pseudo-probe failure and unwind boundary

Re-reading the complete factory `pseudo_probe` slice and donor body closes
the callback's visible error/unwind structure for the audited stock config.
The two readiness gates return `-EPROBE_DEFER` before allocation. Failure to
allocate `m4u_device` returns `-ENOMEM`; failure to create `/proc/m4u`
returns `-ENODEV` without freeing the allocated device object. Missing
IOMMU-v0 logs but proceeds to `of_iomap`; missing LARB nodes and LARB clock
enable failures skip that LARB and continue the loop. If the ION client
creation fails, the callback returns `-ENOMEM` without visible rollback of
the proc entry, MMIO mappings, or allocated device state. Successful
completion initializes the global spinlock and returns 0. These outcomes
match the reviewed donor body, including its incomplete cleanup. The static
body-level error flow is now closed; config-guarded TEE/display-notifier and
dynamic-debug variants are not claimed as matched. Runtime success from the
stock control is separately evidenced above; failure branches have not been
exercised. No source/build/device operation was performed.

### SMI-ext readiness gate for pseudo-M4U

The exact factory KALLSYMS identifies `smi_mm_first_get` at Image offset
`0x9de27c`, `smi_bus_prepare_enable` at `0x9de290`,
`smi_bus_disable_unprepare` at `0x9de564`, and `smi_register` at `0x9df494`.
The first function is 0x14 bytes and returns whether the global
`smi_mm_first` word is nonzero. The focused combined listing
`smi-first-get-and-bus-clock-stock-disassembly-20261203.s` has SHA-256
`c6910f67f93d5f91cb620fe36d8a6023ac37159bccd26fbde8575ce4fc6579fd`.
`smi_bus_prepare_enable` bounds IDs at 29 (`SMI_LARB_NUM=21` plus eight
common devices), records LARB clock use for IDs below 21, returns
`-EPROBE_DEFER` if the indexed SMI device is not ready, and for the factory
non-MT6885/MT6893 branch enables common device 21 before the selected device.
The paired disable path disables the selected device and then common 21.
This is consistent with the MT6877 donor `smi_drv.c` and `smi_port.h` values.

The readiness transition is tied to all-provider registration. Image
`mtk_smi_dev_probe` at offset `0x7f6644` calls `smi_register` at `0x7f6c38`
when `count_number == smi_dev_number + 1`. KALLSYMS initcall entries identify
`mtk_smi_init` as level 3 and `smi_late_init` as level 7; the former registers
the platform drivers, while `smi_register` configures the enabled SMI
subsystems and stores all ones to `smi_mm_first` only after that setup.
Consequently pseudo-M4U's early probe may defer until SMI registration
completes; the saved stock-control pstore showing successful pseudo probes
is consistent with that ordering. At 0.750214 s the saved pstore logs
`pseudo_probe: 1`, directly showing the factory readiness getter was true in
that control run; it then logs missing LARB nodes `3,5,6,8,10,12,15` as
skipped and completes the probe. The direct-call scan proves the
`mtk_smi_dev_probe -> smi_register` edge; it does not reconstruct every
platform-device probe order or establish this exact sequence for attempt
#103.

The two factory provider wrappers also match the donor's probe accounting:
`mtk_smi_common_probe` (offset `0x7f6494`) obtains the expected device count
on the first arrival, reads `mediatek,smi-id` and `mediatek,smi-cnt`,
allocates the indexed device array once, increments the shared arrival
counter, and enters the common device helper. `mtk_smi_larb_probe` (offset
`0x7f6cbc`) reads its SMI ID, increments the same counter, and calls that
helper. Listings `mtk-smi-common-probe-stock-disassembly-20261203.s` (SHA-256
`73e6b7be91c2ef0c5a487219bd8a2958663840e5e838ad32a3b01d15b53475a5`) and
`mtk-smi-larb-probe-stock-disassembly-20261203.s` (SHA-256
`5fc9d221d98d28934ffef1800b7e9c2a59874b19b7ab862a2c7e270e62e8f248`)
bound the wrappers. This closes their visible counting and error checks
against the donor candidate; actual DT node count/order is not established.

Listings: `smi-register-readiness-stock-disassembly-20261203.s`, SHA-256
`2c504ee799410b519dd723bf3ae555f9efd4b232285f96a42a1eaed8160b6bfe`,
Image offsets `0x9df494..0x9dfab4`; and
`mtk-smi-dev-probe-stock-disassembly-20261203.s`, SHA-256
`852b0c4eddf39d11eee3434a3c54f984c56d2372b626a5993bd1d0e1b19433fe`,
offsets `0x7f6644..0x7f6cbc`. Device-helper init ordering and inline property
handling have been bounded, but exact parity of every optional reset/clamp
property, helper internals, common-clock internals, and dependency/config/
Kbuild closure remains open. The active reconstruction's generic
`drivers/memory/mtk-smi.c` does
not yet include this factory MTK_SMI_EXT build path. No source was changed;
no build, test, phone access, or flashing was performed.

### SMI-ext driver initcall registration

Factory KALLSYMS places `mtk_smi_init` at offset `0x1bdf1f8` and its
`__initcall_64_887_mtk_smi_init3` entry at level 3. Exact bounded listing
`mtk-smi-init-stock-disassembly-20261203.s` (SHA-256
`665e07eab5467936ab7438a057c01ac8f6e21a0cd864aee3faba59d8fc986380`)
confirms the function calls `__platform_driver_register` for the common
driver, then the LARB driver. If common registration fails it returns that
error. If LARB registration fails it unregisters only the common driver,
then returns the error. This matches the donor `mtk_smi_init` order and
unwind; the exact initcall table confirms level 3. This closes only the
driver-registration function, not provider probe ordering or the SMI_EXT
source/config closure. No source/build/device operation was performed.

### SMI clock enable/disable helpers

Image offsets `0x7f6130` and `0x7f627c` are `mtk_smi_clk_enable` and
`mtk_smi_clk_disable`, respectively, per exact KALLSYMS. Listing
`mtk-smi-clock-enable-disable-stock-disassembly-20261203.s` has SHA-256
`c49218ccd0deb1db57c3d16496a566c662cca949fe2e9a47beaeb1d9ac01d401`.
Enable rejects a null device state, missing `dev`, or missing clock array
with `-ENXIO`; starts at clock index 1 (leaving clock 0 as MTCMOS), enables
remaining clocks in ascending order, and on an error disables previously
enabled clocks in reverse order before returning the original error. On
success it increments `clk_cnts`. Disable validates those pointers, then
decrements `clk_cnts` and disables clocks in descending order from
`nr_clks-1` through 1. This matches the MTK_SMI_EXT donor implementation in
`drivers/memory/mtk-smi.c`. The clock framework's internal operations and
runtime refcount/error paths are not independently audited. No source/build/
device operation was performed.

In `smi_bus_prepare_enable` at `0x9de290`, the inlined
`smi_unit_prepare_enable` path first calls `clk_prepare_enable` for
`smi_dev[id]->clks[0]`, then `mtk_smi_clk_enable` for clocks 1..n-1. If the
second stage fails, the first clock is released before returning the error.
The bus disable path invokes `mtk_smi_clk_disable` and then releases clock 0.
These orders match the donor's inline helpers. The Image call targets resolve
through KALLSYMS to `clk_prepare`, `clk_enable`, `clk_disable`, and
`clk_unprepare`; their API internals are outside this parity check. Focused
target lookup is saved in `smi-clock-call-targets-kallsyms-20261203.txt`.

### Pseudo-M4U LARB clock wrappers

The exact factory Image slice `pseudo-m4u-larb-clock-on-off-stock-disassembly-20261203.s`
(SHA-256 `fe6f65c0b632896708e24bb69f57041710797cf47ab5c3a87a89a20b58dc0220`)
covers `larb_clock_on` at offset `0xb0c62c` (VA
`0xffffff8008b8c62c`) and `larb_clock_off` at `0xb0c814` (VA
`0xffffff8008b8c814`), ending at the next symbol `m4u_va_align` at
`0xb0c9dc`. With the factory `CONFIG_MTK_SMI_EXT=y`, both wrappers reject
LARB IDs outside `[0, 20]`; they also treat a missing LARB device or the
`m4u_none` name as an ignored LARB. The on wrapper uses the indexed clock
name and calls `smi_bus_prepare_enable`, returning zero when no applicable
clock-name entry exists and normalizing a helper error to `-1`. The off
wrapper calls `smi_bus_disable_unprepare` for an applicable entry and only
logs its error. The `config_mtcmos` argument is unused in both bodies. These
branches and helper ordering match `larb_clock_on/off` in the BL8000 donor
`sources/bl8000-linux-4.19/drivers/misc/mediatek/pseudo_m4u/pseudo_m4u_v2.c`.
This closes the wrapper-level static comparison, not the clock framework,
the full SMI_EXT build closure, or the #103 runtime path. No source/build/
device operation was performed.

### Pseudo-M4U allocation entry and page alignment

Exact KALLSYMS places `pseudo_alloc_mva_sg` at Image offset `0xb1069c`
(`0xffffff8008b9069c`), followed by `pseudo_put_sgtable_pages` at
`0xb1088c`; the allocation-entry listing ends at that symbol boundary and
has SHA-256 `f4e8c9aaae16135d115dcc84c305a1b4dd77b5bbd2b181c392df1ca096cac570`.
The first argument is `port_info`, the second an optional input `sg_table`.
The body returns `-1` when the global `ion_m4u_client` is absent, derives
`M4U_FLAGS_FIX_MVA` and `M4U_FLAGS_SG_READY` from `port_info->flags`, clears
`port_info->va` when SG_READY is absent, aligns VA and size, then calls
`__pseudo_alloc_mva(client, emoduleid, aligned_va, aligned_size, sg_table,
flags, &mva)`. On success it adds the VA alignment offset to the returned
MVA and writes `port_info->mva`; on failure it returns the helper error
without publishing an MVA. This matches the donor entry at
`pseudo_m4u_v2.c:pseudo_alloc_mva_sg`.

Its alignment callee `m4u_va_align` is at offset `0xb0c9dc` and ends at
`pseudo_get_reg_of_path` (`0xb0ca2c`). Exact listing
`m4u-va-align-stock-disassembly-20261203.s` has SHA-256
`5e5b34dd62840ea1b625b96a8e4c8c30778143405c170730c9eec1f60e013e01`.
It returns the original address's low 12 bits, rounds the address down to
4 KiB, adds that offset to size, then rounds size up to 4 KiB. The body
matches the donor helper. This closes only the allocation wrapper/alignment
logic; the main `__pseudo_alloc_mva` mapping/error path and SG-list ownership
helpers remain under audit. No source/build/device operation was performed.

### SG-table page release helper

`pseudo_put_sgtable_pages(table, nents)` is at offset `0xb1088c` and ends at
`__pseudo_dealloc_mva` (`0xb10918`). Its exact listing
`pseudo-m4u-put-sgtable-pages-stock-disassembly-20261203.s` has SHA-256
`bcae337084cb1f37b7ec6071e577eb885fdd194851fa3e811277deb37728f41b`.
The loop follows `sg_next` for `nents` entries, reads each scatterlist's
page link, returns zero immediately for an error pointer, skips null pages,
and drops each valid page reference with `__put_page`. It returns zero on
the normal and error-pointer exits, matching the donor's `IS_ERR`/`put_page`
loop. KALLSYMS resolves the three direct callees to `sg_next`,
`__ll_sc_atomic_sub_return`, and `__put_page` (the latter two are the
inlined `put_page` path). This helper comparison is closed; its callers'
ownership and failure paths remain open. No source/build/device operation
was performed.

### Main pseudo-M4U DMA mapping helper: current coverage

Exact KALLSYMS places `__pseudo_alloc_mva` at offset `0xb0f56c`
(`0xffffff8008b8f56c`), ending at `pseudo_create_client` at `0xb103d0`.
The complete bounded stock slice is saved as
`pseudo-m4u-alloc-core-stock-disassembly-20261203.s` (SHA-256
`627c77b5b8da4f2b55d725e4cdfd328c484a431677de469e0e589b51d1ed67e0`).
Its AArch64 argument registers identify the prototype as
`(client, port, va, size, sg_table, flags, retmva)`. Confirmed call edges
include `pseudo_get_larbdev(port)`, `sg_alloc_table`, `sched_clock`,
`mtk_iommu_get_iova_space`, `m4u_find_max_port_size`, `__m4u_dump_pgtable`,
SG iteration, task-comm capture, client-list insertion, and
`mtk_iommu_trace_log`. The donor source at `pseudo_m4u_v2.c:1572` follows the
same broad stages: obtain the device, prepare/copy SG data or synthesize it
from VA, DMA-map, diagnose invalid IOVA, publish the mapping and buffer
record, then clean up on error.

The provider decompiler request for this 0xb0f56c..0xb103d0 body hit the
REA host deadline (`timed out awaiting tools/call after 450s`). It was not
repeated; the exact Image listing is retained and available. The registry
duplicate and late buffer-allocation failure ownership edges are now closed
below. Entry checks, SG allocation/copy, DMA-map failure diagnostics,
caller-table IOVA propagation and successful buffer-record publication have
since been compared. Remaining comparison includes exact cleanup effects for
every early failure, configuration variants, and interactions with teardown.
The donor comparison is still incomplete and does not claim the mapping helper
is reconstructed.
No source/build/device operation was performed.

#### Allocation-helper cleanup matrix

The common `ERR_EXIT` tail at Image offsets `0xb0fa8c..0xb0fb58` computes its
return code from the first backing physical address only when `table` is
non-NULL: a PA at or above `1UL << MTK_PHYS_ADDR_BITS` yields `-ERANGE`; all
other common failures yield `-EINVAL`. The tail then conditionally calls
`sg_free_table(table)` and `kfree(table)` only when both `table != NULL` and
`free_table == true`, always frees the local `mva_sg` pointer, clears
`*retmva`, and returns the selected code. The call targets at
`0xb0fb3c/0xb0fb44/0xb0fb4c` are `sg_free_table`, `kfree`, and `kfree` by
factory KALLSYMS.

The error edges therefore partition as follows:

| Failure edge | Return / output MVA | Table ownership at cleanup |
| --- | --- | --- |
| `pseudo_get_larbdev()` returns NULL (`0xb0f640`) | direct `-1`; output untouched | no table allocated |
| both VA and SG table are NULL (`0xb0f674`) | direct `-EINVAL`; output untouched | no table allocated |
| private table wrapper allocation fails (`0xb0fa58`) | direct `-ENOMEM`; output untouched | no table allocated |
| `sg_alloc_table()` fails (`0xb0f750`) | helper error; output cleared | wrapper freed directly before return |
| copied SG total is zero, VA-to-SG builder fails, or resulting table is NULL | common `-EINVAL`/`-ERANGE`; output cleared | private table is freed; caller SG_READY table is retained |
| DMA mapping reports a zero/error first DMA address | common `-EINVAL`/`-ERANGE`; output cleared | same `free_table` rule; no explicit DMA unmap in this error tail |
| SG registry-node allocation fails (`0xb0fb90`) | common `-EINVAL`/`-ERANGE`; output cleared | private table freed; caller SG_READY table retained |
| client buffer-record allocation fails (`kmem_cache_alloc_trace` at `0xb0fdc8`, NULL branch at `0xb0fdd0`) | common `-EINVAL`/`-ERANGE`; output cleared | registry node is freed without unlinking if already linked; private table may be freed while registry retains its pointer |

For VA-built SG data and copied non-SG_READY input, `free_table` remains true
and the helper owns the allocated SG table. For SG_READY, `table` aliases the
caller pointer and `free_table` is set false; common failure preserves that
table object. This ownership distinction does not undo a DMA map that may
have partially succeeded before the first-address check; the Image tail has
no visible `dma_unmap_sg_attrs` call. Negative return from the indirect DMA
`map_sg` callback takes `brk #0x800` at `0xb103cc`, outside the ordinary
cleanup matrix, so it must not be described as a recoverable errno path.

These exact edges match the donor's `ERR_EXIT` control flow, with the factory
listing resolving the previously broad cleanup notes into direct-return
versus common-tail behavior. The duplicate-registry and late buffer-record
failure consequences remain as recorded above. This closes the allocation
helper's visible ordinary error unwind for the observed Image configuration;
it does not establish callback-side partial-map semantics, all compile-time
variants, or runtime reachability. Listing SHA-256 is
`627c77b5b8da4f2b55d725e4cdfd328c484a431677de469e0e589b51d1ed67e0`.
No source/build/test/device/flash operation was performed.

#### Active-source restoration status

The active reconstruction tree currently has no
`sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/pseudo_m4u/`
directory, while the comparison tree
`sources/bl8000-linux-4.19/drivers/misc/mediatek/pseudo_m4u/` contains the
candidate `pseudo_m4u_v2.c`, headers, Kconfig and Makefile. The call sites in
the active ION tree already contain `CONFIG_MTK_PSEUDO_M4U` branches, but
that does not supply the missing driver implementation. Consequently, the
Image-derived audit findings in this section are documentation for the
eventual reconstruction; they are not yet an active-source implementation.
The donor remains a logic/layout comparison, and no whole donor directory has
been copied because the provider tables and platform details still require
Image-based review. This source gap remains open until the functions and
build wiring needed by the stock configuration are reconstructed in the
active tree and then reviewed against the Image. No source/build/test/device/
flash operation was performed.

#### Entry validation and SG-table allocation edges

The beginning of the Image body confirms `pseudo_get_larbdev(port)` at
`0xb0f5b8`. A NULL device returns `-1` directly at `0xb0f640..0xb0f670`;
this edge does not clear `*retmva`. When both `va` and `sg_table` are NULL,
the body returns `-EINVAL` directly at `0xb0f674..0xb0f6ac`, also without
clearing the output. Supplying both a nonzero VA and an SG table is accepted
after a diagnostic; it is not rejected. These cases match the donor's early
checks.

For a non-`SG_READY` input table, the Image allocates a 0x10-byte `sg_table`
object at `0xb0f71c..0xb0f73c` and calls `sg_alloc_table` at `0xb0f74c` with
the caller's `nents` and `GFP_KERNEL` (`0x060080c0`). Allocation failure
returns `-ENOMEM` directly without clearing `*retmva`; `sg_alloc_table`
failure frees the wrapper, clears `*retmva`, and returns the helper's error
at `0xb0f750..0xb0f764`. With `SG_READY`, the input table is used directly
and is marked caller-owned for later error cleanup. Subsequent SG copying,
empty-size handling and DMA-map diagnostics are detailed next. No
source/build/test/device/flash operation was performed.

For a non-`SG_READY` table, the stock loop copies each source SG entry into
the allocated working table: page link, length and physical address/DMA length
are populated, and both source and destination cursors advance via `sg_next`
(`0xb0fc60/0xb0fc6c` call `sg_next`). It sums segment lengths; a zero total
goes to the common error path (`-EINVAL` for an in-range first PA). If no
input table exists, it calls `pseudo_get_sg(port,va,size)` only when both VA
and size are nonzero. A NULL result takes that same common error path. These
branches match the donor's table-copy and VA-builder selection.

#### DMA-map result and error diagnostics

The Image calls the device DMA-ops `map_sg` function indirectly at
`0xb0f844..0xb0f860` with `(dev, table->sgl, nents, DMA_BIDIRECTIONAL,
DMA_ATTR_SKIP_CPU_SYNC)`; `nents` is `table->nents` for supplied SG input and
`table->orig_nents` for the VA-built table. The indirect target is selected
through `dev->dma_ops`; this listing alone does not identify which concrete
map callback handled each runtime port. A negative callback result reaches
the Image's `brk #0x800` path at `0xb103cc`. The helper then reads the first
SG DMA address and takes the diagnostic error path if it is zero or
`DMA_MAPPING_ERROR` (`0xffffffffffffffff`); `sched_clock` is sampled before
that check.

On this failure edge, the Image calls `mtk_iommu_get_iova_space` at
`0xb0f8d0`, logs the IOMMU domain/owner and address range, calls
`__m4u_dump_pgtable(NULL, 1, true, 0)` at `0xb0f918`, and chooses error
metadata: when owner is negative it calls `m4u_find_max_port_size(base,max,
&err_port,&err_size)`; otherwise it sets the reported size to `-1`. It then
calls `report_custom_iommu_leakage` and enters common cleanup. The final
return is `-EINVAL` or `-ERANGE`, based on whether `sg_phys(table->sgl)` is
outside `MTK_PHYS_ADDR_BITS`, not a direct propagation of the DMA callback's
zero/error address. This matches the donor's diagnostic sequence and return
selection at the source level.

When a caller supplied `sg_table`, the successful DMA mapping is copied back
to that table: the Image stores the first mapped DMA address into the first
entry, then fills each following entry with the base plus cumulative prior
segment lengths. This assumes a contiguous mapped IOVA span. It matches the
donor loop (`offset` accumulates `s->length`), including the SG_READY case
where the caller's table is also the mapped working table. The exact listing
and KALLSYMS lookups remain the primary evidence; no runtime failure has been
induced. No source/build/test/device/flash operation was performed.

#### Successful client-record population and publication

After setting `*retmva` to the first mapped DMA address, the Image allocates
a 0x20-byte SG registry node and handles list insertion as described above.
It next allocates a zeroed 0x80-byte client buffer record
(`kmem_cache_alloc_trace` at `0xb0fdc8`). Its observed stores map to the
candidate MT6877 `struct m4u_buf_info_t` layout: VA `+0x10`, MVA `+0x18`,
size `+0x20`, port `+0x28`, flags `+0x30`, SG-table pointer `+0x38`,
`mva_align` `+0x40`, `size_align` `+0x48`, timestamp `+0x60`, task name
`+0x68` (16 bytes), and PID `+0x78`. This layout is consistent with the
0x80-byte allocation and the `mach/pseudo_m4u.h` included by the donor source;
the offsets and stores are Image evidence, while these member names come
from the candidate header. Zero initialization leaves fields such as `prot`,
`seq_id`, and `mapped_kernel_va_for_debug` unset/zero.

The stock path converts the sampled `sched_clock` value to milliseconds,
records `current->group_leader`, calls `__get_task_comm(..., 16, task)` and
stores `task_pid_nr(task)`. It then locks the client mutex, links the record
onto the client's list head at `client+0x28`, unlocks, and calls
`mtk_iommu_trace_log(IOMMU_ALLOC, dma_addr, size, flags | (port << 16))`.
The trace call returns success status 0 from `__pseudo_alloc_mva`. This
matches the donor field assignments and `pseudo_client_add_buf()` order.
The registry is published before this client record, so the previously
documented late-allocation failure window is real in the factory control flow.
No runtime allocation or concurrency failure has been induced; teardown and
client lifetime interactions remain open. No source/build/test/device/flash
operation was performed.

### Virtual-address to SG-table builder

The main mapping helper's `va != 0 && sg_table == NULL` branch calls
`pseudo_get_sg(port, va, size)` at Image offset `0xb0db2c` (VA
`0xffffff8008b8db2c`); the next symbol is `m4u_switch_acp` at `0xb0ed74`.
The exact 1177-line bounded slice is
`pseudo-m4u-get-sg-stock-disassembly-20261203.s`, SHA-256
`daf40e59c8dbc57b4a6ee2d3b9b456c1deaa8c234a95193bb95002a831e62dc2`.
Its argument order is `(portid, va, size)`. The stock body follows the
donor sequence: calculate pages from the low VA bits plus size; allocate an
SG table and physical-address array; call the inlined page-gathering loop
(which calls `m4u_user_v2p` at `0xb15704`); inspect the current VMA under
`mmap_sem` for `VM_PFNMAP`; fill SG entries either with referenced `struct
page`s or raw DMA addresses; substitute a nonzero final DMA address if the
last page is absent; then release the temporary array. Allocation, page
lookup, and validation failures free the SG table and array and return NULL.
This is a broad body-level match to donor `pseudo_get_sg` and its inlined
`m4u_get_pages`. The allocation, cleanup, missing-VMA and final-page error
branches are itemized below; diagnostic-only message parity within the
inlined page-gathering loop is still open.

#### `pseudo_get_sg` allocation and cleanup branches

The branch-level review of the same bounded Image body resolves the main
allocation failures. If the initial zeroed `sg_table` allocation returns
NULL (`0xb0db74` branches to the diagnostic/NULL return at `0xb0dbe0`), no
other object exists to free. If `sg_alloc_table` fails, the Image emits its
error log, calls `kfree(table)` at the resolved target, and returns NULL
without allocating the physical-address array. After SG allocation, failure
of the `vmalloc` for the PA array, a nonpositive result from the inlined
`m4u_get_pages`, or a zero PA for any page except the final entry converges
on the shared cleanup at `0xb0e6ec`: call `sg_free_table(table)`, then
`kfree(table)`, and call `vfree(pPhys)` only when the saved PA-array pointer
is non-NULL. The three cleanup call targets resolve in the exact factory
KALLSYMS as `sg_free_table` (`0xffffff80086521fc`), `kfree`
(`0xffffff80083eee54`) and `vfree` (`0xffffff80083dfa74`). The NULL return
epilogue is at `0xb0e708..0xb0e72c`.

After page gathering, the body acquires `current->mm->mmap_sem`, calls
`find_vma(current->mm, va)`, and releases the semaphore. It selects the
raw-DMA-address path only when a VMA exists and has `VM_PFNMAP`; a missing
VMA selects the `have_page` path and is not rejected at this point. For
non-PFNMAP entries, a zero PA on a non-final page enters common cleanup. The
last-page zero substitution occurs only in the PFNMAP/raw-address path: use
the prior PA plus one page when `i > 0`, or `M4U_PAGE_SIZE` for a one-page
range. A last-page zero with `have_page` instead reaches `phys_to_page(0)`
and `sg_set_page`; the Image has no corresponding sentinel substitution in
that branch. These branch distinctions match the donor statements but had
not been explicit in the earlier broad summary.

This closes the visible allocation/unwind branches and the VMA/last-page
selection for this function. It does not prove that a missing VMA is safe
for the subsequent page conversion, identify runtime callers, or establish
which branch executed during #103. Listing identity remains
`daf40e59c8dbc57b4a6ee2d3b9b456c1deaa8c234a95193bb95002a831e62dc2`.
No source/build/test/device/flash operation was performed.

One stock behavior worth preserving when reconstructing the source is the
loop's virtual-address diagnostic progression. The Image adds the running
page offset to `va` on every iteration (the offset itself increases by 4
KiB each time), matching donor statement `va += i * M4U_PAGE_SIZE`; it is
not recalculated from the original VA. The caller's contract supplies a
page-aligned VA, so the accumulated progression remains page-aligned and
does not change the low-bit validity check, though it changes the VA value
reported for later pages. This observation is static; it does not establish
which mappings are exercised during boot. No source/build/device operation
was performed.

### User-page pinning helpers used by the SG builder

Factory KALLSYMS places `__m4u_get_user_pages` at `0xb0d088` (VA
`0xffffff8008b8d088`), with `m4u_get_user_pages` at `0xb0dae4` and
`pseudo_get_sg` at `0xb0db2c`. The helper listing
`m4u-get-user-pages-stock-disassembly-20261203.s` (SHA-256
`569c842f4eedf28236b0ae015956dfa2433ec4ca3726344fe5e3c17e9e07c4a4`)
ends at the wrapper boundary. It matches donor
`__m4u_get_user_pages(eModuleID, task, mm, start, nr_pages, gup_flags,
pages, vmas)`: reject nonpositive counts with zero; check/log the FOLL_GET
and output-pages mismatch; derive read/write and force permissions; walk
VMAs; reject missing VMAs, the observed all-four-flag predicate, any PFNMAP
VMA, or a VMA with no overlap against the computed permission mask;
then pin each page with `get_user_pages`, fault/retry with
`handle_mm_fault`, update task major/minor fault counters, and return a
partial count or branch-specific errors for faults and signals. Exact Image
call targets resolve `find_extend_vma`,
`get_user_pages`, `handle_mm_fault`, `up_read`, `find_vma`, `vfree`, and
`__put_page`.

#### `__m4u_get_user_pages` validation and fault-loop branches

The bounded Image body confirms `nr_pages <= 0` returns zero. The consistency
check between `pages != NULL` and `FOLL_GET` only emits diagnostics; it does
not reject the call. Permission bits are derived from `FOLL_WRITE` and then
masked by either `VM_READ|VM_WRITE` or `VM_MAYREAD|VM_MAYWRITE` when
`FOLL_FORCE` is set. A non-NULL supplied VMA is reused; otherwise the helper
calls `find_extend_vma(mm, start)` for each next VMA span. Missing VMA,
PFNMAP, the explicit “garbage pages” predicate, or a failed permission
intersection returns the pages already acquired (`i`) when nonzero, and
otherwise `-EFAULT`. The “garbage pages” predicate is specifically
`((~vma->vm_flags) & (VM_IO|VM_PFNMAP|VM_SHARED|VM_WRITE)) == 0`, which
rejects only when all four listed flags are set; VM_IO by itself only emits a
warning. The later PFNMAP test independently rejects any PFNMAP VMA in this
helper.

For each accepted page, the helper checks `fatal_signal_pending(current)`
once before the initial `get_user_pages(start, 1, !!(vma->vm_flags &
VM_WRITE), &page, NULL)` call. A result of 1 stores the page in `pages[i]`
when that array is non-NULL. A NULL page enters the `handle_mm_fault` loop.
`VM_FAULT_OOM` returns partial `i` or `-ENOMEM`; `VM_FAULT_HWPOISON` or
`VM_FAULT_SIGBUS` returns partial `i` or `-EFAULT`. Other
`VM_FAULT_ERROR` bits have no visible early-return branch: the helper updates
major/minor counters, adjusts `FOLL_WRITE` only for `VM_FAULT_WRITE` on a
VMA lacking `VM_WRITE`, and retries GUP. The loop has no explicit retry
limit or repeated fatal-signal check in the inspected body.

The donor's `IS_ERR(page)` / `PTR_ERR(page)` branch does not represent an
effective Image return-code mismatch. The helper initializes its local page
pointer to NULL and calls factory `get_user_pages` at
`0xffffff80083cb7a0` with `pages=&page`. That wrapper calls factory
`__get_user_pages` at `0xffffff80083cbb60`; the exact internal body tests an
error return from `follow_page_mask` before its only store through the output
pages pointer. On that error edge it returns the errno from GUP directly and
leaves `page` unchanged. The helper's `if (ret == 1)` is the only assignment
from that output to its page array, and it does not assign the GUP return
code to `page`. Thus the helper's later `IS_ERR(page)` edge cannot be reached
through this observed GUP implementation; failed GUP leaves NULL and enters
the custom `handle_mm_fault` retry loop instead. The donor expression can be
retained as dead source-level code for parity, with no boot-visible
`PTR_ERR` versus `-EFAULT` difference established. The negative GUP return
itself is ignored by this helper unless it changes the output page pointer.

For errors returned by the helper after earlier pages succeeded, it returns
the partial count. Its `m4u_get_pages` caller releases those acquired
references before translating the short count to `-EFAULT`.

After each successful page, it increments `i`, advances `start` by 4 KiB,
and decrements `nr_pages`. It continues within the current VMA while pages
remain and `start < vm_end`, then repeats VMA lookup for the remaining range.
This closes the visible branch and partial-result behavior for the stock
body; runtime MM fault behavior, branch reachability in #103, and complete
diagnostic-string parity remain open. Evidence is the bounded listing above,
the donor body at `pseudo_m4u_v2.c:759-924`, and the new exact Image listings
`get-user-pages-stock-disassembly-20261203.s` (SHA-256
`0c8d1aa7a5ba122402b110f36b9b16f52cbd047c458974ccc5d003e7e897792c`) and
`__get-user-pages-stock-disassembly-20261203.s` (SHA-256
`dd505c944f1146378e20848825beebe424349b2fb5051d9e667afb2a4b7304e9`). No
runtime failure was induced.

#### Factory diagnostic-string references

The string pointers below were resolved directly from ADRP/ADD pairs in the
bounded Image listing, using Image base `0xffffff8008080000`; addresses in
the first column are call-site blocks in `__m4u_get_user_pages`. This proves
which diagnostics the body can emit, not that any branch occurred during #103.

| Image call site | Factory string | Branch represented |
| --- | --- | --- |
| `0xffffff8008b8d364`; also debug-formatted at `0xffffff8008b8d3a0` | `warning: vma is marked as VM_IO` | VM_IO warning; execution continues |
| `0xffffff8008b8d380`; also debug-formatted at `0xffffff8008b8d3c4` | `For a new vma area from 0x%lx` | VMA extension/lookup path |
| `0xffffff8008b8d5a8` | `vma->vm_flags=0x%x, start=0x%lx, module=%d` | VMA flag diagnostic |
| `0xffffff8008b8d624` | `maybe remap of un-permit vm_flags!` | permission rejection diagnostic |
| `0xffffff8008b8d67c` | `%s err flag, 0x%x,0x%x,0x%lx,%d` | fault-flag diagnostic before retry/return handling |
| `0xffffff8008b8d6ac`, `0xffffff8008b8d918` | `error: !!pages != !!(gup_flags & FOLL_GET),` | pages/FOLL_GET consistency warning; execution continues |
| `0xffffff8008b8d6c8`, `0xffffff8008b8d93c` | `Try to get_user_pages from start vaddr 0x%lx with %d pages` | GUP start diagnostic |
| `0xffffff8008b8d6ec`, `0xffffff8008b8d968` | `gup_flags & FOLL_GET=0x%x` | GUP flag diagnostic |
| `0xffffff8008b8d73c`; also debug-formatted at `0xffffff8008b8d8f8` | `error: vma not find, start=0x%x, module=%d` | no VMA found |
| `0xffffff8008b8d764`, `0xffffff8008b8d990` | `error: no memory,` | OOM fault result |
| `0xffffff8008b8d780`, `0xffffff8008b8d9b4` | `error: invalid va,` | invalid-VA/fault error path |
| `0xffffff8008b8d7a0`, `0xffffff8008b8d7c8`, `0xffffff8008b8d80c`, `0xffffff8008b8d9dc`, `0xffffff8008b8da0c`, `0xffffff8008b8da60` | `addr:0x%lx (%d %d)` | address plus major/minor fault counters; shared format string |
| `0xffffff8008b8d7ec`, `0xffffff8008b8da38` | `error: faulty page is returned,` | error-pointer page diagnostic |
| `0xffffff8008b8d830` | `error: m4u_get_pages: bypass garbage pages!` | all-four-flags predicate rejection |
| `0xffffff8008b8d850`, `0xffffff8008b8dabc` | `err vma permission,0x%x,0x%lx,%d` | permission-intersection rejection |

The listing also references source-name string `__m4u_get_user_pages` at
`0xffffff800989c019` for debug output, and some diagnostics are emitted via
two logging call shapes. This dual shape matches donor candidate
`pseudo_m4u_log.h`'s `_M4ULOG`: it gates on `m4u_log_level`, then selects
`pr_info` or `pr_debug` according to `m4u_log_to_uart`. Factory KALLSYMS names
the globals at `0xffffff8009e842b0` and `0xffffff8009e842b4`; the Image reads
these exact addresses in the helper prologue and uses the corresponding
dynamic-debug byte gates in the alternate call blocks. The Image's embedded
line numbers also match the donor at the inspected VM_IO and new-VMA messages
(813 and 793). This supports the macro expansion/level-gate mapping for this
helper. It does not establish the runtime values of either log global or prove
which logging arm ran on #103. Duplicate copies elsewhere in `.rodata` were
not attributed to this function and are not counted as references. Exact
argument parity for every diagnostic remains open. The `faulty page is
returned` format string is present in a factory branch, but the earlier GUP
output-pointer analysis shows that this particular `IS_ERR(page)` branch is
not reachable through the observed factory `get_user_pages`/
`__get_user_pages` path.

The REA pseudo-code request for this function timed out at the provider/client
deadline (450 seconds) without returning analysis evidence. It was not
repeated; these string associations come from local exact Image disassembly
and embedded Image bytes.

The short public wrapper listing
`m4u-get-user-pages-wrapper-stock-disassembly-20261203.s` has SHA-256
`6c75501e712177a4b80a4f538c7c77b582d48f2dda17ad805624010db23e2448`.
It builds `FOLL_TOUCH`, adds `FOLL_GET` when `pages` is non-NULL,
`FOLL_WRITE` when requested, and `FOLL_FORCE` when requested, then forwards
to the helper. In the inlined `m4u_get_pages` path, the caller drops every
partially pinned page and returns `-EFAULT` when fewer than the requested
pages were obtained; on success it converts page pointers to physical
addresses. These semantics match the donor candidate. Page-fault behavior
is reconstructed statically from Image and source only; it has not been
runtime-exercised on the device. Full log/variant parity for this MM helper
is still open. No source/build/device operation was performed.

### User virtual-to-physical translation helper

The inlined `m4u_get_pages` path calls `m4u_user_v2p(va)`, whose exact
factory body is at `0xb15704` (VA `0xffffff8008b95704`) and ends at
`pseudo_probe` (`0xb159d0`). Listing
`m4u-user-v2p-stock-disassembly-20261203.s` has SHA-256
`4c3b699ac0fdf5df40a6fc1cba9a0dc44eacb965b176c116fe170498f2375f93`.
The single argument is the user VA. The body checks `current` and
`current->mm`, walks PGD/PUD/PMD, maps the PTE, and returns zero if any
level is absent/bad or the PTE is not present. For a present PTE it masks
the descriptor with `PHYS_MASK & PAGE_MASK`, restores the original 4 KiB
page offset, unmaps the PTE, and returns the physical address. This matches
the donor helper at `pseudo_m4u_v2.c:708`; no other direct callees appear in
the bounded body. This closes its visible translation logic, not page-table
mutation races or runtime use. No source/build/device operation was
performed.

### Inlined `m4u_get_pages` policy in `pseudo_get_sg`

`m4u_get_pages` is static and inlined into the bounded `pseudo_get_sg`
Image body. Its donor logic is confirmed by the corresponding stock
instructions and constants: the page count is rounded from `(va low bits +
size)`; requests above `0xc800000` (200 MiB) return `-EFAULT`. For user
addresses (`va < PAGE_OFFSET`), stock first requires a nonzero translation
for the initial VA and a containing VMA. In a `VM_PFNMAP` VMA it checks the
requested end against `vm_end + PAGE_SIZE`, translates each page, and
retries a missing translation through `handle_mm_fault` up to 30 times per
page, yielding with `cond_resched`; more than 20 retries return `-1`. In a
normal user VMA it calls `m4u_get_user_pages`; if pinning is short, it
releases every returned page and reports `-EFAULT`, otherwise it converts
all pinned pages to physical addresses. For the stock ARM64 build, the
kernel-address branch uses `virt_to_phys` on each page; the donor's
non-ARM64 vmalloc-page branch is not part of this Image. The exact
`pseudo_get_sg` listing contains these branches; the logic agrees with the
donor's inlined helper. No source/build/device operation was performed.

### SG-table registry removal

`pseudo_del_sgtable(mva)` at Image offset `0xb10f28` ends at
`pseudo_dealloc_mva` (`0xb1105c`). Its listing
`pseudo-m4u-del-sgtable-stock-disassembly-20261203.s` has SHA-256
`12eb8768a87708d36f42b0dbd6dd8a8c8b3c12425b87c06fb613805cb8f5ad1d`.
It takes the pseudo-SG spinlock with IRQ save, walks the global list for a
record whose MVA matches, unlinks the record, restores the list-poison
links, captures its table, unlocks, frees the record and returns the table.
If no match exists it unlocks and returns NULL. This matches the donor's
`pseudo_del_sgtable`. It explains how deallocation retrieves the SG table
registered by `__pseudo_alloc_mva`; the allocation-side duplicate and late
buffer-allocation failure edges are closed below, while broader allocation
and teardown ownership interactions remain open. No source/build/device
operation was performed.

### Allocation registry duplicate and failure ownership

Follow-up of the complete `__pseudo_alloc_mva` listing closes two previously
open ownership branches. The factory allocates the 0x20-byte SG registry
record, stores the SG-table pointer at record `+0x18` and MVA at `+0x10`, then
scans the global `pseudo_sglist` under its IRQ-safe spinlock. For a new MVA,
the inline list-add sequence at Image offsets `0xb0fd08..0xb0fd14` links the
record at the global head (head VA `0xffffff8009e84498`). For a matching MVA,
the path at `0xb0fcd0..0xb0fce8` observes the existing record's table pointer,
logs the duplicate, and continues without linking the newly allocated record.
This corresponds to the donor helper `pseudo_add_sgtable()` returning the
existing table; its return value is ignored by `__pseudo_alloc_mva`. The new
record has no later free on the normal success path, so a duplicate MVA leaks
that unlinked record. The existing registry entry and its SG table are left
untouched.

After the new-record insertion path, failure to allocate the 0x80-byte client
buffer record reaches the common error return. Calls at `0xb0fb3c`,
`0xb0fb44`, and `0xb0fb4c` resolve by KALLSYMS to `sg_free_table`,
`kfree(table)`, and `kfree(mva_sg)` respectively, before `*retmva` is zeroed
at `0xb0fb54`. The observed cleanup frees an owned local SG table when
`free_table` is true and frees the just-allocated SG record. There is no
unlink/list-delete operation between the insertion and that free. Therefore
this error edge leaves a dangling global-list node (and, for an owned table,
a dangling table pointer as well).
With `M4U_FLAGS_SG_READY`, the caller-owned SG table is not freed, but the
registry node is still freed while linked. The factory behavior is documented
as-is for reconstruction; no speculative fix has been made to the active
source.

This is a static allocation-failure/duplicate-path finding, not evidence that
either condition occurred during boot. The principal SG setup, DMA-map
diagnostics and success record are documented above. Exact cleanup effects
for all remaining early failures, configuration variants and teardown
interactions still require closure. Evidence is the bounded
Image listing cited above plus donor `pseudo_m4u_v2.c` lines 1718-1785 and
`pseudo_add_sgtable()` lines 1257-1273. No source/build/test/device/flash
operation was performed.

### Allocation-to-deallocation ownership cross-check

The exact common deallocator at Image offset `0xb10918` obtains the port
device, page-aligns the MVA, and, when passed an input SG table, first calls
`pseudo_client_find_buf(client, mva, 1)` and then
`pseudo_del_sgtable(aligned_mva)`. The list helper removes a found client
record under `client->dataMutex`; the SG helper separately removes and frees
its registry node under `pseudo_list_lock`. Both removals happen before the
SG mismatch check at `0xb109b0..0xb109d0`, which compares only
`sg_page(stored_table->sgl)` with `sg_page(input_table->sgl)`.

If either the registry table is absent (`0xb109ac` returns NULL) or the first
pages differ, the Image returns `-EINVAL` through `0xb10d4c`. In the mismatch
case the registry node has already been unlinked/freed; the client record has
already been unlinked but is not freed; and the SG table is not DMA-unmapped
or freed. In the missing-table case, the client record is likewise detached
and not freed. These are static failure-path leaks that also prevent a normal
retry through the corresponding lists. They follow directly from the Image
ordering and match the donor `pseudo_client_find_buf(..., del=1)` followed by
the early returns in `__pseudo_dealloc_mva`; no runtime mismatch has been
induced.

On a matching SG page, the common path uses `dma_unmap_sg_attrs` with
`table->orig_nents`, `DMA_BIDIRECTIONAL`, and `DMA_ATTR_SKIP_CPU_SYNC`, then
releases page references only when `BufAddr` is nonzero, below `PAGE_OFFSET`,
and outside `[VMALLOC_START, VMALLOC_END]`. It finally calls `sg_free_table`
and `kfree(table)` unconditionally. Therefore an allocation made with
`M4U_FLAGS_SG_READY` records the caller's original table pointer and the
successful SG deallocation path later frees that table object; this is the
observed factory ownership contract. In the non-SG_READY case, allocation
tracks its private copied table, and deallocation frees that private copy.

For the VA-only wrapper (`sg_table == NULL`), the wrapper has already removed
the client record before calling the common helper. It frees the detached
record only when common deallocation succeeds; any missing-device/table or
other error returns with the record detached and allocated. This matches the
Image wrapper at `0xb1105c..0xb11118` and the source's success-only
`pseudo_free_buf_info`. Combined with the allocation-side late-failure
dangling registry entry and duplicate-MVA leak documented above, the
map/unmap bookkeeping has several factory failure quirks that a reconstructed
source must reproduce unless a deliberate behavior change is separately
chosen. This section closes these static ownership branches only; client
concurrency, DMA callback behavior and runtime reachability remain open. No
source/build/test/device/flash operation was performed.

The already-reviewed `pseudo_destroy_client` caller adds a further consequence:
it peeks the first client record, drops the mutex, calls `pseudo_dealloc_mva`,
and does not inspect the return before looping. If the common path returns
early because `pseudo_get_larbdev(port)` returned NULL, the wrapper has already
detached that client record, but does not free it; the SG registry and DMA
mapping are still present because the common function returned before
`pseudo_del_sgtable`. The destroy loop can then see an empty client list and
free the client object, leaving the detached buffer record plus the mapping
and SG-table registry state behind. This follows from the bounded destroy,
wrapper and common-deallocator bodies; the condition is static and has not
been induced at runtime.

### Factory pseudo-M4U allocation caller census

An aligned whole-Image scan of AArch64 `BL` encodings targeting factory
`__pseudo_alloc_mva` and `pseudo_alloc_mva_sg` now separates normal API/ION
consumers from test/debug callers. The ten direct calls to the common helper
are one normal `pseudo_alloc_mva_sg` wrapper call, seven calls from named M4U
tests, and two calls from `m4u_debug_set`. The three direct calls to the
wrapper are from `m4u_alloc_mva_sg`, `ion_mm_heap_phys`, and `ion_fb_heap_phys`.
Exact caller PCs, symbol ranges, Image hash and scan limits are in
`early-boot/pseudo-m4u-allocation-direct-caller-census-20261203.md`.

This establishes a factory production consumer path through ION heap physical
operations, but not an allocation during early boot or before the #103 ACM
response. A direct `BL` match cannot prove a conditional call executed, and
does not cover indirect calls. The result narrows which allocator callers are
likely boot-relevant; pseudo-M4U source/build restoration and exact runtime
consumer attribution remain open. Static Image scan only; no source/build/test/
device/flash operation was performed.

The ION consumer bodies have bounded listings and expose a concrete
source-call delta. Factory `ion_mm_heap_phys` (`0xffffff8008e936ec`) and
`ion_fb_heap_phys` (`0xffffff8008e95480`) each pass `(port_info, sg_table)`
directly to `pseudo_alloc_mva_sg` at `0xffffff8008b9069c`; the factory
`m4u_alloc_mva_sg` wrapper at `0xffffff8008b92188` forwards to the pseudo
helper, but whole-Image direct-BL scan found no direct caller of that wrapper.
Stock config selects `MTK_PSEUDO_M4U`, `MTK_IOMMU_V2`, and
`MTK_IOMMU_PGTABLE_EXT=34`, with `MTK_M4U` unset. The MM heap path passes its
per-domain cloned SG table; the framebuffer path passes `buffer->sg_table`.
Both active ION call sites have now been changed to call
`pseudo_alloc_mva_sg` under `CONFIG_MTK_PSEUDO_M4U`, retaining the legacy
wrapper under `CONFIG_MTK_M4U`. The pseudo-M4U declaration/header, provider,
and Kbuild path remain to be restored with the subsystem. Detailed ABI,
listings, hashes and caller census are in
`early-boot/pseudo-m4u-allocation-direct-caller-census-20261203.md`. This
closes the direct target/argument comparison and updates the two call sites;
surrounding ION flow, other configuration branches, build wiring and runtime
caller activity remain open. No build/test was run.
# Follow-up: restore the factory IOMMU low-power compile branch (2026-12-03)

Exact Image evidence now establishes that `MTK_IOMMU_LOW_POWER_SUPPORT` must
be enabled for `mtk_iommu_v2.c`: the Image contains the three named IOMMU
power-gate callbacks, the `mtk_iommu_pg_handle` static record, and the probe
call to `register_pg_callback` at `0xffffff800873a4d8`. The same probe path
calls the power-switch-off helper after registration. The active source wraps
those callbacks and registration/power-off path in
`#ifdef MTK_IOMMU_LOW_POWER_SUPPORT`; its alternate suspend/resume behavior is
selected by `#ifndef MTK_IOMMU_LOW_POWER_SUPPORT`. No Kconfig symbol, source
definition, or IOMMU Makefile flag previously defined this macro in the
active reconstruction. That meant the active candidate would omit the
factory hook registration and use a different suspend/resume path.

Restored the Image-required per-object compile define in
`drivers/iommu/Makefile`:

```make
CFLAGS_mtk_iommu_v2.o += -DMTK_IOMMU_LOW_POWER_SUPPORT
```

This is based on the exact Image's compiled callbacks and guarded registration
call, not the Xiaomi config. It enables the candidate source's low-power
branch; it does not prove all callback bodies match the Image or that the
IOMMU probe branch ran in #103. No build or device action was performed.
