# BL8000 USB probe: first temporary boot

Date: 2026-11-24

## Probe image

- Path: `build/usb-probe/bl8000-usb-probe.img`
- SHA-256: `eb6c95587a75c54fb271c371c1a6df6968181349b910d6cfd1447d89de79c99f`
- Size: 18,153,472 bytes; `boot_a` partition size is 67,108,864 bytes.
- Built from the saved active `boot_a.img` kernel and DTB; replaced ramdisk with Alpine ARM64 initramfs starting `/init` and configuring USB ACM.
- The active source `boot_a.img` is post-Magisk. Only the kernel and DTB were reused; the saved partition image was not modified.

## Attempt

The phone was rebooted from Android into fastboot, then the host issued:

```text
fastboot boot build/usb-probe/bl8000-usb-probe.img
```

Fastboot transferred 17,728 KB and printed `Booting`. No flash, erase, or partition-write command was issued. The probe did not expose a USB ACM device. The phone returned to Android and became available over ADB again. Android reported `androidboot.bootreason=lk_crash`; `/proc/cmdline` and PID 1 confirmed the running system was Android, so there is no evidence the Alpine initramfs was reached.

The failed attempt leaves the reason unresolved. The image has a valid Android boot magic and `unpack_bootimg` reports header version 2, kernel address `0x40080000`, ramdisk address `0x51100000`, DTB address `0x47c80000`, and page size 2048. These match the unpacked source image's layout. The next attempt needs more evidence about the LK `fastboot boot` path and expected boot-image/DTB handling before another boot test.

Static strings in the saved `lk_a.img` include `cmd_boot`, `cmd_boot,boot_hdr = NULL`, and `booting linux @ ...`, which are consistent with a boot-image handling path in LK. A string scan does not prove the fastboot command is registered or explain why this image failed. REA's firmware signature scan was unavailable because no `REA_BINWALK_COMMAND` is configured; no extraction or deeper LK analysis was performed.

## Host kernel configuration observed on device

The running BL8000 kernel reports `CONFIG_BLK_DEV_INITRD=y`, `CONFIG_USB_MTU3=y`, `CONFIG_USB_GADGET=y`, `CONFIG_USB_CONFIGFS=y`, `CONFIG_USB_CONFIGFS_SERIAL=y`, and `CONFIG_USB_CONFIGFS_ACM=y` in `/proc/config.gz`.

## Compact stock-image control

Date: 2026-11-24

To remove the 64 MiB readback padding as a possible cause, a compact image was built from all three original boot components and the original header values:

- Path: `build/usb-probe/boot-a-stock-repacked.img`
- Size: 29,493,248 bytes (the saved partition readback is 67,108,864 bytes).
- Header: Android boot v2, page size 2048, kernel `0x40080000`, ramdisk `0x51100000`, DTB `0x47c80000`, OS 12.0.0 / patch 2023-11, original command line.
- After repacking and unpacking, kernel, ramdisk, and DTB SHA-256 values matched the saved stock components exactly.

Before the attempt, `adb devices -l` and `lsusb` confirmed the phone in Android. `fastboot boot` was started waiting for the device, then `adb reboot bootloader` was issued so the short fastboot window would not be missed. `fastboot` then transferred the full 28,802 KB image (`Sending 'boot.img' ... OKAY`) and printed `Booting`. It failed after disconnect with `FAILED (Status read failed (No such device))`. No flash, erase, or partition-write command was issued.

After USB re-enumeration, the phone returned to Android: `adb devices -l` found `BL8000EEA0005007`, `sys.boot_completed=1`, and `ro.boot.bootreason=lk_crash`. This confirms the compact repacked stock image was accepted and fully transferred by fastboot, but the temporary boot did not complete. Since the compact image uses the original kernel, ramdisk, and DTB byte-for-byte, the failure is not caused by the Alpine initramfs probe. The observed `lk_crash` suggests failure in LK's temporary boot path or its handoff, but does not identify the exact cause. The host briefly lost USB enumeration during reboot; Android reappeared after about 20 seconds.

Android reports `ro.boot.flash.locked=0`, `ro.boot.vbmeta.device_state=unlocked`, and `ro.boot.verifiedbootstate=orange`; the unlocked state makes a locked-bootloader rejection less likely, though it does not explain the LK failure.

## LK log from current `expdb`

Date: 2026-11-24

Read the current `expdb` partition from Android as root (read-only) into `diagnostics/expdb-current.img` (134,217,728 bytes, SHA-256 `48957cdcdf6eb3aa9ad9a3057c27e0856e18b9a9ef8ba2ea7a9b0c26b497feef`). The focused extraction is `diagnostics/fastboot-boot-lk-panic.txt`.

The LK trace records fastboot `download` for the 29,493,248-byte compact image (`download_size=0x1c20800`), then the `boot` command. Immediately before the panic it prints:

```text
boot image is NULL
panic (caller 0x4822caf5): boot image decapsulate fail!
```

Equivalent `boot image is NULL` / `boot image decapsulate fail!` failures are also present for the 18,153,472-byte probe (`0x1150000`) and the 64 MiB partition readback (`0x4000000`). This places the failure in LK's fastboot boot-image handling, before a kernel handoff; the Xiaomi kernel source mismatch cannot explain this particular crash. The log does not yet reveal why the LK boot-image pointer remains null or whether this LK deliberately lacks usable `fastboot boot` support.

The phone's normal A/B boot path remains functional: after each temporary-boot panic, it starts Android from active slot `_a`. This shows that LK can load the on-device `boot_a` during its normal path; it does not show that the separate fastboot-in-RAM path can parse that same image.

The saved LK binary contains the `oem dump_pllk_log` command string. A direct `fastboot oem dump_pllk_log` host request did not return output during the brief fastboot window, so the current log was recovered from `expdb` instead. `/sys/fs/pstore/console-ramoops-0` contains Linux kernel logs and is not the LK trace.

## Flash to active `boot_a` and boot test

Date: 2026-11-24

The owner confirmed active `boot_a` currently held the Magisk-patched image and explicitly authorized replacing it with the USB probe, with restoration if the phone did not respond. Before flashing, the live 64 MiB `boot_a` partition was read over ADB root to `backups/boot/boot_a-current-before-flash.img`. Its SHA-256 exactly matched the existing known-working `backups/boot/boot_a.img`: `0759ee8eccce886bfe58087d3994c787830d4c2cafe75098d1937a7002f3076a`. This is the verified Magisk-patched restore image.

After checking USB and confirming `BL8000EEA0005007` in fastboot, the following was run:

```text
fastboot flash boot_a build/usb-probe/bl8000-usb-probe.img
```

Fastboot reported `Sending 'boot_a' (17728 KB) OKAY` and `Writing 'boot_a' OKAY`. Then `fastboot reboot` reported `OKAY`. No other partition was changed.

The phone did not return as ADB, as expected for this initramfs. Instead USB enumerated as `1d6b:0104 Linux Foundation Multifunction Composite Gadget`, with descriptors set by the probe (`Blackview`, `BL8000 Linux USB console`, serial `BL8000LINUX`). The host bound `cdc_acm` and created `/dev/ttyACM0`. A read-only command over this console returned:

```text
Linux (none) 4.19.191+ #1 SMP PREEMPT Mon Jan 8 11:37:06 CST 2024 aarch64 Linux
3.24.3
init
```

These are `uname -a`, `/etc/alpine-release`, and `/proc/1/comm`. `/proc/cmdline` showed `init=/init root=/dev/ram`. Therefore the ordinary LK path successfully read `boot_a`, booted the stock 4.19.191 kernel, started the Alpine 3.24.3 initramfs, and exposed a working interactive USB ACM root shell. This isolates the prior failure to `fastboot boot` image handling; the kernel and initramfs themselves boot from the partition path. The probe is still installed in `boot_a`; it has not been restored because it responded successfully.

## Mainline USB serial diagnostic attempt

Date: 2026-11-24

- Built `build/mainline-7.3.6/bl8000-mainline-usbdiag.img` (20,285,440 bytes, SHA-256 `4f169cce703b5ea0af87bcd16df288b4918e92b96bbbac035ef32cc6b197da3a`). It combines Linux 7.3.6, the Alpine 3.24.3 initramfs and a new init script. The script attempts the backlight sequence `15 -> 200 -> 15 -> 100` on `lcd-backlight` (max 255), then waits for `ttyGS0` and offers an interactive shell.
- The kernel has built-in `g_serial`, USB serial console, pstore console and ramoops RAM backend. The diagnostic DT forces MTU3 into peripheral mode to avoid dependence on the unported Type-C role-switch controller.
- The image was flashed to active `boot_a`; `fastboot flash` and `fastboot reboot` both succeeded. During the following ~30 seconds, USB did not enumerate as Android, fastboot, CDC ACM or another device. The user reports the orange-state screen remained visible; no backlight signal was reported. Therefore there is no evidence Alpine `/init` ran, and the absence of USB does not yet distinguish an early kernel failure from MTU3/PHY initialization failure.
- The previously saved Magisk-patched recovery image remains `backups/boot/boot_a-current-before-flash.img` (SHA-256 `0759ee8eccce886bfe58087d3994c787830d4c2cafe75098d1937a7002f3076a`). The phone must be returned to fastboot with its hardware keys before the host can restore it.
