# Reserved-memory vendor source recovery map

Scope: the vendor callbacks from the factory `vendor-4.19.Image` 14-row
`__reserved_mem_of_table`, as bounded in
`arm64-memory-handoff-review-20261201.md`. The factory config source is the
retained Android stock capture `diagnostics/android-stock-boot-20261130/kernel-config.txt`.
The BL8000 donor tree is a source candidate; only callback bodies described in
the Image review are binary-checked. This map does not claim whole-driver parity.

## Stock selector and donor mapping

| Factory table row(s) | Donor source / selected variant | Factory config and Kbuild path | Active reconstruction state |
|---|---|---|---|
| MCUPM share | `drivers/misc/mediatek/mcupm/v2/mcupm_driver.c`, data headers under `mcupm/mt6853/` | `MTK_TINYSYS_MCUPM_SUPPORT=y`; top Mediatek Makefile enters `mcupm/`; `mcupm/Makefile` includes generic `v2/` plus `$(CONFIG_MTK_PLATFORM)` headers. | Full donor `mcupm/` subtree restored; parent Kconfig/Kbuild wired and factory selector enabled. Image callback body and four-record MT6853 layout were previously bounded; whole-module Image parity and all transitive dependencies remain open. |
| PICACHU | `drivers/misc/mediatek/base/power/eem_v2/mt6877/mtk_picachu.c` | `MACH_MT6877=y`, `MTK_BASE_POWER=y`, `MTK_PTPOD=y`; base/power Kbuild selects `eem_v2/`, whose selector chooses `mt6877/`. | Full donor `base/` subtree restored; parent Kconfig/Kbuild and factory power/PTPOD selectors wired. PICACHU callback owner is in selected MT6877 EEM source. Whole EEM/base-power Image parity and external compile dependencies remain open. |
| SCP shared | `drivers/misc/mediatek/scp/rv/scp_helper.c` | `MTK_TINYSYS_SCP_SUPPORT=y`, `MTK_TINYSYS_SCP_RV_SUPPORT=y`; top Mediatek Makefile enters `scp/`, then SCP Kbuild selects `rv/`. | Full donor `scp/` subtree restored; SCP Kconfig and parent Kconfig/Kbuild entries wired. `mtk-mbox.h` and `mtk_tinysys_ipi.h` public headers restored. Whole-module Image parity and remaining platform dependency closure open. |
| CCCI MD1, MD2, MD3-CCIF, shared | `drivers/misc/mediatek/ccci_util/ccci_util_lib_fo.c` | `MTK_CCCI_DEVICES=y`, `MTK_ECCCI_DRIVER=y`; top Makefile enters `ccci_util/`, which compiles `ccci_util_lib_fo.o` when ECCCI is enabled. | Full donor `ccci_util/`, `eccci/` and `ccmni/` trees restored; parent Kconfig/Kbuild wired and factory modem selectors enabled. Callback initializes modem/shared state consumed by eCCCI. Whole CCCI/eCCCI parity and remaining dependency closure open. |
| GZ log | `drivers/misc/mediatek/geniezone/gz-trusty/gz-log.c` | `HAVE_MTK_ENABLE_GENIEZONE=y`, `MTK_ENABLE_GENIEZONE=y`, `HAVE_MTK_GZ_LOG=y`, `MTK_GZ_LOG=y`; top Makefile enters `geniezone/`, whose Kbuild enters `gz-trusty/`. | Full donor `geniezone/` tree restored; parent Kconfig/Kbuild and factory GZ selectors wired. Callback fills `glctx` consumed by the same GZ log implementation. Whole GenieZone/Trusty parity and dependencies remain open. |
| SSPM share | `drivers/misc/mediatek/sspm/v2/sspm_reservedmem.c` | `MTK_TINYSYS_SSPM_SUPPORT=y`, `MTK_TINYSYS_SSPM_V2=y`; top Makefile enters `sspm/`, whose Kbuild chooses `v2/`. | Full BL8000 donor `sspm/` subtree restored; parent Kconfig/Kbuild and factory selectors wired. The callback seeds nine SSPM reserve records consumed by SSPM/platform clients. Whole-module Image parity and transitive dependency closure remain open. |
| minirdump | `drivers/misc/mediatek/aee/mrdump/mrdump_mini.c` | `MTK_AEE_FEATURE=y`; top Makefile enters `aee/`, which builds `mrdump/`. | Full BL8000 `aee/` tree restored and parent Kconfig/Kbuild wired with factory AEE/IPANIC selectors; the original `mrdump_mini.c` callback owns the compatible. The prior standalone adapter is unlinked to prevent duplicate registration. Transitive AEE dependency closure and full-module parity remain open. |
| ION carveout | `drivers/staging/android/mtk_ion/mtk/ion_drv.c` | `STAGING=y` enters `drivers/staging/`; `ANDROID=y` enters Android Kconfig; `ION=y`, `MTK_ION=y`; Android staging Makefile chooses `mtk_ion/` instead of upstream `ion/`, whose Kbuild builds `mtk/ion_drv.o`. | Full BL8000 `mtk_ion/` and `uapi/mtk_ion/` trees restored; all four Kbuild/Kconfig gates and factory selectors represented. Image-bounded callback updates carveout heap descriptor. Whole ION parity and transitive dependencies remain open. |

The factory config has the platform selector split `MACH_MT6877=y` and
`MTK_PLATFORM="mt6853"`. Do not normalize these into a single MT6877 string:
Kbuild selects some source directories using `MACH_MT6877` (for example EEM),
while other source/include paths use `CONFIG_MTK_PLATFORM` (for example MCUPM
headers). Preserve both until the exact producer/configuration provenance is
closed. Factory also has `MTK_GMO_RAM_OPTIMIZE` unset and `MTK_MET_MEM_ALLOC`
unset; the selected MCUPM header therefore defines four reserve records,
matching the Image loop bound. SSPM v2's Image loop bound is nine.

## Recovery boundary

The donor source files identify callback owners, not isolated modules.
Most callbacks populate globals/descriptor arrays consumed by the same vendor
driver and its clients. Restoring only the callback into a new disconnected
file would not restore those consumers. Conversely, copying entire vendor
subtrees without their Kconfig, headers, platform data, and transitive
subsystems would leave an incoherent source tree. Next restoration work must
follow each table row through its complete Kconfig/Kbuild and type/global
consumers, retaining exact Image evidence as the acceptance criterion.

All listed owner directory roots are now represented in the active
reconstruction. MCUPM has been restored as its complete donor subtree. Its
`mcupm_reserve_mem_of_init` seeds the four MT6853 reserve records consumed by
memory mapping, logger, and MCUPM platform-control paths; the active config
retains `MTK_TINYSYS_MCUPM_SUPPORT=y` and `CONFIG_MTK_PLATFORM="mt6853"`.
The callback body and MT6853 record count were bounded against the Image, but
whole-module parity and remaining dependencies are open. PICACHU is restored
through the `base/power/eem_v2/mt6877/` variant selected by `MACH_MT6877` and
`MTK_PTPOD`; its callback seeds five physical-address records consumed by the
same EEM/PICACHU source. The callback matches the bounded Image behavior; whole
EEM/base-power parity and external dependencies remain open. CCCI has been
restored with its `ccci_util/`, `eccci/`, and `ccmni/` trees plus
`mtk_ccci_common.h`/`mtk_boot_common.h` interfaces. Its four compatible keys
select three modem IDs or the shared-pool path; callback/state addresses are
recorded in `reserved-memory-state-symbols-20261202.md`. Whole CCCI/eCCCI Image
parity and external dependencies remain open. GZ log is restored inside the
complete GenieZone/Trusty tree with the factory `HAVE_MTK_ENABLE_GENIEZONE`,
`MTK_ENABLE_GENIEZONE`, `HAVE_MTK_GZ_LOG`, and `MTK_GZ_LOG` selectors. Its
callback populates `glctx.paddr`, `glctx.size`, and `glctx.flag`; exact state
addresses and `no-map` behavior are in
`reserved-memory-state-symbols-20261202.md`. Whole module parity and remaining
Trusty dependencies remain open. SSPM has also been restored from the BL8000 donor: its v2 callback
writes Image-derived pool base/size state and computes nine physical subregion starts; the complete
subtree and factory selector path are present, while whole-module parity and transitive dependency
closure remain open. ION has also been restored from BL8000 donor sources,
including the Android staging selector path; the callback updates the carveout
heap descriptor's base/size. Its Image-bounded state details are in
`reserved-memory-state-symbols-20261202.md`; whole-module parity and dependencies
remain open. SCP has also been restored as its complete donor subtree: its
callback initializes `scp_mem_base_phys` and `scp_mem_size`, consumed by shared
memory mapping, reserved-partition setup, logger/parameter areas, and hardware
DRAM reserve programming. The donor source callback matches the bounded Image
operations and the active copy is byte-identical to the donor; this does not
prove whole-module Image parity. SCP's transitive MediaTek service/IPC and EMI
interfaces still need closure. The active tree has `mtk_sip_svc.h`; recovery
added `mtk-mbox.h`, `mtk_tinysys_ipi.h`, `mtk_rpmsg.h`, MTK PM-QoS/EMI/
clock-meter, AEE, MT6359P and MT6877 DVFSRC headers, plus matching mailbox,
IPI/RPMSG, PM-QoS and EMI implementations/Kconfig routes. Callback Image
parity is bounded; these owner and support modules still require full Image
parity review. Remaining transitive dependencies have not been audited. The original minirdump callback is now present in restored `aee/mrdump/` and
selected through factory AEE/IPANIC Kconfig. The prior standalone
`drivers/of/mediatek_minirdump_reserved_mem.c` source remains unlinked to avoid
duplicate compatible registration. AEE integration also restored the selected
DBGTOP, DFD and debug-latch trees and their Kconfig/Kbuild paths; MediaTek DRM
sources and factory selectors were restored for the AEE DAL calls. Transitive
AEE/DRM dependencies remain under audit. All callback owner trees are now
represented; full Image parity and wider transitive dependency closure remain
open. Exact #103 final FDT/runtime matching is still separate and unproven.
