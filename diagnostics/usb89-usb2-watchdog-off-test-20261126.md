# BL8000 independent kernel #89: USB2 + inherited watchdog stop

Date: 2026-11-26

## Goal

Check whether the independent kernel can stop the inherited LK watchdog and keep its USB2-only ACM initramfs alive long enough to expose logs. This test is separate from the earlier watchdog magic-close check on the Alpine recovery kernel.

## Artifact and procedure

- Image: `build/independent-kernel89-usb2-watchdog-off/boot/bl8000-independent-usb89-usb2-watchdog-off.img`
- Size: 5,666,816 bytes
- SHA-256: `a4e78b6883e6fc7c7b1c0dd84e3d210343d5bc054d0c2fa8d1b05bc43f8c9432`
- The image was flashed to `boot_a` with fastboot; the phone was rebooted normally. `fastboot boot` was not used.
- Before flashing, the recovery-visible pstore files were saved to `pstore-before-usb89-clear-20261126.txt`, then removed. The recovery shell reported `/sys/fs/pstore` empty.
- After the test, the user returned the phone to fastboot. The PLLK dump was saved to `fastboot-pllk-usb89-wdt-off.txt`.
- The known recovery image `build/alpine-stock-screenoff/alpine-stock-screenoff.img` was flashed back to `boot_a`; after reboot the recovery ACM device `/dev/ttyACM0` returned.

## Observations

- During the #89 boot attempt, the host saw neither ACM nor fastboot. The user then entered fastboot using the phone buttons.
- The PLLK dump includes an abnormal-boot record: `RAM_CONSOLE. wdt_status 0x6, fiq_step 0x44, exp_type 0x6`. It is evidence of an abnormal prior boot, but this dump alone does not prove which kernel code caused the reset or whether the stop-watchdog patch ran.
- After restoring recovery, the pstore capture `pstore-after-usb89-wdt-off.txt` was byte-for-byte identical to the pre-test capture (`cmp` returned 0; both SHA-256 values are `22bb3fb48e8b19c8424774430a47113fcafa820cfe7efb09b5976a33b5f40901`). It contains old kernel #86 output, including `BL8000 init failed: limit gadget to High-Speed` and its kernel panic. It contains no #89 marker.
- Therefore the pstore unlink did not provide a clean, durable baseline across this boot sequence. The post-test pstore is stale evidence and cannot be attributed to #89.
- Recovery is running again and ACM is enumerated.

## Conclusion

The independent-kernel watchdog-off test is **inconclusive**. #89 failed to expose ACM, and PLLK reports an abnormal boot, but no fresh #89 kernel log was recovered. Do not infer that watchdog stop succeeded or failed from the recovery-kernel watchdog experiment or the stale #86 pstore.

## Next diagnostic step

Before another kernel flash, establish how this device's bootloader repopulates pstore from `expdb`/`SYS_PSTORE_RAW`, and find a way to clear or uniquely delimit that source. Then repeat with a per-image marker captured through a channel independent of the ACM gadget (for example the LK/PLLK or raw expdb path), while retaining the USB2-only DT. Keep the phone recoverable by restoring the known recovery image after each attempt.

## Nura packaging implications

This #89 image is an experimental diagnostic image, not an upstream-ready Nura kernel package. Per the supplied downstream kernel guide, the eventual package needs a buildable kernel source archive/repository and pinned commit, defconfig, patch files declared in `APKBUILD`, checksums, and a successful `pmbootstrap kconfig check`; the prebuilt diagnostic image cannot substitute for that packaging work.
