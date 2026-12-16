# Independent kernel #93: watchdog disabled

## Build

- Source: `sources/linux-4.19.191-kernel70-usb`, including the source-level MT6877 clock provider additions documented in `uart-clock-source-recovery-20261126.md`.
- `CONFIG_WATCHDOG`, `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED`, and `CONFIG_MEDIATEK_WATCHDOG` are disabled. The initramfs does not start `watchdogd`.
- USB device speed is capped at High-Speed in configfs and in the #88 USB2-only DTBO. CPU topology checks preserve six A55 and two A76 nodes with PSCI.
- Build/package validation passed with `tools/build-independent-usb93-from86-usb2-wdt-off.sh`.
- Image: `build/independent-kernel93-from86-usb2-wdt-off/boot/bl8000-independent-usb93-from86-usb2-wdt-off.img`, 5,662,720 bytes; SHA-256 `38916c080411b6babe869023231ab80fcb6c4eaded86542c9f1439895b0436a6`.

## Device attempt

The image was flashed to `boot_a` successfully and `fastboot reboot` returned OKAY. Host polling found no phone USB device, ACM port, or fastboot device for at least 45 seconds. After the user manually entered fastboot, the stock recovery image was restored and booted; pstore was read over its ACM console into `diagnostics/pstore-after-usb93-watchdog-off-20261126.txt`.

The pstore console contains a fresh #93 boot. PSCI brought all eight cores online, including CPU6/7. The serial provider now succeeds: `ttyS0` became the console at 0.501s and UART1 registered at 0.523s; there are no `could not get clock ...:bus` errors. The initramfs ran as PID1, configured ACM, and the UDC bound at 1.773s; the kernel logged `gadget (high-speed) pullup D+` and heartbeats through 28.88s. So the kernel reached userspace and enabled the USB gadget even though the host never enumerated it during the attempt.

The first MTU3 probe reports `failed to get phy-0` at 0.533s, then deferred probe succeeds at 0.698s and later logs `max_speed: high-speed`, Type-C DEVICE role, and ACM bind. The host-side absence therefore remains unexplained; it is not evidence that the CPU startup or initramfs failed. The console pstore ends at heartbeat 28.88s without panic/Oops. `dmesg-ramoops-0` is stale #85 panic data, and there is no explicit reset-cause record for #93. Kernel watchdog framework and MediaTek watchdog are disabled in #93, but these logs alone do not prove whether LK's inherited hardware watchdog was still armed.

Recovery has since been restored in `boot_a`; the #93 image is retained at the path above but is no longer installed on the phone.
