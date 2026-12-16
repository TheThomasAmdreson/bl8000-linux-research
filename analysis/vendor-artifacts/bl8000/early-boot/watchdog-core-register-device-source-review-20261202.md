# Watchdog core device registration: Image to reconstruction

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `watchdog-core-register-device-stock-20261202.s`
Notifier listing: `watchdog-notifier-stock-disassembly-20261202.s`

## Entry and validation

The entry `watchdog_register_device` at Image `0xd7df74` takes
`x0 = watchdog_device *`, serializes on the deferred-registration mutex and
either calls `__watchdog_register_device(wdd)` after the done byte is set or
queues `wdd->deferred` on the list. The Image uses the list member at
`wdd+0x98`, matching the active `watchdog_device` layout. The source path and
mutex/list ordering match.

`__watchdog_register_device` at `0xd7e010` takes `x0 = wdd`. It rejects null
`wdd`, missing `info`, missing `ops`, missing `.start`, and the combination
of missing `.stop` with no `max_hw_heartbeat_ms`. It checks min/max timeout
only when no max hardware heartbeat is supplied; invalid values are reset
to zero after the stock diagnostic. This matches the validation in
`watchdog_core.c`.

## ID assignment and cdev fallback

If `wdd->parent` exists, the Image looks up its `watchdog` OF alias and tries
that exact ID. A failed/missing alias assignment falls back to IDA range
`0..MAX_DOGS-1` (31). It stores the chosen ID in `wdd->id`, then calls
`watchdog_dev_register(wdd)`.

If registration fails, Image releases the ID. It returns the error unless
the failed ID was 0 and error was `-EBUSY`; that specific collision retries
in IDA range `1..31`, updates `wdd->id`, and attempts registration once more.
On retry failure it releases the second ID and returns that error. This
matches `__watchdog_register_device()` source.

## Reboot and restart callbacks

After successful cdev/pretimeout registration, Image checks
`WDOG_STOP_ON_REBOOT` (status bit 2). With no `.stop`, it emits the stock
unsupported warning. With `.stop`, it stores `watchdog_reboot_notifier` in
`wdd->reboot_nb.notifier_call` at `wdd+0x50`, calls
`register_reboot_notifier(&wdd->reboot_nb)`, and on failure logs, unregisters
the watchdog device, releases its ID, and returns the notifier error.

Independently, if `.restart` is present in `wdd->ops`, Image stores
`watchdog_restart_notifier` at `wdd->restart_nb.notifier_call` (`wdd+0x68`)
and calls `register_restart_handler`. Restart-handler registration failure
only warns; it does not fail watchdog registration. This agrees with the
candidate source. The reboot wrapper receives `notifier_block *`; the restart
wrapper receives `(notifier_block *, action, data)` and dispatches the driver
`.restart(wdd, action, data)` operation.
The Image notifier bodies are at `0xd7e418` and `0xd7e4a4`; their CFI jump
entries are `0x11e5d34` and `0x11e5df8`, respectively. The restart wrapper
validates the indirect driver callback and uses its emitted CFI thunk before
dispatch, matching the same driver ops signature.

BL8000's MTK WDT ops include both `.stop` and `.restart`, and probe sets
`WDOG_STOP_ON_REBOOT`, so both notifier paths are enabled on successful core
registration. The restart callback's hardware loop and the driver's stop
register writes are separately source-reviewed.

## Result and limits

No control-flow mismatch was found in device validation, ID allocation and
fallback, reboot notifier rollback, or restart-handler warning/continue
semantics. This is a static Image/source comparison; it does not establish
successful initcall, alias presence, notifier-registration success, or exact
object-byte parity. No build, boot, flash, test, or device operation was
performed.
