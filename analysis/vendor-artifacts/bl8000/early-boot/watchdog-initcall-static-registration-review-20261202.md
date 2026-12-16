# Watchdog core initcall and deferred-registration drain

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `watchdog-initcall-static-registration-stock-20261202.s`

## Functions, arguments and ordering

The factory initcall descriptor inventory identifies `watchdog_init` as the
4s synchronous initcall; its CFI thunk at `0xffffff8009272448` branches to
Image offset `0x1bfe690`. That wrapper calls `watchdog_dev_init` at
`0x1bfe74c`, returns its negative error unchanged, and only on success calls
the no-argument deferred-registration drain at `0x1bfe6b4`, then returns 0.
The source uses the same `subsys_initcall_sync(watchdog_init)` structure.

`watchdog_dev_init()` has no arguments. Image calls the worker constructor
with flags 0 and name `watchdogd`, stores the returned worker pointer in the
core global, then applies `SCHED_FIFO` with priority 99 to the worker task.
It registers the watchdog class, allocates the `watchdog` character-device
range starting at minor 0 for 32 devices, and returns 0. Failure returns the
worker-creation error after its diagnostic, or unwinds the class/worker on
later registration failures. This matches the active `watchdog_dev_init()`
source and factory config `CONFIG_WATCHDOG=y`.

`watchdog_deferred_registration()` takes no arguments. The Image locks the
deferred-registration mutex, sets the `wtd_deferred_reg_done` byte, drains
the registration list, derives each `watchdog_device *` from its list node
at `wdd+0x98`, removes the node, and invokes
`__watchdog_register_device(wdd)`. It unlocks and returns 0. The candidate
source follows the same order and uses `struct watchdog_device.deferred`.

## MTK driver interaction

The factory initcall descriptor table places MTK watchdog driver init at
level 6, after core `watchdog_init` at level 4s. Thus normal BL8000 WDT probe
registration occurs after `wtd_deferred_reg_done` is set and follows
`__watchdog_register_device` immediately. If another earlier device had
queued a watchdog, the core drain attempts it first. This agrees with the
driver's level-6 registration macro and the existing initcall inventory.

The registration chain then reaches the already-reviewed cdev path, where
`WDOG_HW_RUNNING` plus `WATCHDOG_HANDLE_BOOT_ENABLED=y` starts the immediate
timer; the timer queues `watchdog_ping_work`, whose worker calls the MTK
`.ping` callback. Attempt #103 cannot validate this: its candidate config had
`CONFIG_WATCHDOG` disabled. The factory initcall order explains intended
stock behavior, not runtime success or #103 reset causality.

## Result and scope

No control-flow mismatch was found in this bounded initcall/registration
slice. This closes source comparison for core worker setup, deferred-list
drain, and their ordering relative to the MTK WDT registration level. The
candidate's selected compiler/object parity and all other boot-path pieces
remain open. No build, boot, flash, test, or device operation was performed.
