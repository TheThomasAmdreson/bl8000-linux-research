# Watchdog wrapper and USB test #73 — 2026-11-26

## Goal and source changes

The stock ARM64 Image was disassembled using the project's existing kallsyms-to-offset workflow and `llvm-objdump`; the recovered watchdog code is in `analysis/vendor-artifacts/bl8000/watchdog-driver.s`. Stock `mtk_wdt_probe` preserves an LK-enabled timer, sets `WDOG_HW_RUNNING`, programs the 31-second timeout and reload value, and registers the device with the watchdog core.

Candidate #73 was copied from #72 into `sources/linux-4.19.191-kernel73-usb`. Its watchdog driver now also follows the remaining stock initialization details:

- parses `mediatek,rg_dfd_timeout` and programs `WDT_LATCH_CTL2`;
- sets `max_hw_heartbeat_ms` to 31 seconds;
- calls `watchdog_stop_on_reboot()`;
- uses `devm_watchdog_register_device()` instead of manual registration/removal.

The LK handoff path remains: read `WDT_MODE_EN`; if active, set `WDOG_HW_RUNNING`, set timeout and ping before registering. This is the path we wanted to exercise, and the image was built and flashed to `boot_a`.

Build script: `tools/build-independent-usb73.sh`  
Image: `build/independent-kernel73-usb/boot/bl8000-independent-usb73.img`  
Size: 5,666,816 bytes  
SHA-256: `79caef8ed750260aba9b94ef8dec8136dd53d92eca986633d8d4a35cebc245b9`

## Test result

- Saved pre-test LK output to `diagnostics/fastboot-pllk-before-usb73.txt` (SHA-256 `966065bf9a8904ab84b3fe6a896559b605b73ea3f9a570f4dfbe2d979c745948`). Flashed #73 to `boot_a`; both `Sending` and `Writing` returned `OKAY`; rebooted.
- No USB gadget, ACM, or fastboot was visible at checks around 15, 30, 45, and 60 seconds. At about 75 seconds, MediaTek Android USB (`0e8d:201c`) and fastboot returned. The timing is longer than the 31-second timeout, but alone it does not prove the watchdog was serviced or identify the reset cause.
- Saved post-test LK output to `diagnostics/fastboot-pllk-after-usb73.txt` (SHA-256 `1cb096faa42b9ba9f0f16934a4789ddd3dddbe4b43e3319dcbfe6a354d2ff38c`). It includes a current `wdt_status 0 / fiq_step 0 / exp_type 0` tuple and a retained `0x6 / 0x44 / 0x6` tuple. These do not uniquely attribute the #73 reset.
- **Operator correction:** LK cannot reliably boot the kernel from RAM. I mistakenly tried `fastboot boot` with the control image. Fastboot transferred it, then reported `Booting FAILED (Status read failed (No such device))`; this did not provide a valid pstore capture. Do not use `fastboot boot` for this device. The control image was then correctly restored with `fastboot flash boot_a build/alpine-stock-screenoff/alpine-stock-screenoff.img` and `fastboot reboot`; both operations returned `OKAY`.
- After restoring the control image, USB enumeration showed `Linux Foundation FunctionFS Gadget`; `fastboot devices` and `adb devices -l` showed no device in the last usable probe. `/dev/ttyACM0` appeared intermittently, but serial attempts produced only echoed input and a `>` continuation prompt with terminal escape output; no reliable shell response or pstore was obtained. A sandboxed ADB attempt also failed because `/dev/bus/usb` is unavailable in that sandbox. An elevated ADB enumeration likewise found no device.
- Therefore the pstore for #73 has **not** been captured or attributed. `diagnostics/pstore-after-usb72.txt` remains the old #70 log and is not evidence about #73.

## Current recovery state and next session

The last confirmed flash to `boot_a` is the Alpine control image, SHA-256 `7f77a4f6a2a194fab842f53ef8ca7b24e25e5a86121783f20c776a6b80329216`. The #73 candidate remains available as a separate build artifact. Last USB probe saw the FunctionFS gadget but no ADB/fastboot endpoint; ACM was intermittent and not responding as a usable shell. Re-check device enumeration before issuing any flash.

Next steps:

1. Regain a stable recovery shell/ACM or ADB endpoint and read `/sys/fs/pstore/console-ramoops-0`; check the banner before attributing it to #73.
2. If re-running #73, flash it to `boot_a` and reboot. Do not use `fastboot boot`.
3. Compare fresh kernel evidence for the #73 handoff marker and repeated `[wdtk] kick watchdog` entries. If they are absent, determine why watchdog probe was not reached; do not infer servicing from elapsed time alone.
4. Keep the control Alpine image in `boot_a` after diagnostics unless starting another explicitly requested test.
