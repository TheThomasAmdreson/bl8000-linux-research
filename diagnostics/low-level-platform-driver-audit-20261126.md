# BL8000 low-level platform driver audit

Date: 2026-11-26

## Goal and boundaries

Build an isolated BL8000 platform candidate from the available Linux 4.19 tree, guided by the installed-kernel config, live MT6877 DT and stock Image evidence. Keep prior candidates intact. The initial platform set is the machinery needed to boot, operate clocks/resets/interrupts, initialize PMIC/power, access serial and USB, and provide storage/timers/watchdog/thermal safety. Camera, image sensors, ambient/light/magnetometer/input sensors, Wi-Fi, Bluetooth and modem/cellular functions are excluded for now. Unsupported excluded DT nodes should be disabled in the candidate DT so they do not keep generating deferred-probe noise.

The installed Blackview kernel source is unavailable. The stock binary exists at `analysis/vendor-artifacts/bl8000/vendor-4.19.Image` (SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`); its complete runtime config is `diagnostics/hardware/running-kernel-config.txt`. `sources/bl8000-linux-4.19` and `sources/xiaomi-kernel-ruby` remain reference material, not the BL8000 build base.

## Observed gaps in #109

| Area | Installed BL8000 config / DT evidence | #109 independent config / source | Gap |
|---|---|---|---|
| MT6877 clock tree | `COMMON_CLK_MT6877=y` plus APUs, audio, camera, IMG, I²C, IPE, MDP, MFGCFG, display, MSDC, SCP/ADSP, VDEC, VENC providers | `COMMON_CLK_MT6877_USB` and `COMMON_CLK_MT6877_I2C`; custom `clk-mt6877-usb.c` supplies a small list of PLL factors, USB/PWM/UART/I²C/PWRAP muxes and gates | Most topckgen IDs and all full SoC clock providers are absent. The four clocks named by PWRAP DT are in the small subset; that does not make the overall clock tree complete. |
| SoC fabric / power domains | Live DT has `mt6877-infracfg_ao` and `mt6877-scpsys`; stock config enables `MTK_INFRACFG` and `MTK_SCPSYS` | Both drivers are present in source but `CONFIG_MTK_INFRACFG` and `CONFIG_MTK_SCPSYS` are off | Interconnect/reset and power-domain providers are not registered. |
| PMIC | Live DT has MT6359 PMIC, regulator and RTC nodes; stock config selects MT6359P PMIC/regulator support and MT6358 MFD framework | #109 added a PWRAP driver and one PWRHOLD callback; MFD/PMIC regulators/RTC are not configured | PWRAP access alone does not restore the PMIC framework, regulator children, IRQ handling, or RTC. |
| Boot-critical SoC services | Stock config includes watchdog, RTC, thermal, UFS and MTK MMC; live DT has those blocks | #109 enables watchdog but has no MTK thermal, MTK RTC, UFS or MTK MMC support | Several platform safety and storage services remain missing. |
| GPIO / pins / interrupts | Live DT uses MT6877 pinctrl, EINT, GPIO, GICv3 and ITS | Pinctrl/GPIO/GIC are enabled; the EINT driver is present through MTK pinctrl; reset controller is enabled | Confirm EINT/reset provider registration and consumer links as part of DT/Kconfig reconciliation. |
| USB / serial | Live DT and successful #103/#104/#108 history establish MTU3, XHCI, T-PHY, I²C/TCPC and ACM as boot/diagnostic path | #109 carries tested #103-derived USB/ACM and MediaTek watchdog changes | Preserve these known-good components while restoring their clock and PMIC prerequisites. |

## Implementation order

1. Keep #109 immutable and use `sources/linux-4.19.191-kernel110-platform-base/` for the new candidate.
2. Complete the core MT6877 providers needed by live enabled boot-critical nodes: topckgen/APMIXED/infra, I²C wrappers, reset/power domains, pinctrl/EINT, PWRAP/PMIC, timer/watchdog/RTC, UART, USB PHY/controllers, UFS/MMC and thermal safety.
3. For each DT node in the included set, map its `compatible`, clock/reset/power-domain/regulator/interrupt references to a configured driver. Disable unsupported non-scope peripheral subtrees, including sensors/cameras/radio/modem, in the candidate overlay instead of leaving them partially probed.
4. Build an image and inspect its config, DT graph and probe-error surface before considering a device flash. Hardware validation is a separate step; no image is flashed by this audit.

## Current initial findings

- #109's PWRAP `clocks` entries are topckgen IDs 150 (`pwrap_ulposc_sel`) and 75 (`osc_d10`), plus infracfg IDs 1 (`ifrao_pmic_ap`) and 0 (`ifrao_pmic_tmr`). The custom subset registers those IDs; missing clocks elsewhere in the SoC remain a separate gap.
- The user-visible #109 loop has no attributable ramoops trace. Do not use it as proof that a specific missing driver caused the reset.
- Full 4.19 MT6877 clock source is present in the local reference tree, but is not part of the BL8000 build tree. It requires a careful port/audit; copying the entire Xiaomi kernel remains out of bounds.

## Candidate #110 implementation update

- Added the MT6877 core clock provider to the isolated #110 tree. It registers the full TOPCKGEN factor/mux/composite set, APMIXEDSYS PLL set and infracfg clock gates. PLL integer width is set to 8 bits from the vendor driver; its old generic PLL framework defaulted to 7, so `clk-pll.c` now honors the per-PLL integer width.
- The provider source required the matching vendor `clk-mux.c`/header. The candidate adapts the vendor PLL table to the existing kernel 4.19 PLL API, removes the vendor-only suspend PLL-force-off helper, and uses the live DT's `dram_type = 8` (LPDDR5) when choosing PLL table. Debug bring-up notices are disabled.
- Enabled `COMMON_CLK_MT6877`, `COMMON_CLK_MT6877_I2C`, `MTK_INFRACFG`, `MTK_SCPSYS`, and `MMC_MTK` in #110. The active eMMC node is `mmc@11230000`; the other MMC host is disabled in the live DT. The full core TOPCKGEN table provides the eMMC source clocks.
- Build script: `tools/build-independent-usb110-platform-base.sh`. Image: `build/independent-kernel110-platform-base/boot/bl8000-independent-usb110-platform-base.img`, SHA-256 `29da39ca2722e2f8295ed3c9c6eb6d6a2261a7a9fc0620f45ccf11184d95f3de` (5,984,256 bytes). Full kernel link, DTBO packaging checks and boot image packaging completed. The image has not been flashed.
- This is a first platform layer, not a complete driver recovery. The candidate tree still lacks MTK UFS host support and MT6877 thermal support despite the active UFS node and stock config. MT6359 MFD/IRQ/regulator/RTC integration is also missing. The live DT still contains excluded sensor/camera/radio/modem nodes, which have not yet been pruned from the candidate overlay. These are outstanding implementation items, not presumed solved by successful linking.
- The stock Image analysis is still pending: the Ghidra import exceeded the tool deadline and yielded no code evidence. #110 is based on matching local 4.19 MT6877 source, stock runtime config, live DT and prior candidate source, not a completed binary disassembly.

## Status

Candidate #110 was created as a copy of #109 and has now been built with the core MT6877 clock/infrastructure layer. The file remains an active gap audit; platform restoration is incomplete and no hardware validation has been performed.

## Candidate #110 update — UFS foundation (2026-11-27)

- Replaced the generic UFS subsystem in the isolated #110 tree with the matching BL8000 vendor 4.19 UFS core/host implementation. The first attempt to combine only the vendor MediaTek host driver with the generic UFS core failed because the host driver uses vendor UFS variant callbacks and fields absent from the generic core; the errors were interface skew, not missing clock hypotheses.
- Added the vendor UFS HCD/platform/MediaTek host stack, RPMB core, MediaTek PM-QoS, and UFS M-PHY. The MT6877 PHY compatible is accepted and the candidate DT now adds `#phy-cells = <0>`, phandle `0x200`, and a `phys` reference from `/ufshci@11270000` to `/ufs_mphy@11fa0000`. Existing live node registers, clocks, resets, supplies, and host-compatible remain sourced from the original DT.
- The vendor debug helper's command-history/tracepoint implementation was replaced with API-compatible no-op hooks. Enabling the vendor global tracepoint/event-tracing path in this candidate pulled in broader trace framework changes and failed because this base tree lacks matching task-struct tracing hooks. Core UFS register dumps and host driver callbacks remain present; command-history tracing is not restored yet.
- Restored only the generic in-kernel RPMB provider/core; the vendor TEE-backed `rpmb-mtk` device is not included. This leaves secure RPMB userspace support outside the platform foundation.
- Fixed a vendor reset-error path that cleared an `ERR_PTR` before returning its error, and corrected malformed UFS/UFS-PHY log format strings found during compile. Build completed with UFS HCD, MediaTek host, M-PHY, PM-QoS, and RPMB enabled. `.config` confirms those options; compiled objects are present. Packaged DT references UFS M-PHY phandle `0x200` from the host.
- Image: `build/independent-kernel110-platform-base/boot/bl8000-independent-usb110-platform-base.img`, 6,303,744 bytes, SHA-256 `7279b681e70331c0fa7f371f96e5c88d91b05097c1a79dffb66f6a59a9384557`. The image has not been flashed and the phone was not rebooted.
- Remaining major platform gaps: MT6877 thermal stack, explicit DT pruning of excluded sensors/cameras/radios/modem, and a full audit that every enabled boot-critical DT provider/consumer resolves. UFS hardware operation has not been runtime-tested.

## Thermal source/DT discovery (2026-11-27)

- The active DT contains `/therm_ctrl@1100b000`, compatible `mediatek,therm_ctrl`, with a main clock and two IRQs. The exact BL8000 vendor tree has the MT6877 LVTS thermal controller (`drivers/misc/mediatek/thermal/mt6877/src/mtk_lvts_tc.c`) and its wrapper/thermal IPI sources; its compatible matches this node. The generic `drivers/thermal/mtk_thermal.c` in this tree only matches MT8173/MT2701/MT2712/MT7622, so it does not cover this device.
- Stock runtime config enables `CONFIG_MTK_LEGACY_THERMAL`, `CONFIG_MTK_THERMAL`, and the generic thermal framework. The MT6877 source build also includes the PMIC sensor drivers and expects multiple MediaTek support headers/services. None of this chipset-specific thermal code is integrated in #110 yet. Next thermal work must reconcile the actual dependencies of the active `therm_ctrl` provider before enabling it; do not substitute the generic driver or treat the board thermistor nodes as the CPU thermal controller.

## Thermal integration update — 2026-11-27

- #110 now builds the exact MT6877 LVTS provider and wrapper for the active `/therm_ctrl@1100b000` node. Integrated the shared CPU thermal zone, thermal platform/monitor API, thermal timer and CPU cooling/thermal-limit dependencies, plus the actual MediaTek devinfo provider used to obtain LVTS efuse calibration. No fake `get_devinfo_with_index()` or thermal symbol stubs were added.
- The source selection is limited to CPU/GPU thermal management glue. Board thermistor and other environmental zones, Wi-Fi/modem/camera thermal zones, and PMIC thermistor sources are not compiled. Hardware thermal sensor names used by the SoC driver are labels for internal LVTS channels, not activation of the excluded camera or radio drivers.
- A complete build succeeded and packaged the image with clocks, infrastructure, PMIC, UFS and thermal layers: `build/independent-kernel110-platform-base/boot/bl8000-independent-usb110-platform-base.img`, 6,361,088 bytes, SHA-256 `39fed36faf8813be501681356dfff984c97b4173ed2c09734d31ca92fc7510f4`. The image is not flashed and has no runtime thermal validation.
- The earlier entry's statement that MT6877 thermal support was not integrated is historical and superseded by this update. Remaining tasks are candidate DT pruning for excluded subsystems, full enabled-node provider/consumer reconciliation, and remaining boot-critical driver audit. The original stock Image disassembly has not completed; evidence remains vendor source + stock runtime config + live DT.
- The same #110 build script now disables the explicit excluded nodes for sensors/input (including board thermistors, fingerprint, I2C Hynitron and SPI Ilitek touch devices), camera/imaging, Wi-Fi/Bluetooth/FM/GPS connectivity and cellular/modem (CCIF/DPMAIF/SIM/MD DMA) while leaving the shared SoC clock/fabric/power providers in place. Assertions verify every listed exclusion is `status = "disabled"`, and that the active MT6877 `therm_ctrl` and UFS controller compatibles remain. The packaged DT is checked byte-for-byte after unpacking the boot image.
- Latest packaged image: 6,363,136 bytes, SHA-256 `ea45a115b17d9c999a8dcab8e052bdb7d04b1c0a62029fc9b10305834980378b`; build and packaging checks pass. #109 remains untouched. This does not establish that every remaining enabled DT node has a driver; full provider/consumer reconciliation and hardware validation remain open. No flash was performed.

## Candidate #110 continuation — low-level providers (2026-11-27)

- Clock providers: all 12 secondary `COMMON_CLK_MT6877_*` provider objects now compile with the MT6877 base clock provider. The common gate framework has the vendor power-domain-aware status fields/logic needed by those providers.
- DMA/memory: restored vendor `MEDIATEK_CQDMA`, `MEDIATEK_MC`, DRAMC and EMI/MPU/ISU sources. Build assertions verify configuration and object presence; live vendor DT includes CQDMA, EMICEN and DRAMC nodes.
- Latest #110 image: 6,414,336 bytes, SHA-256 `b2247fd2ca5924d83033b692f65e4aa43139773401bdadfad835f3f364518cf6`. Build completed. Existing Kconfig USB choice warning and vendor EMI pointer-width/format warnings remain. No flash/reboot.
- Remaining audit: this does not yet establish full low-level DT coverage or runtime stability. Stock MTK CPU frequency/power and SMI extension support are among the outstanding areas to map and reconcile. Excluded peripheral consumers remain disabled/pruned as documented above.

## Exact installed config and SMI dependency finding — 2026-11-27

The exact installed config is available at `sources/bl8000-linux-4.19/device/blackview/bl8000/reference/running-kernel.config`. It confirms stock `MTK_SMI_EXT`, `MTK_CPU_FREQ`, `MTK_QOS_V2`, `MTK_CMDQ`, and `MTK_UART_APDMA` settings. A trial port of vendor SMI showed that the DT-compatible common/LARB branch calls `smi_register()` from the vendor SMI service, which then requires `register_pg_callback()` and `mtk_check_subsys_swcg()` from the vendor MT6877 power-group/clock-check stack. The latter controls MTCMOS using direct physical register mappings; candidate #110 currently uses DT-based generic scpsys. The SMI trial was removed instead of leaving unresolved symbols or placeholder callbacks. Shared SMI service remains unresolved until its power-domain integration is reconciled.

Current #110 remains buildable after reverting the trial: 6,414,336-byte image, SHA-256 `ac150572e0ec0af1d37fa28aabb6d3127ceb4e4113e3df4592a6d373b1e289e5`. Config and objects verify all 12 secondary MT6877 clocks, CQDMA and DRAMC/EMI. The exact runtime-config audit remains open; MTK CPU frequency and additional platform services have not been restored.

## Superseding integration update — 2026-11-27

The preceding SMI/CPU sections describe an earlier checkpoint and are superseded by the later #110 build recorded in `diagnostics/kernel110-platform-base-status-20261127.md`. The candidate now links the SMI common/LARB provider, `smi_register`, `register_pg_callback`, MT6877 PG and clock-check services; generic `mtk-scpsys` does not match the MT6877 power-controller node, avoiding double binding. CPUFreq/FHCTL/EEM/MCUPM and the MT6877 PPM backend are also restored and build-verified. Live-DT exclusions and subsequent DT cleanups are enforced by the build script. Hardware probe/power/frequency sequencing remains unverified because the candidate has not been booted on-device. The unmatched-compatible TSV is a string-search heuristic and must not be treated as a definitive missing-driver list.

## UART APDMA, DEVAPC and DBGTOP — 2026-11-27

Restored the stock UART APDMA driver for the active `mediatek,mt6577-uart-dma` node, the MT6877 DEVAPC v2 provider for live `mediatek,mt6877-devapc`, and the vendor DBGTOP driver for active `mediatek,dbgtop`. The build script checks exact stock config options, object files and key linked `vmlinux` symbols. Latest packaged #110 image is 6,434,816 bytes, SHA-256 `4c646f850acb0f09f722cb6dc64a99913b300206524fb1cc76d4891d34b2ed17`; package checks pass. No flash/runtime test. SMI and stock MTK CPU frequency/power remain outstanding; do not mark the platform foundation complete.

## SDA bus parity and AEE/IPANIC — 2026-11-27

Restored the vendor SDA bus-parity controller for the active DT node and stock `MTK_SDA`/`MTK_BUS_PARITY_CHECK`. Added stock AEE Feature/AED/IPANIC/hangdet support needed by the driver’s `aee_sram_printk`, plus the vendor `aee_wdt_zap_locks` hook in printk. `bus_parity_probe`, `aee_sram_printk` and `aee_wdt_zap_locks` are all verified in `vmlinux`; build and package checks pass. Base config has modules disabled and no anonymous VMA name support, so AEE emits an empty module list and skips optional anon-VMA labels. Vendor AEE format warnings remain. Latest image: 6,475,776 bytes, SHA-256 `52355b592c48078b5144913f2ff2506465d429ae421545b62651990c9b38fcd2`. No runtime validation. SMI power-domain reconciliation and CPU frequency/power remain open.

## CPU DVFS dependency audit — 2026-11-27

- Rechecked current #110: its generated `.config` has generic `CPU_FREQ` disabled, and its source tree has no MT6877 CPUFreq, EEM, frequency-hopping or MCUPM implementation. Only the MT6877 PPM platform header is present; it is not an implementation.
- The BL8000 vendor CPUFreq platform source maps `mediatek,mt6877-apmixedsys` and `mediatek,mcucfg-dvfs`, then requests four regulator handles named `proc1`, `proc2`, `sram_proc1` and `sram_proc2`. Vendor and live DT provide these supplies on `/mt_cpufreq`, backed by the MT6315 VPROC1/VPROC2 and PMIC VSRAM_PROC1/PROC2 regulators.
- The MT6877 CPUFreq implementation programs PLL/MCUCFG registers directly and may call FHCTL. It cannot be restored by enabling generic `CPU_FREQ` alone. The stock hybrid path is selected by `CONFIG_MTK_TINYSYS_MCUPM_SUPPORT` and therefore must be reconciled with MCUPM/SSPM and EEM/PPM interfaces.
- Vendor Makefiles use `CONFIG_MACH_MT6877` to select MT6877 sources, while the installed kernel deliberately reports `CONFIG_MTK_PLATFORM="mt6853"`. Candidate #110 currently has no `MACH_MT6877` Kconfig symbol or Mediatek CPUFreq Kconfig integration; the port must preserve the vendor's MT6877 source selection without pulling the MT6853 backend.
- No CPU DVFS code was enabled during this audit: the source dependency and probe evidence shows that a one-line config toggle would be incomplete. The matching MT6877 CPUFreq + FHCTL + EEM/PPM + MCUPM stack remains a concrete outstanding implementation unit.

## Follow-up: SC8541, ACCDET and DT exclusions — 2026-11-27

- SC8541 is now integrated in #110 from the GPL-2.0 reference at `https://lists.openwall.net/linux-kernel/2025/10/13/404`, checked against the stock Image decompile and runtime messages. The standalone `primary_dvchg` power-supply name is stock-specific; build verifies SC8541 probe/init symbols and MTK charger-class linkage.
- The stock MT6359P PMIC ACCDET driver is now restored with `CONFIG_MTK_ACCDET=y`; its input-core dependency matches stock `CONFIG_INPUT=y`. Build verifies the MT6359 implementation object and `mt_accdet_probe` symbol.
- Audit of the built DTB found and disabled residual modem fabric, camera-only SMI/CCU/DIP/pseudo-M4U, BTIF, and fingerprint SPI nodes. The exclusion list is enforced by the build script. Inventory: `analysis/kernel110-candidate-dtb-nodes-20261127.tsv` (602 compatibles; 506 enabled, 96 disabled).
- Latest #110 image is 7,692,288 bytes, SHA-256 `e8cc27ec604c5f7bf8a00ff5fd87bf0e242dd861807b9d505f414fb3f4fce24c`. Build/package and script assertions pass; not flashed or boot-tested. This does not close the broad enabled-node audit. Timer and remaining diagnostic/platform providers still require config/DT/source/runtime reconciliation.
