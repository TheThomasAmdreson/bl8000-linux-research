# Watchdog core without MediaTek driver — #76

## Build

- Built from the same source snapshot as #70: `sources/linux-4.19.191-kernel70-usb`. The effective config delta from #70 is `CONFIG_WATCHDOG=y`, `CONFIG_WATCHDOG_CORE=y`, and `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y`; `CONFIG_MEDIATEK_WATCHDOG` is explicitly disabled. PSTORE, PSTORE_RAM, PSTORE_CONSOLE, kernel source, DTB, and ramdisk match the control.
- Build script: `tools/build-independent-usb76-coreonly.sh`.
- Image: `build/independent-kernel76-coreonly/boot/bl8000-independent-usb76-coreonly.img`, 5,666,816 bytes, SHA-256 `99248e22e68a823a678bf369a3704e5427027665ae90f4eb28f7440e760df900`.

## Device run

- Flashed to `boot_a` and rebooted. No stable host-side USB or ACM appeared. The host briefly saw MediaTek preloader around 42 and 64 seconds; fastboot returned at about 76 seconds.
- Restored the stock-kernel Alpine recovery image and read the fresh #76 console from the original ramoops area. Full pstore capture: `diagnostics/pstore-after-usb76-coreonly.txt` (51,403 bytes, 792 timestamped lines).
- The log proves ramoops attached at `0.020408 s`; `watchdog_init` ran and returned success at `0.043472 s`; Alpine PID 1 started at `0.180631 s`; Type-C sink attach selected device role and MTU3 asserted D+ at `0.283624 s`.
- The last timestamp is `0.307617 s` (307 ms), ending in the completed `usb_port_attached` message. Source is `tcpci_report_usb_port_attached()` in `drivers/misc/mediatek/typec/tcpc/tcpci_alert.c`, which logs `TCPC_INFO("usb_port_attached\n")`; the final `attac` + `hed` fragments reconstruct that full string, not `header`. The ramoops console capacity is 262,144 bytes; the captured 51,403 bytes are about 20%, so the console buffer did not fill. The #70 capture ends at the same Type-C event (`0.307618 s`). This is the end of recorded printk output, not evidence that the kernel ran for only 0.3 seconds.
- Immediately after that log, the attach path updates the PD wake lock and may queue `pd_put_cc_attached_event()`. A stall there or later in the Type-C/PD path is one plausible reason for no subsequent printk; it is not proven by this log alone.

## Result

The watchdog core by itself does not prevent ramoops from registering, producing a fresh pstore record, or reaching Alpine PID 1 and the Type-C device-role path. This narrows the #71–#74 difference toward the MediaTek watchdog driver/probe or its interaction with the inherited hardware watchdog. It does not identify why the pstore output stops at the Type-C attach event or why the host USB endpoint fails to enumerate.

After capturing #76, flashed the known #70 image back to `boot_a` and rebooted. #70 again produced no stable host USB/ACM; fastboot returned at about 80 seconds in this run. The phone is currently in fastboot, and `boot_a` contains #70 (SHA-256 `fc20b8a242f1bdf78dd345f1038a32832d5aa50a977148095324d3f961194578`).
