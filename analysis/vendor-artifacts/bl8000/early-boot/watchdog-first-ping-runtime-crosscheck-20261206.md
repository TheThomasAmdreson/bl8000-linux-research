# Factory watchdog first-ping runtime cross-check — 2026-12-06

## Direct observation

The 2026-11-25 successful Alpine capture uses the factory Linux 4.19.191+
Image and factory DTB with an external initramfs. Its single `dmesg.txt`
contains this ordered sequence at uptime 0.961893–0.961996 s:

1. PID 1 (`swapper/0`) logs `[wdtk] kick watchdog` at `0.961893`.
2. PID 118 (`watchdogd`) logs the same kick at `0.961982`, 89 µs later.
3. PID 1 logs `mtk-wdt 10007000.toprgu: Watchdog enabled (timeout=31 sec, nowayout=0)` at `0.961996`.

Evidence: `diagnostics/alpine-stock-20261125/dmesg.txt`, lines 2203–2205.
This is a same-run runtime observation, not an inference from the later Android
capture; the capture provenance and exact boot image hash are in
`diagnostics/alpine-stock-20261125/README.md`.

## Source-to-log attribution

The first log is consistent with the exact MTK probe order in the active
4.19.191 reconstruction and factory Image review:
`mtk_wdt_probe()` reads inherited `WDT_MODE.EN`, marks `WDOG_HW_RUNNING`, then
`mtk_wdt_init()` calls `mtk_wdt_set_timeout()` before
`devm_watchdog_register_device()`. `mtk_wdt_set_timeout()` writes the 31-second
length and calls `mtk_wdt_ping()`, which writes reload key `0x1971` to
`WDT_RST` and prints the log. This explains a ping on PID 1 before the
registration-success message.

The second log is consistent with the watchdog core: the 4s synchronous core
initcall first creates `watchdogd`; the later level-6 MTK driver registration
marks the device hardware-running; `watchdog_dev_register()` seeds
`last_hw_keepalive` to just before now and starts its hrtimer with zero delay
when `handle_boot_enabled` is true. The hrtimer queues `watchdog_ping_work()`;
the worker calls `__watchdog_ping()` and dispatches the MTK `.ping` callback.
The logged task name `watchdogd`, the 89-µs spacing, the exact worker source
review, and the factory config (`WATCHDOG=y`,
`WATCHDOG_HANDLE_BOOT_ENABLED=y`, `MEDIATEK_WATCHDOG=y`) agree with that chain.
The matching static reviews are
`watchdog-initcall-static-registration-review-20261202.md`,
`mtk-wdt-probe-source-instruction-review-20261202.md`, and
`watchdog-core-ping-worker-source-review-20261205.md`.

## What this closes—and what it does not

For this exact factory-kernel test run, the probe's initial hardware reload and
the watchdog core's immediate pre-userspace worker ping are directly observed
within the first second of Linux uptime. This closes the missing runtime
evidence for the *first ping sequence* on the factory kernel and confirms that
the watchdog worker executes before userspace `/init` proceeds (Alpine's
`Run /init` appears later at 2.085 s).

Do not attribute these pings to attempt #103. Its preserved candidate config
has `CONFIG_WATCHDOG` unset, so that binary has neither this MTK driver nor the
Linux watchdog worker. The #103 reset cause remains unproven; LK's nominal
30-second refresh path, a missing Linux service path in #103, and the last
heartbeat near 28.92 s are consistent with watchdog expiry but are not a reset
register or terminal reset trace. This runtime cross-check also does not prove
the reconstructed tree has these exact bytes or that its probe/initcall path
will work on-device. No source was changed; no build, test, reboot, or flash
was performed.
