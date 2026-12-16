# Watchdog core cdev registration and inherited-timer handoff

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Instruction export: `watchdog-core-registration-and-ping.s`

## Registration object and ABI

The Image path beginning at `0xd7e51c` receives `x0 = watchdog_device *` and
allocates a zeroed `watchdog_core_data` of `0x4f0` bytes. Stock offsets
resolved from stores, pointer uses and callback `container_of` operations
are:

| Field | `watchdog_core_data` offset | Evidence/use |
|---|---:|---|
| `dev` | `+0x000` | Device fields initialized; parent/groups/release/name assigned. |
| `cdev` | `+0x3b8` | `cdev_init` and `cdev_device_add` arguments. |
| `wdd` | `+0x440` | Stores input `watchdog_device *`; worker loads it here. |
| `lock` | `+0x448` | Mutex initialization and worker lock/unlock. |
| `last_keepalive` | `+0x468` | Used by `__watchdog_ping` timing logic. |
| `last_hw_keepalive` | `+0x470` | Initialized to `ktime_get()-1`; advanced on successful ping path. |
| `timer` | `+0x478` | hrtimer init/start/cancel; timer callback uses `container_of`. |
| `work` | `+0x4c0` | kthread work init/queue; ping worker uses `container_of`. |
| `status` | `+0x4e8` | Internal open/keepalive state bits used by device operations. |

The first reconstruction had a real layout mismatch: Image cdev callbacks
use the object at `+0x3b8`, but the next `wdd` pointer is at `+0x440`. The
active 4.19 `struct cdev` definition is `0x68` bytes for this arm64 ABI,
ending at `+0x420`; the following 0x20 stock bytes have no known meaning in
the reviewed path. I added `u64 stock_opaque_420[4]` to the private record.

The active 4.19 `struct hrtimer` is `0x40` bytes. Image initializes it at
`+0x478` and places the next `kthread_work` at `+0x4c0`, leaving another
unreferenced 8-byte gap at `+0x4b8`; the Image's timer callback pointer is
stored at `timer+0x28` (`+0x4a0`), consistent with the active type. I added
`u64 stock_opaque_4b8` after the timer. With both opaque slots, `wdd` is at
`+0x440`, mutex at `+0x448`, last-keepalive fields at `+0x468/+0x470`, timer
at `+0x478`, work at `+0x4c0`, internal status at `+0x4e8`, and record end
at `+0x4f0`, matching observed Image addresses and allocation size. These
slots do not assert that the original source called these bytes padding
rather than unused fields; the shared `struct cdev` and `struct hrtimer`
headers were left unchanged.

## Registration path and branch behavior

The Image initializes the mutex, links `wdd->wd_data`, rejects a null/error
global watchdog worker, initializes the device and work/timer callbacks, and
registers the legacy misc device for watchdog ID 0. It initializes and adds
the cdev/device, records `last_hw_keepalive = ktime_get() - 1`, then checks
`WDOG_HW_RUNNING` at `wdd+0x90`. On the running branch it pins the ops owner
and core-data device references. The read-only `handle_boot_enabled` byte
selects either immediate `hrtimer_start(timer, 0, HRTIMER_MODE_REL)` or the
stock diagnostic that the pre-userspace handler is disabled. These branches
and ordering match `watchdog_cdev_register()`.

The timer callback at Image `0xd7e8ac` takes `x0 = hrtimer *`, finds the
containing core-data object (`timer` offset `+0x478`), queues its work on the
global watchdog kthread worker, and returns `HRTIMER_NORESTART`. Worker
`0xd7e860` takes `x0 = kthread_work *`, derives core-data via work offset
`+0x4c0`, locks `+0x448`, verifies `wdd` is non-null and either
`WDOG_ACTIVE` or `WDOG_HW_RUNNING`, calls `__watchdog_ping(wdd)`, then unlocks.
This matches `watchdog_timer_expired()` and `watchdog_ping_work()`.

`__watchdog_ping` at Image `0xd7e8d4` takes `x0 = watchdog_device *`. It
enforces `min_hw_heartbeat_ms` using `last_hw_keepalive`; when too early it
rearms the hrtimer for the remaining interval and returns without touching
hardware. Otherwise it updates the last hardware keepalive and dispatches
`ops->ping(wdd)` (fallback `ops->start(wdd)`) via the CFI-checked callback
pointer, then applies the `watchdog_update_worker()` timing/cancel logic. The
indirect callback CFI type ID recorded from Image is
`0xbe274fca2d8b1887`; the MTK target is `mtk_wdt_ping` at `0xc012c`.
The active source implements the same timing gate, dispatch, and rearm logic.

## Consequence and limits

For stock configuration with `WATCHDOG_HANDLE_BOOT_ENABLED=y`, this path
immediately schedules a core timer after the MTK probe marks an inherited
timer `WDOG_HW_RUNNING`; worker activity can then feed it before userspace.
The first-pass structure layout did not match; both opaque gaps have now been
restored and subsequent fields land at the observed Image offsets. The
handoff behavior agrees with the source. This still does not prove that a candidate
image has matching object bytes or that the inherited-mode and registration
branches succeeded in #103. The #103 config disabled the watchdog core, and
its exact reset cause remains unproven. No build, test, boot, flash or device
operation was performed.
