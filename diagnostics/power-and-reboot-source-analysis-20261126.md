# BL8000 poweroff and reboot-to-bootloader source analysis

Date: 2026-11-26

This note records source-level findings for the independent 4.19 port. The vendor Image was used only to corroborate symbols and control flow; future work belongs in maintainable C drivers and DT, not binary patches.

## Poweroff

The independent kernel currently falls back to the arm64 PSCI `SYSTEM_OFF` callback. The decompiled vendor `psci_sys_poweroff()` calls firmware function `0x84000008` and returns if firmware returns. This matches the observed behavior: `poweroff` and `poweroff -f` return to the live shell instead of cutting power.

The BL8000 vendor source takes a different path:

1. `drivers/misc/mediatek/rtc/mtk_rtc_common.c:rtc_device_init()` assigns `pm_power_off = mt_power_off`.
2. `mt_power_off()` calls `rtc_bbpu_power_down()`, which enters `hal_rtc_bbpu_pwdn()`.
3. `drivers/misc/mediatek/rtc/mt6358/mtk_rtc_hal.c` performs RTC BBPU/alarm sequencing, then calls `rtc_bbpu_pwrdown(true)`.
4. `rtc_bbpu_pwrdown()` calls `PMIC_POWER_HOLD(0)`. The BL8000 live tree identifies its PMIC as **MT6359** (not MT6358). In the MT6359 register map this is `PPCCTL0` (`0xa08`), bit 0 (`PMIC_RG_PWRHOLD`). The vendor PMIC implementation accesses it via the PMIC wrapper/register API.

Candidate #109 now adds the vendor MT6877 PMIC wrapper source, the four PWRAP clock paths used by the live DT, and `drivers/power/reset/mt6359-poweroff.c`. The callback obtains the parent's wrapper regmap and clears `PPCCTL0[0]`, with a readback log. It never treats `0xa08` as an AP physical address. This is the first source-port slice for poweroff, not the full vendor RTC shutdown sequence: RTC alarm cleanup, sparse-alarm handling, and charger/KPOC behavior still need a later RTC/MFD port. No PMIC action has yet been tested on-device.

The #109 source tree is `sources/linux-4.19.191-kernel109-mt6359-poweroff/`; its builder is `tools/build-independent-usb109-mt6359-poweroff.sh`. The image built successfully and includes both `pwrap_probe`/`pwrap_node_to_regmap` and `mt6359_power_off` symbols. Image: `build/independent-kernel109-mt6359-poweroff/boot/bl8000-independent-usb109-mt6359-poweroff.img`, SHA-256 `62d522cb2816068bde600ac13015e9f8b00b350a6d7f0b13e32753a220da9e7a`. It has not been flashed.

## Reboot to fastboot

Vendor `mtk_wdt_restart()` is a watchdog reset loop; it does not interpret a reboot command. The boot target is selected earlier by the reboot-mode notifier:

- BL8000 DT `toprgu@10007000/reboot-mode`: compatible `syscon-reboot-mode`, offset `0x24`, mask `0x0f`, `mode-bootloader = 3`.
- Generic `drivers/power/reset/syscon-reboot-mode.c` registers the reboot-mode writer. `RESTART2("bootloader")` should write magic `3` to that syscon field before the reset handler runs.
- The independent #108 source adds a readback log to the generic writer. Hardware testing reset the phone, but it returned to LK/reloader rather than enumerating fastboot. This means the syscall/reset path is live, while LK's interpretation of the selected mode remains unproven.

Do not claim fastboot is fixed until the write/readback is captured from the same boot and the next USB state is actually fastboot. If readback is `3`, next investigation is LK's boot-mode table/fastboot entry conditions and whether the register survives the reset; if it is not `3`, debug DT syscon mapping/notifier registration first.

## Screen image and backlight

Backlight PWM and the DSI panel are separate devices. Setting backlight to zero only dims the panel; it does not clear the image retained by the LCD. The independent kernel does not yet bind a DSI/panel driver, so the source-level display-off/sleep-in sequence and panel rail shutdown still need porting before a clean screen-off can be expected.

## Source locations

- Vendor RTC shutdown: `sources/bl8000-linux-4.19/drivers/misc/mediatek/rtc/mtk_rtc_common.c`
- Vendor MT6359 RTC sequencing is selected by `CONFIG_MTK_PMIC_CHIP_MT6359`; the vendor source names the shared implementation directory `rtc/mt6358/`.
- Vendor PMIC hold implementation: `sources/bl8000-linux-4.19/drivers/misc/mediatek/pmic/mt6359/v1/pmic_initial_setting.c`
- MT6359 `PPCCTL0`/`PWRHOLD`: `sources/bl8000-linux-4.19/include/linux/mfd/mt6359/registers.h`
- BL8000 live reboot-mode DT: `sources/bl8000-linux-4.19/device/blackview/bl8000/reference/vendor-live.dts`
- Independent reboot-mode implementation: `sources/linux-4.19.191-kernel106-backlight/drivers/power/reset/syscon-reboot-mode.c`

No device image was built or flashed as part of this source inspection.
