# Stock config to active Kconfig closure review — 2026-12-03

## Scope and inputs

This is a symbol-availability comparison, not proof that the saved config is
the exact config used for the factory Image. Inputs:

- captured stock-config audit: `build/stock-config-audit/.config`, SHA-256
  `cddf37c99e29385c9186e38fc2abf67c157d33f4444f2dc3437f8da58d296a35`;
- active source tree: `sources/linux-4.19.191-stock-reconstruction`;
- the active BL8000 defconfig's resolved Kconfig output:
  `/tmp/bl8000-stock-reconstruction-config-audit/.config`, SHA-256
  `2d494f635c30be3a327a39eb5cc7744515314dbd96592a874c633e0a223b1daf`;
- the captured stock config was re-run through Kconfig after restoring the
  arm64 gzip/LZ4 capability selectors:
  `/tmp/bl8000-stockconfig-remap2/.config`, SHA-256
  `726f7963cf8e60c58b671a74aa67e9815a6343c7d8248041f6ff61a9d140e9ce`.

Only Kconfig resolution was run in temporary output directories. No kernel
compile, boot-image build, test, flash, or phone operation was performed.

## Findings

### Captured stock config remapped through active Kconfig

The saved file has 4,627 symbols; the remapped result has 3,891, with 3,861
symbols shared. Five shared values differ:

- `CONFIG_THERMAL_GOV_STEP_WISE`: `n` → `y`;
- `CONFIG_THERMAL_DEFAULT_GOV_STEP_WISE`: `n` → `y`;
- `CONFIG_KALLSYMS_BASE_RELATIVE`: `n` → `y`;
- `CONFIG_GCC_VERSION`: `100300` → `160201` (generated compiler-version
  metadata, not evidence of the factory Image compiler);
- `CONFIG_DEBUG_FS`: `n` → `y`.

There are 277 stock-enabled symbols that fail to survive the active Kconfig
remap: 246 `y`, 4 module-valued, and 27 numeric/string-valued entries.
Eighteen of these have declarations in the active tree but remain unreachable
in this resolution; all 277 have declarations somewhere in the donor tree.
Representative missing
families include scheduler/uclamp and MediaTek scheduler extensions; arm64
DMA/IOMMU and tagged-address ABI; CPU idle/frequency; inline block encryption
and speculative page fault; Android UID stats/default settings; MediaTek low
power, APUSYS, camera/display/sensors, connectivity, NFC, audio, thermal,
PMIC, UFS and CQDMA; trusted memory/TEE; BinderFS, fs-verity and incremental
filesystem. This is not a list of safe options to force on: each symbol needs
its corresponding implementation, headers, Kconfig/Kbuild and dependencies
restored or an evidence-based reason to omit it.

The row-level symbol/value/declaration inventory is
`stock-config-missing-kconfig-symbols-20261203.tsv`. Donor declarations locate
candidate wiring; they do not establish that the corresponding donor C code
matches the factory Image.

The source remap also enables four entries absent from the saved file:
`ANON_INODES`, `BLK_DEBUG_FS`, `BT_DEBUGFS`, and `MI_DISP_DEBUGFS`.

### Active BL8000 defconfig

The resolved defconfig output contains 2,134 symbols, versus 4,627 in the
saved stock config. Of the shared symbols, 207 values differ; 837 stock-enabled
symbols are not represented in that resolved output, and 15 enabled symbols
appear only in the target output. This is a larger gap because the target
starts from a purpose-written defconfig, not the captured stock `.config`.
These two comparisons answer different questions and must not be conflated.

Resolved target `.config` is outside the source tree in `/tmp`; it confirms
that the current Kconfig accepts the reviewed ARM64 entry/security settings
and bootloader command-line choice. It does not establish factory parity or
close the missing vendor Kconfig/source families.

The Kconfig resolution exposed and corrected a defconfig error: `SND=y` had
been requested without its parent `SOUND=y`, so ALSA was disabled. `SOUND=y`,
`SND=y`, and `SND_SOC=y` now all resolve. It also exposed that arm64 had no
`HAVE_KERNEL_GZIP`/`HAVE_KERNEL_LZ4` selects; these are restored in
`arch/arm64/Kconfig`, and explicit `KERNEL_GZIP=y` resolves. The saved factory config additionally
has `SND_SOC_MEDIATEK=y`, `SND_SOC_MT6877=y`, and
`SND_SOC_MT6877_MT6359=y`; none resolves in the active tree. Its
`sound/soc/mediatek/Kconfig` lacks the MT6877 entries, its Makefile has no
`mt6877/` object selection, and that driver directory is absent. The donor
tree contains those selectors and driver files, but they remain candidate
evidence only until checked against factory Image data/instructions.

## Audit consequence / next work

The boot audit is **not complete**. Work the missing symbols in dependency
clusters, starting with those tied to observed early boot and the required
Android/USB boot path (arm64 platform and DMA/IOMMU, memory/reserved-memory,
clocks/PMIC/thermal, storage/UFS, USB/Type-C, Binder/filesystems, then
remaining device features). For each cluster, recover implementation and
Kconfig/Kbuild wiring from exact Image evidence and the local vendor candidate;
use donor Xiaomi sources only to compare architecture. Re-run the same
config remap after source recovery and record the residual symbol set. Do not
declare completion based on this config comparison alone.

## Current active-defconfig re-resolution after laptop restart (2026-12-03)

The active BL8000 defconfig was freshly resolved from the current
`stock-reconstruction` tree with:

```text
make O=/tmp/bl8000-active-config-audit ARCH=arm64 bl8000_initramfs_defconfig
make O=/tmp/bl8000-active-config-audit ARCH=arm64 olddefconfig
```

Both Kconfig commands exited successfully; no kernel objects or Image were
built. The persisted resolved output is
`active-bl8000-defconfig-resolved-20261203.config` (SHA-256
`621e942327ac2c0b441dbb567281598d9c289ae99bf66a3ce327b7c8b5df93a8`). Its
row-level comparison against the same saved stock-config artifact is
`active-defconfig-vs-stock-config-20261203.tsv` (SHA-256
`52522aa1f91fdf14b4bd5740329d369661cd9423e6b09c4c12cd206db017c5c8`). The
input identities are active defconfig SHA-256
`21872b1094dc5c22b6947a2e1d5b630b89ec813f46df23fa3cd7ad7ad95db7b6` and saved
stock `.config` SHA-256
`cddf37c99e29385c9186e38fc2abf67c157d33f4444f2dc3437f8da58d296a35`.

For this current output, the target has 2,159 symbols / 695 enabled; the
saved stock artifact has 4,627 symbols / 1,631 enabled. Of stock-enabled
symbols, 670 remain enabled in the target, 771 are absent from its resolved
symbol map, and 190 are present but not enabled. The target has 25 enabled
symbols absent or non-enabled in the stock artifact. Across the symbol union,
2,739 values/presence rows differ. This supersedes the earlier *active
defconfig* counts (2,134 symbols, 837 stock-enabled absent, 15 target-only)
for this saved current output; the separate stock-config-through-active-
Kconfig remap counts above are a different measurement and remain unchanged.

The resolved output confirms the required selectors are effective, including
`ARCH_MEDIATEK`, `MACH_MT6877`, watchdog core / boot-enabled / MTK driver,
`USB`, MTU3 dual-role, USB role switch, configfs ACM, extcon MTK USB, TCPC, and
MTK USB Type-C/U3 mux. It also resolves `ARM64_DMA_USE_IOMMU=y`,
`MTK_IOMMU_V2=y`, `MTK_IOMMU_PGTABLE_EXT=34`, `MTK_PSEUDO_M4U=y`, and
`MTK_SMI_EXT=y`, matching those values in the saved stock-config artifact.
This closes only those configuration gates at the current source snapshot.
The large residual source/config gap remains open;
the saved stock `.config` is a runtime capture artifact, not data embedded in
the factory Image and not proof of exact Image build configuration.

### Re-resolution after Android Binder selectors (2026-12-03)

After adding factory-captured `ANDROID_BINDER_IPC=y` and
`ANDROID_BINDER_DEVICES="binder,hwbinder,vndbinder"` to the active defconfig,
the same defconfig/`olddefconfig` Kconfig resolution completed in
`/tmp/bl8000-binder-config-audit`. No kernel objects were compiled. The
persisted resolved config is
`active-bl8000-defconfig-resolved-binder-20261203.config` (SHA-256
`42c0d7835c05a985abfa49345dbcde2cc0a0f7f0e9331e6f2a155c3c682c428f`); the
updated row-wise comparison is
`active-defconfig-vs-stock-config-binder-20261203.tsv` (SHA-256
`4c8b5ac3b689aa9ae9b82ec49b6bb733f757cb84885645c71c01c37b57feadb1`). The
input defconfig SHA-256 is `65c41aae8f44d523b9e5e6b6eaed46ea48084024955bbcec21c93a434efd068f`;
the captured stock config remains `cddf37c99e29385c9186e38fc2abf67c157d33f4444f2dc3437f8da58d296a35`.

Current resolved target: 2,161 symbols / 696 enabled. Captured stock config:
4,627 symbols / 1,631 enabled. Of stock-enabled symbols, 671 remain enabled,
771 are absent from the target symbol map, and 189 are present but not `y`;
the target has 25 enabled symbols that are absent or not enabled in the saved
stock config. Across the union, 2,736 values/presence rows differ. This
supersedes the earlier current-target counts above, which predate the Binder
selector change; the separate stock-config-through-active-Kconfig remap
counts are unchanged. It verifies Kconfig selection only, not Binder body
parity or factory Image config identity.

## Stock Android storage/filesystem boot gate (2026-12-04)

The missing filesystem/storage selectors are required for the stated
stock-like Android boot target, even though they are not required by the
separate Alpine initramfs-only experiment. The retained factory runtime mount
table mounts `/` and `/vendor` as ext4 and `/data` as f2fs; fastboot reports
the userdata partition type as f2fs. The same-capture `ro.boot.boot_devices`
property identifies the platform UFS host (`11270000.ufshci`), and the
captured stock config enables the MediaTek UFS host/PHY, block inline crypto,
device-mapper verity/crypt, ext4, f2fs and filesystem encryption selectors.
Evidence hashes: `mounts.txt` `4917db1cccab61010495d1a0ee0698381338be50aa51014b32092aee596fae67`,
`fastboot-getvar-all.txt` `8405d31227d356d9a7fe4951aacc7739bb3ec0b0bca72c6add58f540fdca1ad4`,
`getprop.txt` `f20a2dfaa64d3f0c749a890bf51f6ec6f7c6b272f39e2984388a612fbd322faf`,
and stock `.config` `cddf37c99e29385c9186e38fc2abf67c157d33f4444f2dc3437f8da58d296a35`.

The active primary tree currently has only the generic UFS core: it lacks the
MediaTek host driver files `drivers/scsi/ufs/ufs-mediatek.c` and
`ufs-mediatek-dbg.c`, `PHY_MTK_UFS` and its `phy-mtk-ufs.c`, as well as the
MediaTek UFS Kconfig/Makefile wiring. It also lacks the BL8000 block-inline
crypto implementation (`block/blk-crypto*.c`, `include/linux/blk-crypto.h`)
visible in the same-version local BL8000 source tree. The active resolved
defconfig correspondingly omits SCSI UFS, block inline encryption, DM verity
/ crypt, ext4, f2fs and filesystem-encryption selections. This means that the
current reconstruction cannot establish the factory Android storage path;
successful Alpine initramfs execution does not close it.

Next source-recovery pass: use `sources/bl8000-linux-4.19` as the device-
specific candidate (it is also 4.19.191), map its selected UFS/crypto/filesystem
objects to exact factory Image symbols, initcall descriptors, callsites and
register/control-flow spans, then restore matching sources and config wiring
in `stock-reconstruction`. Do not infer parity from same-version provenance
alone; Xiaomi remains architecture reference only. No source/config/build or
device change was made in this finding.

### UFS Image/source checkpoint (2026-12-04)

The saved stock config additionally selects `SCSI_UFS_FEATURE`, `SCSI_UFS_HPB`,
`SCSI_UFS_TW`, `SCSI_SKHPB`, `SCSI_UFS_CRYPTO`, and `MTK_UFS_BLOCK_IO_LOG`.
The local BL8000 candidate contains corresponding `ufsfeature`, `ufshpb`,
`ufstw`, `ufshpb_skh`, `ufshcd-crypto`, and `ufs-mtk-block` sources; none of
those MTK UFS-specific integrations is present in the primary UFS directory.
It also contains `block/blk-crypto*.c` and the crypto header missing from the
primary tree. This narrows the source-closure inventory beyond generic UFS
host/PHY support.

Exact Image checks now establish a bounded candidate match: factory
`ufs_mtk_probe` gates on `ufs_mtk_get_boot_type()==2`; its MT6877 host config
data is exactly quirk mask `0x5` (bits 0 and 2), matching the candidate's
`CONFIG_MACH_MT6877` initializer; factory `ufs_mtk_init`'s optional-PHY
`-ENODEV` path matches candidate logic; and PHY probe call order/clock names
match. This is not full parity proof for the UFS candidate. Exact ranges,
listing hashes, and remaining full-driver/crypto comparisons are tracked in
`ufs-mtk-probe-image-source-closure-20261204.md`. No source import, build, test,
device operation, or flash was performed.

### Generic UFS core coupling found (2026-12-04)

Do not add only `ufs-mediatek.c` to the primary tree: the local BL8000 candidate
changes generic core interfaces and request paths that its vendor features
need. `ufshcd.c` differs (active SHA-256
`d3c1ca8476cf0df645bf066c959fc0f43a70521fef0e97342b89f5e45353aaf4`, candidate
`538234f822c68f079277fc7842fcbae325dabcec763a817fce0d94caf7b2f32d`; 8,220
versus 9,435 lines), and `ufshcd.h` differs (active SHA-256
`071f0c5fef7c7b43e65549c256894122e105b729685fa15f2984a4f93f990b16`, candidate
`ed72e0bb13957cd35f543653a236dfb2b4a6527f0610c4c4927fcca7622dc41c`; 1,051
versus 1,357 lines). Candidate diffs add crypto keyslot state and vops, HPB/TW
request hooks, SKHPB state, plus platform and UFS data structure changes.
Factory Image KALLSYMS includes the matching `ufshcd_crypto_*`, `ufsf_hpb_*`,
`ufsf_tw_*`, and `skhpb_*` function families; exact addresses are captured in
`ufs-stock-feature-kallsyms-20261204.txt` (SHA-256
`3306b78a393c4f361f265a26cd2d30d39129a529e1fafd94da934eec40a43d2c`).

This establishes that generic-core recovery is required alongside the MTK
host file, but does not establish that every donor hunk matches factory Image.
Next source pass must map feature call sites and data layouts from Image before
selectively porting candidate changes; whole-file replacement would import
unverified code and conflict with primary-tree adaptations. No active kernel
source was changed in this checkpoint.

### Superseding storage-tree/config inventory (2026-12-05)

The Dec 3 inventory above is historical and must not be used as the current
primary-tree state. Subsequent work restored the selected UFS/MTK host, PHY,
HPB/TW/SKHPB/crypto paths and block inline-crypto source set in
`sources/linux-4.19.191-stock-reconstruction`, then updated the target
defconfig. Exact-config Kconfig resolution now enables the audited storage
selectors (`SCSI_UFS_MTK`, UFS features/HPB/TW/SKHPB/crypto, MTK UFS PHY,
block crypto, DM crypt/verity/FEC, ext4, f2fs and filesystem encryption);
the resolved review config SHA-256 is
`3b977a4ade8ee8ff085008b9625479fa685fe17d776fd9df810fee5ba19f47a6`.
See the Dec 5 UFS source closure reports and `SESSION_CONTEXT.md` for exact
paths and evidence. The old 277-symbol remap counts were produced before these
tree/config mutations; they are not current counts. The whole captured-stock
config remap must be rerun before reporting a current missing-symbol total.
This closes the listed storage-selector/config gap only; source-to-Image
parity, transitive dependency closure, broader remap gaps, build and boot
audit remain open. No kernel compilation, test, flash or device operation.
