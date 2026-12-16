# I2C clock providers: kernel #68

## Changes from #67

- Preserved #67 in `sources/linux-4.19.191-kernel67-usb`; #68 is a separate source tree.
- Ported Xiaomi's MT6877 I2C wrapper gate provider as `drivers/clk/mediatek/clk-mt6877-i2c.c`, registering the six `mediatek,mt6877-imp_iic_wrap_*` compatibles.
- Added the MT6877 clock binding header, Kconfig symbol `COMMON_CLK_MT6877_I2C`, and Makefile entry.
- Extended the small BL8000 clock provider with the I2C clock chain from the stock DT: read-only `i2c_sel` (preserves the LK-selected mux), `i2c_ck`, `ifrao_i2c_pseudo`, and `fi2c_pseudo_ck`.
- Build script: `tools/build-independent-usb68.sh`.

## Build and package

- Kernel release/banner: `4.19.191-bl8000-usb68`, `#68`.
- `CONFIG_COMMON_CLK_MEDIATEK=y`, `CONFIG_COMMON_CLK_MT6877_USB=y`, `CONFIG_COMMON_CLK_MT6877_I2C=y`.
- Image: `build/independent-kernel68-usb/boot/bl8000-independent-usb68.img` (5,660,672 bytes; SHA-256 `6986f77ef976dbae3861ee346bdd5e7a038ecbba12e3b70a4e806a164604f3ed`). The build script's package checks passed for kernel, ramdisk and stock DTB.

## Device attempt

- Saved pre-test PLLK at `diagnostics/fastboot-pllk-before-usb68.txt`.
- Flashed #68 to `boot_a`; fastboot returned `Writing OKAY`, then rebooted. After about 67 seconds the host saw neither fastboot nor ACM; the phone was then returned to fastboot.
- Post-test PLLK: `diagnostics/fastboot-pllk-after-usb68.txt` (SHA-256 `a57882be4c1ab2e33ec50471f4ce8c5f16b870738cb08ce45936a79c5e9f9242`). The first current `wdt_status`/`fiq_step`/`exp_type` tuple is `0/0/0`; a retained `0x6/0x44/0x6` tuple also appears, so LK does not prove this reboot was watchdog-triggered.
- Restored `build/alpine-stock-screenoff/alpine-stock-screenoff.img` to `boot_a`; the recovery ACM is available again.
- Post-test pstore: `diagnostics/pstore-after-usb68-stockrecovery.txt` (SHA-256 `ec0b197dc99534c9a2db008e93511d48fc72a8206ac99aa49f47552a772861d7`).

## Pstore findings

- #68 no longer reports `cannot get main clock`. I2C5 reaches probe and reports a 24.96 MHz source frequency. The `mux`, `p_main`, and `p_univ` lookups still log as missing, but those are optional in this driver.
- The MT6360 TCPC at `5-004e` probes successfully and reads chip ID `0x3493`. Type-C reports `Attached.SNK`; PD manager sees sink VBUS, and the MTK extcon reports `old_state=0, new_state=1`.
- The TCPC path is working, but USB data still did not enumerate on the host. Pstore shows `mtk-extcon-usb: failed to get id gpio` / `failed to init id pin` and the MT6877 pinctrl warning `hwirq 0xd9 is too large for :pinctrl`. MTU3 registers xHCI and Alpine ACM binds to the gadget; pstore ends around 0.308 s with no panic/Oops explaining the later Orange State reboot.
- A second attempt to create the MT6360 client gets `-16` because a client at `5-004e` is already bound and working. Remove the explicit duplicate-client creation in the next iteration and rely on the I2C DT client path.

## Diagnostic iteration #69

- Started from the #68 source snapshot. Removed the delayed `i2c_new_device()` duplicate registration; the DT-instantiated MT6360 client still probes and reads chip ID `0x3493`.
- Added visible MTU3 USB role-switch logs. The image `build/independent-kernel69-usb/boot/bl8000-independent-usb69.img` (5,660,672 bytes; SHA-256 `4fc60e9bcfdf7ddbdb3aa628af5c3b9019d69f91082a74e69ef2b9d4fc269bf6`) was packaged successfully and flashed to `boot_a`.
- Saved pre/post PLLK in `diagnostics/fastboot-pllk-before-usb69.txt` and `diagnostics/fastboot-pllk-after-usb69.txt`; saved pstore in `diagnostics/pstore-after-usb69.txt` (SHA-256 `14f568499a8482d0ae13a47949e0009f67036e62f33ed4a2333318fea5d7069e`).
- #69 removes the duplicate registration error. The Type-C client probes normally; MTU3 and Alpine ACM bind. However, visible role logs show the extcon sends only `USB_ROLE_NONE` (twice), and no later `DEVICE` role reaches MTU3.
- On `TYPEC_UNATTACHED -> TYPEC_ATTACHED_SNK`, `extcon-mtk-usb` skips `DUAL_PROP_DR_DEVICE` because the stock DT sets `mediatek,bypss-typec-sink`. Its alternative power-supply notifier is compiled but never initialized in this TCPC configuration. This leaves the gadget bound but the controller in role NONE; it is the strongest current explanation for absent host-side USB enumeration.
- Host sees no USB gadget or ACM during the 95-second run; the phone returns to fastboot. The first LK watchdog tuple remains `0/0/0`; a retained reset tuple exists, so watchdog attribution is still unproven. No panic/Oops is present in the captured pstore.
- Restored `build/alpine-stock-screenoff/alpine-stock-screenoff.img` to `boot_a`; recovery ACM is back.

## Next test: #70

- Keep the #69 fixes and diagnostics; on Type-C sink attachment, explicitly request `DUAL_PROP_DR_DEVICE` even when `mediatek,bypss-typec-sink` is set.
- Expected discriminator: pstore should show `Type-C sink attached; selecting USB device role` and MTU3 `role-switch applied DEVICE`; host-side enumeration will tell whether the remaining issue is in PHY/role hardware or earlier initialization.
- #70 source and build are ready: `sources/linux-4.19.191-kernel70-usb` and `tools/build-independent-usb70.sh`; packaged image is 5,660,672 bytes, SHA-256 `fc20b8a242f1bdf78dd345f1038a32832d5aa50a977148095324d3f961194578`.
- #70 has not yet been flashed. The phone is currently back in the Alpine control system, exposing ACM; BusyBox `reboot` there does not support Android's `bootloader` argument, so it simply restarts the current boot path. The next test can proceed as soon as the phone is placed in fastboot.

## Device test: #70

- Saved pre/post PLLK to `diagnostics/fastboot-pllk-before-usb70.txt` and `diagnostics/fastboot-pllk-after-usb70.txt`.
- Flashed #70 to `boot_a`, rebooted and observed no stable host-side enumeration. The device returned to fastboot around the 37-second check; it briefly enumerated as MediaTek preloader. Exact reset cause remains undetermined.
- Restored `build/alpine-stock-screenoff/alpine-stock-screenoff.img` to `boot_a` and captured `diagnostics/pstore-after-usb70.txt` (SHA-256 `d10de9983e1d95ca49ff88b334cc238ffe0f70669974c0363f2e8e77cd7f8c51`). The control Alpine/ACM is running again.
- #70 confirms the Type-C role path now works: at 0.280 s the TCPC reports sink attach, extcon requests role 2 (`USB_ROLE_DEVICE`), and MTU3 logs gadget pullup `D-`, then `D+`, and `role-switch applied DEVICE`. Thus the #69 role-NONE issue is fixed, but the host still did not enumerate the gadget or the run was interrupted by a reset shortly after startup.
- TCPC probe succeeds; I2C5 still has its 24.96 MHz source with no `cannot get main clock`. Pstore contains the existing pinctrl `hwirq 0xd9` warning and deferred `failed to get phy-0`, but MTU3 later probes, binds the gadget, and performs pullup. No panic/Oops is captured. LK's current WDT tuple is `0/0/0`; retained `0x6/0x44/0x6` remains inconclusive.
- Next investigation should focus on why the MTU3 device pullup does not produce host enumeration and whether the ~37-second return to fastboot is a watchdog reset. Keep #70 image/source and captured logs unchanged as the current best diagnostic milestone.

## Watchdog diagnosis and candidate #71

- Config inspection explains the short #70 run: `build/independent-kernel70-usb/.config` has `# CONFIG_WATCHDOG is not set`; consequently `CONFIG_MEDIATEK_WATCHDOG` is absent and pstore has no `mtk-wdt` probe. The stock kernel logs `mtk-wdt 10007000.toprgu: Watchdog enabled (timeout=31 sec, nowayout=0)` at 0.962 s. #70's return to fastboot around 37 s is therefore strongly consistent with an unserviced inherited 31-second watchdog, though LK reset tuples alone do not prove it.
- Built #71 from the #70 source with only the watchdog support added: `CONFIG_WATCHDOG=y`, `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y`, `CONFIG_MEDIATEK_WATCHDOG=y`. Kernel packaging checks passed; image `build/independent-kernel71-usb/boot/bl8000-independent-usb71.img` is 5,666,816 bytes, SHA-256 `59aa8ea5a560f2b94cfe7027616bbc32a1ff88cc2eff7c9af97a9291c34ca364`.
- #71 is not yet flashed. Phone is back on the Alpine control image in `boot_a`, with ACM available. Next test: flash #71 and check pstore for the WDT probe, then keep the run beyond 31 seconds. If stable but USB still does not enumerate, investigate USB signalling/PHY and host-side enumeration separately.

## Device test: #71 watchdog configuration

- Captured pre/post PLLK in `diagnostics/fastboot-pllk-before-usb71.txt` and `diagnostics/fastboot-pllk-after-usb71.txt`; flashed #71, then restored Alpine control image to `boot_a` after the device returned to fastboot.
- Host saw no gadget/ACM at approximately 20, 42, or 72 seconds. Fastboot returned by roughly 97 seconds. This is longer than the #70 ~37-second return, but the run still did not enumerate USB.
- `diagnostics/pstore-after-usb71.txt` is byte-identical to the prior #70 pstore (SHA-256 `d10de9983e1d95ca49ff88b334cc238ffe0f70669974c0363f2e8e77cd7f8c51`) and still reports the #70 banner. It therefore does not establish whether #71 reached the watchdog probe or why the test ended.
- Read-only expdb filters are saved as `diagnostics/expdb-lk-summary-usb71.txt`, `diagnostics/expdb-wdt-usb71.txt`, and `diagnostics/expdb-build-markers-usb71.txt`. The expdb contains several historical LK boot records, so its `mtk-wdt` line and `jump to linux` entries are not uniquely attributable to #71 without a matching #71 banner/kernel-size record. Do not count them as proof of #71 handoff or watchdog probe.
- #71's source config is correct (`WATCHDOG`, `WATCHDOG_HANDLE_BOOT_ENABLED`, `MEDIATEK_WATCHDOG` all `y`); `mtk_wdt_probe()` calls `mtk_wdt_stop()` before registering the watchdog. However, this iteration did not capture fresh kernel evidence to confirm that code ran. The watchdog hypothesis is still open; the longer time to fastboot is suggestive, not conclusive.
- The known Alpine control image is installed again and ACM is available. USB role/device pullup remains confirmed from #70, but host enumeration is unresolved.

## Watchdog handoff analysis and candidate #72

- The stock DT `toprgu@10007000` advertises both `mediatek,mt6877-wdt` and the generic fallback `mediatek,mt6589-wdt`; both stock and independent driver match the fallback, so the basic OF binding/Kconfig is present.
- The missing behavior is in the generic probe: it unconditionally stops the hardware and never marks `WDOG_HW_RUNNING`. With `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y`, the watchdog core only starts its early `watchdogd` ping worker if that status bit is set.
- Xiaomi/vendor `mtk_wdt.c` instead checks `WDT_MODE_EN`; if LK left the watchdog active it sets `WDOG_HW_RUNNING`, updates timeout (which pings it), and lets watchdog core keep pinging. Its `mtk_wdt_stop()` also clears the status bit. Stock logs show `[wdtk] kick watchdog` and a `watchdogd` worker near the WDT probe.
- Built #72 from #71 with this boot-watchdog handoff, plus visible `inherited watchdog active` and `[wdtk] kick watchdog` markers. `CONFIG_WATCHDOG`, `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED`, and `CONFIG_MEDIATEK_WATCHDOG` are all `y`; package checks passed. Image: `build/independent-kernel72-usb/boot/bl8000-independent-usb72.img`, 5,666,816 bytes, SHA-256 `e318c67d2e3df7055aff1ae0a5750dbcd70947684f78d64475f78623df0a165f`.
- #72 was flashed to `boot_a` and tested. No fastboot, ACM, or USB gadget appeared during roughly 115 seconds; the phone then returned to fastboot. `diagnostics/fastboot-pllk-after-usb72.txt` contains a current `wdt_status 0x0, fiq_step 0x0, exp_type 0x0` tuple and a retained `0x6/0x44/0x6` tuple, so LK does not uniquely attribute this reset to the watchdog. The phone was restored to the Alpine control image.
- `diagnostics/pstore-after-usb72.txt` is byte-identical to the old #70 pstore (SHA-256 `d10de9983e1d95ca49ff88b334cc238ffe0f70669974c0363f2e8e77cd7f8c51`) and carries the #70 banner. It gives no evidence that #72 reached its watchdog probe or emitted the handoff/ping markers. The #72 run therefore did not validate or falsify the watchdog wrapper.

## Stock watchdog wrapper reverse-engineering notes

- The stock boot image has been unpacked at `build/alpine-stock-screenoff/stock/kernel`. Its decompressed ARM64 `Image` is saved at `analysis/vendor-artifacts/bl8000/vendor-4.19.Image` and includes 168,096 kallsyms entries. Using the existing kallsyms extractor to locate `mtk_wdt_*`, then wrapping the raw Image as an ELF for `llvm-objdump`, recovered the actual stock driver disassembly. REA does not accept raw ARM64 Image, but that did not block the project's established Ghidra/objdump workflow. The exact instruction dump is saved as `analysis/vendor-artifacts/bl8000/watchdog-driver.s`.
- In stock `mtk_wdt_probe` at Image offset `0xbfbf4`, the inlined init reads WDT_MODE bit 0. If active, it atomically sets status bit 3 (`WDOG_HW_RUNNING`), writes WDT_LENGTH using the 31-second timeout and key `0x8`, writes reload key `0x1971` to WDT_RST, logs, and registers the watchdog. If inactive, it clears status bit 3 and then registers it. The probe does not stop the inherited hardware watchdog. The stock functions at `0xc0048` (`mtk_wdt_start`), `0xc00e0` (`mtk_wdt_stop`), `0xc012c` (`mtk_wdt_ping`), and `0xc0164` (`mtk_wdt_set_timeout`) also match the MediaTek register protocol in the reference source.
- Compared with that recovered stock path, #72 does the essential handoff in the same order: detect enabled hardware, set `WDOG_HW_RUNNING`, set timeout/reload, register with watchdog core. The source wrapper is not yet byte-for-byte behavior-equivalent: it omits stock DT parsing for the DFD latch setting and `watchdog_stop_on_reboot()`, and uses regular registration with explicit remove cleanup rather than devm registration. These differences do not explain the absence of USB during the #72 run; fresh #72 kernel evidence is still needed.
- The independent stock runtime evidence is stronger: stock dmesg at 0.961893 s shows `[wdtk] kick watchdog`, at 0.961982 s shows a kick from PID 118 `watchdogd`, and at 0.961996 s reports `mtk-wdt ... Watchdog enabled (timeout=31 sec, nowayout=0)`. Matching sequences appear in stock-kernel pstore captures. This confirms the expected early handoff and watchdog-core service at runtime.
- The stock disassembly confirms the same handoff pattern found in `sources/bl8000-linux-4.19/drivers/watchdog/mtk_wdt.c` and `sources/xiaomi-kernel-ruby/drivers/watchdog/mtk_wdt.c`: preserve an active LK watchdog, set `WDOG_HW_RUNNING`, program/reload it, then register it with the core. #72 implements this behavior. Its stale pstore still means we cannot tell whether #72 reached that code at runtime.
- Follow-up #73 incorporated the additional stock wrapper behavior and was tested on 2026-11-26. Its timing and LK output are summarized in [the #73 session record](watchdog-usb73-session-20261126.md). A fresh pstore with the #73 banner and watchdog markers is still needed to establish whether the driver probe ran and the watchdog core serviced the inherited timer.
