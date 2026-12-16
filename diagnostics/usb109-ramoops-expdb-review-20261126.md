# #109 post-boot log recovery attempt

Date: 2026-11-26

## Device state during capture

- USB exposed `1d6b:0105 FunctionFS Gadget` and `/dev/ttyACM0`.
- ACM opened an Alpine shell running the stock `4.19.191+` kernel. `/proc/cmdline` contains `init=/init` and `androidboot.bootreason=lk_crash`; uptime was about 7 minutes. This confirms that the phone was no longer cycling during this capture and had reached the Alpine recovery environment. The exact current `boot_a` contents were not independently read back.
- No reboot, flash, pstore clear, or device-side write was performed during this investigation.

## ramoops

Both files under `/sys/fs/pstore` were copied over ACM:

- [`pstore-after-usb109-console-ramoops-0-20261126.txt`](pstore-after-usb109-console-ramoops-0-20261126.txt) — 68,730 bytes. It identifies itself as kernel `4.19.191-bl8000-usb108-backlight-reboot-fix` (#108), records heartbeats through 124 seconds, then device shutdown and `reboot: Power down`. This is not a #109 log.
- [`pstore-after-usb109-dmesg-ramoops-0-20261126.txt`](pstore-after-usb109-dmesg-ramoops-0-20261126.txt) — 4,149 bytes. It identifies kernel `4.19.191-bl8000-usb85-acm-highspeed` and the old PID 1 panic at 0.205 seconds. This is not a #109 log.

Therefore ramoops did not preserve a console or panic attributable to #109. The files appear stale relative to the failed test.

## Live recovery shell and expdb

- [`usb109-live-console-20261126.txt`](usb109-live-console-20261126.txt) contains `uname`, command line, uptime and current `dmesg` excerpts. The current kernel is stock `4.19.191+`; the live dmesg shows the recovery shell and ordinary Android vendor background activity, not #109.
- `/proc/partitions` showed `sdc3` as a 64 MiB partition, matching the project's LK/expdb source. It was read only using `strings -a`; no raw data was written or cleared.
- [`expdb-after-usb109-filtered-20261126.txt`](expdb-after-usb109-filtered-20261126.txt), [`expdb-after-usb109-markers-20261126.txt`](expdb-after-usb109-markers-20261126.txt), [`expdb-after-usb109-tail-20261126.txt`](expdb-after-usb109-tail-20261126.txt), and [`expdb-boot-handoff-context-20261126.txt`](expdb-boot-handoff-context-20261126.txt) preserve the filtered strings and one boot-handoff context.
- expdb contains repeated Preloader/LK records with watchdog state/reboot-reason markers, but it is persistent mixed history. The captured records do not identify an image as #109 or provide a unique, attributable Linux handoff/failure trace for that attempt. Do not interpret the repeated WDT or `exp_type` strings as proof of a #109 watchdog timeout.

## Conclusion

The user-observed reboot loop remains consistent with repeated resets during early boot, but the captured persistent diagnostics cannot localize it to kernel handoff, the incomplete PWRAP/PMIC clock additions, or the new poweroff callback. The PWRHOLD callback was not invoked. A fresh controlled reproduction with a unique early marker and preserved console/ramoops would be needed to identify the failure stage.
