# Watchdog-disable diagnostic #74 — 2026-11-26

## Change

Candidate #74 keeps the MediaTek watchdog driver in the kernel but changes its LK handoff path: if the hardware watchdog is active when the driver probes, the driver logs `inherited watchdog active; disabling for diagnostic` and clears `WDT_MODE_EN` instead of handing the active watchdog to the watchdog core. This distinguishes disabling the hardware watchdog from merely omitting the Linux driver, which could leave the LK timer running.

The change is carried as `tools/patches/disable-inherited-watchdog.patch`; `tools/build-independent-usb74.sh` applies it for the build and restores the shared #73 source on exit.

Image: `build/independent-kernel74-usb/boot/bl8000-independent-usb74.img`  
Size: 5,666,816 bytes  
SHA-256: `2aab43c47b000eb19b20d87baad861bd7328dd1934c0913f79fa47dd24e7109a`

## Run and result

- #74 was flashed to `boot_a`; fastboot reported `Sending` and `Writing` `OKAY`, and `fastboot reboot` reported `OKAY`.
- Host-side USB did not enumerate as ACM, ADB, or fastboot on checks through approximately 80 seconds. At approximately 100 seconds, MediaTek USB and fastboot returned.
- The fresh LK dump is saved in `diagnostics/fastboot-pllk-after-usb74.txt`. It contains current `wdt_status 0x0 / fiq_step 0x0 / exp_type 0x0` and a retained `0x6 / 0x44 / 0x6` tuple. Neither uniquely identifies the #74 reset cause.
- The Alpine control image was restored to `boot_a` and rebooted successfully. Its ACM console returned. The pstore read from that control boot is still banner `kernel70`; it is stale and contains no #74 marker. No fresh #74 kernel log or pstore was captured, so it is unknown whether the watchdog probe ran and logged the disable message.

## Conclusion and next evidence

This run did not produce usable #74 kernel logs. The timing and fastboot return resemble earlier tests and do not establish whether the watchdog was disabled, whether the kernel reached the watchdog probe, or what caused the reset. Do not use the control image's #70 pstore as evidence about #74.

The known Alpine control image is restored in `boot_a`. To make another attempt informative, first add a very early persistent marker before the watchdog probe (or another independent capture path), then confirm the #74 disable marker in fresh pstore before interpreting the reset behavior.
