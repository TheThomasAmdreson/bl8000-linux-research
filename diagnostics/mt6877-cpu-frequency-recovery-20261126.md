# MT6877 CPU frequency path: recovery notes

## Evidence from the independent-kernel run

The independent kernel has `CONFIG_CPU_FREQ` and `CONFIG_CPU_IDLE` disabled. Its saved pstore log nevertheless shows PSCI starting secondary CPUs and bringing all eight online, including CPU6 and CPU7 (MPIDRs `0x600` and `0x700`). CPUFreq is therefore not required for CPU7 selection or secondary-core bring-up. It controls the later frequency/voltage operating point and scheduler capacity updates.

The live stock DT already describes all eight CPU nodes and `cpu-map`: A55 CPUs0–5 and A76 CPUs6–7. It gives each node a nominal `clock-frequency` of 2 GHz, points the two groups at separate OPP tables, and sets scheduler capacities to 273 (A55) and 1024 (A76). CPU7 therefore has its own MPIDR, CPU type, OPP-table reference and capacity entry in the DT. `clock-frequency` is descriptive; actual PLL state is read by the platform DVFS driver.

## Stock-kernel reverse engineering

The stock `vendor-4.19.Image` was loaded into the saved Ghidra project at `0xffffff8008080000`. Forced function creation made the previously unlabeled entries decompilable. The export is `diagnostics/vendor-cpufreq-ghidra-force-functions.txt`.

Confirmed stock symbols and behavior:

- `_mt_cpufreq_pdrv_probe` (`0xffffff80088f5ea0`) initializes the CPU DVFS topology, maps/initializes platform state, reads current PLL rates for three domains, synchronizes each current rate to its OPP table, and registers CPU online handling.
- `_mt_cpufreq_target` (`0xffffff80088f68e8`) resolves a CPU to a DVFS cluster, clamps the requested index to the cluster's min/max bounds, then dispatches the frequency change through the platform DVFS path.
- `mt_cpufreq_dts_map` (`0xffffff80088fbd24`) requires `mediatek,mt6877-apmixedsys` and `mediatek,mcucfg-dvfs`; it maps both MMIO regions and fails if either is missing.
- Stock cluster metadata is Little/LL on CPU0 (shared by CPUs0–5), Big/L on CPU6 (shared by CPUs6–7), and CCI as a third DVFS domain. The public cluster mask helper treats CPUs6 and 7 as the Big cluster.

The extended export `diagnostics/vendor-cpu-topology-ghidra.txt` covers the stock secondary CPU and topology path:

- `smp_init_cpus` enumerates the DT CPU nodes and validates each logical CPU through its selected `cpu_operations` implementation. `smp_cpu_setup` invokes that CPU's `cpu_ops->cpu_init(cpu)` and only marks it possible after success. On this device the live DT selects `enable-method = "psci"`; it does not select spin-table or a guessed per-core PLL sequence.
- `smp_prepare_cpus` sets up CPU topology and invokes the selected CPU operations' prepare callback for secondary CPUs.
- `topology_parse_cpu_capacity` reads `capacity-dmips-mhz` from each CPU node. `topology_normalize_cpu_scale` divides each raw capacity by the maximum and scales to 1024. This is the scheduler's little/big performance ranking path, separate from CPUFreq.
- The observed pstore confirms the same path completed: PSCI 1.1 was detected; CPUs0–5 (MIDR `0x412fd050`) and CPUs6–7 (MIDR `0x411fd410`) all reached “Booted secondary processor”; the kernel reported eight online CPUs.

The independent kernel's embedded live DT already has the matching PSCI methods, MPIDRs, CPU types, cpu-map, OPP references, and capacity values. Its kernel source already contains the generic ARM64 PSCI/SMP and `arch_topology` implementations. So there is no missing CPU7 bring-up routine to recreate from the vendor binary.

The pstore does report `Unsupported CPU feature variation detected` after the A55/A76 register comparisons. That is a separate generic ARM64 feature-register sanity/taint warning; it does not stop PSCI from bringing up CPU6 or CPU7. The concrete differences logged are `SYS_CTR_EL0` plus AArch32 feature registers (`SYS_ID_ISAR4_EL1`, `SYS_ID_PFR0_EL1`, `SYS_ID_PFR1_EL1`). I have not weakened those architectural checks: the `SYS_CTR_EL0` cache-granule difference is also treated as strict by this 4.19 kernel, so hiding the warning without a hardware-safe compatibility rule would be an unsafe workaround.

## Source-code recovery boundary

Correction: `sources/bl8000-linux-4.19/` is a Xiaomi `ruby-s-oss` reference tree, not BL8000 kernel source. Its cpufreq files are not evidence that the same implementation or register sequence exists in the BL8000 stock binary. The stock behavior above comes from Ghidra analysis of `vendor-4.19.Image`; any new driver code must be reconstructed and checked against that binary and the live DT. The Xiaomi tree may help explain common MT6877 definitions, but must be labeled as a reference and not copied wholesale.

The independent kernel currently leaves CPU PLLs and voltages at LK-programmed settings. A safe source-level DVFS port still requires recovering the exact BL8000 PLL/divider/regulator sequence and its dependencies; the present startup evidence does not show CPUFreq is needed to bring CPU6/7 online.

## Porting boundary

The independent build tree does not contain a BL8000 MT6877 DVFS implementation; its generic MediaTek cpufreq driver does not list MT6877. The Xiaomi reference CPUFreq source has platform/framework dependencies (MTK regulator/PMIC wrappers, PPM, EEM, PLL/frequency-hopping helpers, devinfo and MTK platform headers). It cannot safely be enabled by toggling `CONFIG_CPU_FREQ` alone or by substituting `cpufreq-dt` while the CPU PLL clock provider and regulator path are absent.

No CPU frequency or voltage writes have been added to the independent kernel. The next implementation step is to port the MT6877 clock/PLL and regulator dependencies needed for a controlled DVFS transition, then wire the recovered cluster/OPP path into the independent kernel. Until then, preserve LK-programmed CPU PLLs and voltages; do not test an incomplete DVFS path on the phone.

## 2026-11-27 current-tree correction

The preceding “no CPU frequency or voltage writes have been added” statement describes an earlier audit state and is no longer current. Candidate #110 currently enables and links the MT6877 CPUFreq platform implementation, PMIC regulator path, EEM/PTPOD, FHCTL, MCUPM and PPM. The candidate has not been run on the phone, so its DVFS runtime behavior remains unverified.

The exact installed stock config enables `MTK_CPU_FREQ`, `MTK_TINYSYS_MCUPM_SUPPORT`, `MTK_FREQ_HOPPING`, and PTPOD; stock pstore records CPUFreq probe, four regulator mappings, energy-model success, Little/Big OPP tables and PPM COBRA initialization. The current build asserts the MT6877 CPUFreq, EEM, FHCTL, MCUPM, PPM objects and strong linked CPU voltage/frequency/leakage functions.

During revalidation, `CONFIG_MTK_PLATFORM="mt6853"` was found selecting `ppm_v3/src/mach/mt6853` despite `CONFIG_MACH_MT6877=y`. The candidate now selects `mt6877/` first and builds that exact PPM backend. See `diagnostics/kernel110-platform-base-status-20261127.md` for the current image/hash and broader audit status. No image was flashed.
