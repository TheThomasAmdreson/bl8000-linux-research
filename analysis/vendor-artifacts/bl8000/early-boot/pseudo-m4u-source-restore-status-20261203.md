# Pseudo-M4U / SMI source restoration status — 2026-12-03

## Factory selection and active-tree wiring

The retained factory `.config` selects `CONFIG_MTK_PLATFORM="mt6853"`,
`CONFIG_MACH_MT6877=y`, `CONFIG_MTK_IOMMU_V2=y`,
`CONFIG_MTK_IOMMU_PGTABLE_EXT=34`, `CONFIG_MTK_SMI_EXT=y`, and
`CONFIG_MTK_PSEUDO_M4U=y`. Active reconstruction now declares the donor
`MTK_SMI_EXT` and `MTK_PSEUDO_M4U` Kconfig options, sources their Kconfig
fragments, adds `smi/` and `pseudo_m4u/` object directories, and selects both
options in `bl8000_initramfs_defconfig`. `MTK_PSEUDO_M4U` retains the candidate
dependency `IOMMU_API && !MTK_M4U`; the existing active `MTK_IOMMU_V2` Kconfig
selects `IOMMU_API`.

For `CONFIG_MTK_PLATFORM="mt6853"` plus `CONFIG_MACH_MT6877=y`, the candidate
pseudo-M4U Kbuild chooses `pseudo_m4u_v2.o` and `pseudo_m4u_debug.o`. The
selected MT6853 platform wrappers redirect `pseudo_m4u.h`, `mt_iommu.h`,
`mt_iommu_plat.h`, `mt_iommu_port.h`, and `pseudo_m4u_plat.h` to the MT6877
versions. The SMI Makefile independently selects the `mt6877` platform
directory from `CONFIG_MACH_MT6877`, while `CONFIG_MTK_PLATFORM="mt6853"`
selects the MMDVFS PM-QoS implementation. These selector paths agree with the
factory config and the already-observed 21 primary plus six fake LARB layout.

## Imported source scope

The following candidate subtrees were copied into the active reconstruction:

| Active path | Candidate source | Current evidence status |
| --- | --- | --- |
| `drivers/misc/mediatek/pseudo_m4u/` | Xiaomi `ruby-s-oss`, byte-identical at the whole-directory level | Only the functions listed below have bounded Image review; this is not BL8000 source provenance |
| `drivers/misc/mediatek/smi/` | Xiaomi `ruby-s-oss`, byte-identical at the whole-directory level | Init/clock/bus helpers are reviewed, rest remains cross-device comparison code |
| `drivers/misc/mediatek/mmdvfs/` | Xiaomi `ruby-s-oss`, byte-identical at the whole-directory level | Source and selected PM-QoS object are not yet Image-audited |
| `drivers/misc/mediatek/cmdq/` | Xiaomi `ruby-s-oss`, byte-identical at the whole-directory level | Provides stock-config-selected `MTK_CMDQ`/`MTK_CMDQ_MBOX_EXT` scaffolding and SMI's `cmdq-util.h`; no whole-CMDQ parity claim |
| `drivers/misc/mediatek/mdp/` | Xiaomi `ruby-s-oss`, byte-identical at the whole-directory level | Restores the source path for Image-bounded `cmdq_init`/`cmdq_core_late_init` initcalls; remaining MDP source is unverified |
| `drivers/misc/mediatek/mmp/` | Xiaomi `ruby-s-oss`, byte-identical at the whole-directory level | Provides stock-config-selected `MMPROFILE` scaffolding required by imported IOMMU extension; full Image parity remains open |
| `drivers/iommu/mtk_iommu_v2.c`, `mtk_iommu_ext.c` | Xiaomi `ruby-s-oss`; active `mtk_iommu.h` is separately Image-derived | Provider Kbuild is restored; several provider paths are Image-bounded, but imported bodies and header/source agreement are not fully audited |
| selected MT6853/MT6877 `mach` headers and MT6877 DT binding | Xiaomi `ruby-s-oss`, with the direct `pseudo_alloc_mva_sg` prototype added from Image ABI | Structure offsets, FIX_MVA/SG_READY bits, LARB bounds/stride and ION's UNKNOWN/GPU constants are Image-checked; the rest is cross-device comparison code |
| `drivers/iommu/mtk_iommu_ext.h` | Xiaomi `ruby-s-oss` | Declaration/header only; full API and macro parity is open |

The project README states that `sources/bl8000-linux-4.19` was
misidentified as a BL8000 source tree and actually starts from Xiaomi
`ruby-s-oss` commit `914ba8403bb3a957ed37b99dcecdbafce9d16121`. Independent
`diff -qr` checks confirm that its pseudo-M4U, SMI, MMDVFS, CMDQ, MDP, and
MMP directories match `sources/xiaomi-kernel-ruby`; the imported IOMMU v2/ext
files and selected platform headers also compare byte-for-byte. This proves
cross-tree provenance only, not factory-Image equivalence. Treat the imported
code strictly as a comparison scaffold unless a function/ABI/layout is
separately bounded against the factory Image.

Image-reviewed functions include pseudo-M4U `mtk_pseudo_init`, `pseudo_probe`,
`pseudo_port_probe`, `pseudo_remove`, client create/get/put/destroy,
`pseudo_get_larbdev`, SG allocation/deallocation helpers and LARB clock
wrappers; SMI `mtk_smi_init`, first-get readiness, bus clock wrappers and
`mtk_smi_clk_enable/disable`. The exact function evidence and limitations are
indexed in `boot-audit-status-20261130.md` and
`arm64-dma-iommu-source-gap-review-20261203.md`. These bounded comparisons do
not cover every call, unwind, static table, CFI edge, or runtime branch in the
imported source trees.

## Remaining dependency and parity gaps

The SMI_EXT Makefile still references optional platform-specific EMI,
EMI-BWL, and DRAMC include directories that are absent from the active tree.
However, stock config selects `MEDIATEK_EMI=y`, and active generic
`include/memory/mediatek/emi.h` and `dramc.h` files exist; these satisfy the
unconditional selected `<memory/mediatek/...>` includes seen in SMI/MMDVFS.
`emi_mbw.h` is guarded by `MTK_EMI_BWL`, which is not selected in the captured
stock config. This narrows the issue to conditional/platform-specific closure
and exact include selection; the absent `-I` paths are not by themselves
proof of a compile blocker. The stock `MMPROFILE=y` path is now wired to the
imported Xiaomi comparison `mmp/` tree because `mtk_iommu_ext.c`
unconditionally includes `<mmprofile.h>`. Its implementation/API parity
remains unaudited. The Xiaomi comparison CMDQ subtree, including
`mailbox/cmdq-util.h`, is now imported and wired; the active
defconfig sets factory `CONFIG_MTK_CMDQ=y`, `CONFIG_MTK_CMDQ_MBOX_EXT=y`, and
`CONFIG_MTK_CMDQ_MBOX=y`. Factory KALLSYMS independently confirms CMDQ is part
of the image: level-3 initcalls include `cmdq_sec_init` and `cmdq_drv_init`,
level 4 includes `cmdq_init`, level 6 includes `cmdq_bwmon_drv_init`, and
level 7 includes `cmdq_sec_late_init`, `cmdq_util_init`, and
`cmdq_core_late_init`. The exact table entries are in
`vendor-kallsyms-early-arch-20261130.txt` (offsets `0x01cb8348`,
`0x01cb8360`, `0x01cb8508`, `0x01cb8fa8`, `0x01cb9dc8`, `0x01cb9dd0`,
`0x01cb9de0`). `smi_drv.c` includes `<cmdq-util.h>` and calls
`cmdq_util_msg()` under `CONFIG_MTK_CMDQ_MBOX_EXT`; the Xiaomi comparison tree
contains the matching mailbox header and implementation. This establishes a
real source/config dependency. The active generic
`drivers/mailbox/mtk-cmdq-mailbox.c` has since been replaced by the Xiaomi
comparison source: exact factory initcall descriptor level/name/line and
bounded `cmdq_drv_init` body agree with that source. The separate CMDQ MDP
initcall path is also resolved: factory level-4 `cmdq_init` line 1452 maps to
`mdp/mdp_driver.c:1452`, and level-7 `cmdq_core_late_init` maps to the MDP
helper. The factory config reaches `mdp/` through `MTK_CMDQ=y`, with the
relevant objects selected by `MTK_CMDQ_MBOX_EXT=y`; `MTK_CMDQ_V3` and
`MTK_FB` are not needed for these initcalls. Bounded Image bodies and active
MDP source integration are documented in
`cmdq-mdp-initcalls-image-review-20261203.md`. This is still not full-file
equivalence. The full MMDVFS
and SMI_EXT control/data paths, all 193 port IDs, pseudo-M4U test and debug
paths, error unwinds, and complete Kconfig dependency closure remain open.
Do not claim this import builds or is behaviorally equivalent.

The CMDQ initcall path is now resolved without selecting v3 or framebuffer
code: the factory descriptors' source line 1452 and level 4 match the MDP
`cmdq_init`, while the level-7 `cmdq_core_late_init` body matches the MDP
helper's conditional logging path. The MDP subtree is now staged in active
reconstruction and selected under `MTK_CMDQ`. The helper line marker differs
by 34 lines from the Xiaomi comparison source, and full MDP/CMDQ object,
callback and device-path parity remains open. Descriptor evidence:
`initcall-descriptor-callbacks-20261201.md`; detailed bounded source map:
`cmdq-mdp-initcalls-image-review-20261203.md`.

No build, test, device operation, or flash was performed; the boot-audit gate
remains open.
