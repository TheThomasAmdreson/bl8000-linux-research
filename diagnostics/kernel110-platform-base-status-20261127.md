# Kernel candidate #110 status — 2026-11-27

## Audit correction — 2026-11-27

The prior statement that the static boot foundation was complete was premature. A fresh exact stock-config comparison found that the platform-base candidate had periodic ticks and omitted `NO_HZ_IDLE`, legacy `NO_HZ`, high-resolution timers, and the MTK menu CPUIdle governor. The build script attempted to enable the governor, but candidate Kconfig had no symbol or Kbuild entry, so it was silently ignored. The audit also found stock ramdisk block support (`BLK_DEV_RAM`, 16 devices, 4096 KiB) and asynchronous SCSI scan absent from the candidate.

Restoration is now staged in candidate Kconfig/Kbuild and the reproducible build script, including the vendor MTK menu governor source/header. The script also enables stock ramdisk/SCSI settings and asserts them. A configuration-only Kconfig resolution in `/tmp/kernel110-fullstack-config-audit` confirmed `TICK_ONESHOT`, `NO_HZ_COMMON`, `NO_HZ_IDLE`, `NO_HZ`, `HIGH_RES_TIMERS`, `CPU_IDLE_GOV_MENU`, `CPU_IDLE_GOV_MTK_MENU`, `BLK_DEV_RAM`, `SCSI_SCAN_ASYNC`, and `MMC_BLOCK_MINORS=32` resolve as intended. No kernel/image build or device operation was performed for this correction.

This correction supersedes earlier claims of complete static closure. The historical image hashes below refer to older builds and do not contain these changes. Continue the full stock-config, Kbuild, and active-DT dependency audit before allowing a release build.

## GPIO fallback and complete grouped image build — 2026-11-27

- Added the missing `ARCH_NR_GPIO` Kconfig option to the isolated #110 ARM64 Kconfig with vendor default 256; the generic header previously fell back to 512. The build script now stages two headers required by the restored MMDVFS/DVFSRC sources (`mt6853-larb-port.h` and `helio-dvfsrc-opp-mt67xx.h`).
- The first incremental attempt stopped after config regeneration exposed the missing headers, then MP2762 was successfully compiled once the Kbuild command/config state resynchronized. The full reproducible grouped script then completed from staging/config through compile, static assertions, DT clock audit, and package verification.
- Current artifact: `build/independent-kernel110-platform-base/boot/bl8000-independent-usb110-platform-base.img`, 9,031,680 bytes, SHA-256 `0ce474b67a1d39c95a1d69d0e534297f0a2c9c67008806f878723de3f8f842d0`. Clock audit: 117 enabled consumers, 329 references, 36 providers; zero unresolved/disabled/malformed references and zero out-of-range IDs. Script completed with exit 0 and boot package kernel/ramdisk/DTB comparisons passed.
- This build/package validation was followed by one on-device flash/boot attempt; see the latest capture in `diagnostics/kernel110-bootloop-20261127.md`. The candidate rebooted before any attributable kernel pstore was available. Recovery has since been restored to `boot_a`; peripheral omissions and runtime uncertainties documented below remain.

## Stock-config / active-DT closure pass — 2026-11-27

- Re-read the resolved stock runtime config (`diagnostics/hardware/running-kernel-config.txt`), candidate #110 `.config`, linked `System.map`, and the 152-row active-DT gap inventory after the build. The earlier inventory notes were stale in two areas: the current script includes MMC inline crypto (`BLK_INLINE_ENCRYPTION`, fallback, `MMC_CRYPTO`, and compiled keyslot/MMC objects) and MTK gauge v3.0/battery services. Those are present in the just-built image.
- Reconciled remaining stock-only symbols in the low-level name families. ARM64 IOMMU DMA behavior is supplied by candidate `IOMMU_DMA` plus MTK IOMMU-v2 and the 2-MiB alignment cap; stock `MTK_DEVINFO` is supplied by `NVMEM_MTK_LK_DEVINFO`; `MTK_GIC_EXT`, QoS, timer/watchdog, PMIC/RTC, cpuidle/LPM, thermal/AUXADC, SCP/DVFSRC, UART APDMA, regulators, MMC/UFS, SMI/IOMMU, trusted memory and board memory reservations have config/source/DT assertions in the build script. The remaining nearby differences are scheduler/debug/API choices, NFC/AI/camera/modem/audio/display/peripheral stacks, or feature paths without an active BL8000 low-level client; GZ IRQ remains deliberately disabled due the documented stock GIC IRQ warning.
- Cross-checking active-DT gaps shows no currently unserviced CPU/PSCI, memory/reserved-memory, interrupt, clock/reset, PMIC/regulator, thermal, or storage foundation node. Remaining rows correspond to excluded cellular/modem, Wi-Fi/Bluetooth/NFC, camera/video, audio, display/touch/fingerprint/sensors, flashlight/legacy LED clients, and optional debug/firmware hooks. This is static source/config/DT closure, not hardware proof.
- The candidate is complete for the currently defined static boot-foundation scope and has a reproducibly packaged image. One boot attempt was made, but it is not proven bootable: retained logs are stale and no #110 kernel trace was recovered. The exact BL8000 ILI7807S panel sources remain unavailable. Preserve this distinction in any next step.

## Device evidence from failed #109 boot

See [ram-read-attempt-20261127.md](ram-read-attempt-20261127.md). USB briefly exposed FunctionFS/ACM, but neither adb nor fastboot had a stable device and no Alpine console was available. No fresh pstore/RAM contents were extracted. Existing pstore data is stale and cannot be attributed to #109. No device writes or reboots were issued.

## Source restoration progress

Work is isolated to `sources/linux-4.19.191-kernel110-platform-base`; #109 remains unchanged. In addition to the MT6877 base/power stack (CPUFreq, EEM, FHCTL, MCUPM/SSPM, SWPM and PPM), the candidate now builds MT6359P PMIC/DLPT, MT635X AUXADC, GPUFreq/fmeter, PBM, and the Energy Model/OPP power callbacks. PBM's modem power contribution is compiled out when the modem stack is absent; no modem driver was added. The candidate includes the platform PBM and thermal interface headers needed by those providers. Optional PPM CPI profiling remains omitted because its vendor implementation depends on perf_event internals not present in this kernel. Sensors, cameras, Wi-Fi, and modem functionality remain outside this pass.

## Build result and remaining fidelity gap

The build script now exits successfully (2026-11-27). It compiles `vmlinux` and `Image.gz`, packages the candidate boot image, unpacks it, and checks the packaged kernel matches the built kernel. The prior exit 141 was a `grep -q`/pipefail issue in `nm` symbol checks after successful image creation; those checks now consume the full `nm` output.

Historical note: the battery/gauge paragraph below was superseded by later integration. The current candidate sets vendor `MTK_GAUGE_VERSION=30`/`MTK_CHARGER=y` and builds the MTK battery/gauge service objects; MMC inline crypto is also restored. See the latest grouped-build record at the top and the integration sections below. The image remains untested on the phone.

A first stock-config delta audit also shows additional low-level candidates not yet integrated: MediaTek cpuidle/LPM, GIC extensions, and some IOMMU/SMI plumbing. These need dependency tracing before enabling them; multimedia-facing and sensor/modem options from the same config delta remain excluded per scope.

Progress update: stock cpuidle/LPM/GIC/IOMMU sources have now been copied or wired into #110. The live DT confirms per-cluster CPU idle states and `mediatek,mtk-lpm`; build integration and compilation are in progress. Changes remain isolated to candidate #110 and its build script.

Image SHA-256: `a0b21d98025d85f28b38963dc57737c66303b82b0beea0df74365691a24e7970`.

## Update — low-power integration build

The #110 build now succeeds with PM/suspend, MT6877 cpuidle/LPM, GIC v3 extensions, and MTK IOMMU enabled. The current boot image is 7,235,584 bytes, SHA-256 `00657d0bb5b1560f89b193be4cf127d9a9932eee40ccc57e64cb4ad9956d1d21`. Stock `CONFIG_MTK_SMI=y` is selected by IOMMU Kconfig, but the vendor multimedia SMI extension (`MTK_SMI_EXT`) and its incomplete `smi_drv` integration are excluded; compiling that source caused unresolved camera MMDVFS/platform-provider references. IOMMU's generic memory SMI provider remains enabled.

The vendor LPM logger references Android `wakeup_reason` functions that this base kernel does not implement. Its header now supplies no-op diagnostic hooks to keep the platform code link-safe; wake-reason reporting is therefore not restored yet. Candidate configuration includes PM, SUSPEND, CPU_IDLE, ARM_MTK_NEW_ARCH_CPUIDLE, MTK_LPM_MT6877, MTK_GIC_V3_EXT, and MTK_IOMMU_V2. No camera, sensor, Wi-Fi, or cellular/modem drivers were added. The image has not been boot-tested or flashed.

## Update — native MT6877 IOMMU and SMI providers

The earlier IOMMU config flag had selected a generic driver whose match table did not cover the live `mediatek,iommu_v0` nodes. Replaced it with the MT6877 vendor IOMMU V2 implementation and its 34-bit ARMv7S page-table changes, and restored the matching SMI core/EXT providers plus MT6877 power-group callbacks. The MT6877 IOMMU low-power callback path is enabled again. Camera HRT MMDVFS ioctl requests return `-EOPNOTSUPP`; no camera client driver is included. The pseudo-M4U-only page-table dump call was replaced with the IOMMU driver's own IOVA-space diagnostic.

Build and package assertions pass for `mtk_iommu_v2.o`, `mtk_iommu_ext.o`, MTK SMI objects, the MT6877 PG object, and linked `mtk_iommu_of_ids`, SMI APIs, and `register_pg_callback`. Current image: 7,286,784 bytes, SHA-256 `03f6636fd129ce1791fbaf1e39931dd61c5479c72c307d263054f6882c6ebf9d`. The image has not been flashed or boot-tested.

Remaining stock-config deltas include the Android wake-reason provider (currently vendor logger hooks are no-ops) and platform services still needing source/DT dependency review (including devinfo/SoC-info and MTK RTC/charger integration). The platform restoration remains incomplete; DEVMPU is restored in the update below.

## Update — MT6877 DEVMPU

Restored the stock MT6877 DEVMPU driver and enabled it for the live `mediatek,device_mpu_low` node at `0x1021a000`. Build/package checks now require `CONFIG_DEVMPU_MT6877`, its driver object and linked `devmpu_probe`; DT checks require that compatible to remain enabled. Full build/package passes. Current image: 7,288,832 bytes, SHA-256 `98e484279ad11cf193f6525f6491a2076746abdbc37759958eff4927dafb5bf7`. Not flashed or boot-tested. Remaining known work includes a real Android wake-reason provider and stock devinfo/SoC-info plus RTC/charger and other low-level deltas; see the stock-config audit before enabling additional options.


## Update — full BL8000 MT6359 RTC driver

Replaced the reduced RTC implementation in isolated #110 with the complete driver from `sources/bl8000-linux-4.19/drivers/rtc/rtc-mt6358.c`. This restores PMIC power-on alarm/KPOC decisions, threaded RTC IRQ handling, suspend coordination and alarm ioctl support for the live `mediatek,mt6359-rtc` child. Adapted the wakeup-source registration call to the kernel 4.19 API; kept `rtc_read_pwron_alarm()` available despite the vendor helper config being absent. Build/package succeeds. `vmlinux` contains `rtc_read_pwron_alarm`, `mtk_rtc_pdrv_probe`, `mtk_rtc_irq_handler`, and power-on alarm routines. Image: 7,290,880 bytes, SHA-256 `3a4cc7d94ed8dd023d855f55e4ee4d19827fef7428d2dba96411505bc1935a23` (verify hash below).

Known RTC gap: stock `CONFIG_MTK_RTC=y` is still not restored in the candidate; with that vendor helper layer absent, `rtc_mark_kpoc()` resolves to the header no-op. Restore/trace the MTK RTC HAL/common layer before calling RTC parity complete. Image is not flashed or boot-tested.


## Update — MT6359P miscellaneous provider and RTC integration

The live DT has an active `mediatek,mt6359p-misc` child under the MT6359 PMIC, and the stock config sets `CONFIG_MT6358_MISC=y` and `CONFIG_MTK_RTC=y`. Restored the BL8000 `drivers/mfd/mt6358-misc.c` provider and its `rtc_misc.h` interface, added Kconfig/Makefile wiring, enabled it in #110, and restored the stock RTC integration flag. This makes the full RTC driver's `rtc_mark_kpoc()` call resolve to the PMIC spare-register implementation rather than the no-op header macro. Also restored `mtk_rtc_debug_v1` so the RTC driver-created debug child has a matching platform driver. The build script checks config, object files, and linked `rtc_mark_kpoc`/`rtc_read_pwron_alarm` symbols. Full build/package succeeds. Current image: 7,297,024 bytes, SHA-256 `24400a472debab1ce0e13c83997ad268edeabb66110422b2f577af6f4486d5cf`. Not flashed or boot-tested.

A raw stock-enabled-config delta contains 1,127 symbols; many are generic defaults or out-of-scope subsystems. Remaining evidence-based platform candidates include charger/power-off-charging and selected SCP services, to be filtered against active live-DT nodes and source providers before enabling.


## Follow-up — RTC debug child

Restored the stock `mtk_rtc_debug_v1` platform child and wired it under `CONFIG_MTK_RTC`; the full #110 build/package and the new object assertion pass. The charger remains unaudited/incomplete: stock enables `MTK_CHARGER`, kernel power-off charging and SC8541, and the live DT contains charger nodes including SC8541. This is the next relevant platform stack to trace; no charger code was added in this update.

Current image: 7,297,024 bytes, SHA-256 `24400a472debab1ce0e13c83997ad268edeabb66110422b2f577af6f4486d5cf`.


## Update — MTK charging-manager integration (SC8541 still missing)

Restored the MTK battery v30 interface from the stock-selected `mt6853` power path, MPS MP2762 provider, USB boost's vendor dummy CPU-frequency provider, and the stock external charger type-detect config (`MTK_EXTERNAL_CHARGER_TYPE_DETECT=y`). Added the no-SKU empty-string fallback because BL8000 does not supply Xiaomi's optional `MI_HARDWARE_ID` value; the prior hardware trace documented a `strlen(NULL)` failure when this API returned NULL. Build-script gates now check the battery/boost/MP2762 objects and linked manager symbols. Build/package passes.

Image: 7,555,072 bytes, SHA-256 `fd47405e8cb93493a0e3d89f3dcc049b45c14dc4310f4ef1004a2215d9d21849`. Rebuilt after fixing a PBM wrong-volt format-string warning; assertions pass. Not flashed or boot-tested.

At that stage charger restoration was incomplete. The current SC8541 progress and build result are recorded below.

## Stock SC8541 Image analysis progress

Local Ghidra 12.1.4 headless analysis of the exact stock ARM64 Image completed in 466 seconds, mapped at `0x40080000`. Fourteen SC8541-related function bodies are identified, including ADC reads, device init, threshold/alarm programming and charge-state callbacks. Runtime dmesg shows `work mode is standalone`, `primary_dvchg` power-supply registration, and a final `sc8541[slave]` success string. The latter is generated by the stock code's `mode == MASTER ? "master" : "slave"` expression, so this is a logging quirk rather than evidence that DT mode resolution failed.

Update: recovered the previously undefined probe body at `0x40df22cc` by disassembling the raw Image range. Full Ghidra output is saved at `analysis/stock-sc8541/sc8541-probe-decompile-20261127.log`. It confirms DT/regmap-field parsing, silicon ID detection, chip initialization, GPIO/IRQ setup, power-supply and MTK charger-class registration, plus cleanup branches.

## SC8541 restore and build — 2026-11-27

- Integrated the GPL-2.0 SC8541 implementation reference from https://lists.openwall.net/linux-kernel/2025/10/13/404 into candidate #110. The matching version string (`1.0.0_G`), SC8541 ID (`0x41`), register fields, DT property names, probe sequence and runtime log strings are consistent with the shipped Image. The stock-specific standalone supply name is `primary_dvchg`, confirmed in both Image and dmesg; the public reference's different standalone name was changed accordingly.
- Adapted I2C probe/remove callbacks to the 4.19 interface; enabled the in-tree MTK charger-class path. Replaced unmanaged GPIO acquisition with devm cleanup, used non-devm power-supply registration to match explicit unregister paths, added charger-device unregister on remove, and guarded debug-node cleanup. The runtime's `PRESENT` property warning is retained because that is also present in the stock log.
- Build/package passes. `CONFIG_SC8541_CHARGER=y`, `CONFIG_MTK_CLASS=y`; `sc8541_charger.o`, `sc8541_charger_probe`, `sc8541_charger_driver_init`, `sc8541_init_device` and `charger_device_register` are verified in the linked image. Current packaged image is 7,561,216 bytes, SHA-256 `2375d25949d5c9bf5d59469f13f049c19d38a0544760992ec2f76da922b2cd20`. No SC8541/runtime hardware test; image not flashed.
- Remaining work is broader than the charger: reconcile every enabled candidate DT node and provider/consumer dependency against the stock config and runtime, resolve the remaining low-level diagnostics/stubs, and preserve the explicit peripheral exclusions. No claim of full platform completion yet.

## DT exclusion audit and PMIC ACCDET — 2026-11-27

- Parsed the actual packaged #110 DTB (`dtc -I dtb -O dts`) and found residual enabled modem-fabric nodes (`ap_ccif*`, `infra_dpmaif*`, `infra_md`, MD debug/APC/CLDMA AO), camera-only SMI/CCU/DIP/pseudo-M4U nodes, BTIF, and a Focaltech fingerprint SPI child. Added their exact paths to the build script's excluded-node list; the build checks every one is `disabled`.
- The resulting DT has 602 compatible nodes: 506 remain enabled, 96 are disabled. The remaining active camera-related entries are three CAMSYS syscon providers retained for SoC clock/fabric dependencies. The node inventory is saved at `analysis/kernel110-candidate-dtb-nodes-20261127.tsv`; a literal-compatible search report is heuristic only and is not proof that a provider is missing.
- Restored stock `MTK_ACCDET` from the BL8000 vendor tree under the MT6359P PMIC path; adapted the wakeup-source calls to the candidate's 4.19 API and enabled the generic input core/evdev required by the stock accessory event driver. Stock dmesg confirms ACCDET initializes at runtime in Android. Build/package passes and links `mt_accdet_probe`, `accdet_mod_init`, plus SC8541 symbols. Latest image: 7,692,288 bytes, SHA-256 `e8cc27ec604c5f7bf8a00ff5fd87bf0e242dd861807b9d505f414fb3f4fce24c`. Not flashed or boot-tested.
- Further active-node reconciliation is still open; notably, the stock runtime config also has timer support and the DT inventory contains additional diagnostic/platform nodes that need provider and dependency checks. No claim of full foundation completion.

## Cache parity checker — 2026-11-27

- Stock config enables `CONFIG_MTK_CACHE_PARITY_CHECK`; live DT provides `mediatek,mt6873-cache-parity` with ECC IRQ properties; the matching BL8000 driver was present in the vendor tree but missing from the isolated candidate source files.
- Updated the #110 build script to stage the vendor driver, enable the option, and assert the config/object. Adapted only the diagnostic counter print to use `atomic_read()`.
- Build/package passes without cache-parity compiler warnings. Latest image: 7,696,384 bytes, SHA-256 `1fa8d7d4a22509ef4f99f07daa6c5744742f4126c4ac06519bd584c1f3627450`. Not flashed or boot-tested.
- Timer audit: stock `CONFIG_MTK_TIMER=y` is already present in #110. The active live-DT `sys_timer@10017000` advertises `mediatek,mt6765-timer`, which the generic `timer-mediatek.c` matches. The separate APXGPT driver matches `mediatek,apxgpt`, but stock config does not enable `CONFIG_MTK_TIMER_APXGPT_V1`; do not enable that variant based only on the APXGPT node/clock name. No timer config change made pending stronger Image/runtime evidence.

## Thermal/UFS revalidation and vibrator restore — 2026-11-27

- Rechecked the current tree and generated image after finding stale earlier audit notes. MT6877 thermal is already enabled and linked (`CONFIG_MTK_THERMAL_MT6877`, LVTS/wrapper objects); its `mediatek,therm_ctrl` match covers the active controller. MediaTek UFS host and PHY are likewise configured and linked, including `mediatek,mt8183-ufshci`; those items are not outstanding in the current candidate.
- Found one active omission with direct evidence: stock config enables `MTK_VIBRATOR`, live DT provides `mediatek,vibrator`, and stock dmesg records successful probe. Staged the vendor driver and MT6877-selected MT6853 backend, added Kconfig/Makefile wiring, and enabled its stock generic LED class dependency.
- Build/package passes; assertions verify the driver objects. `vib_probe`, `vibr_Enable_HW`, `mt_get_cust_vibrator_hw` and LED class registration are linked. Latest image: 7,700,480 bytes, SHA-256 `870e5290a1cab368168a03f21d77bbd6211dd108ba51485629432b9bd1d19338`. Not flashed or boot-tested.
- A wider exact-config delta still contains many stock-only symbols; those need classification against active hardware, explicitly excluded subsystems, and Android/vendor-only frameworks before choosing more ports. Platform audit remains open.
- Also restored the bus tracer and its stock SRAM debug-flag/timebase dependencies after matching stock config, active `mediatek,bus_tracer-v1` DT node, and `/chosen` SRAM flag layout. The candidate copy replaces the vendor-only `sched_clock_get_cyc()` diagnostic read with the ARM arch counter; the remaining timestamp service uses the staged vendor arch-counter conversion code. `bus_tracer_dump`, `bus_tracer_register`, `set_sram_flag_timestamp`, `mtk_get_archcounter_time`, and `plat_dbg_info_init` are linked. Build/package passes with no new warnings from these drivers. Latest image: 7,706,624 bytes, SHA-256 `49831684bb9811fdf50a944005d588395da8cfa81056875f148c451fd51d2987`. Not flashed or boot-tested.
- Restored the stock `MTK_GIC_TARGET_ALL` routing policy in candidate GICv3: SPI interrupts default to any CPU, and affinity-mask updates use GICv3's shared target mode. Added the config symbol and build assertion. The GICv3 object links with the option enabled; full build/package passes without GIC compiler warnings. Latest image: 7,706,624 bytes, SHA-256 `d24e2301a2ad106cc257b8f3db72fa0390a6afaa0325d0f90124fbbf3d83d6ae`. Not flashed or boot-tested.
- Rechecked SCP as an outstanding item: stock config enables the RISC-V SCP path and live DT has `/scp@10500000`; stock boot logs show the helper and SCP-DVFS probing. A source-port trial reached link but depends on the MT6877 DVFSRC OPP API, while stock config explicitly disables `MTK_DVFSRC`; its mailbox subdrivers also log missing channel resources in stock. Left SCP disabled in the candidate pending a coherent SCP/OPP/mailbox dependency plan, rather than shipping a partial coprocessor stack. This remains an audit gap.
- Rebuilt the candidate after removing that incomplete SCP enablement. The GIC/vibrator/bus-tracer/cache-parity configuration assertions pass; final image is 7,706,624 bytes, SHA-256 `9e1316fcc63ecdf069ca3fdb454d4e8cce45db4a1082ae2a95f6fdb264dd7fbb`. Not flashed or boot-tested.

## SCP RV and MT6877 DVFSRC v3 restore — 2026-11-27

- Corrected the earlier “DVFSRC disabled, therefore SCP impossible” conclusion. Stock has `CONFIG_MACH_MT6877=y` and enables SCP RV/logger; vendor build logic selects MT6877 DVFSRC v3 support through the SoC config even though generic `CONFIG_MTK_DVFSRC` remains unset. Live DT and stock boot logs independently confirm `/scp@10500000`, SCP initialization, and SCP-DVFS probe.
- Staged the BL8000 RV SCP tree and full DVFSRC v3 MT6877 helper set in isolated #110. Adapted the two `wakeup_source_register()` calls to Linux 4.19 and fixed two SCP mailbox log format strings. Added explicit MT6877 QoS/PMIC include paths because this BSP advertises `MTK_PLATFORM=mt6853` while selecting `MACH_MT6877`.
- Fixed an actual vendor DVFSRC bug in `dvfsrc_calc_hrt_opp()`: its `dvfsrc_rsrv` local was uninitialized; it now reads `DVFSRC_RSRV_4`. Build/package completes and objects are present for SCP RV and DVFSRC OPP/v6877/IP/SMC/QoS. Linked image contains `scp_init`, `mt_scp_dvfs_init`, and `helio_dvfsrc_probe`. SCP feature config assertions pass.
- Current #110 image: 7,749,632 bytes, SHA-256 `3de343e421e4356b6f876318768dd4c98d14e712cf85a4aef51a3ba0b9b3c8d9`. Not flashed or boot-tested. Build log: `/tmp/kernel110-scp-dvfsrc-build6.log`. The vendor SCP mailbox resource messages remain a runtime concern documented in stock logs; runtime behavior of this candidate is not yet verified. Low-level platform audit remains open.

## Android wake-reason provider restore

- Replaced #110's no-op `include/linux/wakeup_reason.h` hooks with the matching 4.19 Google wakeup-reason provider from the local BL8000 reference tree. It captures IRQ, threaded-IRQ, suspend-abort and abnormal wake reasons, prints resume causes, and exposes the existing `wakeup_reasons` sysfs attributes. It is built under the already-enabled `CONFIG_SUSPEND`.
- The final build asserts the provider object and linked `log_irq_wakeup_reason`, `log_threaded_irq_wakeup_reason`, `log_suspend_abort_reason`, and SCP/DVFSRC entry points. Corrected the related MT6877 LPM logger `%x` format for its `u32`, plus two malformed QoS/uPower Makefile conditionals.
- Final #110 build/package succeeds with no C compiler or Makefile parse warnings in the log; remaining warnings are Kconfig duplicate type/USB choice notices and linker `-z norelro` notices. Image: 7,749,632 bytes, SHA-256 `5082f84287114a2c2a4d0dc7daa2ae7d22ea54b8ace5eb14ca59ee60fe99a612`. Not flashed or boot-tested. The initial status notes about no-op wake reason hooks are historical and superseded here.

## CPU DVFS/PPM source selection correction

- Revalidated the live #110 tree rather than relying on the older CPU DVFS gap note. `CONFIG_MTK_CPU_FREQ`, generic CPUFreq, MT6877 EEM/PTPOD, FHCTL and MCUPM are already enabled and their objects link. Stock pstore shows the CPUFreq probe, all four regulator mappings, successful energy-model registration, MT6877 Little/Big OPP tables, and PPM COBRA/power-data initialization.
- Found a backend selection bug hidden by the nominal config: with `CONFIG_MTK_PLATFORM="mt6853"`, `ppm_v3/src/mach/Makefile` was compiling the MT6853 policy backend even though `CONFIG_MACH_MT6877=y`. Its weak voltage/leakage callbacks happened to be overridden by strong CPUFreq/EEM symbols, but its platform tables/policy definitions were still the wrong SoC variant. Changed selection to prefer `mt6877/` for `MACH_MT6877`; added the required MT6877 thermal and GPU-frequency header include paths.
- Build script now requires the MT6877 PPM object in `built-in.a`, its platform init symbol, plus strong linked `mt_cpufreq_get_cur_volt`, `mt_cpufreq_get_cur_phy_freq_no_lock`, `mt_cpufreq_find_Vboot_idx`, and `mt_spower_get_leakage` implementations. Full build/package passes. Latest image: 7,749,632 bytes, SHA-256 `8ee8d67b85a1e5f9b4e13fdb19d35515d720468c13134afa89460db2e13d1800`. Not flashed/boot-tested; do not treat stock runtime logs as candidate runtime proof. The older statement that CPU DVFS/FHCTL/EEM/MCUPM source was absent is superseded; candidate-specific runtime validation remains open.
- Rechecked the current tree's SMI path against the old “SMI unresolved” audit note. Stock config enables `MTK_SMI` and `MTK_SMI_EXT`; the candidate links the generic common/larb provider and MediaTek SMI service, while active DT contains common/larb nodes needed by that service. `smi_register`, `mtk_smi_dev_get`, and `mtk_smi_clk_enable` resolve, and `register_pg_callback` is provided by the MT6877 PG driver. The PG driver is the only one matching `mediatek,mt6877-scpsys`; generic `mtk-scpsys` has no MT6877 match, so there is no duplicate binding on that node. Build/package now asserts both SMI provider objects and `smi_register`. Latest build log `/tmp/kernel110-platform-smi-verify.log`; image 7,749,632 bytes, SHA-256 `d5ecb32c6a10ed9c43b7b64775035fd0e16567d5ef04c95dabcf844e3a4ddb4b`. SMI power callback sequencing still needs candidate runtime confirmation; the earlier source-level SMI integration gap is superseded.

## MT6360 PMU/charger stack — 2026-11-27

- Exact stock config enables `MFD_MT6360_PMU`, PMU charger/type-detect, MT6360 PMIC and LDO. Live DT has active I2C5 MT6360 PMU charger/ADC and PMIC/LDO/regulator children; stock pstore records successful `mt6360_i2c_probe`.
- Restored the PMU I2C/IRQ, charger/type-detect, PMIC I2C, LDO I2C and TCPC MT6360 dependencies. Added omitted stock IIO buffer/kfifo and CRC8 config required to build these drivers. The #110 build checks the config and all relevant objects. A missing 4.19 `phy_set_mode_ext` API was added with a T-PHY BC1.1 implementation so the charger retains its PHY mode behavior.
- Disabled the live-DT MT6360 FLED and RGBLED children (plus the existing camera flash node) to keep camera flash and RGB LED functions out of this platform scope; their drivers remain unconfigured. Build/package passed, image 7,782,400 bytes, SHA-256 `2520b0f70c281c87bd332084d192cccc4810d3e16cb875ec7bcea4affa2fadcb`; log `/tmp/kernel110-platform-mt6360-final.log`. Only known Kconfig duplicate-type/USB choice and linker `-z norelro` notices appear. Not flashed or boot-tested; charger probe and regulator sequencing still need candidate runtime confirmation.

## MT67xx secure hardware RNG — 2026-11-27

- The live DT has an enabled `/hwrng` node with `mediatek,mt67xx-rng`; stock config enables `HW_RANDOM_MTK`. The generic in-tree MTK RNG driver only matches the unrelated `mt7623-rng`, while the BL8000 BSP supplies a dedicated MT67xx driver that obtains entropy via `MTK_SIP_KERNEL_GET_RND` secure monitor calls.
- Staged that driver in isolated #110, wired `HW_RANDOM_MT67XX`, and asserted the config, object and linked probe. Build/package passes; image 7,786,496 bytes, SHA-256 `c4cb77d8d3491049460fb601688364061e806d4a8de376c20f3cc287e501aeae`, log `/tmp/kernel110-platform-rng.log`. Not flashed or boot-tested; actual secure-firmware RNG response remains runtime-unverified.

## Cellular DT exclusion completion — 2026-11-27

- A fresh scan of the packaged live DT found eight enabled AP-side CLDMA register nodes (`apcldmain`, `apcldmaout`, two `apcldmamisc` and four AO counterparts) left alongside the already disabled modem CLDMA/CCIF/DPMAIF nodes. Added all exact paths to the exclusion list. The build script verifies every excluded node reports `status = "disabled"`; a DTB decompile independently confirms all eight are disabled.
- Full build/package passes. Current image: 7,786,496 bytes, SHA-256 `3a987a06531e1e53a0133d410376da829683dda364cea148188c1783c7ab7878`, log `/tmp/kernel110-platform-cellular-dt-cleanup.log`. DT decompile emitted existing live-tree structural warnings (e.g. reg cell lengths and unit-address naming); these are source DT quality warnings, not build failures. No flash/runtime test.

## MT6877 GCE/CMDQ mailbox provider — 2026-11-27

- The live DT contains an active MT6877 GCE mailbox node (`mediatek,mt6877-gce`); stock config enables `MTK_CMDQ` and `MTK_CMDQ_MBOX`. Restored the vendor GCE mailbox controller and its CMDQ helper/packet allocator, copied the matching 4.19 vendor mailbox headers, and added the CMDQ Kconfig/Makefile wiring. Adapted the wakeup-source registration to the kernel 4.19 API.
- The optional SMI first-error dump path referenced a CMDQ v3 extension not present in the isolated candidate. Kept that call conditional on `MTK_CMDQ_V3`; the normal SMI logging fallback remains active. No empty stub was added. This candidate builds the GCE provider/helper; it does not restore the full multimedia CMDQ v3 consumer/extension stack.
- Config/object/probe assertions pass in full build/package. Image at that checkpoint: 7,811,072 bytes, SHA-256 `46054f0498f124a92a7b42e98229c69064679cbaf475ef61c8e7cafd8e1d4b49`; log `/tmp/kernel110-platform-cmdq5.log`. Not flashed/boot-tested; hardware GCE probe remains runtime-unverified.

## Final DT exclusion reconciliation — 2026-11-27

- At the NFC/CMDQ-test exclusion checkpoint, both were disabled and the intermediate inventory showed 602 nodes: 494 enabled and 106 disabled. Subsequent secure-GCE and video-codec exclusions are recorded below.
- That intermediate full build/package checked all then-current exclusion paths and `fdtget` confirmed NFC and CMDQ-test disabled. Image: 7,811,072 bytes, SHA-256 `b87af50b0382a9994de8576500e5349608dc4b86535e35ddacf15d31eb584c9f`, log `/tmp/kernel110-platform-finaldt.log`. No flash/boot test.
- Further CMDQ DT reconciliation found the live secure GCE mailbox child (`mediatek,mailbox-gce-sec`) whose vendor driver is part of secure multimedia/camera integration and not present in the restored base provider. Disabled that child; normal `mediatek,mt6877-gce` remains active and is handled by the restored provider. Updated inventory: 493 enabled / 107 disabled. Latest build/package succeeds and its exclusion assertion plus direct `fdtget` pass. Image 7,811,072 bytes, SHA-256 `15af278bee01a90896c934ff15f75ff512838576c7dae490af212d79f1c7a122`; log `/tmp/kernel110-platform-secure-cmdq-exclude.log`. Not flashed/boot-tested.

## ATF logger provider — 2026-11-27

- Stock config enables `MTK_ATF_LOGGER`, live DT contains active `mediatek,atf_logger`, and its reserved shared log memory exists. Staged the BL8000 ATF logger driver, enabled its config and Makefile wiring, and asserted config, object and linked probe symbol.
- Full build/package passes. Image 7,813,120 bytes, SHA-256 `f8560222d2ddb3596d51550ce279bab5b376578134d25abbc673b12831ba7032`; log `/tmp/kernel110-platform-atf-logger3.log`. The firmware SMC/shared-memory behavior needs runtime confirmation; image not flashed/boot-tested.

## Remaining stock-config delta classification — 2026-11-27

- `MTK_DEVINFO` is not represented in the candidate `.config`, but the isolated tree builds `drivers/misc/mediatek/devinfo/devinfo.o` unconditionally; `get_devinfo_with_index` and DT parser are present in `vmlinux`, so calibration/efuse readers have a provider.
- Stock-only `MTK_SOCINFO` is a sysfs reporting interface, and no live DT device selects it. `MTK_SPMTWAM` has no `mediatek,spmtwam` node in the live tree. Systracker v2 and DRAM log-store were initially misclassified as having no live DT backing; later audit found the active `bus_dbg-v2` node and bootloader log-store handoff, and both are restored in the current candidate (see sections below).
- Live `mediatek,trng` has no matching driver/compatible entry in the BL8000 vendor driver sources and no stock Kconfig option; the actual configured active RNG service is `/hwrng`/`mediatek,mt67xx-rng`, now restored.
- `MTK_CMDQ_MBOX_EXT` is an optional debug/secure-path extension (test client, profiling/error dumps, secure multimedia integration). The active secure mailbox and test child are disabled; the MT6877 normal GCE mailbox/helper are enabled. Camera, radio, NFC, sensors, flash/RGB, and modem-only stock symbols remain excluded with their DT consumers.

## USB pinctrl EINT warning cleanup — 2026-11-27

- Historical candidate pstore repeatedly reported `hwirq 0xd9 is too large for :pinctrl`; the stack is `of_device_alloc` mapping the `ssusb_ip_sleep` node's two EINT specifiers. The MT6877 pinctrl EINT domain has `ap_num=128`; its first specifier is valid hwirq 119, while the stale second one is 217. The BL8000 USB IP-sleep driver itself consumes only index 0.
- Candidate DT now keeps the valid first EINT and removes the malformed second cell pair. The build asserts `/ssusb_ip_sleep/interrupts == <0x77 0x08>`. Full build/package passed at that checkpoint; image SHA-256 `f66188371aa8898f49d80d27cccaca7425b4c3bc97817dba6126ec3f4d919195`, log `/tmp/kernel110-platform-eint-cleanup.log`. No device runtime confirmation; the old pstore warning came from earlier candidates.

## VDEC/VENC duplicate platform-device cleanup — 2026-11-27

- Historical pstore from #108 reports duplicate `/devices/platform/1602f000.vdec` and `/devices/platform/17020000.venc`. The live DT creates both an aggregate `vcu` device whose resource list includes those blocks and separate VDEC/VENC nodes at the same addresses. These are video codec functions outside the boot platform base; disabled the `vcu`, codec/GCON and JPEG encoder DT clients while retaining VDECSYS/VENCSYS syscon clock providers.
- Build-script exclusion checks pass; direct `fdtget` confirms VCU, VDEC, VENC and JPG encoder nodes are disabled. Updated inventory: 481 enabled / 119 disabled of 602 compatible nodes. Full build/package passes. Image: 7,813,120 bytes, SHA-256 `69acb1bb4b59ce41f58d58924b21d531177fb1f279f46960c993c37394d26a4e`, log `/tmp/kernel110-platform-codec-dt-cleanup.log`. Not flashed/boot-tested.

## Historical pstore error recheck — 2026-11-27

- UART0/1 `could not get clock ...:bus` errors are from known-good #6, before #110's MT6877 infra clock restoration. Live DT bus IDs 15/16 match #110's `ifrao_uart0/1` gates; `CONFIG_MTK_UART_APDMA=y` and its driver are asserted by the build script. This is source/config consistency, not runtime proof on #110.
- USB MTU3 `failed to get phy-0` is followed during deferred-probe init by successful probe (`returned 1`); classify it as temporary dependency ordering, not a terminal failure. VDEC/VENC duplicate sysfs and invalid USB hwirq warnings from older logs have candidate-DT cleanups described above.
- No new code change was justified by this log review. Correction to older audit notes: the source-level SMI/power-group integration and CPUFreq/PPM backend mapping were subsequently restored and build-verified (see the SMI and CPU DVFS sections above). Their device runtime sequencing remains unverified. Current images are unflashed and runtime-unverified.

## Type-C extcon optional ID GPIO cleanup — 2026-11-27

- Historical #108 pstore reports `failed to get id gpio` / `failed to init id pin` for the active MTK extcon node. The live DT sets `mediatek,bypss-typec-sink`, has no `id-gpios`, and supplies Type-C/TCPC role events through the active controller. The vendor driver nevertheless unconditionally requested the legacy ID GPIO.
- Updated the isolated #110 extcon driver to skip that legacy request only when the Type-C bypass property is present; other configurations retain the ID-GPIO initialization and its failure path. The build script asserts the DT property, absence of `id-gpios`, `CONFIG_EXTCON_MTK_USB` and the built driver object.
- Full build/package and those assertions pass. The built `vmlinux` contains `mtk_usb_extcon_probe` and the Type-C no-ID branch. Current image is 7,813,120 bytes, SHA-256 `4571ba7cffc79b4c23e941c96853ae3f2e6fd72091be006c47fd6bf25727a179`; log `/tmp/kernel110-platform-extcon-id-fix.log`. Only the previously known Kconfig/USB-choice and linker `-z norelro` warnings remain. Not flashed or boot-tested.
- Historical MT6360 child-device creation failures are from #108 before the MT6360 PMU/PMIC/LDO drivers were restored. The candidate contains their configured drivers, but disappearance of those messages requires candidate runtime evidence.

## Active DT clock-reference graph audit — 2026-11-27

- Added `analysis/audit_clock_phandles.py` and wired it into the #110 build after the DT overlay checks. It finds 117 enabled nodes with clock properties, 329 clock references and 36 active clock-capable providers; unresolved phandles, references to disabled providers and malformed clock specifiers are all zero. It also checks every used one-cell MT6877 clock/power-domain ID against the relevant `NR_CLK`/`SCP_NR_SYSS` binding constant; out-of-range IDs are zero.
- This verifies DT graph topology, specifier arity and binding ID bounds. It does not prove runtime registration of every ID or hardware clock behavior; provider config/object checks and runtime validation remain separate evidence.
- Full build/package passes with the gate enabled. Latest image: 7,813,120 bytes, SHA-256 `08ecf87b63db5df4a35a74bb35684923d6e71714f1ad4ad50ed0561492742bf1`; log `/tmp/kernel110-platform-clock-id-audit.log`. Not flashed or boot-tested.

## MT6360 I2C client reconstruction — 2026-11-27

- The #110 input DTB had the `mt6360_*_dts` configuration nodes but omitted the actual `subpmic` I2C clients. Historical #108 therefore logged `of_i2c` modalias failures for those config-only nodes. The full live-DT reference and stock pstore show the real clients and successful probes at bus 5 addresses `0x34`, `0x1a`, and `0x64`.
- The build now disables the three config-only nodes for I2C enumeration, retaining them for the MT6360 drivers' name-based config parsing, and creates the real clients with stock compatible strings/addresses: `mediatek,subpmic`, `mediatek,subpmic_pmic`, `mediatek,subpmic_ldo`. FDT assertions verify all three metadata/client pairs. This fixes the missing device description at source level; candidate runtime probe is still unverified.
- Refreshed `analysis/kernel110-candidate-dtb-nodes-20261127.tsv` from the packaged candidate DTB with all compatible strings: 701 compatible rows across 596 nodes; 475 nodes are enabled and 121 disabled. This supersedes earlier inventory counts, which came from a prior candidate-DTB inventory snapshot.
- Full build/package and clock graph/ID gate pass. Image 7,813,120 bytes, SHA-256 `686e244a26e177cd0df55fee130695470cecb0c831f57827c49a1ec0d09f42c9`; log `/tmp/kernel110-platform-mt6360-dt-clients2.log`. Not flashed or boot-tested.

## MT6877 MIPI TX clock/PHY provider — 2026-11-27

- Active DT node `/mipi_tx_config@11e50000` advertises `mediatek,mt6877-mipi-tx`, `#clock-cells = <0>`, `#phy-cells = <0>` and is referenced by the active DSI node. Stock config enables DRM/MediaTek DRM; the candidate's old MIPI TX driver only matched MT2701/MT8173.
- Added the stock MT6877-capable MIPI TX implementation as an independent platform driver under `drivers/phy/mediatek/`, preserving its MT6877 PLL/PHY code, clock output, PHY registration, panel lane-swap ABI and CMDQ helpers. It does not enable the incomplete candidate DRM pipeline.
- Build config/object/symbol assertions pass. Stock/runtime config diff also exposed three active `/odm/rt5133-gpio{1,2,3}` `regulator-fixed` nodes with `REGULATOR_FIXED_VOLTAGE` missing in #110; enabled the standard driver and asserted its config/object.
- Full build/package and clock graph audit pass. Latest image is 7,819,264 bytes, SHA-256 `1bab69d397f3cc28fbe2f3d4a96cfc0eeb9c18a28000dce9dfadd5e6304009e3`. Not flashed or boot-tested; MIPI and fixed-regulator runtime probes remain unverified.

## MT6877 MMC/CQHCI/RPMB restoration — 2026-11-27

- Active candidate DT `/mmc@11230000` uses `mediatek,mt6877-mmc`; upstream candidate host did not match it and lacked CQHCI. Staged the stock vendor `mtk-sd.c`, CQHCI sources, and RPMB header into #110. Adapted only the absent vendor `struct mmc_host.host_function` extension into a private host field.
- Enabled stock `MMC_CQHCI`, RPMB HMAC/SHA256 primitives, and linked the vendor RPMB registration provider. Added config/object/System.map assertions for MT6877 host data, CQHCI, `mmc_rpmb_register`, fixed regulator and MIPI TX provider. The old candidate kernel branch does not define its stock `MMC_CRYPTO` extension, so optional inline-encryption hooks are compile-guarded; do not claim that path is restored.
- Full build/package and clock graph audit pass. Latest image is 7,866,368 bytes, SHA-256 `cbf0dc2e4102529ad82693802a598897bca3b160f5c8e8a5d675488b705ff5c4`. Not flashed or boot-tested; runtime MMC/CQHCI/RPMB probes are unverified.

## RT5133 active power regulator — 2026-11-27

- Stock/runtime config and active live DT show Richtek RT5133 at I2C3 address `0x18`, with eight LDO regulator definitions and GPIO/event support. Candidate lacked the driver. Staged stock `rt5133-regulator.c` and event header; enabled `REGULATOR_RT5133` and required CRC8/regmap support. Config, object, and linked `rt5133_probe` assertions pass.
- Active WL2864C at I2C3 address `0x29` feeds camera rails (`camldo1/2`), so it remains in the explicit camera exclusion.
- Enabled stock `ARM_ARCH_TIMER_EVTSTREAM=y` for the active ARM architectural timer and added a config assertion. Full build/package and the clock graph audit pass (117 active nodes, 329 refs, no unresolved/disabled/malformed references, no out-of-range clock IDs).
- Latest image is 7,870,464 bytes, SHA-256 `f3fdd94881f02c49c50955016ad6fb05f396675855341bb9da36eb64d1433fd5`. Not flashed or boot-tested; RT5133, MIPI, MMC/CQHCI and regulator runtime probing is unverified.

## Active MT6877 DFD bring-up — 2026-11-27

- Candidate DT has active `/dfd@0c600000` and `/dfd_cache`; live DT enables DFD and sets `dfd_infra_base=0x34`, `dfd_ap_addr_offset=24`. Stock config uses `MTK_DFD_INTERNAL_DUMP=y` and `MTK_PLATFORM="mt6853"`; its stock MT6853 callbacks match those live DT values.
- Staged stock DFD core and `mt6853/plat_dfd.c`; enabled the stock config and added object/link assertions. Linked symbols include `dfd_init`, `dfd_setup`, `check_dfd_support`, `dfd_infra_base`, and `dfd_ap_addr_offset`.
- Full build/package and clock graph audit pass. Latest image is 7,872,512 bytes, SHA-256 `041c4ff79c9757837e2332d0de4fa4448a29dacd1b68b528033f165f65ff02c9`. Not flashed or boot-tested; DFD runtime initialization and exception dump path remain unverified.

## Backward-compatible thermal governor — 2026-11-27

The #110 build script previously requested `THERMAL_GOV_BACKWARD_COMPATIBLE` even though its Kconfig/source did not implement it, so the stock-config thermal policy was absent. Restored the stock governor object, Kconfig choice and default macro, and registration lifecycle hooks; asserted config, object, and linked registration symbol. Full image build/package and DT clock graph/ID audit pass. Image: `build/independent-kernel110-platform-base/boot/bl8000-independent-usb110-platform-base.img`, 7,870,464 bytes, SHA-256 `c76716525ee5645a12f991a1d8cc9f8b0fd4bfd037740388a64993e66c5573ac`. Not flashed or runtime-tested.

## MT6877 bus Systracker v2 — 2026-11-27

The active live/candidate DT has `/bus_dbg@10208000`, compatible `mediatek,bus_dbg-v2`, with two register windows and the infra control offset. Stock config enables `MTK_SYSTRACKER_V2`; #110 was missing the interface source and Kconfig/Makefile wiring. Staged the stock v2 interface/header, enabled it and asserted config, object, `systracker_init` linkage, DT compatible and infra offset. Full build/package and clock graph/ID audit pass. Image: 7,874,560 bytes, SHA-256 `a0b760dbc7cd11656977cb459f8904305afcbd5b9e19eb7d51da853d8d954a48`. Not flashed or runtime-tested.

The stock DRAM log-store driver is the next relevant diagnostic gap, but #110 DT currently lacks both stock `/chosen/log_store` metadata and the `mediatek,log_store` reserved-memory node. The stock reference describes `<0xdf1100 0x10000>` and a reserved region at `0x7ffbf000` size `0x40000`; reconcile these against #110's memory map before enabling the driver to avoid mapping unreserved or invalid memory.

## Bootloader DRAM log-store restoration — 2026-11-27

Resolved the preceding DT metadata gap using the BL8000 live DT. Restored `/chosen/log_store = <0xdf1100 0x10000>` and the `mediatek,log_store` reserved-memory range `<0 0x7ffbf000 0 0x40000>` with `no-map`. This tail carveout is beyond the candidate's declared normal memory end, so Linux won't allocate it as RAM; it matches the stock live reservation. Staged the stock log-store source and Kconfig/Makefile wiring; enabled stock config values `MTK_DRAM_LOG_STORE=y`, `ADDR=0x0011DF00`, `SIZE=0x100`. Build asserts config, linked object/initcall, chosen metadata, and reserved-memory properties. Full build/package and DT clock graph/ID audit pass. Image: `build/independent-kernel110-platform-base/boot/bl8000-independent-usb110-platform-base.img`, 7,876,608 bytes, SHA-256 `72a86e1e82d3f21b03764a3cd1f37d350d665ea7e1421df5440294deea688db0`. Not flashed/runtime-tested; SRAM header signature and DRAM buffer pointers are only knowable on the device.

## MMC inline crypto scope audit — 2026-11-27

> Historical finding; superseded by the grouped restoration documented below.

Stock config has `MMC_CRYPTO=y` and `BLK_INLINE_ENCRYPTION=y`; #110 currently omits both. This requires a real subsystem backport: candidate lacks block `keyslot-manager`, `bio-crypt-ctx`, `blk-crypto` and fallback sources/Kconfig, bio crypto context and request-queue KSM fields, MMC request keyslot/DUN fields, MMC core queue/host hooks, and AES/XTS config. The staged MT6877 MMC host currently compile-guards the optional crypto path because those APIs do not exist. It is a known outstanding storage feature; setting the symbol alone would be incorrect.

## Grouped ION, Mali, DRM, UFS and MMC integration build — 2026-11-27

- Completed the grouped #110 integration and package build. The image is 8,839,168 bytes, SHA-256 `d6d6f13b1a59a9241168894f3231ba8e8871a3df40ee30997c1f01f3246f1225` at `build/independent-kernel110-platform-base/boot/bl8000-independent-usb110-platform-base.img`.
- Restored the stock-config-selected `STAGING`/Android MTK ION path, including its DMA-BUF ABI fields/callbacks and reference tracking, ION page-pool reclaim accounting, MTK user-VA cache-maintenance routines, 34-bit Pseudo-M4U mapper, and active-DT MMDVFS PMQoS provider. The missing MMDVFS parent Kbuild and MT6877 SMI include path are now wired. Linked symbols include `mm_qos_add_request`, `get_virtual_port`, `mmdvfs_qos_get_freq_steps`, `m4u_mva_map_kernel`, `dma_buf_get/put`, and user-area cache routines.
- The output config includes `STAGING`, Android, ION/MTK_ION, Pseudo-M4U, Mali, MediaTek DRM, MTK QoS v2 and UFS Turbo Write. Object/link assertions passed. Clock audit: 117 consumers, 329 refs, 36 providers, zero unresolved/disabled/malformed refs or out-of-range IDs.
- The full compiler log has 507 warnings, including vendor format/initializer warnings; no compiler or linker errors. The exact ILI7807S panel source remains absent, so building the DSI core does not prove the BL8000 display works. The image was not flashed and candidate runtime behavior is unverified. Continue auditing stock-config and active-DT deltas before calling the platform foundation complete.

## OTP and CPU/MCUPM follow-up build — 2026-11-27

- Continued the grouped audit before building: live DT contains active `mediatek,mcupm` and `mediatek,cpumssv` nodes, and MT6877 platform Kconfig selects `MTK_CPU_MSSV` and `MTK_CPU_KORO`; enabled both in candidate #110. Stock config and LK partition evidence also confirm an `otp` eMMC partition, so restored its stock ioctl checks/helper and Kconfig wiring.
- Grouped build/package passed. The resulting image at `build/independent-kernel110-platform-base/boot/bl8000-independent-usb110-platform-base.img` is 8,839,168 bytes, SHA-256 `619891a8acc6e6297691dde807b35e0f2c5e9f5dae04d8badbbbeb6d8b2a926c`. Config assertions confirm OTP, CPU MSSV and KORO enabled; MMC block object compiled. Clock audit remains clean: 117 consumers, 329 refs, 36 providers, zero unresolved/disabled/malformed refs or out-of-range IDs. Log: `/tmp/kernel110-build.log`; 507 warnings, no compile/link errors.
- Not flashed or runtime-tested. Exact ILI7807S panel implementation is still absent; the remaining stock-config delta is mostly excluded peripheral stacks and optional diagnostics/services. The DTB inventory tool was run successfully on live `device-tree-live.dtb` (769 compatible rows, 664 nodes); the candidate's `dtb-usb2-only` is a MediaTek wrapped blob, so it must be unpacked before using that tool on it.

## Grouped memory-map and low-level DT restoration — 2026-11-27

- User requested that image builds follow the grouped audit and edits. The complete #110 package build passed after restoring the live 12-GiB `/memory` map and all 32 static `mblock` reservations, the live dynamic reserved-memory nodes, the 192-MiB SSMR CMA pool, and the 64-entry OF reserved-memory limit. Direct comparison against `diagnostics/hardware/device-tree-live.dtb` confirms all 32 `mblock` compatibles, `reg` values, and reservation flags match, except the intentional candidate `no-map` on `mblock-6-log_store`.
- Also retained the grouped TCPC MT6360 child and ODM vibrator node/config; stock-supported CPU MSSV/KORO and eMMC OTP remain enabled. Clock audit passes: 117 enabled consumers, 329 references, 36 providers, with zero unresolved/disabled/malformed references or out-of-range IDs.
- Current image: `build/independent-kernel110-platform-base/boot/bl8000-independent-usb110-platform-base.img`, 8,843,264 bytes, SHA-256 `ffb77796243e22a7f17dd08ed2dc276846e8f146ec3f9fd2c19714642ce7cd2f`; build log `/tmp/kernel110-build-memory-map.log`. Build completed without compile/link errors; log contains 507 warnings, including vendor diagnostics and linker notices.
- Refreshed candidate compatible inventory is `analysis/kernel110-candidate-dtb-nodes-20261127.tsv` (737 compatible rows / 632 nodes). This artifact has not been flashed or boot-tested. The exact live ILI7807S panel driver source remains absent; sensor/touch, camera, Wi-Fi/Bluetooth and modem/cellular remain outside scope.

## Key input and board thermal sensor coverage — 2026-11-27

- The active live DT also binds `/kp@10010000` (`mediatek,kp`) and `/gpio_keys`; #110 had retained these nodes but lacked `KEYBOARD_MTK` and `KEYBOARD_GPIO`. Restored the stock MediaTek keypad source/Kconfig/Kbuild and enabled stock one-key PMIC reset and `KPD_PWRKEY_USE_PMIC` options. Adapted one `wakeup_source_register()` call to this base kernel's API and removed two duplicate declarations in the supplied vendor keypad file. Both keypad and gpio-keys objects and linked driver/probe symbols are verified.
- Three live board thermal nodes (`mediatek,mtboard-thermistor1/2/3`) were being disabled even though these are thermal safety inputs, not the excluded ambient/motion/touch sensors. Restored their stock BTS/BTSMDPA/BTSNRPA thermal-zone drivers and the stock `MEDIATEK_MT6577_AUXADC` IIO driver; all four objects compile/link, all nodes remain active, and AUXADC `io-channels` references are now serviced. This also keeps the thermal driver stack aligned with stock configuration.
- Grouped build/package passed with all script assertions. Image: `build/independent-kernel110-platform-base/boot/bl8000-independent-usb110-platform-base.img`, 8,859,648 bytes, SHA-256 `f89a746c8b939b2b11875101e33fbfe40cb30b66b8e1bd8d67c56607d9656cc9`; log `/tmp/kernel110-build-input-thermal-final.log`. Clock audit: 117 enabled consumers, 329 refs, 36 providers; zero unresolved, disabled, malformed or out-of-range references. The compiler log reports 507 warnings and no compile/link errors.
- Re-exported candidate DT inventory (`737 compatible rows / 632 nodes`) and saved a full live-active versus candidate-enabled comparison to `analysis/kernel110-live-active-dt-gaps-20261127.tsv` (152 compatible entries over 148 paths). Remaining rows are classified by the existing scope: radio/modem, camera/codecs, touch/fingerprint/sensor, debug/firmware, secure multimedia and known unsupported panel nodes. The exact live TRULY ILI7807S source is still unavailable. The seven `/odm/led@*` nodes are legacy LED configuration data; stock Kbuild chooses the dedicated `LEDS_MTK_PWM` branch instead of the `MTK_LEDS` legacy driver, and the active PWM backlight is already covered.
- Not flashed or runtime-tested. Continue static low-level driver/config integration and keep prior candidates intact.

## MT6877 SPI host provider — 2026-11-27

- Reconciled the eight active live-DT `/spi0..spi7` hosts. All use `mediatek,mt6765-spi`; stock config enables `SPI`, `SPI_MASTER` and `SPI_MT65XX`, but #110 had SPI disabled. The generic base driver does not match this compatible, so staged the BL8000 vendor `spi-mt65xx.c`, including MT6765 DMA address extension support. Adapted `mtk_chip_config` with the five timing members expected by this vendor driver while preserving the base struct's existing members/order.
- Enabled SPI core/MT65XX and added build gates for all eight DT host matches, config, object and linked `mtk_spi_probe`. The touchscreen and fingerprint SPI clients remain disabled; the host infrastructure is independent of those clients. The `hct,tiny_lcm` child remains described in live DT, but its source driver is absent from the supplied source tree (stock has `TINY_LCM_SUPPORT=y`); no substitute was enabled.
- Grouped build/package passed. Image: `build/independent-kernel110-platform-base/boot/bl8000-independent-usb110-platform-base.img`, 8,880,128 bytes, SHA-256 `557bbe2adbd524f5a9188e399c08381cf3b5a74da9dfdfced83555b5c6b439f3`; log `/tmp/kernel110-build-spi-platform-final.log`. 507 warnings, no compile/link errors. Clock audit: 117 consumers, 329 refs, 36 providers, zero unresolved/disabled/malformed/out-of-range references.
- Candidate compatible inventory was regenerated. The active-DT gap list still contains 152 live-active compatible rows over 148 paths, primarily scope exclusions; it does not encode missing software drivers when their DT nodes are present (for example `hct,tiny_lcm`), so use it with the stock-config delta and driver-match audit rather than treating it as complete driver proof. Not flashed or runtime-tested.

## Follow-up exact-config reconciliation — 2026-11-27

- The current packaged #110 image was produced at 18:48 after the newer grouped script changes, not the earlier checkpoint recorded in some historical sections. Its `.config` and objects confirm `BLK_INLINE_ENCRYPTION`, fallback crypto, `MMC_CRYPTO`, MTK GPU/Mali r32p1, MTK DRM/DSI, SPI, keypad and prior platform layers were included. Image SHA-256 is `557bbe2adbd524f5a9188e399c08381cf3b5a74da9dfdfced83555b5c6b439f3`; build log `/tmp/kernel110-build-spi-platform-final.log`; clock audit is clean. It remains unflashed and untested on-device.
- Static comparison with the installed config found a meaningful DMA/IOMMU policy delta: stock enables `ARM64_DMA_USE_IOMMU` and caps large IOVA alignment with `ARM64_DMA_IOMMU_ALIGNMENT=9`; #110 already uses generic ARM64 `IOMMU_DMA` and MTK IOMMU v2, but lacked the stock 2-MiB alignment cap. The #110 build script now adds the compatible Kconfig parameter and applies the cap in `drivers/iommu/iova.c` while retaining the generic kernel's DMA-domain setup. This grouped source change is not in the existing image yet; it is pending the next integration build.
- Remaining material source/config gaps identified in the same review include active audio/AFE nodes with stock MT6877 audio config but no candidate audio driver stack, the active `mediatek,trusted_mem` node with stock `MTK_SSMR` disabled in the candidate, the active tiny-LCM client with absent source, and the exact ILI7807S panel driver absent from the supplied source tree. Audio and trusted-memory dependencies need classification against the platform-foundation boundary; do not mark those DT nodes serviced merely because their parent clocks are present. Panel/tiny-LCM support cannot be claimed from the available sources.
- The stock-only config delta also contains the explicitly excluded sensor, camera, radio/modem and secure multimedia stacks, plus broad Android/userspace, network, tracing and optional service selections. Those are not candidates for blind `scripts/config` enablement. Continue dependency review before the next grouped image build; preserve the current artifact and all earlier candidates.

## Boot-critical scope reconciliation — 2026-11-27 (no build)

- Refined the objective to kernel-entry stability and core architecture/SoC bring-up; functional peripheral stacks remain out of scope. The live vendor `.config` and candidate #110 `.config` were compared statically, and Kconfig dependency clauses were read directly; no build was run to infer dependencies.
- A concrete core mismatch: the candidate defconfig explicitly disables ARM64 CPU errata, ARMv8 feature support, EL0/EL2 hardening and the architected-timer out-of-line workaround, while the running vendor config enables them. The prior stock pstore identifies six CPU cores as MIDR `0x412fd050` (Cortex-A55) and two as `0x411fd410` (Cortex-A78); the A55 `ARM64_ERRATUM_1024718` workaround is directly relevant. The other stock erratum options are runtime alternatives and only activate on matching CPU revisions.
- The old #108 pstore also contains `CPU features: SANITY CHECK: Unexpected variation` for A55/A78 register values, but immediately reports all eight CPUs activated. The same warning exists in both candidate and vendor `cpufeature.c`, so this known heterogeneous-core warning is not, by itself, evidence of a boot-blocking source mismatch.
- Updated `tools/build-independent-usb110-platform-base.sh` to set/assert stock ARM64 errata (`826319`, `827319`, `824069`, `819472`, `832075`, `843419`, `1024718`, `1463225`, `1542419`, and timer `858921`), architectural features (`AFDBM`, `PAN`, `LSE`, `VHE`, `UAO`, `RAS`, `SVE`, `SSBD`, TTBR0-PAN), crypto acceleration and stock hardening switches. Kconfig closure is available in the supplied source; `843419` selects module PLTs when modules are enabled, and timer erratum `858921` selects the OOL workaround. `ARM64_ERRATUM_845719` is tied to COMPAT/AArch32, and `ARM64_TAGGED_ADDR_ABI` is not implemented by this candidate source; neither is required for kernel entry. The script passes `bash -n`.
- These edits are script/source preparation only. The packaged #110 image still has the prior config and was not rebuilt; `boot_a` currently contains the known recovery image. Current pstore remains stale #108 and expdb does not prove #110 handoff, so this static config gap is a correctness fix for the next grouped candidate, not a demonstrated cause of the observed reset.

## Follow-up boot-foundation closure audit — 2026-11-27 (no build)

- Rechecked the stock-only ARM/MTK symbols against the #110 build script, resolved candidate `.config`, and linked `System.map`. The actual MTK system timer (`MTK_TIMER`, `mtk_gpt_init`) and ARM architected timer are present; MTK GIC V3 extensions/target routing, MT6877 DEVAPC/DEVMPU, SMI, IOMMU, LPM/CPU idle, SCP-RV/DVFSRC, DRAM log-store, UART APDMA, RTC, and NVMEM LK devinfo are enabled and represented in the linked candidate. These are already in the platform foundation; no duplicate source additions are needed.
- Remaining nearby config deltas were classified: `MTK_SOCINFO` only exposes SoC identity to Android userspace and has no active DT device; `MTK_SPMTWAM` has no matching live-DT node; `MTK_CLKBUF_NFC` is consumed by the excluded NFC path; the stock `ARM64_DMA_USE_IOMMU` maps to candidate `IOMMU_DMA` plus the restored MTK IOMMU-v2 path and 2-MiB alignment cap. `MTK_GIC_EXT`, `MTK_QOS_FRAMEWORK`, and `MTK_QOS_V2` are in fact enabled in candidate config despite appearing in earlier raw config-delta excerpts.
- Set the stock command-line fallback and 8-CPU limit in the build script, alongside the previously prepared ARM64 errata/feature switches. The independent 4.19 branch does not define the vendor `CMDLINE_FROM_BOOTLOADER` choice symbol: `CMDLINE_FORCE` unset is already its bootloader-args mode, with `CONFIG_CMDLINE` used as fallback. Found that candidate Kconfig lacked stock `ARCH_NR_GPIO`; generic header therefore fell back to 512. Restored the option with the stock 256 default and explicit build-script set/assert. The complete image/package pass is in progress with this last Kconfig correction.

## Grouped SSMR/MTEE and IOVA alignment integration — 2026-11-27

- Completed the requested audit-first batch and successful #110 package build. Image: `build/independent-kernel110-platform-base/boot/bl8000-independent-usb110-platform-base.img`, 8,943,616 bytes, SHA-256 `c73d438b6107df4792d7fe048d345f2c8c7a0d200f3b734893d329c896ff429e`; build log `/tmp/kernel110-platform-integration.log`. The prior #110 package was replaced only after this successful build; older numbered candidates remain untouched. No image was flashed or boot-tested.
- Added stock-aligned `ARM64_DMA_IOMMU_ALIGNMENT=9` (2 MiB cap) and restored active-DT trusted memory: `MTK_SSMR`, trusted-memory subsystem, GenieZone/KREE core and the required GZ virtio/TIPC transport. Build assertions check the config and archived `gz_main`, `tz_system`, `trusty-ipc`, and `memory_ssmr` objects; linked `KREE_CreateSession` and `tmem_core_ssmr_allocate` are present. Disabled GZ IRQ support because its stock IRQ mapping emits the known GIC warning; Nebula DT subtree is disabled due to the incompatible SMC version logged on stock. Sensor, camera, Wi-Fi/Bluetooth and cellular/modem paths remain excluded.
- Full build/package and clock audit pass: 117 active consumers, 329 references, 36 providers, zero unresolved/disabled/malformed references or out-of-range IDs. Compiler log has 510 warnings, mostly existing vendor format/initializer diagnostics; no compiler or linker errors. The trusted-memory subtree retains format warnings that are explicitly non-fatal for its vendor `-Werror` policy.
- Active AFE/audio DT nodes remain without the stock MT6877 audio driver stack; that peripheral stack was not part of this platform-foundation batch. Exact ILI7807S/tiny-LCM sources also remain unavailable. Candidate runtime and boot behavior remain unverified; do not treat this package as flash-approved.
# Continuation note — 2026-11-27

User requested that kernel images be built after the audit and grouped changes, not after each edit. The current MMC inline-crypto integration build stopped on one API mismatch (`mmc_request.req`); that field and MMC request marker are now restored conditionally and populated during block request preparation. Continue static integration and active-DT review before the next full build. The latest earlier successful artifact is still the DRAM log-store image (`72a86e1e82d3f21b03764a3cd1f37d350d665ea7e1421df5440294deea688db0`); it does not contain the in-progress crypto additions. No candidate has been flashed.

The pending batch now also stages the stock Mediatek DRM/DSI subtree and MTK ION backend, enables Android ION and DT-required CMA, restores UFS inline-crypto/HPB/Turbo Write config, and adds the active MT6877 PWM/backlight drivers. It disables the standalone MT6877 MIPI-TX PHY driver to avoid duplicate binding to the same compatible. Active DSI panel `truly,ili7807s,120hz,vdo,dj` still has no C source in the supplied decompiled tree; the available TD4330 panel driver is not interchangeable. Do not claim complete panel support. The one integrated compile/package pass is deferred until the batch is audited.

