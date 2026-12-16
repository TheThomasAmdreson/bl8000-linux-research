# Device-tree audit: boot clocks and watchdog

Compared the stock boot DTB with the DTB used by #90/#91. The only changed USB-node properties are:

- `phys`: stock U2+U3 list reduced to U2 only;
- `maximum-speed`: `super-speed` reduced to `high-speed`;
- `mediatek,usb3-drd`: removed.

No other DT nodes/properties differ in the decompiled FDT comparison.

## Watchdog is already described in DT

`/toprgu@10007000` is present with:

- compatible list `mediatek,mt6877-wdt`, `mediatek,mt6589-wdt`, `mediatek,toprgu`, `syscon`, `simple-mfd`;
- `reg = <0 0x10007000 0 0x1000>`;
- interrupt 0x6d;
- `mediatek,rg_dfd_timeout = <0x1ffff>`.

The #73 MTK WDT driver matches the existing `mediatek,mt6589-wdt` compatible and maps this MMIO range. Its probe does not call the clock framework and its binding does not require a `clocks` property. Adding a guessed WDT clock entry would not be supported by this driver.

## Clock providers are already present

The USB clock provider nodes in the DT are present and retain their stock properties:

- `syscon@10000000`: `mediatek,mt6877-topckgen`, one clock cell;
- `syscon@10001000`: `mediatek,mt6877-infracfg_ao`, one clock cell;
- `syscon@1000C000`: `mediatek,mt6877-apmixedsys`, one clock cell;
- DRAM node `mediatek,mt6877-dramc` has `dram_type = <8>`.

The USB controller retains the stock four clock inputs and names (`sys_ck`, `ref_ck`, `dma_ck`, `host_ck`) plus `mediatek,clk-mgr`, `mediatek,spm-mgr`, `mediatek,force-vbus`, and `usb-role-switch`. The #90 log confirms the custom `COMMON_CLK_MT6877_USB` subset registers and reads `dram_type=8`, retaining LK-selected rates. The stock DT has no `assigned-clocks` properties; the recovered USB PLL driver intentionally has no `set_rate` implementation and its muxes are read-only, so inventing assigned parents/rates is unsafe.

## Conclusion

There is no missing watchdog or USB clock node to add to the DT used for #90/#91. The watchdog node and clock providers are intact; the current DT changes only remove the U3 USB path and cap the gadget at USB2 High-Speed. The #91 post-run pstore was stale and lacked the `BL8000_USB91` marker, so it does not show whether Linux reached the watchdog or clock probes. Do not treat the lack of host USB enumeration as evidence that one of these existing DT nodes is missing.

## Independent kernel integration

The independent kernel source is `sources/linux-4.19.191-kernel70-usb`. Its original `drivers/watchdog/mtk_wdt.c` did not preserve an LK-enabled timer: probe stopped it before registering with the watchdog core. Candidate #91 had been replacing that file temporarily with the recovered implementation from kernel73, so stock handoff behavior was present in the #91 build but absent from the maintained kernel70 source.

The recovered driver is now integrated into kernel70. It reads the inherited `WDT_MODE_EN` state, marks the device `WDOG_HW_RUNNING`, applies the stock DT `mediatek,rg_dfd_timeout` to `WDT_LATCH_CTL2`, programs the 31-second heartbeat/reload, and registers the running watchdog with the core. The #91 build script now consumes this source directly; watchdog options remain explicit in that diagnostic build profile rather than being silently enabled in the baseline defconfig.

The USB clock subset recovered from stock is already in kernel70 at `drivers/clk/mediatek/clk-mt6877-usb.c`; #86 logs show it registering before the MTU3 attach path. The concrete missing independent-kernel piece found in this review was the persistent stock-compatible watchdog implementation, not another DT clock node. Rebuilt the #91 diagnostic image after removing the temporary copy step; build completed. Image: `build/independent-kernel91-from86-usb2-watchdog/boot/bl8000-independent-usb91-from86-usb2-watchdog.img`, 5,666,816 bytes, SHA-256 `84e609ced8827bb9c94e80eef45e9402ed599838abf397d76ab48b9d402c9369`. It has not been flashed; the device recovery state is unchanged.

## CPU, memory, and early platform description

The full live platform tree is recorded in `sources/bl8000-linux-4.19/device/blackview/bl8000/reference/vendor-live.dts`. It describes eight CPUs (six Cortex-A55 and two Cortex-A76), PSCI CPU bring-up, CPU OPP tables, the 12 GiB DRAM range at `0x40000000`, reserved-memory regions, PSCI, GICv3, and the ARM architectural timer. The independent #91 config enables `SMP`, `ARM_PSCI_FW`, `ARM_GIC_V3`, `ARM_ARCH_TIMER`, and `OF_RESERVED_MEM`, so the core CPU/memory/interrupt/timer boot plumbing is present.

The #91 image embeds the complete device tree (in a single-entry Android DTBO table), with the USB2 changes applied to the stock tree; it is not a CPU-less fragment. The independent kernel does not currently build a replacement BL8000 DTS from source. Added build-time checks to `tools/build-independent-usb91-from86-usb2-watchdog.sh` so future #91 images fail if the embedded tree lacks the six A55 nodes, two A76 nodes, PSCI/SMC declarations, or the BL8000 RAM range. Other vendor-described facilities such as CPU frequency/idle states, thermal management, and MediaTek power domains are disabled in the diagnostic config. They are runtime power-management features, not missing CPU or RAM descriptions, and should be enabled only with their matching drivers and after checking stock-kernel early-init evidence.

The #90 pstore confirms that Linux actually brought up CPU6 and CPU7 (`0x600` and `0x700`) and reported `smp: Brought up 1 node, 8 CPUs` by 5.7 ms. The CPU OPP tables are present in the FDT, but `CONFIG_CPU_FREQ` is disabled in the independent config, and the in-tree MediaTek cpufreq driver does not list MT6877 as a supported compatible. Therefore Linux starts CPU7, but does not consume the per-cluster OPP tables to perform CPU frequency/voltage scaling; clocks remain at the LK handoff state unless another firmware mechanism changes them. The #91 build now validates CPU topology and PSCI/SMC plus RAM properties before packaging. Rebuilt image SHA-256 with these assertions: `9fd0a13f1671187af4ba15d519fe0cc6af440b748fe2247deb8216e13ec0f015`.
