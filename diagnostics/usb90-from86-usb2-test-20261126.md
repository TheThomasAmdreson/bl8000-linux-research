# Test #90: #86 kernel/ramdisk with USB2-only DT

## Construction

The image uses the kernel and ramdisk extracted from the known log-producing #86 image byte-for-byte. Only the device tree was replaced with the prepared USB2-only DT from #88.

- Image: `build/independent-kernel90-from86-usb2/boot/bl8000-independent-usb90-from86-usb2.img`
- Size: 5,662,720 bytes
- SHA-256: `f2cf8877ab439e493062a5f08212880698997a20997aa352c50c9df1dbbd2a7c`
- Kernel: exactly #86 `4.19.191-bl8000-usb86-acm-highspeed`
- Ramdisk: exactly #86; watchdog configuration and init script unchanged
- DTB: #88 USB2-only payload: `maximum-speed = "high-speed"`, `phys = <0xcb 0x03>` (U2 only), no `mediatek,usb3-drd`

The image was flashed to `boot_a` and rebooted normally. No `fastboot boot` was used. After the run, PLLK was saved to `fastboot-pllk-usb90-from86-usb2.txt`; the known Alpine recovery image was restored to `boot_a` and booted. Recovery FunctionFS USB and `/dev/ttyACM0` returned.

## Fresh kernel console from the #90 run

The recovery pstore capture is `pstore-after-usb90-from86-usb2.txt`. Its `console-ramoops-0` section is the #90 run: it identifies kernel #86 and differs from the saved pre-#90 #86 console. Its later `dmesg-ramoops-0` section begins with `Panic#1` and contains the older #85 init panic; do not attribute that panic section to #90.

Key #90 console entries:

- First MTU3 probe at 0.128 s reports `failed to get phy-0`; the controller is retried during deferred probe and initializes successfully at 0.137 s.
- The successful probe reports `dr_mode: 3, is_u3_dr: 0, u3p_dis_msk: 0, drd: auto` and `max_speed: high-speed`.
- xHCI platform host is registered; Type-C/TCPC reports Sink attach; role switch applies `DEVICE`.
- ACM gadget binds and MTU3 reports `gadget (high-speed) pullup D+`.
- Kernel heartbeat is present each second through 29.300713 s, matching #86's known observation window.
- No U3 TPHY init/power-on message appears in this console. The U3 PHY phandle and `mediatek,usb3-drd` were absent from the DT used for this run.

## Result

This shows that the #86 kernel/ramdisk can run the USB2-only DT far enough to initialize MTU3 in OTG/DRD mode, select the device role, bind the High-Speed-capped ACM gadget, and continue producing logs through the expected ~29-second window. The early U3 DT path is absent. This is the closest current match to “stock USB stack behavior, limited to USB 2.0,” while retaining the #86 diagnostic baseline.

The host did not enumerate the ACM device during the test, so there is no host-side confirmation of a completed USB High-Speed link. The kernel confirms its configured cap and D+ pull-up, not a completed external enumeration. The ~29-second endpoint is consistent with #86's watchdog-disabled observation window; it is not an observed USB failure.

## Recovery

The recovery boot image was written back to `boot_a`, rebooted, and the recovery USB gadget became visible again.
