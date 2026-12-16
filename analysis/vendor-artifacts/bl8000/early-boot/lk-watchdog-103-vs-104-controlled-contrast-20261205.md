# LK watchdog: controlled #103 / #104 contrast — 2026-12-05

## Evidence sources

- #103 result: `diagnostics/usb103-success-20261126.md`; retained console
  `diagnostics/pstore-after-usb103-force-vbus.txt`; exact flashed image hash
  recorded in the report: `ec21899ae9b148ab6a5f365d941ba94d8353db0f90f1f43354d12a419696e4bb`.
- #104 result and serial capture: `diagnostics/usb104-watchdog-acm-test-20261126.md`,
  `diagnostics/usb104-acm-live-capture.raw.txt`; image hash
  `4a67d81ac62f41e7a9b65552dd6b2a5071b347035500b0337423c3df9ef534d8`.
- Build scripts: `tools/build-independent-usb103-force-vbus.sh` and
  `tools/build-independent-usb104-force-vbus-watchdog.sh`.
- Captured build configs: `build/independent-kernel103-force-vbus/.config` and
  `build/independent-kernel104-force-vbus/.config`.
- Watchdog implementation: `sources/linux-4.19.191-kernel70-usb/drivers/watchdog/Kconfig`,
  `watchdog_dev.c`, and `mtk_wdt.c`.

## What changed between the controls

Both build scripts use the same source tree (`linux-4.19.191-kernel70-usb`),
the same MTU3 force-VBUS patch, USB2 DTB, High-Speed ACM/RNDIS gadget setup,
and the same delayed-bind initramfs logic. Script diff shows changed test
labels/build version and watchdog config options. The saved `.config` diff
contains only `LOCALVERSION` and watchdog symbols: #103 has
`# CONFIG_WATCHDOG is not set`; #104 enables `WATCHDOG`,
`WATCHDOG_HANDLE_BOOT_ENABLED`, and `MEDIATEK_WATCHDOG` (plus the core's
derived config symbols). The init scripts differ only in their `USB103` /
`USB104` diagnostic labels.

## Observed results

- #103 successfully raised D+, enumerated at high speed, and reached the ACM
  shell. Its retained kernel console continues one-second heartbeats to
  `28.921430 s`, first appearing at `2.817487 s`, then ends without a panic,
  oops, explicit watchdog warning, or logged reset cause. The last heartbeat
  is about 1.08 seconds before the 30-second mark on the Linux uptime clock;
  LK's refresh happens before the Linux clock starts, so this is a close
  temporal fit for an unserviced inherited 30-second watchdog, not a direct
  measurement of its start/deadline.
- #104 ran the same USB path with the MediaTek watchdog enabled. Its direct
  ACM read reported uptime `140.85 s`; kernel heartbeats continue to
  `140.369536 s`, with watchdog-driver `[wdtk] kick watchdog` messages through
  `140.196602 s`.
- `WATCHDOG_HANDLE_BOOT_ENABLED` Kconfig help states that the core pings a
  watchdog already running before driver load until userspace takes over.
  In `watchdog_dev.c`, registration checks `watchdog_hw_running(wdd)` and
  starts the hrtimer when that option is enabled. `mtk_wdt_ping()` reloads
  WDT and emits the `[wdtk]` line. The #104 capture therefore directly
  demonstrates the kernel servicing the inherited boot watchdog while its
  ACM session remains active.

## Audit conclusion and limits

This is a strong controlled contrast supporting the causal explanation that
#103's ~29-second observation window resulted from leaving an inherited
boot-enabled LK watchdog without Linux watchdog-core handoff/pings; #104's
corresponding Linux watchdog configuration and observed pings remove that
time limit. The LK-side candidate loop programs a 30-second watchdog
immediately before its conditional SMC handoff, while #103 first heartbeats at
2.817 s and last heartbeats at 28.921 s; this reinforces the timing fit. It is
not a direct reset-cause capture from #103: its pstore has
no terminal cause, and the saved LK dump's nonzero tuple is explicitly
restored retained state rather than a #103-matched live record. Report the
watchdog explanation as strongly supported by the control, not as an
observed #103 watchdog reset. This narrows the next source objective: match
factory watchdog registration, boot-enabled handoff, timeout and kick
semantics in the reconstructed tree so that USB ACM remains alive after the
factory boot handoff.

No device action, build, test, or flash was performed during this audit pass;
this note reanalyzes retained artifacts and local source only.
