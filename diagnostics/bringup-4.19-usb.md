# BL8000 4.19 USB bring-up target

## Target

Build a 4.19.191 ARM64 kernel for the BL8000 that reaches the already proven
Alpine initramfs and exposes its interactive USB ACM shell. The camera is out
of scope for this first boot.

## Known-good boot path

`usb-probe-first-boot.md` records a successful ordinary LK boot of the stock
4.19.191 kernel with Alpine 3.24.3. The initramfs enumerated as Linux USB ACM,
and `uname`, `/etc/alpine-release`, and `/proc/1/comm` were read over the serial
shell. LK's `fastboot boot` RAM path panics before kernel handoff, so the
temporary test image must be installed through the normal boot partition path.

For the first custom-kernel comparison, preserve the known-good boot header,
vendor DTB, and Alpine initramfs; change only the kernel payload. The probe
booted with this DTB and initramfs before, so this isolates kernel and early
USB-controller differences.

## BL8000-specific build profile

`tools/build-bl8000-4.19-usb.sh` starts from the saved live BL8000 kernel
config (`reference/hardware/running-kernel-config.txt`), leaves MT6877/MTU3
support selected, and explicitly enables configfs ACM. It disables the camera
and optional charger features that are unrelated to early boot. The output is
`build/bl8000-4.19-usb-out/arch/arm64/boot/Image.gz`.

The 4.19 source checkout contains MT6877 BSP code used as the SoC support
base. The build profile and board data are Blackview-specific; Redmi board DTS
and Redmi config are not used. The initial test deliberately keeps the captured
BL8000 vendor DTB instead of substituting a Xiaomi board DTB.

## Success condition

After packaging the new kernel with the unchanged known-good DTB and Alpine
ramdisk and booting through the ordinary LK boot path, the host must see the
USB ACM gadget and accept an interactive shell. Camera and other peripherals
are later work.

## First custom-kernel attempt

The build completed with Android Clang r383902 / Clang 11.0.1. The kernel is
`build/bl8000-4.19-usb-out/arch/arm64/boot/Image.gz` (SHA-256
`143aa146120a2880d1158742f3565551180c6d39fa5e1f65ced7755302f81c37`). The
test boot image is `build/bl8000-4.19-usb/bl8000-4.19-usb.img` (17,508,352
bytes; SHA-256
`e82cf605e08cc61dcefa60d6e641ceb772d5f6e95043f88858195d6b89d8d28a`). It
keeps the captured stock DTB and known-good Alpine ramdisk, and adds
`sku=bl8000` to the command line for the imported HWID-dependent SoC code.

The image was flashed to `boot_a` only. LK displayed Orange State, then the
screen went black and the phone rebooted repeatedly. The host saw transient
MediaTek Preloader USB IDs `0e8d:2000` / `0e8d:0003`; it never enumerated the
Alpine ACM gadget. This places the failure after LK accepts the image but
before the USB shell comes up; it does not yet prove whether the kernel panics
before init or init/USB setup fails.

Recovery was completed by restoring only `boot_a` from
`backups/boot/boot_a-current-before-flash.img` (64 MiB, SHA-256
`0759ee8eccce886bfe58087d3994c787830d4c2cafe75098d1937a7002f3076a`). The
phone returned to Android and ADB reports Linux `4.19.191+`, Android release
13, slot `_a`. The stock image and all other partitions remain untouched.

Blackview documents Power + Volume Up as its recovery-entry combination:
<https://support.blackview.hk/faq/367>. If recovery offers “Reboot to
bootloader” / “Fastboot”, use that and do not select a wipe/reset option.
Before another flash, investigate the early kernel handoff and capture usable
panic evidence.

## Panic found in pstore

After restoring stock and booting Android, the previous boot's ramoops console
was recovered to `diagnostics/pstore-after-4.19-usb-test.txt`. It records an
early kernel Oops in `iio_read_channel_processed`, called by
`mtkts_btsquiet_get_hw_temp` during the `mtkts_btsquiet_init` thermal-zone
registration path. This happens before init or the Alpine USB gadget can start.

The imported MT6853 thermal-zone list included `mtk_ts_quiet.o`, while the
BL8000 is MT6877. At the time of the panic, the driver's `thermistor-ch4` IIO
channel was unavailable. The MT6877 build now omits only this BTSQUIET zone;
other thermal drivers remain enabled. The rebuilt kernel ELF contains no
`mtkts_btsquiet` or `mtk_ts_quiet` symbols.

The rebuilt image is `build/bl8000-4.19-usb/bl8000-4.19-usb.img` (17,504,256
bytes; SHA-256
`060ba616549f44caf52290bada05dbb01d45f1459de3d54d5905a82d9207ef4f`). It is
within the 64 MiB `boot_a` limit. It was flashed to `boot_a` after checking
product `k6877v1_64_k419`, active slot `a`, and partition size `0x4000000`.
The phone entered another reboot loop and did not expose Alpine USB ACM. The
saved stock `boot_a` image was restored and Android booted; pstore was read to
`diagnostics/pstore-after-btsquiet-fix-test.txt`.

The second panic is the same NULL-IIO failure pattern, now in
`mtkts_btsntc_init -> mtkts_btsntc_get_hw_temp -> iio_read_channel_processed`.
The active vendor device tree exposes only `thermal-sensor1`, `thermal-sensor2`,
and `thermal-sensor3`. The imported MT6853 `mtk_ts_ntc` driver binds to
`thermal-sensor6`, which is absent, while its initcall still registers a zone
and reads the missing channel. The MT6877 Makefile guard now omits both this
zone and BTSQUIET. The trace also contains nonfatal WARNs from the MT6877 LVTS
driver reporting a missing watchdog API; the fatal Oops occurs later in
BTSNTC.

## Follow-up image with both absent zones omitted

The next image omits `mtk_ts_quiet.o` and `mtk_ts_ntc.o` for MT6877. The
kernel ELF has no `mtkts_btsquiet`, `mtkts_btsntc`, `mtk_ts_quiet`, or
`mtk_ts_ntc` symbols. Image SHA-256:
`2ac2875e61224cbaa95d1f3fdbbe8b48d00f29daa1812cd2f3052917fad5002b`;
boot image SHA-256:
`818547174255348122c4f159f08a8356eb8dffc454dce9d4c1335e2ef8051596`.

It was flashed to `boot_a` and rebooted. The host saw no Fastboot, ADB, or
Alpine ACM device. The stock `boot_a` backup was restored, Android booted, and
the new ramoops log was saved as
`diagnostics/pstore-after-btsquiet-btsntc-omission-test.txt`.

The next panic is `mtkts_btsflash_init -> mtkts_btsflash_get_hw_temp ->
iio_read_channel_processed`, again with a NULL IIO channel. The BL8000 active
DT contains only thermal sensors 1 through 3; the imported MT6853 flash and
Wi-Fi zones require sensors 8 and 7 respectively. The MT6877 guard now omits
all four mismatched legacy zones (quiet 4, NTC 6, Wi-Fi 7, flash 8), while
retaining zones tied to sensors 1 through 3 and the SoC's LVTS thermal driver.

## Follow-up image with all absent thermistor zones omitted

The next image was built after excluding the four zones above. Its kernel ELF
has none of their driver symbols. Image SHA-256:
`d91d36f3bd69a7ebff9fa0446984476365a60684fea185efb1970a1b27c12ad8`;
boot image SHA-256:
`2bc588da784e6b9954f07c1f08a8356eb8dffc454dce9d4c1335e2ef8051596`.

It was flashed to `boot_a` and rebooted. The phone entered another boot loop;
the host saw no USB ACM, Fastboot, or ADB, so this attempt's failure is not
yet identified. The saved stock `boot_a` backup was restored and Android
booted. Unlike the prior attempts, `/sys/fs/pstore` was empty after recovery.
The LK/PLLK dump was saved as `diagnostics/lk-pllk-after-thermal-zones-test.txt`;
it contains bootloader initialization logs but no definitive kernel panic
reason.

## USB PHY panic and initramfs marker

`tools/usb-probe-init` signals entry into Alpine `/init` by setting the
backlight to 15, 200, 15, then 100 (clamped to the panel's max brightness).
That marker was included in the next image (boot image SHA-256
`a5a96e0e9ef15db7de0e690b30620628c3dfb1ce0f6f4be22365e155be0de693`). The
new pstore log is saved as `diagnostics/pstore-after-initramfs-marker-test.txt`.

The kernel passed the four mismatched thermistor zones and then panicked at
`mtu3_driver_init` around 5.16 seconds, before `/init` could run. The trace is
`mtu3_probe -> devm_of_phy_get_by_index -> mtk_phy_xlate -> phy_parse_property
-> extcon_parse_cmdline -> strlen(NULL)`. `get_hw_sku()` returned NULL because
the Blackview boot supplies no Xiaomi SKU to that API. The active USB2 PHY DT
has the generic `mediatek,eye-*` tuning properties, so the PHY code now uses
those when SKU is unknown; the HWID getter also returns an empty string for an
unset SKU. The initramfs marker therefore was not expected to flash on this
attempt. Stock `boot_a` was restored and Android booted after capture.

## Independent 4.19 hardware test and LK DTB conflict

The independent kernel includes the MT6877 USB clock provider, LK devinfo NVMEM provider, T-PHY calibration and ACM support. Its Alpine initramfs no longer requires `/dev/console` before PID 1 continues. The freshly rebuilt kernel and ramdisk hashes are `9ab733f692d191a0e4190aeb1e0d20ddd22cf18676598efd3b3ce6aa78b73237` and `4636a52260d3f79da68309bfa7e5d7054da5a566850275a90ef35b76e6dc5c29`.

The first hardware candidate, `build/independent-4.19/boot/bl8000-independent-usbdiag.img` (SHA-256 `89fa3bf043f2ba2df3f4206941ffc6dddbde30bab161ccc0867c1961d05f4030`), was flashed to `boot_a`. The phone bootlooped without exposing ACM. After re-entering fastboot, `build/alpine-stock-screenoff/alpine-stock-screenoff.img` (SHA-256 `7f77a4f6a2a194fab842f53ef8ca7b24e25e5a86121783f20c776a6b80329216`) was flashed back to `boot_a`. This recovery was confirmed over ACM: `uname` reported stock `4.19.191+`, Alpine release `3.24.3`, and the USB gadget enumerated as `1d6b:0105` with both CDC ACM and RNDIS interfaces. `/sys/fs/pstore` was empty.

The failed run's expdb is readable from the recovery Alpine as `/dev/sdc3`. Its filtered extract is saved at `diagnostics/lk-after-independent-boot-test.txt`. For the test kernel size `0x0011c618`, LK reports `reserved_memory_conflict_check:1728 failed i:15 0:1:1:1` followed by `reserved_memory_conflict_check fatal error keep while (1)`; this precedes `booting linux`/the kernel handoff. The test DTB had added a fixed `ramoops@48090000` node. The stock boot DTB does not; LK's successful runtime tree already reserves that same range as `mediatek,pstore` (`mblock-16-pstore`). The duplicate reservation is the leading explanation for the LK fatal conflict, so this failure does not yet test whether Linux accepts LK's DTB handoff.

## Watchdog-enabled independent image (2026-11-25)

The stock DT's `10007000.toprgu` has compatible `mediatek,mt6877-wdt`, `mediatek,mt6589-wdt`, `mediatek,toprgu`; independent Linux 4.19.191 matches the fallback `mediatek,mt6589-wdt` and stops the timer during probe. The independent config had `CONFIG_WATCHDOG` disabled, while stock runtime dmesg showed a 31-second MediaTek watchdog. Enabled `CONFIG_WATCHDOG=y` and `CONFIG_MEDIATEK_WATCHDOG=y` in `arch/arm64/configs/bl8000_initramfs_defconfig`.

Rebuilt image: `build/independent-4.19/boot/bl8000-independent-usbdiag-stockdtb.img`, 5,392,384 bytes, SHA-256 `534e5867418d2373b690c78c86a197df9c049e525c3210a5e2b37a2ed23d628a`. It was flashed to `boot_a` from fastboot and rebooted. User reports the display remained at Orange State until forced shutdown. The phone then returned to fastboot; LK/PLLK was saved to `diagnostics/lk-pllk-current-fastboot.txt`, and the known Alpine recovery image was flashed back to `boot_a` to access pstore and expdb over ACM. The pstore contents in `diagnostics/pstore-after-watchdog-enabled-test.txt` are from the previous successful independent-kernel image `#6`: they show `/init` and ACM binding, so they do not describe the watchdog-enabled run. The filtered LK expdb is in `diagnostics/lk-expdb-after-watchdog-test.txt` and its tail/context in `diagnostics/lk-expdb-watchdog-tail.txt` and `diagnostics/lk-expdb-watchdog-kernel-context.txt`. Latest test's LK entry reports `kernel real kernel_sz=0x0011c617`, but no subsequent `booting linux` or `jump to K64` appears in that saved trace; the latest log ends during firmware/memory setup, after VPU/modem preload. This points to an LK-side stall before logged Linux handoff, but we do not yet have a definitive error line. Current `boot_a` is the working Alpine stock-kernel recovery image. Do not use `fastboot boot`; LK's RAM boot path panics before Linux handoff.

A corrected stock-DTB candidate was built as `build/independent-4.19/boot/bl8000-independent-usbdiag-stockdtb.img` (initial SHA-256 `126eb4cb8d42754c87e1cdce608658cbec4b1a3eeb390eca8befa3c93ca0b0f8`). `tools/prepare-independent-usb-dtb.py` starts from the original boot-image DTB and changes only MTU3 `dr_mode` to `peripheral`; it does not add a second ramoops reservation. This version was flashed and pstore later proved it reached `/init` and bound ACM. A watchdog-enabled rebuild subsequently replaced that file and was tested separately; see the watchdog section above. The confirmed Alpine recovery image is now installed in `boot_a`. Do not use `fastboot boot`: LK's RAM boot path panics before Linux handoff.

## LK secure-call candidate for the Orange State stall

Comparing `diagnostics/lk-expdb-watchdog-map-context.txt`, the known successful kernel `0x0011c618` run logs `Map 0x40000000 to 0x8e000000 for MD1`, then logs the MD-bank-remap result lines and next map one millisecond later, then hands off to Linux. The watchdog image (`0x0011c617`) has a partial `Map ... for M` line as its last entry; no following `[md_bank4_remapping_by_slot] addr` or `BANK4_MAP` line is present.

Ghidra analysis of the saved LK binary shows the map message in `FUN_4604f9c4`, immediately before a loop calling `FUN_460229cc`. That helper first logs `[md_bank4_remapping_by_slot] addr`, then invokes SMC function ID `0x8200040b`; its callee executes `smc #0` at `0x4603580e`. See `diagnostics/lk-dtb-analysis.md` for REA Evidence IDs and function details. Since the watchdog trace lacks even the helper's pre-SMC log, the exact stop point could be in the map logger, the helper entry/log, or the SMC. The secure-world meaning of `0x8200040b`, its input values during both runs, and whether the call was reached remain unknown. This is a bounded lead, not a confirmed root cause. The phone remains on Alpine recovery; do not repeat the same watchdog image until the divergence is better understood.

## DTBO table correction after review of LK errors (2026-11-25)

The old MTU3 DTB patcher had a real table-metadata bug. The 64-byte prefix in the input is Android's big-endian DTBO table header plus its single entry, not an LK wrapper. The patched FDT grew by 8 bytes, but the helper wrote the table `total_size` little-endian and did not update the entry's `dt_size`. The failed candidate therefore contained a 189725-byte table whose big-endian `total_size` decoded as `0x1de50200`; the entry size was still 189653 while the FDT was 189661.

This matched the earlier candidate LK trace's `get_dfd_size_from_dts: error: kernel fdt is NULL!` and fallback AP/MD shared-memory layout (`0x910000`). The successful stock boot finds its kernel FDT and uses `0x1d0000`. `tools/prepare-independent-usb-dtb.py` validates the table and updates both size fields in big-endian. Corrected candidate SHA-256: `b0e787c9a1c3080ec7d4dca1122ee420b01d0426534dbd1169945b9fdee5d722`; structural checks pass. It was flashed and stayed at Orange State for about two minutes; post-fastboot PLLK had no candidate kernel-size/handoff markers, and Alpine recovery yielded only stale logs. A subsequent stock-kernel control with that corrected DTBO did reach Linux, then hit the extcon panic documented below. RPMB, RKP, `apwdt_en`, and DSI/I2C errors were cross-checked in the successful stock LK log and are nonfatal there.

### Stock-kernel DTBO control: Linux panic in USB extcon (2026-11-25)

The control image described above was flashed and rebooted. User observed Orange State disappear, then a boot image appear, followed by a bootloop. Fresh pstore `diagnostics/pstore-after-stockkernel-dtbo-control.txt` proves the stock kernel entered and panicked at about 1.97 s. MTU3 reports `dr_mode: 2`, which is peripheral mode. In `drivers/usb/mtu3/mtu3_plat.c`, peripheral mode jumps past the dual-role setup and does not register the USB role switch. The overlaid tree still enables `mediatek,extcon-usb`; its probe registers a device connection and then requests that missing role switch. If the request defers, the probe retry adds the same list node again. Pstore captures `list_add corruption` in `device_connection_add()` from `mtk_usb_extcon_probe()`, then an Oops. This confirms the corrected DTBO was accepted and the control bootloop is a Linux extcon panic, distinct from the independent-kernel attempt. `boot_a` was restored to Alpine recovery and ACM returned.

The DT patcher now disables that extcon node whenever it patches MTU3 to peripheral mode. New stock-kernel control: `build/independent-4.19/boot/bl8000-stockkernel-peripheral-noextcon-control.img`, SHA-256 `2af8e07b5b2e0aa4feaa21a12e9fcc96f1803d0f98f2b2254c1b2fcb1ca75595`. It was flashed and booted to Alpine 3.24.3 on stock 4.19.191+; ACM shell was responsive and uptime reached 155 s. Current `dmesg` shows MTU3 brought up the gadget, with no extcon probe, role-switch error, Oops, or panic. `/sys/fs/pstore/console-ramoops-0` still contains the previous run's extcon panic, so it is stale and not evidence against this boot. The current dmesg query and uptime were observed over ACM but not separately saved. This confirms disabling the stale extcon node avoids the immediate panic and allows the control kernel to reach userspace. New independent 4.19 candidate: `build/independent-4.19/boot/bl8000-independent-usbdiag-stockdtb.img`, SHA-256 `28831744989c6bc22d0445ec8e391404dc18abd9bb1c4308b98ead350c7c21fd`; its unpacked FDT has the same peripheral MTU3 plus disabled extcon. It is ready for the next test. The phone must return to fastboot manually: `reboot bootloader` from the Alpine shell returned to its prompt and did not enter fastboot.

### Independent kernel attempt with extcon disabled (2026-11-25)

The independent candidate above was flashed to `boot_a`. User observed persistent Orange State, no LK image, and no automatic reboot. After manually entering fastboot, LK/PLLK was saved as `diagnostics/fastboot-pllk-after-independent-noextcon-test.txt` (236,651 bytes, SHA-256 `8ac3b290aa10c86621ae44423a4db1e9c283bd15606e7478edd9331200a59cc4`). Recovery Alpine exposed `/dev/sdc3` expdb; filtered strings are saved in `diagnostics/lk-expdb-after-independent-noextcon-test.txt`, and the raw tail in `diagnostics/expdb-tail-after-independent-noextcon-test.txt`. The recent-looking expdb entries include `dtbo_total_len: 0xcad4`, `[get_dfd_size_from_dts] error: kernel fdt is NULL!`, and memory-map messages, but no `kernel real kernel_sz`, `booting linux`, or `jump to K64`. As expdb is persistent and mixed, this supports a pre-handoff LK stall without locating the exact instruction. Pstore recaptured after this attempt still contains the same old `mtk_usb_extcon_probe()` Oops from the earlier stock-kernel control; no fresh independent-kernel pstore record was present. The tested independent image is therefore still blocked before any captured Linux execution; disabling extcon fixes the stock-kernel panic but does not resolve this separate LK-side failure. `boot_a` was restored to the verified Alpine recovery image and Alpine/ACM was confirmed.

To isolate the independent kernel from its custom initramfs, a stock-kernel + independent Alpine ACM ramdisk control was tested. The first version panicked because `/init` exited with status 1 at 1.99 s. Inspection found the stock kernel has `# CONFIG_DEVTMPFS is not set` and does not expose `/proc/sys/kernel/hotplug`; the first init script unconditionally mounted devtmpfs, then a later revision treated setting the absent hotplug helper as fatal. The script now uses the already-proven tmpfs+mknod+mdev setup, treats absent `kernel.hotplug` as optional, and creates `/dev/ttyGS0` from `/sys/class/tty/ttyGS0/dev` when hotplug events are unavailable. With this correction, the same stock-kernel control booted Alpine 3.24.3 on stock 4.19.191+, reached ACM shell, and remained up for at least 49 seconds. Saved kernel messages: `diagnostics/dmesg-stockkernel-independent-initramfs-fixed.txt`. The final control image SHA-256 is `6a7083f1702ff9f5846e57ec4985e0a5a3568ade84a22065d40a5ec6bb96af88` (18,153,472 bytes). The independent image was rebuilt with the same fixed initramfs as `build/independent-4.19/boot/bl8000-independent-usbdiag-stockdtb.img`, SHA-256 `f667d8c7ad73260d11d2375d6570217dc9fa82bc25d018635e6f84025107b449`; next test this kernel now that the stock control proves the custom initramfs works.
