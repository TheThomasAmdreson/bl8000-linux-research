# Watchdog core timer and inherited-watchdog ping worker — 2026-12-05

## Evidence and bounds

Factory basis: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`,
SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Image base is `0xffffff8008080000`. The exact saved listing is
`watchdog-core-registration-and-ping.s`, SHA-256
`73c57831f3d37a0a94e6382b355bcb2f11b76fa40e8451edc075a7c7fe694b9f`.
Its relevant KALLSYMS bodies are:

| Function | Image VA | Image offset | Bounded end |
|---|---:|---:|---:|
| `watchdog_ping_work` | `0xffffff8008dfe860` | `0x00d7e860` | `0x00d7e8ab` |
| `watchdog_timer_expired` | `0xffffff8008dfe8ac` | `0x00d7e8ac` | `0x00d7e8d3` |
| `__watchdog_ping` | `0xffffff8008dfe8d4` | `0x00d7e8d4` | `0x00d7ea47` |

Comparison target is the active reconstruction at
`sources/linux-4.19.191-stock-reconstruction/drivers/watchdog/watchdog_dev.c`
(SHA-256 `c54775ee708cfcb68ce06d8146df9570c4accb72f32bc76a91ae8bb614190834`),
plus `mtk_wdt.c` (SHA-256
`f769c16eba0af7ddd32294be4f5b3f3085f12b9e0678744a2b36e2228c032058`).

## Timer-to-worker dispatch

Factory `watchdog_timer_expired(timer)` retrieves the global watchdog worker,
computes the embedded `kthread_work` address as `timer + 0x48`, queues it, and
returns `HRTIMER_NORESTART` (zero). The allocation/setup path places the timer
at core-data `+0x478` and the work item at `+0x4c0`; the `0x48` delta is exact.
This matches active `container_of(timer, ...); kthread_queue_work(...,
&wd_data->work); return HRTIMER_NORESTART`.

Factory `watchdog_ping_work(work)` locks the core-data mutex, obtains `wdd`,
and checks its status. It calls `__watchdog_ping(wdd)` only if either
`WDOG_ACTIVE` or `WDOG_HW_RUNNING` is set, then unlocks. Its generated field
addresses align with the enclosing allocation: `wdd` at `+0x440`, mutex at
`+0x448`, work item at `+0x4c0`; status checks use `watchdog_device+0x90`.
This matches `watchdog_worker_should_ping()` and the active worker body.

## Hardware minimum interval and driver callback

At `__watchdog_ping(wdd)`, the Image reads `wdd->wd_data` at `wdd+0x88`,
`min_hw_heartbeat_ms` at `wdd+0x44`, and `last_hw_keepalive` at core-data
`+0x470`. It computes
`earliest = last_hw_keepalive + min_hw_heartbeat_ms * 1,000,000 ns` and
compares it with `ktime_get()`:

- If `earliest` is in the future, it starts the core-data hrtimer at `+0x478`
  for `earliest - now`, with relative mode, and returns success without
  touching hardware. This preserves the driver's minimum interval.
- Otherwise it records `now` as `last_hw_keepalive`, calls `wdd->ops->ping`
  when present or falls back to `wdd->ops->start`, then updates worker
  scheduling and returns the driver's result. The indirect callback passes
  the factory CFI interval check before dispatch.

The active source has the same arithmetic, early-reschedule branch, timestamp
update, `ping`/`start` selection and returned status. The exact MTK ping body
at Image offset `0x00c012c` writes reload key `0x1971` to WDT register `+0x08`
and emits `[wdtk] kick watchdog`; its bounded source review is
`mtk-wdt-ops-source-instruction-review-20261202.md`.

## Repeat scheduling after each worker ping

The inlined `watchdog_update_worker()` path first computes timeout milliseconds
from `wdd+0x34`, reads `max_hw_heartbeat_ms` at `wdd+0x48`, and checks status
at `wdd+0x90`:

- For an active watchdog whose requested timeout exceeds the hardware maximum,
  it schedules the earlier of half the supported hardware interval and the
  time remaining until the virtual userspace timeout minus the hardware
  heartbeat window. This corresponds to `watchdog_need_worker()` plus
  `watchdog_next_keepalive()`.
- For an inactive but hardware-running inherited watchdog, it schedules half
  of `min(timeout_ms, max_hw_heartbeat_ms)` (with the zero-maximum case using
  the nonzero timeout). This is the boot-handoff servicing case.
- If neither case requires worker servicing, it cancels the hrtimer.

The branches, time units, comparisons, schedule/cancel calls and ignored timer
helper results correspond to the active source. Registration separately
seeds `last_hw_keepalive` to one nanosecond before current time and starts the
timer immediately when `watchdog_hw_running(wdd)` and
`CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED` are true; see
`watchdog-core-register-device-source-review-20261202.md`. Therefore the
first core worker is allowed to ping an inherited watchdog immediately, then
the inactive/hardware-running branch keeps it serviced before userspace opens
`/dev/watchdog`.

## Finding and limits

No semantic control-flow discrepancy was found in this bounded factory
timer→worker→ping→reschedule chain against the active source. It completes the
static watchdog-core handoff slice behind the strong #103/#104 contrast:
attempt #103 had watchdog support disabled, while #104 recorded Linux `[wdtk]`
events and remained alive over 140 seconds. It still does not prove that the
factory Image's exact initcall/probe succeeded on any reconstructed boot, nor
does it turn #103's missing terminal reset record into direct proof of a WDT
reset. Overall source/compiler parity, runtime boot verification and the full
boot audit remain open. No build, test, boot, reboot, flash or device operation
was performed.
