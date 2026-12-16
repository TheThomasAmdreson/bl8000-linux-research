# Test #91: USB2 stack from #90 with watchdog handoff enabled

## Image

- Image: `build/independent-kernel91-from86-usb2-watchdog/boot/bl8000-independent-usb91-from86-usb2-watchdog.img`
- Size: 5,666,816 bytes
- SHA-256: `5d1f7b2c7ef69403e6073ad79cb575a9696f19441199ee8a0e53fc1500e32e3e`
- Kernel source/build lineage: kernel70, same independent kernel source/config baseline as #86, with MediaTek watchdog source from kernel73 and watchdog enabled.
- Config: `CONFIG_WATCHDOG=y`, `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y`, `CONFIG_MEDIATEK_WATCHDOG=y`.
- Gadget cap: High-Speed in configfs.
- DTB: same USB2-only DT as #90 (`maximum-speed=high-speed`, only U2 PHY, no `mediatek,usb3-drd`).
- Unique markers: kernel version `4.19.191-bl8000-usb91-from86-usb2-watchdog`; initramfs prefix `BL8000_USB91`.

The image was flashed to `boot_a` and rebooted normally. The host saw no ACM/fastboot during the first ~30 seconds; fastboot became visible around 40 seconds. PLLK was saved to `fastboot-pllk-usb91-watchdog-on.txt`. The known Alpine recovery image was then restored to `boot_a`; its FunctionFS USB/ACM became visible again.

## Available evidence

- The build artifact contains the new #91 kernel and ramdisk markers, and the built config enables the watchdog handoff path.
- The post-run recovery pstore capture `pstore-after-usb91-watchdog-on.txt` is byte-for-byte identical to the prior #90 capture (`5acca3ac...`). It still identifies kernel #86 and has no #91 marker or watchdog handoff/ping line. It is stale and cannot describe the #91 boot.
- PLLK's current tuple is `wdt_status=0, fiq_step=0, exp_type=0`; it also contains retained `0x6/0x44/0x6` from an earlier abnormal run. This does not identify the #91 stopping point or prove that Linux serviced the watchdog.
- Therefore it is not established that #91 reached the Linux kernel or watchdog driver's probe. The observed return to fastboot is not enough to attribute the event to watchdog expiry or to the USB stack.

## Conclusion

The #91 watchdog-on experiment is **inconclusive**. The image was built and flashed, but no fresh #91 console, `BL8000_USB91` marker, `inherited watchdog active; handing off to watchdog core`, or `[wdtk] kick watchdog` was recovered. Do not conclude from this run that the enabled watchdog fixed the clocks or kept the kernel alive.

## Recovery

`build/alpine-stock-screenoff/alpine-stock-screenoff.img` was restored to `boot_a`; recovery USB appeared afterward.
