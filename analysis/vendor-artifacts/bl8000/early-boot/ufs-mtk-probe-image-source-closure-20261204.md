# BL8000 factory UFS probe Image/source cross-check — 2026-12-04

## Scope and authority

This is a bounded static reconstruction of the factory UFS PHY/host init
wrappers and probe entry points. The authority is
`analysis/vendor-artifacts/bl8000/vendor-4.19.Image` (SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`). The
BL8000 4.19.191 tree under `sources/bl8000-linux-4.19` is a candidate for
comparison, not ground truth. No build, test, device access, or flash was done.

The seven reproducible bounded listings are saved beside this file:

| Factory function | VA / Image offset | Range | Listing SHA-256 |
|---|---|---|---|
| `ufs_mtk_phy_probe` | `0xffffff80080bc00c` / `0x3c00c` | `0x170` | `139a98487da76414851a8812e9a588ae6d24368709a3243f0695ae9461433583` |
| `ufs_mtk_probe` | `0xffffff8008c5258c` / `0xbd258c` | `0x60` | `932bfb03532709765b24710a7a9bbc729e73ab81caf51bcb6d914ff8721174e3` |
| `ufs_mtk_phy_driver_init` | `0xffffff8009c23c24` / `0x1ba3c24` | `0x20` | `610c0c223bcc45919d24b66ad4ea50d603c4f27bcb00761bb1f1a9c2b6a0238f` |
| `ufs_mtk_pltform_init` | `0xffffff8009c78ab0` / `0x1bf8ab0` | `0x20` | `a33fc2791a78593292a41c0594f1010f3ce73febe094e233ac134d665d5e6380` |
| `ufs_mtk_init` | `0xffffff8008c5262c` / `0xbd262c` | `0x4dc` | `ac862449f3e1849a8ef945f9b5b10c143f561482587f55367aef6d58d1bbd561` |
| `ufs_mtk_get_boot_type` | `0xffffff8008c522b8` / `0xbd22b8` | `0xb8` | `b05d4e76caac98706154350fb9cd393877cc1e9d51d8304adb869813813a7e07` |
| `ufshcd_pltfrm_init` | `0xffffff8008c50708` / `0xbd0708` | `0x500` | `456669d427a0bd027e4feb511fc124cc2bba5c7d2962eec506ab030b1a614549` |

These offsets follow the project KALLSYMS mapping. Factory initcall descriptors
already record level-6 PHY init at `0x01cb8cb0`, host init at `0x01cb9310`, and
UFS debug init at `0x01cb9318`; see
`initcall-descriptor-callbacks-20261201.md`.

## Image-derived behavior

### PHY probe

At `0x80bc00c`, AArch64 ABI register `x0` is the `platform_device *`; the
function takes `&pdev->dev` (`x0 + 0x10`) and allocates a 32-byte zeroed
private object with GFP flags `0x006080c0`. Null returns `-ENOMEM`. It requests
resource 0 of type `IORESOURCE_MEM` (`0x200`), maps it with
`devm_ioremap_resource`, and propagates mapping errors. It obtains clocks
named `unipro` and `mp` respectively, stores them at private-object offsets
`+0x18` and `+0x10`, logs and
clears an optional/error clock result while continuing. It then calls
`devm_phy_create(dev, NULL, &ufs_mtk_phy_ops)`, returns its error on failure,
stores the private object in the generic PHY's driver-data slot at `+0xb8`,
and calls `__devm_of_phy_provider_register(dev, NULL, of_phy_simple_xlate)`.
Provider registration failure is logged; the return is `PTR_ERR_OR_ZERO`.
The exact function and branch instructions are in
`ufs-mtk-phy-probe-stock-disassembly-20261204.s`.

Candidate sources used for this comparison:
`drivers/scsi/ufs/ufs-mediatek.c` SHA-256
`12849807bdc6a3b034a791cf22397c93e129969129bbcf035a195fbec9be52b5` and
`drivers/phy/mediatek/phy-mtk-ufs.c` SHA-256
`556f17feef6626275b444b06782d30e93630d03e8863e2812431991ad01fdc53` in
`sources/bl8000-linux-4.19`.

Candidate `sources/bl8000-linux-4.19/drivers/phy/mediatek/phy-mtk-ufs.c`
contains the same high-level allocation/resource/map/clock/PHY/provider flow
and the same provider xlate. Image strings and call arguments confirm the
candidate's `unipro`/`mp` names and order; the probe also calls
`ufs_mtk_phy_clk_init` before PHY creation. This is promising structural
agreement, but does not yet prove private layout, PHY operation bodies, or
compiler-level parity. There is a concrete OF-bind discrepancy: the factory
Image string table at `0x1955aa0` contains `mediatek,mt8183-ufsphy`, matching
the candidate PHY driver's OF table, while both the official base+overlay FDT
(`lk-main-dtb-overlay0-20261130.fdt`, SHA
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`) and the
separate stock live FDT (`diagnostics/hardware/device-tree-live.dtb`, SHA
`44f29a20fca188932955bf6db6ec6699462e32cd5aaf40ea0cc809b2f254d854`) report
`mediatek,ufs_mphy` for `/ufs_mphy@11fa0000`. The captured strings search found
no `mediatek,ufs_mphy` string in Image. Image driver object at file offset
`0x1d05b58` points at match table `0x1955a60`; the string bytes begin at
`0x1955aa0`, the `compatible` member at table offset `+0x40`. The official
base+overlay UFS host node has no `phys` property, so the saved FDT contains no
standard phandle link from host to this PHY node; the separate stock live FDT
likewise has no host `phys` property. Factory `ufs_mtk_init` (VA
`0xffffff8008c5262c`) calls `devm_of_phy_get_by_index(dev, dev->of_node, 0)`.
Its exact CFG tolerates `-ENODEV` by logging “ufs mphy is no dev”, clearing
the pointer and continuing; it logs `-EPROBE_DEFER` and propagates it, as it
does other non-`-ENODEV` errors. Candidate `ufs_mtk_bind_mphy()` has the same
policy and call. Thus the compatible mismatch is real for binding the
standalone PHY node, but its absent host phandle plus the factory's optional
`-ENODEV` branch show it is not a blocker for host initialization when the
saved FDT is passed unchanged. Whether LK changes the node on the actual
handoff remains open. Do not transplant the candidate over the primary tree's
existing MediaTek T-PHY implementation.

### Host probe

At `0x8c5258c`, `x0` is retained as the platform device. The wrapper calls
`ufs_mtk_get_boot_type()` and proceeds only when the result is `2`; all other
values return `-ENODEV` (`-19`). For type 2 it calls
`ufshcd_pltfrm_init(pdev, <factory data pointer>)`; nonzero status is logged
using the device at `pdev + 0x10`, then returned unchanged. The candidate
`ufs-mediatek.c` has the same apparent decision and generic-init structure;
the numeric mapping of `BOOTDEV_UFS` and the pointed-to factory data/vops
object still require direct object/string/rodata cross-reference.

The helper is now decoded too: `ufs_mtk_get_boot_type(void)` reads the
`atag,boot` property below `/chosen` into a stack tag buffer and reads
`boottype` at tag offset `+0x0c`. Values 0–2 pass through; values above 2 are
normalized to 1 (`BOOTDEV_SDMMC`). Missing `/chosen` or missing `atag,boot`
returns the initialized default 2. The candidate header defines
`BOOTDEV_UFS` as 2 and its function has the same fallback/clamp behavior, so
the probe's `== 2` gate is confirmed as “only UFS boot” by exact Image code,
not inferred from the function name.

#### Superseding host-probe gate note — 2026-12-05

The earlier two-sentence uncertainty above about the numeric boot-type mapping
and factory data pointer is stale. The decoded helper and object cross-check
resolve the gate: `BOOTDEV_UFS == 2`; missing `/chosen` or missing
`atag,boot` returns the helper's initialized default 2; `boottype` 0, 1, 2
passes through, and values greater than 2 are normalized to 1 (SDMMC). The
factory probe accepts only value 2 and returns `-ENODEV` before generic UFS
init for all others. On accepted UFS boot it passes the factory MTK vops/data
object to `ufshcd_pltfrm_init()`, logs nonzero errors, and returns the same
error. Active `ufs_mtk_get_boot_type()` / `ufs_mtk_probe()` implements the same
mapping and return policy. This closes the boot-type gate source slice; it
does not prove the actual value in attempt #103's final handoff FDT.

### Driver registration wrappers

The level-6 PHY and host init wrappers each form a pointer to a static driver
object, pass null owner, and call `__platform_driver_register` at Image offset
`0x89768`; the host wrapper has a separate `ufsdbg_init` returning zero.
The host driver's registered object is at VA `0xffffff8009e92118` / Image
offset `0x1e12118`. Its first callbacks are CFI entries for
`ufs_mtk_probe` (`0xffffff800926f5e4`), `ufs_mtk_remove`
(`0xffffff800926f620`), and `ufshcd_pltfrm_shutdown`
(`0xffffff80092687bc`). Its `name` pointer at object `+0x28` resolves to
`ufshcd-mtk`; `of_match_table` at `+0x50` points to `ufs_mtk_of_match`
(`0xffffff8009b0dbe8`), and PM ops at `+0x98` point to
`ufs_mtk_pm_ops` (`0xffffff8009b0dd78`). These agree with the candidate's
`ufs_mtk_pltform` initializer. The final post-LK FDT and exact runtime probe
binding remain unobserved.

The factory `ufshcd_pltfrm_init(pdev, vops)` wrapper is separately disassembled
at `0xbd0708..0xbd0c08`. Its bounded call flow matches the candidate's
`ufshcd-pltfrm.c`: obtain/map resource 0, obtain platform IRQ 0, allocate the
HBA, set variant ops, parse clocks and regulators, initialize lane counts,
call `ufshcd_init(hba, mmio_base, irq)`, then set platform drvdata and enable
runtime PM. Error branches unwind the HBA on later failures and propagate the
error. This directly links the tiny MTK probe wrapper to the generic-core
initialization path whose supporting structures differ substantially in the
candidate. It does not by itself close every generic UFS function's parity.

### Host variant init / optional PHY branch

The 0x4dc-byte `ufs_mtk_init` body is saved in
`ufs-mtk-init-stock-disassembly-20261204.s`. It allocates a 536-byte zeroed
host-private object, attaches it as the HBA variant, finds the host OF match,
and calls `devm_of_phy_get_by_index(dev, dev->of_node, 0)`. If the call returns
`-ENODEV` (`-19`), the function logs the “ufs mphy is no dev” path, clears
host `mphy`, and continues. If it returns `-EPROBE_DEFER` (`-517`) or another
error, the function logs, clears the HBA variant and propagates the error.
On success it keeps the PHY pointer. This matches the policy and call in the
candidate `ufs_mtk_bind_mphy()`; the saved factory host FDT's missing `phys`
therefore selects an explicitly supported no-PHY branch, assuming no later
LK property mutation.

The factory host node does match `mediatek,mt8183-ufshci`; Image string bytes
for that compatible are at `0x1a8dc28`, and KALLSYMS places
`ufs_mtk_of_match` at VA `0xffffff8009b0dbe8` / Image offset `0x1a8dbe8`.
The table data pointer at Image offset `0x1a8dca8` resolves to
`0xffffff8009b0de30` (`ufs_mtk_mt8183_cfg`); its first u32 is `0x5`. Candidate
header defines quirk bits 0 (`BROKEN_AUTO_HIBERN8`) and 2 (`UFS_VCC_ALWAYS_ON`),
and its `CONFIG_MACH_MT6877` branch sets exactly those bits (`1 | 4 = 5`).
This is a strong Image-to-source match for the MT6877 build configuration,
not merely a Xiaomi/MT8183 architecture analogy.

### PHY power callback disassembly and reconstruction

The bounded listing `ufs-mtk-phy-power-stock-disassembly-20261204.s` covers
factory `ufs_mtk_phy_power_on` (`0x3c17c..0x3c474`) and
`ufs_mtk_phy_power_off` (`0x3c474..0x3c6fc`); SHA-256
`d561c35ca6db8fa5b0fd8ae14c8e0ec981c8f995f58aff980471b9934e2be407`.
KALLSYMS resolves the clock calls to `clk_prepare` (`0x630eb4`),
`clk_enable` (`0x6310c0`), `clk_disable` (`0x630fb0`) and `clk_unprepare`
(`0x630dc0`). The `power_on` body reads the generic PHY drvdata at `+0xb8`,
then private members `unipro_clk` at `+0x18` and `mp_clk` at `+0x10`.
For each non-NULL clock it calls prepare then enable. An `mp` failure
unwinds `unipro` with disable then unprepare; a `unipro` failure returns
without touching `mp`. Once both succeed, it performs the active register
sequence and returns zero.

Decoded factory `set_active` register order agrees with candidate
`phy-mtk-ufs.c`: at `MP_GLB_DIG_8C` set PLL power bit 11, clear forced-power
bit 10, clear PLL isolation bit 9, clear forced-isolation bit 8; at
`MP_LN_RX_44` set CDR power bit 18, clear forced-power bit 17, clear CDR
isolation bit 20, clear forced-isolation bit 19; at `MP_LN_DIG_RX_AC` set
RX SQ bit 1 then clear force bit 0; after a one-microsecond delay clear
`FSM_DIFZ_FRC` bit 18 at `MP_LN_DIG_RX_9C`. The call at Image offset
`0x11a501c` resolves to `__const_udelay`; argument `0x10c7` is the ARM64
constant-delay expansion used by `udelay(1)` here.

Factory `power_off` first sets DIFZ force, then forces RX SQ and clears its
active bit, forces CDR isolation, forces CDR power and clears active power,
then forces PLL isolation and PLL power while clearing their active bits.
It then disables/unprepares `unipro` and `mp` in that order and returns zero.
This matches candidate `ufs_mtk_phy_set_deep_hibern()` and
`ufs_mtk_phy_power_off()` operation-for-operation, including register offsets
and masks. Together with the previously recorded probe flow and private
layout, this closes the bounded static comparison for the candidate PHY
probe, clock setup, power-on and power-off bodies. It does not establish
compiler-level parity or that this standalone PHY actually binds at runtime;
the saved host FDT has no `phys` property and its PHY compatible differs from
the Image's standalone PHY match string.

The candidate file was copied into the active reconstruction at
`sources/linux-4.19.191-stock-reconstruction/drivers/phy/mediatek/phy-mtk-ufs.c`
as reconstructed source based on this comparison. Restored its
`PHY_MTK_UFS` Kconfig entry and `phy-mtk-ufs.o` Makefile entry in the active
tree, preserving the candidate dependency `ARCH_MEDIATEK && OF` and
`GENERIC_PHY` selection. The parent PHY Makefile already includes the
MediaTek directory under `ARCH_MEDIATEK`. The captured factory config enables
`PHY_MTK_UFS`; the saved active resolved config predates this Kconfig addition
and does not contain the symbol. Kconfig resolution has not been rerun, so the
active reconstructed config state remains unverified. The source copy's SHA-256 is
`556f17feef6626275b444b06782d30e93630d03e8863e2812431991ad01fdc53`.

### Active-tree platform glue recheck

The primary reconstruction already contains generic
`drivers/scsi/ufs/ufshcd-pltfrm.c`; its `ufshcd_pltfrm_init()` follows the
same Image-confirmed sequence as the candidate: resource map, IRQ, HBA
allocation, variant ops assignment, clocks/regulators, lane defaults,
`ufshcd_init()`, drvdata and runtime PM, with HBA unwind on parse/init errors.
The active function differs in diagnostic text and has a non-const vops
parameter in its local API; these do not change the observed call sequence.
The saved factory listing is `ufshcd-pltfrm-init-stock-disassembly-20261204.s`
(`0xbd0708..0xbd0c08`), SHA-256
`456669d427a0bd027e4feb511fc124cc2bba5c7d2962eec506ab030b1a614549`.
This wrapper does not need replacement. The MTK host driver was absent in the
primary-tree inventory and has now been imported from the BL8000 candidate;
its full callbacks and generic-core differences reached after `ufshcd_init()`
remain under audit.

### Primary-tree UFS source gap inventory

Direct candidate-vs-primary directory inventory shows these candidate files
are absent from the active tree: `ufs-mediatek.c/.h`,
`ufs-mediatek-dbg.c/.h`, `ufs-mtk-block.c/.h`, `ufshcd-crypto.c/.h`,
`ufsfeature.c/.h`, `ufshpb.c/.h`, `ufshpb_skh.c/.h`, `ufstw.c/.h`, and
`ufs_bsg.c/.h`. The resolved factory config comparison records `y` for
`SCSI_UFSHCD`, `SCSI_UFSHCD_PLATFORM`, `SCSI_UFS_MEDIATEK`,
`SCSI_UFS_CRYPTO`, `SCSI_UFS_FEATURE`, `SCSI_UFS_HPB`, `SCSI_UFS_TW`,
`SCSI_SKHPB`, `MTK_BLOCK_TAG`, and `MTK_UFS_BLOCK_IO_LOG`; `SCSI_UFS_BSG`
and `SCSI_UFS_TW_IGNORE_GUARANTEE_BIT` are `n`. Source:
`early-boot/active-defconfig-vs-stock-config-20261203.tsv` rows 1373, 1683,
2221, 2224–2233. This confirms several missing components are part of the
factory build, beyond the host probe itself.

The candidate `ufshcd.c` and active primary `ufshcd.c` have a raw unified-diff
output of 4,456 lines; `ufshcd.h` has 635. Those counts are not a semantic
classification, but they show why wholesale replacement would be unsafe.
The inventoried candidate modules and their headers have now been copied into
the active tree, together with `include/trace/events/ufs_mtk.h`, the RPMB
subsystem, MTK block-tag sources/public headers, and the candidate UFS Kconfig
and Kbuild entries. This is an initial source reconstruction from the
same-device 4.19.191 candidate, not a claim that every imported function has
been matched to Image. The captured config enables the relevant host, crypto,
feature, HPB, TW, SKHPB, block-tag and block-log symbols; BSG and TW guarantee
override stay disabled. The primary generic `ufshcd.c/.h` remains unchanged,
and the active `BLK_INLINE_ENCRYPTION` Kconfig/crypto hooks are still missing,
so the current source/config closure is incomplete.

### Factory setup-clocks path

The exact factory `ufs_mtk_setup_clocks` listing is saved as
`ufs-mtk-setup-clocks-stock-disassembly-20261204.s`, covering Image
`0xbd2b08..0xbd2e30`, SHA-256
`2b14f5299e5125a56afffdda9b028b5f5b94e8cc318b7c671ad6abbbf1734528`.
KALLSYMS confirms the inlined link-state wait uses `ktime_get`,
`usleep_range(100, 200)`, and a 15,000,000 ns deadline; it writes debug-select
`0x20`, reads the UFS probe register, and compares its upper nibble with the
requested link state. This matches candidate `ufs_mtk_wait_link_state()`
(`ktime_add_ms(..., 15)`, the same MMIO offsets/shift, sleep range and
`-ETIMEDOUT`). For `off + PRE_CHANGE`, a successful wait gates performance,
PM-QoS, reference clock and PHY in that order. For `on + POST_CHANGE`, the
Image powers the PHY, enables the ref clock, applies PM-QoS and performance
setup, then ungates bio logging; candidate ordering agrees. The alternate
status combinations return without this transition. The host's optional
missing-PHY branch remains safe here: active generic `phy_power_on(NULL)`
returns zero, matching the factory no-PHY continuation. This closes the
bounded static setup-clocks/wait comparison only; the remaining host callbacks
and crypto/feature hooks still need Image-level checks.

### Generic HBA initialization delta

The factory `ufshcd_init` listing is saved as
`ufshcd-init-stock-disassembly-20261204.s` (`0xbab328..0xbad8b4`), SHA-256
`0416e84fd0146db627aad32bd59d862ad0ffaaed7d478002284e421c24c46faa`.
Image stores HBA enable delay `1000` at `hba+0x18e`, then follows the
controller initialization path through host memory/IRQ and `scsi_add_host`.
After host registration the listing invokes the variant `device_reset`
callback indirectly, calls factory `ufshcd_hba_init_crypto` at
`0xbbdc70`, then `ufshcd_hba_enable` at `0xba7e6c`; later it initializes
HPB at `0xbccc84` before queuing `ufshcd_async_scan`. KALLSYMS confirms these
targets. This ordering agrees with the BL8000 candidate `ufshcd_init()`.

The current primary has since restored the 1000-us HBA delay, variant device
reset/event notification, UFS crypto initialization, and post-enable UFS
feature/SKHPB initialization before async scan. Added the missing `eh_sem`,
BSG, UFS feature, SKHPB and factory-shaped event-history fields needed by these
paths. Image evidence places `ufs_stats.event` at HBA `+0x260`; later HBA
member offsets, including whether the current declaration reaches that offset,
still need reconciliation. The 4,456-line raw `ufshcd.c` difference is not a
safe whole-file replacement. No build/config resolution was run.

## Config/source closure status

The captured factory `.config` enables `SCSI_UFSHCD`,
`SCSI_UFSHCD_PLATFORM`, `SCSI_UFS_MEDIATEK`, `PHY_MTK_UFS`, inline block
encryption, EXT4 and F2FS. The primary
`sources/linux-4.19.191-stock-reconstruction` tree now contains the statically
compared PHY source and the candidate UFS host/support modules with initial
Kconfig/Kbuild wiring. The broader Android storage stack remains incomplete,
and the imported host modules still need bounded Image comparison. The primary
generic UFS core lacks inline block-crypto Kconfig/integration and has
substantial differences from the candidate; see
`stock-config-kconfig-closure-review-20261203.md`.

## Remaining work

1. **Static object decoding is complete** in “Driver registration wrappers”
   and “Host variant init / optional PHY branch”: host callbacks/name/PM ops,
   OF match table, MT6877 data pointer and quirk value are Image-anchored. The
   remaining question is runtime-only: whether LK changes the FDT before the
   actual handoff so the standalone PHY binds. The retained factory FDT has no
   host `phys` link, and the Image supports the host's no-PHY `-ENODEV` path.
2. Verify the restored PHY Kconfig/Makefile wiring and dependencies against
   the resolved factory config and exact Image registration objects; static
   body/layout comparison is recorded above, but Kconfig resolution/build is
   not yet checked.
3. Trace `ufshcd_pltfrm_init` into the MTK host data/vops, required clocks,
   regulators, PHY, reset, device quirks, and storage crypto hooks; compare
   candidate sources to exact Image CFG/call targets.
4. Reconstruct required UFS, block inline-crypto, ext4/f2fs and device-mapper
   source/config closure in the primary tree, checking the full factory Image
   path and the existing #103 USB/ACM boot objective.
5. Re-resolve the captured stock config and review the residual source/config
   delta. This UFS entry/probe slice is not a completed boot audit.


### Saved-project pseudocode check (2026-12-04)

Used the pre-existing Ghidra project `ghidra-project/bl8000-vendor-4.19-corrected.gpr`
through Ghidra 12.2's headless runner in `-readOnly -noanalysis` mode. The
selected function is at VA `0xffffff8008c2b328` (Image offset `0xbab328`);
Ghidra pseudocode is retained as
`ufshcd-init-stock-pseudocode-20261204.c`, SHA-256
`0729506190a18af8263372c27b4be7f834fe497838c6dd6afbdc525142140a0e`. It
confirms the 16-bit store `1000` to `hba+0x18e`, the indirect variant
`device_reset` callback after `scsi_add_host`, then HBA crypto init at
`0xffffff8008c3dc70`, HBA enable at `0xffffff8008c27e6c`, and HPB init at
`0xffffff8008c4cc84` before async scan. Crypto-init error removes the SCSI
host and follows the controller unwind. This corroborates the bounded assembly
listing. The decompiler's names/parameter types are provisional and are not
reconstructed C source.

The function remains a partial source-port hold point: the active/candidate
`ufs_hba` member layout differs before `+0x18e`, and HPB/crypto feature
dependencies still prevent a full Image-matched `ufshcd_init()` port. A later
focused pass has restored the confirmed HBA enable delay field assignment and
poll timing in the active tree; the complete layout and crypto/reset/HPB init
order remain open (see below).

### Follow-up audit checkpoint — active-tree init order versus HBA ABI — 2026-12-05

Re-read the active primary files after the later restoration work. The current
`drivers/scsi/ufs/ufshcd.c::ufshcd_init()` now visibly executes the factory
order at the source level: `ufshcd_vops_device_reset(hba)` after
`scsi_add_host()`, `ufshcd_hba_init_crypto(hba)`, `ufshcd_hba_enable(hba)`,
the runtime-PM/default-state setup, conditional UFS feature init and
`ufshcd_init_hpb(hba)`, followed by `async_schedule(ufshcd_async_scan, hba)`.
The error path after crypto/HCE failure removes the SCSI host and unwinds clock
scaling/gating before HBA exit. This closes the earlier *missing source-order*
finding for the active tree; it does not prove instruction-level equivalence.

The exact factory observation remains the 16-bit store of `1000` to
`hba+0x18e` at Image offset `0xbab37c` (VA `0xffffff8008c2b37c`), with
`hba` passed in `x0`. Active `ufshcd.h` declares `hba_enable_delay_us`, but its
declaration follows a long sequence of fields and conditional members
(`CONFIG_SCSI_UFS_CRYPTO`, feature-layout additions, and other config-controlled
types). No compiler-produced layout, DWARF/BTF record, or independent complete
offset calculation has yet established that the active member lands at
`+0x18e`; its present comment/semantic name is not evidence of ABI placement.
The factory also stores `inv_resp_work` at `hba+0x1e0` and places the event
history at `hba+0x260`, providing independent later layout anchors. Until all
three anchors and intervening feature-dependent fields agree, the active
`struct ufs_hba` must remain a source-port hold point. No source edit or build
was made in this checkpoint.

The saved factory config confirms the relevant ABI-changing feature selections:
`CONFIG_SCSI_UFS_FEATURE=y`, `CONFIG_SCSI_UFS_HPB=y`,
`CONFIG_SCSI_UFS_TW=y`, `CONFIG_SCSI_SKHPB=y`, and
`CONFIG_SCSI_UFS_CRYPTO=y`; block inline encryption and filesystem encryption
are also enabled. The reconstruction tree has Kconfig declarations and Kbuild
entries for these symbols, but its standalone
`arch/arm64/configs/bl8000_initramfs_defconfig` contains no UFS or inline-crypto
selections. That file is therefore not evidence of the final factory-equivalent
effective config. Resolve from the captured factory `.config` (and verify
`olddefconfig` retention/dependencies) before deriving the compiled HBA layout.
That was the open item at the time of this checkpoint; the config-only
resolution result follows below. Compilation remains unperformed.

#### Factory-config resolution result — 2026-12-05

As a config-only audit step, copied the captured factory config to
`/tmp/bl8000-ufs-config-audit/.config` and ran
`make -C sources/linux-4.19.191-stock-reconstruction
O=/tmp/bl8000-ufs-config-audit ARCH=arm64 olddefconfig`. No kernel objects or
Image were built. The resolved config preserves all UFS layout gates in the
active `ufshcd.h`: `SCSI_UFS_FEATURE=y` (including `ufsf` and its compatibility
gap), `SCSI_SKHPB=y` (all SKHPB members), and `SCSI_UFS_CRYPTO=y` (crypto
capabilities/config/ksm members). It also preserves UFSHCD/platform/MTK, HPB,
TW, `BLK_INLINE_ENCRYPTION`, fallback, `FS_ENCRYPTION_INLINE_CRYPT`, PHY MTK
UFS and MTK block tag. Thus this resolution is useful to model the current
source's UFS conditional member set.

It is **not** a factory-equivalent full config: comparison against the captured
config reports 303 changed symbols across 4,787 factory and 3,933 recognized
symbols, including 248 factory `=y` symbols no longer `=y`; the concrete
UFS-adjacent *symbol* loss is `FS_ENCRYPTION_ALGS=y` becoming unset because
that symbol is absent from this tree's Kconfig. A focused check shows this
does not drop the encryption algorithms in the resolved config: factory and
resolved values both have `CRYPTO_AES/CBC/CTS/ECB/HMAC/SHA256/SHA512/XTS/CTR`,
`FS_ENCRYPTION`, ext4/f2fs encryption and `FS_ENCRYPTION_INLINE_CRYPT` set to
`y`. The active tree's `FS_ENCRYPTION` Kconfig directly selects those
algorithms, while the donor splits them into `FS_ENCRYPTION_ALGS`; record this
as a Kconfig-model difference, not proven fscrypt capability loss. The config
header also records the running host GCC 16.2.1, not the factory Android Clang
11 metadata. The 303-symbol
delta prevents treating this `olddefconfig` output as whole-system config
closure; it does not change the observed equality of the listed UFS struct
gates. No compiler record-layout probe was run, so `hba+0x18e`, `+0x1e0`, and
`+0x260` remain unverified against the active C declaration. The resolved
config was preserved as
`stock-config-olddefconfig-20261205.config` (SHA-256
`c4728a5113e368f8520ffc9a192d35f2a8c6cd6f761410e588294ad73046cf4e`); its
temporary output tree remains under `/tmp/bl8000-ufs-config-audit/`.

#### Clang record-layout probe — 2026-12-05 (supersedes the unverified-offset note)

Ran a syntax-only AArch64 record-layout probe with the Android Clang 11
`clang-r383902` already present in the workspace, using the resolved factory
UFS feature gates and `-Xclang -fdump-record-layouts`; compiler exit status 0.
The probe source and extracted complete `struct ufs_hba` layout are retained as
`ufs-hba-layout-probe-20261205.c` (SHA-256
`ea35d57e94889919e4fc59ad1c09553ec09752dd708307ea6c6929ec86d80931`) and
`ufs-hba-layout-clang11-20261205.txt` (SHA-256
`4ab3f043f8311458f32779a106037ac3423f8a5d1e42285c2d03bd9e52c1184d`). To
parse this partial tree, the probe included the same-device donor's
`ufs-mtk-ioctl.h` from a temporary isolated include overlay and supplied
`NAME_MAX=255` for the unrelated relay header. No object or kernel Image was
produced. Existing generated ARM64 headers and HZ=250 timeconst from the
workspace's prior output tree supplied the generated-header inputs; the exact
HBA anchors below independently corroborate the resulting ABI calculation.

Compiler-measured active reconstruction offsets:

| HBA member/anchor | Current source | Factory Image | Result |
|---|---:|---:|---|
| `hba_enable_delay_us` | `0x18e` | `0x18e` | match |
| `inv_resp_work` | `0x1e0` | `0x1e0` | match |
| `ufs_stats.event[0]` | `0x260` | `0x260` | match |
| `feature_layout_gap` / fatal latch | `0xfb8` | `0x1030` | source is `0x78` early |
| `ufsf` base | `0x1058` | `0x10c0` | source is `0x68` early |
| `crypto_capabilities` | `0x13d0` | `0x1458` | source is `0x88` early |
| `crypto_cap_array` | `0x13d8` | `0x1460` | source is `0x88` early |
| `crypto_cfg_register` | `0x13e0` | `0x1468` | source is `0x88` early |
| `crypto_cfgs` | `0x13e8` | `0x1470` | source is `0x88` early |
| `ksm` | `0x13f0` | `0x1478` | source is `0x88` early |

This is now a confirmed partial ABI match and a confirmed tail-layout mismatch;
do not describe the active HBA layout as fully aligned. In particular, the
earlier crypto-report inference that the primary layout gap had moved `ufsf`
to `+0x10c0` is superseded by this compiler result. The aggregate tail needs
at least `0x78` bytes recovered before the gap, a `0x10` reduction in the gap
span, and a further `0x20` represented between the `ufsf` base and crypto
members to make the factory offsets line up. Those arithmetic deltas localize
the mismatch but do not identify which missing/oversized semantic fields own
the bytes; use additional factory access sites before changing the declaration.

### Follow-up: `ufs_dev_info` restored; tail mismatch narrowed — 2026-12-05

The preceding layout table is historical: it measured the primary tree before
restoring the truncated `struct ufs_dev_info`. The active reconstruction had
only its two leading write-protect flags, while the same-device donor and
existing primary call sites establish these additional members:
`max_lu_supported`, `wmanufacturerid`, `model`, `wspecversion`, and
`clk_gating_wait_us`. Restoring those fields in
`sources/linux-4.19.191-stock-reconstruction/drivers/scsi/ufs/ufs.h` makes
Clang 11 place `auto_bkops_enabled` at HBA `+0x988`, exactly where the factory
Image reads it. This is a strong independent ABI anchor for the restored
24-byte device-info layout (rather than the former 2-byte prefix).

The updated syntax-only AArch64 record layout is preserved as
`ufs-hba-layout-clang11-after-dev-info-20261205.txt` (SHA-256
`0974453487a233970818cd93cb61af94eb4edb1ac011b97bb56908b201c276b8`). It
measures `feature_layout_gap +0xfd0`, `ufsf +0x1070`, and crypto/KSM
`+0x13e8..+0x1408`; the first three earlier anchors remain exact, and
`auto_bkops_enabled +0x988` is newly exact. Factory offsets are `+0x1030`,
`+0x10c0`, and `+0x1458..+0x1478`. Therefore the source still needs `0x60`
of semantically recovered state before the feature gap. The current gap record
measures `0xa0` bytes because `unknown_1090[0x30]` follows a delayed-work
object; the factory interval `+0x1030..+0x10c0` is `0x90`, so that opaque
tail is 16 bytes too large. Reducing it to `0x20` is arithmetically
consistent, but is not yet made as a source edit pending confirmation of the
field boundaries. The remaining `0x20` between the corrected UFSF base and
factory crypto offsets also needs field-level Image evidence. No guessed
padding or semantic fields were added for these unresolved bytes.

Probe limitations remain unchanged: syntax-only record-layout extraction;
no kernel object/Image, runtime, device, boot, or flash. The restored
`ufs_dev_info` source SHA-256 is `5227a009e9888dbb5db28da1817922163865171fd6b8d8345ded21408ab2353e`.

### HBA enable delay and readiness polling source recovery — 2026-12-04

Reused the saved Ghidra project read-only/no-analysis to export the factory
`ufshcd_hba_enable` body at VA `0xffffff8008c27e6c` (Image offset `0xba7e6c`),
ending at `0xffffff8008c28077`. Pseudocode:
`ufshcd-hba-enable-stock-pseudocode-20261204.c`, SHA-256
`579efd2618eb1469045c8e75a3ae36a74b2fcf242c498d9c15358a2162bd074a`.
It confirms the configurable 16-bit delay at `hba+0x18e`, sourced from the
`1000` initialization recorded in `ufshcd-init-stock-pseudocode-20261204.c`;
the ready poll sleeps `usleep_range(1000, 1100)` and uses the 50-iteration
timeout pattern. Candidate `ufshcd_delay_us(us,tolerance)` implements
`udelay` below 10us and `usleep_range(us,us+tolerance)` otherwise, matching
the Image's call sites. Active `ufs-mediatek.c` already calls this helper for
reference-clock gating delays, but the primary generic core had no definition.

Restored `ufshcd_delay_us()` and its header declaration, added the
`hba_enable_delay_us` member, set it to 1000 in active `ufshcd_init()`, and
changed active HBA readiness delay/poll timing to the Image-matched helper,
50 retries and 1000–1100us sleeps. This addresses the confirmed delay/poll
slice and the missing helper used by the MTK host source. It does not yet
restore the Image's UFS crypto enable/disable calls around controller start,
nor the exact HBA private structure offsets: the member's active C placement
is semantic and its compiled offset is unverified. Factory `ufshcd_init()`
also calls variant `device_reset`, initializes UFS crypto and HPB in a
specific order; those remain open. No build, test, config resolution, device
operation or flash was run.

Important runtime input to that delay is already present in active
`ufs_mtk_hce_enable_notify()`: the Image-matched callback overwrites the
default delay during PRE_CHANGE, setting it to 0 when `host->unipro_lpm` is
true, or 600us otherwise before the MTK reset sequence. Factory default 1000us
therefore is not necessarily the value used for the first HCE attempt. This
callback's exact disassembly and candidate comparison are recorded in
`ufs-crypto-image-source-closure-20261204.md` and
`ufs-mtk-hce-enable-notify-stock-disassembly-20261204.s`.

### UFS MTK init error gates after PHY bind — 2026-12-05

The current source checks and propagates only `ufs_mtk_bind_mphy()` failure
from this part of `ufs_mtk_init()`. After successful bind it invokes
`ufs_mtk_init_reset()` (void), `ufs_mtk_parse_dt()` (void),
`ufs_mtk_mphy_power_on(hba, true)`, `ufs_mtk_setup_clocks(hba, true,
POST_CHANGE)`, and `ufs_mtk_perf_init_crypto(hba)` without testing their
return values; then it completes init. The factory bounded `ufs_mtk_init`
body agrees: each reset get has a logged, clear-and-continue failure route;
PHY bind's error is gated at `0xbd289c..0xbd28ac` and goes to shared error
exit unless it is the tolerated `-ENODEV`; later PHY-power and setup-clocks
calls at `0xbd2940` and `0xbd2950` have no conditional branch on returned
`w0`. Crypto performance clock/property/allocation failures are logged and
place the performance feature in force-disabled mode, but do not reach shared
probe error exit. The observed policy is that PHY association is required
(except absent PHY) while the listed later power/clock/QoS setup is best-effort
at this init stage.

This closes local error-propagation policy for these calls, not helper side
effects, complete instruction parity, provider success, or exact #103 handoff
DT. Evidence: `ufs-mtk-init-stock-disassembly-20261204.s` SHA-256
`ac862449f3e1849a8ef945f9b5b10c143f561482587f55367aef6d58d1bbd561` and
active `ufs-mediatek.c::ufs_mtk_init()`. No build/test/device action.

### Captured FDT resources and crypto-performance optional clocks — 2026-12-05

Inspected the preserved candidate final FDT and the independent live stock DT.
Both UFS host nodes (`ufshci@11270000`, compatible
`mediatek,mt8183-ufshci`) contain `resets` with `reset-names = "hci_rst",
"unipro_rst", "crypto_rst"`; reset phandle `0x79` resolves to the
`infracfg_ao` syscon reset-controller with one reset cell. Thus these two
preserved FDTs include all three reset resources and do not exercise the
optional-missing-reset branch. Candidate final FDT SHA-256 is
`f2b49f548f5e9bc904424f0378d08cd54cee071f5fd80e0079468d321d3eaeb1`; live
stock FDT SHA-256 is `44f29a20fca188932955bf6db6ec6699462e32cd5aaf40ea0cc809b2f254d854`.
Neither is proven to be the exact final handoff FDT from attempt #103.

Both UFS nodes expose `clock-names = "ufs-clk", "ufs-unipro-clk",
"ufs-mp-clk", "ufs-crypto-clk"`, not the three names requested by
`ufs_mtk_perf_init_crypto()` (`ufs-vendor-crypto-clk-mux`,
`ufs-vendor-crypto-normal-parent-clk`, `ufs-vendor-crypto-perf-parent-clk`).
The helper is a direct `devm_clk_get(dev, name)` wrapper. Within these saved
FDTs the vendor names are absent, so the first lookup should fail; the source
then sets `perf_mode = PERF_FORCE_DISABLE` and returns, while `ufs_mtk_init()`
ignores that status. This explains the best-effort behavior from the actual
available DT artifacts and corroborates the nonfatal path; it does not prove
the exact runtime log/error or whether LK rewrote clock properties in the
targeted boot. No source edit or device/build action.

## Same-capture runtime probe confirmation — 2026-12-05

The ordinary stock capture metadata (`diagnostics/android-stock-boot-20261130/README.md`)
identifies the running kernel as factory `4.19.191+ #1`, Android 13, slot `_a`,
uptime 167 s and `sys.boot_completed=1`. Its bootprof records the platform
probe `drv=ufshcd-mtk(ufs_mtk_pltform)` at 1108.617233 ms taking 17.291615 ms,
and `ufs_mtk_pltform_init` at 1108.813310 ms taking 17.612847 ms. This shows
the named host driver and its initcall ran in the stock boot; bootprof does
not itself include initcall return values.

The same capture's later `dmesg.txt` shows UFS/HPB activity on
`ufshcd-mtk 11270000.ufshci`: LU 2 HPB suspend/resume and successful host
runtime suspend/resume log returns around 57.99–59.80 s, repeated later. The
`pl_lk.txt` boot log separately records UFS init and the MT512GBCAV8U31 device;
that is LK/pre-kernel behavior and is not used as proof of Linux probe success.

Together with Android's boot-completed state and the host's later kernel PM
messages, this is runtime evidence that the factory UFS host bound and handled
storage activity on this stock run. It does **not** prove the reconstructed
primary `ufshcd_init()` has a binary-equivalent layout or that all UFS crypto,
HPB, feature, Kconfig and transitive source paths are complete. Those remain
static reconstruction obligations; no source build/test/device/flash was
performed. Capture hashes: `bootprof.txt` SHA-256
`9bf06bbc5a21a227edcb6681e4cb3db5c26d49375d1d3c880c6fb8fb0827a1d3`,
`dmesg.txt` SHA-256
`08821825d8baebae5b55e0e79eb6888abe0beab61116473e40405bda7fe2c6ea`,
`pl_lk.txt` SHA-256
`c107290c702557da73778609480a4cf3ed74af09737b997330fd702960e10ee2`.

### Follow-up: confirmed opaque spans and moved known factory anchors — 2026-12-05

The earlier layout follow-up is superseded by a targeted source/layout
correction. `unknown_1090[0x30]` was reduced to `unknown_10a0[0x20]`: the
factory delayed work begins at HBA `+0x1038`, its embedded timer at `+0x1068`,
and the Clang-measured object size is `0x68`, so it ends at `+0x10a0`. The
factory `ufsf` base at `+0x10c0` leaves exactly `0x20` opaque bytes; compiler
layout confirms the corrected gap size is `0x90`.

The active field sequence places `bsg_queue` at `+0xfc8`, ending at `+0xfd0`;
the factory fatal-response latch is independently established at `+0x1030`.
The active HBA therefore now preserves the intervening `0x60` bytes as
`unknown_fd0[0x60]` under `CONFIG_SCSI_UFS_FEATURE`. This is an opaque layout
placeholder, not a claim about field semantics. A fresh Clang 11 AArch64
syntax-only layout pass against autoconf generated directly from the captured
factory `.config` confirms:

| HBA member/anchor | Current reconstruction | Factory Image | Result |
|---|---:|---:|---|
| `auto_bkops_enabled` | `0x988` | `0x988` | match |
| `bsg_queue` | `0xfc8` | not yet directly anchored | pending |
| opaque bytes after queue | `0xfd0..0x102f` | before latch at `0x1030` | size reconciled |
| fatal latch / layout-gap start | `0x1030` | `0x1030` | match |
| delayed work | `0x1038` | `0x1038` | match |
| embedded timer | `0x1068` | `0x1068` | match |
| `ufsf` base | `0x10c0` | `0x10c0` | match |
| `crypto_capabilities` | `0x1438` | `0x1458` | 0x20 early |
| `crypto_cap_array` | `0x1440` | `0x1460` | 0x20 early |
| `crypto_cfg_register` | `0x1448` | `0x1468` | 0x20 early |
| `crypto_cfgs` | `0x1450` | `0x1470` | 0x20 early |
| `ksm` | `0x1458` | `0x1478` | 0x20 early |

Complete record layout:
`ufs-hba-layout-clang11-after-fd0-gap-restore-20261205.txt` (SHA-256
`1f27398a646b3be0248788bf7659e1c1c5a3d04d4d002fa353fcc915c60c317f`). This
was syntax-only; no kernel object/Image or device operation was performed.
`unknown_fd0` closes the measured size gap while the members remain
unidentified. The post-UFSF `0x20` still needs direct field evidence; do not
insert guessed named fields there.

Reproduction artifacts for the exact factory-config layout probe are retained
beside this report: `stock-config-exact-autoconf-20261205.h` (SHA-256
`905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`),
generated from the captured config whose SHA-256 is
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d` by
`stock-config-to-autoconf-20261205.py`. The include overlay is
`ufs-layout-probe-overlay/scsi/ufs/ufs-mtk-ioctl.h` (SHA-256
`e1ee074eb821c11addc53e6a7a9d92b9cecab6e5e24518fed39c10b8a962e6d4`).
The saved record-layout output above is the result; rerunning the earlier
syntax-only Clang 11 command is needed to reproduce compiler offsets. The
Ghidra 12.2 project is separately retained at
`analysis/vendor-artifacts/bl8000/ghidra-project/bl8000-vendor-4.19-corrected.gpr`;
open it read-only and do not let an older Ghidra version migrate it.

The remaining `0x20` crypto displacement is still unresolved. The obvious
candidate span begins at the post-UFSF `CONFIG_SCSI_SKHPB` state. In the
current compiler layout, `skhpb_lup[8]` is at HBA `+0x1378`,
`skhpb_eh_work` at `+0x13b8`, `skhpb_quirk` at `+0x13e8`,
`skhpb_quicklist_lu_enable[8]` at `+0x13ed`, and `sdev_ufs_lu[8]` at
`+0x13f8`; the latter ends at `+0x1438`, exactly where the current crypto
member begins. Factory crypto starts at `+0x1458`. Thus the missing `0x20`
lies somewhere in this tail span or is a field placement difference before
crypto; size arithmetic does not distinguish an added work item from a
different array extent or another member. Do not select among those models
without factory Image accesses/strides.

A scoped Ghidra listing scan attempted in the previous session did not
produce results and was not completed; it must not be cited as evidence. The
currently retained Image pseudocode/disassembly and exact Clang layout remain
the evidence base. Next concrete step is to enumerate factory references to
`hba+0x1378..0x1458`, classify access width/stride and compare each against
the retained `skhpb` pseudocode and HBA candidate fields. No source edit is
justified by this unresolved delta.

### Follow-up: SKHPB HBA tail aligned to factory Image — 2026-12-05

Direct factory Image disassembly resolves the `0x20` HBA crypto displacement
as an unidentified size span immediately before the SKHPB pointer table. The
Image SHA-256 is
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`;
KALLSYMS gives the function entries below. Relevant raw instructions are in
`ufs-skhpb-tail-stock-disassembly-20261205.s` (SHA-256
`e02efbc0b26b77f100606eb3c4dc178d3afb3d4ba20782ea08345de5388005d7`). This
excerpt spans `skhpb_suspend` through the end of `skhpb_error_handler`, so
the `work-0x13d8` container recovery is included.

| Factory function / evidence | HBA member and observed offset |
|---|---|
| `skhpb_init_handler` `0xffffff8008c4b2f4`: recovers the HBA base from the work item at `HBA+0x1308`; reads state at `+0x12fc`, feature word at `+0x12f8`, writes max-region count at `+0x1300` | Prefix fields match current layout |
| `skhpb_init_handler` `0xffffff8008c4b3a4..0x8c4b3a8`: forms `HBA + index*8 + 0x1398`, loads the pointer, and bounds index at 8 | `skhpb_lup[8]` starts `+0x1398` |
| `skhpb_suspend` `0xffffff8008c4ac24`: walks indices 0..7 from the same `+0x1398` base; reads quirk bit 20 through byte `HBA+0x140a` | Confirms eight-pointer table; quirk word at `+0x1408` |
| `skhpb_error_handler` `0xffffff8008c4cd2c`: computes `HBA = work - 0x13d8`, then passes that HBA to `skhpb_release` | `skhpb_eh_work` is embedded at `+0x13d8` |
| `skhpb_init_handler` `0xffffff8008c4cc98..0x8c4ccf4`: clears eight pointers at `+0x1418,+0x1420,...,+0x1450`; factory crypto capability is separately anchored at `+0x1458` | `sdev_ufs_lu[8]` starts `+0x1418`; crypto follows at `+0x1458` |

These observations put the current source sequence at the factory offsets after
inserting 32 opaque bytes before `skhpb_lup`: `skhpb_lup +0x1398`,
`skhpb_eh_work +0x13d8`, `skhpb_quirk +0x1408`, and `sdev_ufs_lu +0x1418`;
all five crypto/KSM members now land at `+0x1458..+0x1478`. The preceding
`issue_ioctl` byte is at `+0x1370` by the same-device source/layout; the Image
does not directly reference it in the scanned SKHPB paths. The seven bytes
from `+0x1371` to pointer alignment at `+0x1378` are explicit padding.
`unknown_1378[0x20]` accounts for the remaining span to the observed array
base, but its contents and semantic identity are not recovered.

Clang 11 AArch64 syntax-only layout against exact captured factory autoconf
confirms every listed offset. Probe source:
`ufs-hba-skhpb-layout-probe-20261205.c` (SHA-256
`98c0d3a5085f83db147bebcb49f8759946963b7685567ac0b828f07bbe6abc59`);
full compiler record layout:
`ufs-hba-layout-clang11-after-skhpb-gap-restore-20261205.txt` (SHA-256
`804268bcaa73a35844f6421e476e59637f57fdb505496e38169889c09f648449`). It
emits one unrelated pre-existing `devfreq_dev_profile` visibility warning,
no errors, and creates no object or Image. This closes the measured SKHPB to
crypto size delta, not the opaque bytes' semantics, full UFS parity, or the
boot audit.

Current primary `drivers/scsi/ufs/ufshcd.h` SHA-256 after this correction:
`3a3e89b0dc9bcb1504be113326152023e4a2a1bf52a2b6a6b5daa56286d647be`.

### Nested SKHPB `delayed_work` field map — 2026-12-05

The exact-config Clang record layout retained in
`ufs-hba-layout-clang11-after-kabi-skhpb-trim-20261205.txt` gives the nested
members of `skhpb_init_work` (HBA `+0x1308`) explicitly. For the captured
config, `CONFIG_LOCKDEP` is unset, so the two nested type layouts are:

| HBA offset | Nested member |
|---:|---|
| `+0x1308..+0x1337` | `delayed_work.work` (`work_struct`, size `0x30`), including its two Android KABI reserves at `+0x1328/+0x1330` |
| `+0x1338..+0x136f` | `delayed_work.timer` (`timer_list`, size `0x38`), including its two Android KABI reserves at `+0x1360/+0x1368` |
| `+0x1370` | `delayed_work.wq` pointer |
| `+0x1378` | `delayed_work.cpu` integer (with alignment before the next 64-bit member) |
| `+0x1380`, `+0x1388` | `delayed_work` Android KABI reserve slots 1 and 2 |
| `+0x1390` | following HBA field `issue_ioctl` |

The active header documents this mapping immediately above `skhpb_init_work`
(current `ufshcd.h` SHA-256
`3a55ada15881eee65a836400ba70a9c38e477c43629047254a4ed2ff6dd611a4`). The
layout probe source was updated to expose the nested `work_struct`,
`timer_list`, `wq`, `cpu`, and KABI-reserve offsets instead of referring to
removed `unknown_1370`/`unknown_1391` members (probe SHA-256
`77d94ca6c9cf7729a5b21d2b8e7c535de93b72df6fadf79a0dc78c2cc525d122`). The
compiler naturally inserts seven alignment bytes between `issue_ioctl` and
`skhpb_lup`; the previous explicit `unknown_1391[7]` array has been removed
without changing the pointer table's `+0x1398` offset. This supersedes the
earlier description of `+0x1370..+0x138f` as an opaque HBA span. KABI reserve
slots preserve ABI size; their values are not assigned factory semantics.
UFS behavioral parity and the overall boot audit remain open. No kernel build,
test, device, boot, or flash operation.

### Superseding correction: issue flag and per-LU work offsets — 2026-12-05

The preceding paragraph's placement of `issue_ioctl` at `+0x1370` is
incorrect and superseded. The current source places an unidentified
`unknown_1370[0x20]` span first, then `issue_ioctl` at `+0x1390`; seven bytes
at `+0x1391..+0x1397` align the pointer table at `+0x1398`. Direct factory
Image stores in `skhpb_issue_req_dev_ctx` (`0xffffff8008c4a338`) toggle the
byte at HBA `+0x1390`. Its first argument is the LU object; the function reads
its HBA pointer at LU `+0xa48`, indexes `sdev_ufs_lu` at HBA `+0x1418` using
the LU `lun` at `+0xa40`, and uses the shared `issue_ioctl` byte. Thus the
opaque HBA span is `+0x1370..+0x138f`; it is not the flag.

Factory `skhpb_suspend` calls `__cancel_work_timer` on delayed work at LU
`+0x80` (`is_dwork=1`), regular work at `+0x190` (`is_dwork=0`), and delayed
work at `+0x108` (`is_dwork=1`). This anchors `skhpb_pinned_work`,
`skhpb_map_req_retry_work`, and `skhpb_rsp_work`, respectively. The compiler
layout uses opaque `unknown_e8[0x20]` and `unknown_170[0x20]` spans to reach
those factory offsets; their semantics remain unknown. The same layout places
`lun +0xa40`, `hba +0xa48`, and `hpb_lock +0xa50`.

Current source hashes: `ufshcd.h`
`eddcbc304a6a8d494f8fc1448a7f8d6132ff53e808eacf0962dd0ea3a6e90190`;
`ufshpb_skh.h`
`be60631170c833ec52538eacdfc7cd29b598aa9ee53aefd4ae21c5ebfe7a4f18`.
The exact-config Clang 11 syntax-only record layout is
`ufs-layout-clang11-after-skhpb-work-gaps-20261205.txt` (SHA-256
`56bb4b6fca5ef0e4012c22c4465fae5202fb7bb260b71c2db8c9289e234c5751`); probe
source `ufs-hba-skhpb-layout-probe-20261205.c` SHA-256
`b2288724c86008af2f331b8a3ece384bb95ab85efdfc7fe8d87ac2a7cae82209`; saved
factory disassembly excerpt `ufs-skhpb-tail-stock-disassembly-20261205.s`
SHA-256 `3fa47862535ccdc47adf17a1669a6004c4947123b9b3bbb08adfcf364300dc8b`.
The syntax-only probe emitted one unrelated `devfreq_dev_profile` visibility
warning and produced no object or Image. This establishes these structure
offsets, not SKHPB semantic completeness, full UFS parity, or boot completion.

### Bounded reference scan of the preceding HBA opaque span — 2026-12-05

The saved SKHPB listing range from `skhpb_issue_req_dev_ctx` at
`0xffffff8008c4a338` through `skhpb_pinned_work_handler` at
`0xffffff8008c4cd9c` contains direct references to HBA `+0x1390` and
`+0x1398`, but no literal field access into `+0x1370..+0x138f`. The preceding
`skhpb_prep_fn` has one `+0x1398` access at `0xffffff8008c49d48`; it does not
identify the opaque span either. Exact matching instructions and scan limits
are retained in `ufs-skhpb-hba-tail-reference-scan-20261205.txt`. This is
bounded negative evidence only; it does not justify naming or deleting the
opaque source bytes.

### Per-LU opaque work-gap scan and structure boundary — 2026-12-05

Correction to the preceding investigation: the `+0x170` store/load/free
sequence near Image `0xffffff8008c4208c` and `0xffffff8008c46e4c` belongs to
generic `ufshpb_*` code, before the SKHPB function range. It is not evidence
about `struct skhpb_lu` and must not be used to name its `unknown_170` bytes.

The KALLSYMS-bounded address window around the SKHPB family is
`0xffffff8008c49d18..0xffffff8008c5057c`; it includes `ufshcd_init_hpb` and
adjacent platform functions, so it is not strictly SKHPB-only. In the SKHPB
function contexts, direct per-LU work references are `+0x80`, `+0x108`, and
`+0x190`; no direct literal member reference to `+0xe8` or `+0x170` appears.
The `+0x170` matches in this window are stack save/restore operands in
`skhpb_init_handler`. This is a bounded negative scan, not proof the gaps are
unused and not a semantic field decode. Exact scope and classification are saved in
`ufs-skhpb-lu-work-gap-reference-scan-20261205.txt`.

### Recheck of generic `ufshcd_init()` source closure — 2026-12-05

The earlier remaining-work bullet saying the primary generic UFS core lacks
inline block-crypto integration and has substantial differences is a broad
tree-level/config finding; it must not be read as saying the active
`ufshcd_init()` still lacks the factory init sequence. Re-reading active
`drivers/scsi/ufs/ufshcd.c` at lines 8322–8516 confirms that the source now
contains the factory-proven high-level order: `scsi_add_host`, variant
`device_reset`, `ufshcd_hba_init_crypto`, `ufshcd_hba_enable`, default PM and
device-active setup, feature/SKHPB initialization, then async scan. The saved
factory pseudocode and listing independently anchor that order at Image
`0xffffff8008c2b328`; see
`ufshcd-init-stock-pseudocode-20261204.c` and
`ufshcd-init-stock-disassembly-20261204.s`. The former missing-source-order
finding is closed.

This does not close `ufshcd_init()` parity or UFS source closure. The active
function includes `ufshcd_def_desc_sizes()` before `ufshcd_hba_init()` and a
config-gated feature-layout delayed-work initializer. These statements
require individual Image call or store attribution before they can be labeled
factory behavior. The `inv_resp_work` initializer is separately confirmed by
the factory callback/offset evidence below. The remaining
visible candidate difference needing bounded confirmation is the auto-Hibern8
predicate. The apparent `MAX_CDB_SIZE` versus donor `UFS_CDB_SIZE` distinction
is symbolic only (both are 16; see command-length macro check below), and the
HCE diagnostic order has since been directly confirmed and corrected below.
Conversely, the factory pseudocode directly
confirms a complex variant callback after SCSI host registration; its opaque
callback slot is not yet a named source-level contract. The active `struct
ufs_hba` ABI mismatch documented above remains a hard hold point, regardless
of source call ordering. Do not copy donor code or rename fields on this basis.

At this checkpoint, no source edits, builds, device operations, or flashing
had been performed. Next UFS step: attribute the disputed init statements against
the exact factory CFG/instructions (including any inlined helpers), then
continue `ufshcd_pltfrm_init()` and required UFS/block/filesystem closure.

#### Factory init helper and work-item attribution — corrected interpretation

Correction: the calls to Image offsets `0x21f004` and `0x220f90` around
`0xbabf44..0xbabfa4` are lock initializers, not a count of workqueue
initializers. The earlier claim of two ordinary work initializations and one
delayed-work initialization is withdrawn. Factory Ghidra pseudocode explicitly
labels the first two helper calls `hba->uic_cmd_mutex` at `hba+0x158` and
`hba->dev_cmd_lock` at `hba+0x8f0`; the third initializes
`hba->clk_scaling_lock` at `hba+0xc18`. The active syntax-only layout places
`uic_cmd_mutex` at `+0x158` and `dev_cmd.lock` at `+0x8f0`, exact matches.
It places `clk_scaling_lock` at `+0xbf8`, so that member has a confirmed
`0x20` ABI offset delta. Preserve the factory string/offset observations;
the helper function names remain unnamed unless independently resolved.

The work-item initializations are visible separately in the factory
pseudocode and callback thunk table. It directly initializes three work
objects in this order: `hba+0x1b0` → `ufshcd_err_handler`, `hba+0x210` →
`ufshcd_exception_event_handler`, and `hba+0x1e0` →
`ufshcd_inv_resp_handler`. Factory thunk targets resolve through
`ufs-completion-kallsyms-20261204.txt`; current active Clang layout has those
same three member offsets. Thus `inv_resp_work` is factory-backed, not an
extra active-only initializer. The active source's former order
`eh_work, inv_resp_work, eeh_work` was reordered to the factory order
`eh_work, eeh_work, inv_resp_work`. No callback or field name is inferred
from the mutex lock-helper callsites.

#### HCE failure diagnostic order — source corrected

Factory pseudocode at `0xffffff8008c2b328` shows the HCE error branch calling
`ufshcd_print_host_state` (`0xffffff8008c233a0`) and then
`ufshcd_print_host_regs` (`0xffffff8008c234a4`), before host removal. The
address-to-name mapping is independently retained in
`ufs-completion-kallsyms-20261204.txt`. Active `ufshcd_init()` had these two
calls reversed. Corrected the active source to print state first, then regs;
this is now directly Image-backed. No build was run.

#### Command-length macro check

The earlier candidate-delta note listed `MAX_CDB_SIZE` versus the donor's
`UFS_CDB_SIZE`. This is a naming-only difference in the inspected trees:
active `drivers/scsi/ufs/ufs.h` defines `MAX_CDB_SIZE` as 16, while active
`include/uapi/scsi/scsi_bsg_ufs.h` defines `UFS_CDB_SIZE` as 16; the BL8000
donor likewise defines its `MAX_CDB_SIZE` as 16. The `ufshcd_init()` source
expression therefore has the same numeric value as the donor expression.
This removes it as a demonstrated behavioral delta, while the factory store
to the `Scsi_Host` field remains to be anchored in the Image before claiming
instruction-level parity.

#### Root cause of the clock-gating / scaling offset delta

Factory `ufshcd_init` pseudocode independently anchors
`clk_gating.gate_work` at HBA `+0xa08`, its timer at `+0xa38`, and
`clk_gating.ungate_work` at `+0xa90`. The active Clang layout before this
repair had the same gate-work and timer starts, but `ungate_work` at `+0xa70`.
That exact 0x20 gap matches two absent Android KABI reserve pairs: the
same-device donor's `timer_list` ends with `ANDROID_KABI_RESERVE(1/2)`, and its
`delayed_work` also ends with `ANDROID_KABI_RESERVE(1/2)`. The active
reconstruction had neither pair in those two types. The existing donor DWARF
records `timer_list` as 56 bytes and `delayed_work` as 136 bytes; the active
pre-repair Clang layout had 40-byte timer and 104-byte delayed work.

Restored those four reserve slots in active `include/linux/timer.h` and
`include/linux/workqueue.h`, following the same-device donor. This adds 0x10
to the timer and another 0x10 to delayed_work, making the gate-work-to-ungate-
work stride 0x88 as the factory Image requires. It also grows
`struct ufs_clk_gating` by 0x20, which predicts the observed factory shifts:
`clk_scaling_lock +0xbf8` → `+0xc18`, scaling suspend/resume work each +0x20,
and the following HBA members +0x20. The direct factory offsets and donor
layout corroborate this root cause. A post-edit compiler record-layout probe
has not yet been run; do not treat later HBA offsets as resolved until that
probe is regenerated and compared against all Image anchors. No kernel object
or Image was built.

### Superseding correction: KABI-reserved delayed-work closes SKHPB tail — 2026-12-05

The immediately preceding sentence about a pending post-edit layout probe is
stale: the exact-config Clang 11 syntax-only record-layout probe has now been
rerun against the current primary source. Its output is
`ufs-hba-layout-clang11-after-kabi-skhpb-trim-20261205.txt` (SHA-256
`caba2cc680fe3b95f1fb7852fd7bb1e9fbd6a40094450c88adf69caefff30584`), with
current `ufshcd.h` SHA-256
`634a1dbce4c811f0f3909e6d95ef0a6d3946794a2ef53d727f2ef1904d1add3f`.
The probe completed with exit code 0, emitted the already-known unrelated
`devfreq_dev_profile` visibility warning, and created no object or Image.

The earlier `unknown_1370[0x20]` compensation is removed. Factory-derived
HBA anchors place `skhpb_init_work` at `+0x1308`; with the restored Android
KABI reserve slots, `struct delayed_work` is `0x88` bytes and ends at
`+0x1390`. The current compiler layout then places `issue_ioctl +0x1390`,
`unknown_1391[7]`, `skhpb_lup +0x1398`, `skhpb_eh_work +0x13d8`,
`skhpb_quirk +0x1408`, `sdev_ufs_lu +0x1418`, and the crypto/KSM sequence at
`+0x1458/+0x1460/+0x1468/+0x1470/+0x1478`, matching the retained Image
anchors. The bounded scan's observation that no literal field access was
found in `+0x1370..+0x138f` remains accurate; its classification as an
unidentified source gap is superseded. These bytes are the tail of the
embedded `skhpb_init_work`, including its timer and KABI-reserved members.

The same `0x88` delayed-work extent is independently supported by three
factory HBA sequences: `clk_gating.gate_work +0xa08` to
`ungate_work +0xa90`; feature delayed work `+0x1038` to `ufsf +0x10c0`; and
`skhpb_init_work +0x1308` to `issue_ioctl +0x1390`. The feature-area compiler
layout places `unknown_after_bsg_queue` at `+0x1000` with size `0x30`, followed
by `feature_layout_gap +0x1030` and `ufsf +0x10c0`. The remaining `0x30` bytes
are still opaque and are not assigned a semantic name. This resolves the
measured member placement in these HBA regions, not the full UFS source parity
or the overall boot audit.

### Superseding correction: HBA layout rerun after kobject KABI restoration — 2026-12-05

The immediately preceding compiler-layout statement became stale when four
Android KABI reserve slots were restored in `include/linux/kobject.h` to match
factory PM-field offsets. Each embedded `struct device` consequently grew by
`0x20`; the old HBA compensation array then incorrectly left
`feature_layout_gap` and all following members `0x20` late. The factory Image
anchor is the recovery latch at HBA `+0x1030`, with UFSF at `+0x10c0` and the
SKHPB delayed-work/crypto anchors recorded above. Reduced
`unknown_after_bsg_queue` from `0x30` to `0x10`; no semantic field was inferred
for those remaining bytes.

Reran the exact-config Android Clang 11 (`clang-r383902`) syntax-only
`-fdump-record-layouts` probe with `linux/kconfig.h`, the captured factory
autoconf overlay and generated ARM64/timeconst headers. Exit status 0; only the
existing unrelated `devfreq_dev_profile` visibility warning. Full saved output:
`ufs-hba-layout-clang11-after-kobject-kabi-ufs-gap-20261205.txt` (SHA-256
`056e19d1ca535f8393492317c070c84b030fea10bb4c78b9207242675c07566f`). Current
`ufshcd.h` SHA-256 is `ec249feeb1f631de1be029e932ddf21d8fa3cab159eea03940ca2eb273d61e14`.
The new measured offsets are `bsg_queue +0x1018`, compensation bytes
`+0x1020..+0x102f`, feature gap/latch `+0x1030`, UFSF `+0x10c0`,
`skhpb_init_work +0x1308`, `issue_ioctl +0x1390`, `skhpb_lup +0x1398`,
`skhpb_eh_work +0x13d8`, `skhpb_quirk +0x1408`, `sdev_ufs_lu +0x1418`, and
crypto/KSM `+0x1458/+0x1460/+0x1468/+0x1470/+0x1478`. These agree with the
current retained factory anchors from the feature gap onward.
`bsg_queue +0x1018` itself remains compiler-derived; its exact member
identity/offset has not yet been independently established by a direct Image
access. The older
`caba2cc...` layout predates the kobject KABI restoration and must not be used
as the current-source result.
This closes the measured UFS HBA offsets in this region; it does not close
other UFS paths or the broader boot audit. No object/Image, device, reboot or
flash operation was performed.

The outstanding BSG member identity has a concrete config boundary: the
captured factory config has `# CONFIG_SCSI_UFS_BSG is not set`. In active
`ufshcd.h`, `bsg_dev` and `bsg_queue` are unconditional `ufs_hba` members, but
the only active UFS source references outside the declaration are in
`drivers/scsi/ufs/ufs_bsg.c`, whose object is excluded by that selector. Thus
the factory Image is not expected to contain BSG callsites that directly
anchor `bsg_queue`; retain its current `+0x1018` as compiler-derived source
layout, not as an independently observed Image field. The `+0x1020..+0x102f`
span remains deliberately opaque; only its ending at the observed feature
latch `+0x1030` is closed.

### Superseding correction: async device-parameter branch restored — 2026-12-05

The earlier remaining-work statement that descriptor-default initialization
still needed Image attribution is superseded. The factory Image's
`ufshcd_probe_hba` (`0xffffff8008c2ebec`) has two direct BL calls to
`ufshcd_init_desc_sizes` (`0xffffff8008c30e50`): at `0xffffff8008c2f214`
after `ufshcd_complete_dev_init`, and at `0xffffff8008c2f22c` under the
`param_2 & 1` branch. Exact callsite words, aligned-image BL targets, and
source changes are documented in
`ufs-async-device-params-stock-closure-20261205.md`.

The caller argument is independently established from direct instructions:
`ufshcd_host_reset_and_restore` passes `w1=0`, while `ufshcd_async_scan`
passes `w1=1`. The asynchronous branch clears device-info state, repeats
descriptor sizing, reads geometry descriptor IDN 7 and device descriptor IDN
0, stores max-LU/manufacturer/model/spec-version fields at HBA
`+0x972/+0x974/+0x978/+0x980`, queries attribute `0x17` into
`clk_gating_wait_us +0x984` for UFS 3.0+, runs quirks and initializes WPE and
power-mode state. This is now represented by primary
`ufshcd_device_params_init()`; the former unconditional early descriptor-
default assignment was removed. Model allocation is released in HBA exit.

The feature-work initializer is also factory-attributed: Image init at
`0xbabf04..0xbabf38` installs delayed work at HBA `+0x1038`, timer at
`+0x1068`, and callback `ufshcd_rpm_dev_flush_recheck_work` at `+0x1050`;
`0xbabe88/0xbabe8c` clear feature-state bytes, including pending at `+0x1031`.
Active source has matching `INIT_DELAYED_WORK` and pending-state
initialization; the worker body/scheduling paths are recovered in
`ufs-crypto-image-source-closure-20261204.md`.

Remaining adjacent UFS probe questions are complete error/recovery paths. The
VCC rail and Auto-Hibern8 findings below supersede the corresponding open
items in this checkpoint; UFS and boot audits remain open.

### Superseding correction: Auto-Hibern8 updater restored — 2026-12-05

Factory Image/KALLSYMS place exported `ufshcd_auto_hibern8_update` at
`0xffffff8008c2791c` (`Image+0xba791c`) and its enable helper at
`0xffffff8008c27a28`. Primary source now has a shared exported updater in
`ufshcd.c`, a header prototype and no file-local sysfs duplicate. Direct flow
shows capability gating, locked cached AHIT update, runtime-PM state check,
resume/hold, MMIO write, release and PM put. The suspended-state field offsets
also exposed the missing 32-byte `kobject` reserve tail; restoring four
Android KABI slots in active `include/linux/kobject.h` moves `device.power`
and the PM fields to the factory offsets. See
`ufs-auto-hibern8-update-stock-reconstruction-20261205.md`. No layout probe
was run in this update.

### Superseding correction: VCC LPM/HPM conditions restored — 2026-12-05

Raw Image slices for `ufshcd_vreg_set_lpm` (`Image+0xbb1b04`) and
`ufshcd_vreg_set_hpm` (`Image+0xbb2238`) establish an optional
`has_vcc_always_on` callback plus bit-29 early return, unconditional 2 ms
pre-LPM wait when the link is inactive, and a 5 ms post-rail-off wait for
VCC-present devices with quirk bit 11. Primary `ufshcd.c` and `ufs_quirks.h`
now represent those conditions; HBA regulator offsets match the exact-config
layout. Detailed branch and member ledger:
`ufs-vcc-rail-image-source-reconstruction-20261205.md`. No build, test,
device, reboot or flash operation.

### Superseding correction: startup/reset event history restored — 2026-12-05

The saved `ufshcd_probe_hba` and `ufshcd_host_reset_and_restore` Ghidra
pseudocode shows each failure/result is appended to its 8-entry event ring and
reported through variant `event_notify`. Active source already matches the
four-attempt DME startup retry loop, optional second round, HBA re-enable,
`-ENXIO` no-device result, and diagnostic order, but lacked the two event
updates. Added `UFS_EVT_LINK_STARTUP_FAIL` on startup errors and
`UFS_EVT_HOST_RESET` after each host-reset attempt. Their event IDs, HBA offsets,
callback args, and source changes are documented in
`ufs-startup-reset-event-history-20261205.md`. Later error-handler and PM
recovery parity remain open. No build, test, device, reboot or flash operation.

### Superseding correction: latched-response branch in regular EH restored — 2026-12-05

The saved `ufshcd_err_handler` pseudocode (`0xffffff8008c2c81c`) has an
additional path after successful `ufshcd_reset_and_restore()`: if fatal latch
HBA `+0x1030` remains set, it issues MTK HCI reset with mask 1, re-enables HBA,
clears DME attribute `0xd0a8`, marks link active, makes HBA operational, then
clears the latch. This is separate from the already reconstructed
`ufshcd_inv_resp_handler` worker at HBA `+0x1e0`; it was missing from active
`ufshcd_err_handler`. Restored the branch and exact call/argument order in
primary source. Details:
`ufs-error-handler-latched-response-recovery-20261205.md`. Full EH/runtime-PM
parity remains open; no build, test, device, reboot or flash operation.
The regular error worker also now downs `eh_sem` at HBA `+0x198` before
PM-runtime get/hold and ups it after release/PM put, matching the factory
serialization with the invalid-response worker.

### Reset-control lookup error branch: caller effect traced — 2026-12-05

Active `ufs-mediatek.c` has a local return-value bug in
`ufs_mtk_init_reset_control()`: after detecting `IS_ERR(*rc)`, it logs,
clears `*rc` to `NULL`, then returns `PTR_ERR(*rc)` (zero). The BL8000
candidate has the same source sequence. Tracing every consumer shows why this
does not propagate into the observed init result: the only caller
`ufs_mtk_init_reset()` invokes the helper for `hci_rst`, `unipro_rst`, and
`crypto_rst`, discards every result, and returns `void`; its sole call from
`ufs_mtk_init()` likewise has no error return to check.

Factory `ufs_mtk_init` instructions `0xbd27b4..0xbd2870` independently
confirm the three lookups. Each call passes `x0=dev`, `x1=property string`,
zero in `w2-w4`, and stores the result into host offsets `+0x20`, `+0x28`,
`+0x30`. `cmn x0,#0xfff` checks the ERR_PTR range. A valid pointer continues
to the next lookup; an error logs through `_dev_info`, clears the matching
host slot, then continues. Instructions at `0xbd2874` begin the next init
work, confirming these error branches do not abort this segment. The effective
Image behavior therefore matches the restored source, though its unused local
return expression is defective. No edit was made.

Evidence: `ufs-mtk-init-stock-disassembly-20261204.s`, SHA-256
`ac862449f3e1849a8ef945f9b5b10c143f561482587f55367aef6d58d1bbd561`, plus
the active source's only-callers graph. The inlined helper has no separate
function object in the saved Ghidra program; this finding is based on bounded
Image instructions. This closes only the reset-control failure branch and
caller effect, not full MTK UFS or boot parity.

Optional-reset API semantics confirm the continuation is safe. Active
`drivers/reset/core.c::reset_control_assert()` and
`reset_control_deassert()` explicitly return 0 for a NULL handle; the public
header contract contains the same behavior. The MTK HCE callback's later
`ufs_mtk_host_reset()` unconditionally applies assert to HCI, crypto, UniPro
handles and deasserts them in reverse order. Therefore an unavailable handle,
cleared to NULL by the Image failure branch, is a no-op at the reset API
boundary rather than a null dereference. The caller still sets the 600-us HBA
enable delay and proceeds to crypto secure-monitor enable when the HBA crypto
capability register is nonzero. This closes the missing-reset handle safety
question for that API sequence; it does not prove which reset resources exist
in the exact LK handoff DT or runtime branch. Source evidence is primary
`drivers/reset/core.c` and `include/linux/reset.h`; factory callback ordering
is in `ufs-mtk-hce-enable-notify-stock-disassembly-20261204.s`.

### Optional-reset API semantics confirm null-safe recovery

The reset core in the active 4.19 tree explicitly returns 0 when
`reset_control_assert(NULL)` or `reset_control_deassert(NULL)` is called; the
public API comments state the same optional-reset contract. The factory HCE
callback later runs the common `ufs_mtk_host_reset()` sequence over HCI,
crypto and UniPro handles. Thus a handle cleared after `devm_reset_control_get`
failure is skipped safely by the generic reset API rather than dereferenced.
The factory callback still applies the 600-us HBA enable delay and checks HBA
crypto capability before the secure-monitor enable request. This closes the
missing-handle safety concern across lookup→HCE reset, but exact reset-node
presence and final LK FDT state remain unknown. Evidence: active
`drivers/reset/core.c`, `include/linux/reset.h`, and
`ufs-mtk-hce-enable-notify-stock-disassembly-20261204.s`.

### Platform regulator parser: factory's missing-current-limit behavior restored — 2026-12-05

The exact Image helper at offset `0xbd0c08` takes `x0=device`, `x1=supply
name`, `x2=&hba->vreg_info` slot. The platform-init caller invokes it in order
for `vdd-hba`, `vcc`, `vccq`, and `vccq2`, passing slots at HBA `+0x9a8`,
`+0x990`, `+0x998`, and `+0x9a0`. The bounded helper listing is
`ufshcd-populate-vreg-stock-disassembly-20261205.s`, SHA-256
`e4d414b5915260bf627d5e29103c408821cf279cce649b1c55b38d45543a14ac`.

Factory control flow: an absent `<name>-supply` logs “assuming enabled” and
stores NULL with success. A present supply allocates/zeros the vreg, copies
the name, and skips current-limit lookup when `<name>-fixed-regulator` is set.
Otherwise it reads `<name>-max-microamp`; a read error is logged and a zero is
written to the vreg's `max_uA` field, after which the helper still fills
voltage bounds and returns success. Thus the active source's former `goto
out` on this read error was a real boot-flow mismatch: it returned the DT
error and made `ufshcd_pltfrm_init()` deallocate the HBA before
`ufshcd_init()`.

Changed primary `drivers/scsi/ufs/ufshcd-pltfrm.c` to preserve the logged
error but reset `ret=0`; `devm_kzalloc` already leaves `max_uA=0`, so the
normal voltage setup runs and the out-parameter is stored, matching the
Image. This matters for all three preserved factory/candidate FDTs: each has
`vcc-supply` (phandle `0x75`) but no `vcc-max-microamp`; none has
`vdd-hba-supply`, `vccq-supply`, or `vccq2-supply`. The latter three therefore
take the absent-supply success path. The exact #103 handoff FDT is still not
proven identical to these captures.

The same captured FDTs have four clock names and an eight-cell
`freq-table-hz` whose values are all zero. Their count/length satisfies the
source parser's expected `2 * 4` layout; it will construct four clock-info
entries with zero min/max. The Image platform-init listing follows the same
four-entry allocation/list path and then calls the four regulator helpers.
This closes the missing-current-limit branch and the saved-DT input shape,
not every clock helper side effect or final LK handoff property. No build,
test, device, flash, or reboot operation was performed.

### Platform clock-table path and BL8000 `ref_clk` applicability — 2026-12-05

Rechecked factory `ufshcd_pltfrm_init` at Image `0xbd0708` (saved listing
`ufshcd-pltfrm-init-stock-disassembly-20261204.s`, SHA-256
`456669d427a0bd027e4feb511fc124cc2bba5c7d2962eec506ab030b1a614549`)
against primary `ufshcd_parse_clock_info()`. With a valid positive
`clock-names` count, Image obtains `freq-table-hz`, requires its 32-bit cell
count to equal `2 * clock_count`, allocates the array, reads values, and
creates one `ufs_clk_info` list entry per name with the adjacent min/max
values. Its missing-property path logs and continues without clock entries;
malformed lengths return `-EINVAL`; non-`-EINVAL` array read errors and
string-index/allocation errors propagate. The active source implements the
same target-relevant gates and list construction. On the preserved BL8000
FDTs the count is four and the property is eight zero-valued cells, so the
four entries are constructed successfully.

The saved factory `ufshcd_init` pseudocode
(`ufs-init-work-stock-pseudocode-20261204.c`, around the
`ufshcd_init_clocks` loop) and active `ufshcd_init_clocks()` both acquire
each named clock with `devm_clk_get()`, but call `clk_set_rate()` only when
`max_freq != 0`. Therefore these zero-valued entries still require successful
clock-provider lookups and later pass through clock enable; they do not issue
a set-rate request. The factory pseudocode also maps a clock literally named
`ref_clk`'s current rate (19.2/26/38.4/52 MHz) to the device ref-clock enum.
That special case is present in the same-device candidate source but omitted
from primary. It is not exercised by all three inspected BL8000 FDTs, whose
four clock names are `ufs-clk`, `ufs-unipro-clk`, `ufs-mp-clk`, and
`ufs-crypto-clk`; primary initializes `dev_ref_clk_freq` to INVALID and thus
retains the factory effective default on this target. Do not treat this as
proof for a modified or exact #103 handoff DT; the final handoff blob is still
unverified. This closes only the platform clock-table branch for captured
DT inputs, not clock-provider probe/order parity or the whole UFS path. No
build/test/device/flash/reboot was performed.

Followed the four named clock indices into the same saved DT and the active
MT6877 provider tables. Phandle `0x45` is `mediatek,mt6877-infracfg_ao`
(clock provider); its first four IDs are decimal 49/43/44/50, corresponding
to `CLK_IFRAO_UFS` (`ifrao_ufs`), `CLK_IFRAO_UNIPRO_SYSCLK`
(`ifrao_unipro_sysclk`), `CLK_IFRAO_UFS_MP_SAP_BCLK` (`ifrao_ufs_bclk`), and
`CLK_IFRAO_AES_UFSFDE` (`ifrao_aes_ufsfde`). The active
`clk-mt6877.c` registers all four gates and the header IDs match the DT cells.
The DT additionally contains unnamed cells `(0x45, 0x3e)` and `(0x47, 0xb4)`;
`clock-names` has only four entries, so the generic platform parser and
`devm_clk_get()` loop do not request these two unnamed entries. Provider
identity evidence is the preserved embedded FDT and `clk-mt6877.c` plus
`include/dt-bindings/clock/mt6877-clk.h`. This establishes source table
coverage and index mapping, not successful probe/order of both suppliers in
the exact #103 boot.

#### Correction: saved BL8000 DT takes the fixed-regulator branch

Follow-up property-presence checks on the embedded factory FDT, overlay-0
FDT, and #103 base-plus-DTBO candidate found all three properties on
`/ufshci@11270000`: `vcc-supply`, `vcc-fixed-regulator`, and no
`vcc-max-microamp`. Because `ufshcd_populate_vreg()` tests
`vcc-fixed-regulator` before reading the maximum-current property, these
captured DTs bypass the missing-current-limit branch entirely. The previous
paragraph saying this branch applied to the saved BL8000 FDT inputs is
superseded: the source correction still restores generic factory behavior
for a present non-fixed supply with a missing/malformed max-current property,
but it is not a BL8000 probe blocker or the cause of the earlier mismatch in
this target configuration. The three other rails remain absent and take the
assumed-always-on branch. Exact #103 final handoff DT is still unverified.

### Auto-Hibern8 init guard equivalence — closed 2026-12-05

The saved factory `ufshcd_init` pseudocode and raw listing show a two-part
guard before assigning `ahit=0xc96`: load byte HBA `+0xca` and test its sign
bit, then test word HBA `+0xa4` for zero. Earlier active-source comparison
flagged the shorter source condition as a possible mismatch. Exact Image init
instruction `0xbab984` stores the 32-bit capabilities value at HBA `+0xc8`
(paired with the interrupt mask at `+0xcc`); therefore the sign bit of byte
`+0xca` is `MASK_AUTO_HIBERN8_SUPPORT` bit 23. The Image AHIT field is `+0xa4`.

The active exact-config Clang 11 layout record
`ufs-hba-layout-clang11-after-kabi-reserves-20261205.txt` independently places
`struct ufs_hba::ahit` at decimal offset 164 (`0xa4`) and `capabilities` at
offset 200 (`0xc8`). Active source uses the same capability mask and assigns
the same value, built from timer 150 and scale 3 (`0xc96`). Its HBA private
bytes come from `scsi_host_alloc()`, which the exact Image listing
`scsi-host-alloc-stock-disassembly-20261204.s` proves requests with
`__GFP_ZERO` on this device; active `drivers/scsi/hosts.c::scsi_host_alloc()`
uses `kzalloc()`. Active UFS source has no pre-init write to `hba->ahit`, and
the factory `ufshcd_hba_enable` pseudocode at `ufshcd-hba-enable-stock-pseudocode-20261204.c`
contains no HBA `+0xa4` store. Thus `ahit` is zero when the Image guard is
reached in the reviewed init flow, making the source capability-only condition
behaviorally equivalent there. No source change is needed for this guard.

Evidence anchors: `ufshcd-init-stock-pseudocode-20261204.c` and
`ufshcd-init-stock-disassembly-20261204.s` (Image offsets `0xbab984` and
`0xbac514..0xbac52c`); factory zero-allocation evidence is documented in
`ufs-crypto-image-source-closure-20261204.md`; active layout and source paths
are cited above. This closes only the Auto-Hibern8 init predicate concern;
HBA layout-tail and transitive UFS parity remain open. A fresh REA assembly
request for `ufshcd_hba_enable` hit the 450-second client deadline; no result
was returned, so this conclusion uses the already saved exact-Image pseudocode,
disassembly and allocation evidence rather than counting that timeout as a
finding.

### Superseding correction: generic descriptor-default claim in `ufshcd_init()` — 2026-12-05

The earlier statement in “Recheck of generic `ufshcd_init()` source closure”
that active `ufshcd_init()` calls `ufshcd_def_desc_sizes()` before
`ufshcd_hba_init()` is stale and incorrect. The current active tree contains
no `ufshcd_def_desc_sizes` symbol or call. Its `ufshcd_init()` body sets the
HBA delay, calls `ufshcd_hba_init()`, then reads capabilities/version and
prepares memory/IRQ/host state; there is no descriptor-size initializer in
this body. The exact factory `ufshcd-init-stock-disassembly-20261204.s`
spans the complete bounded function (`0xbab328..0xbad8b4`) and contains no
direct BL to the Image symbol `ufshcd_init_desc_sizes` at
`0xffffff8008c30e50`. The factory's two observed direct calls to that helper
are instead in `ufshcd_probe_hba`, after `ufshcd_complete_dev_init()` and
under the async parameter branch, as recorded in
`ufs-async-device-params-stock-closure-20261205.md`.

Current primary `ufshcd_init_desc_sizes()` callers are likewise the probe-HBA
path and host-reset path. Therefore the descriptor-default statement is
removed as an `ufshcd_init()` parity question. Do not insert a new
initialization call there. The rest of the bounded init review remains
applicable; wider generic UFS, feature, config and runtime parity remain open.
No source edit, build, test, or device operation was made.

