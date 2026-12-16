# Console to fastboot path

Date: 2026-11-26

## Finding

The live BL8000 device tree defines a reboot-mode node under `toprgu@10007000`:

- register offset `0x24`, mask `0x0f`
- `mode-bootloader = 3`

The Linux `SYSCON_REBOOT_MODE` driver registers a reboot notifier. On `RESTART2("bootloader")`, it should write the DT-specified magic through the `toprgu` syscon regmap before restart. The live DT specifies mode 3, but the actual LK response still needs confirmation.

Kernel #104 had `# CONFIG_SYSCON_REBOOT_MODE is not set`, so its Alpine shell could not write the bootloader mode through this standard path. The helper initially used an incorrect command constant (`0xa1b2c3d5`); the kernel returned `EINVAL` (22). It is corrected to `0xa1b2c3d4` in `tools/reboot-bootloader.c`.

## Candidate #105

- Build script: `tools/build-independent-usb105-force-vbus-reboot-mode.sh`
- Init script: `tools/alpine-acm-rndis-init-usb105-force-vbus-reboot-mode`
- Image: `build/independent-kernel105-force-vbus/boot/bl8000-independent-usb105-force-vbus-reboot-mode.img`
- Image SHA-256: `117f0985fc303980094bd874d126584be5b82acf601d09f1329c7bd21b6785ff`
- Enables `CONFIG_SYSCON_REBOOT_MODE=y` and `CONFIG_REBOOT_MODE=y`; carries the working #104 watchdog and #103 USB/force-VBUS configuration.
- Packages the helper as `/sbin/reboot-bootloader` in the Alpine initramfs.

Hardware test on #107: the corrected helper caused a reset, but the user observed LK/reloader rather than fastboot. Candidate #108 was subsequently flashed and booted; `RESTART2("bootloader")` again reset into LK/reloader, not fastboot. The #108 generic syscon writer logs the written value and register readback, but the previous-boot log has not yet been recovered, so confirm the actual write/readback before drawing conclusions about LK.

- #108 build script: `tools/build-independent-usb108-backlight-reboot-fix.sh`
- #108 image: `build/independent-kernel108-backlight-reboot-fix/boot/bl8000-independent-usb108-backlight-reboot-fix.img`
- SHA-256: `8451336231c4ece482d0169a63d7972c1338a275b096e6a44715fb23d4b746e4`

Source-level shutdown and reboot analysis, including the MT6358 PWRHOLD shutdown path and unresolved LK mode behavior, is in `diagnostics/power-and-reboot-source-analysis-20261126.md`.
