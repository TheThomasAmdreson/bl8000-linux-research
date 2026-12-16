# Inherited LK watchdog handoff migrated into the primary source tree

## Evidence and source gap

The stock Image path is documented in `watchdog-inherited-handoff-20261201.md`,
`mtk-wdt-probe-source-instruction-review-20261202.md`,
`mtk-wdt-ops-source-instruction-review-20261202.md`, and
`watchdog-core-register-device-source-review-20261202.md`. The Image shows
`mtk_wdt_probe` detecting an already enabled TopRGU watchdog, marking
`WDOG_HW_RUNNING`, programming its timeout/reload, and registering it with a
watchdog core configured to handle boot-enabled devices. The core's worker
then pings the driver's callback before userspace.

Before this migration, the primary `sources/linux-4.19.191-kernel6` driver
stopped the watchdog during probe, used `watchdog_register_device`, set a
software maximum timeout, and installed shutdown/remove behavior absent from
the factory Image. Its `watchdog_dev.c` also lacked the opaque `0x20` bytes
required to place `wdd` at core-data `+0x440` and the `0x8` bytes required to
place worker state at `+0x4c0`.

## Migration

Moved the Image-reviewed `drivers/watchdog/mtk_wdt.c` and `watchdog_dev.c`
from the temporary stock-reconstruction tree into the primary kernel6 tree.
The driver now preserves an inherited active timer, applies the Image-matched
DFD property path, registers with devres and matches the observed probe,
callback, and reset-controller behavior. The watchdog-core private structure
now contains explicit opaque reserve words at `+0x420..+0x43f` and `+0x4b8`,
matching the Image-derived `wdd` and work offsets. `watchdog_core.c` itself is
byte-identical across the two source trees, so it required no migration.

The candidate driver includes `dt-bindings/reset-controller/mt2712-resets.h`
and `mt8183-resets.h`, which were absent from the primary tree; both
Image-supported headers were migrated as well. SHA-256 comparison confirms
the two C files match the reviewed candidate at migration time. No Kconfig
change was needed for these source paths.

## Limits

This aligns the source handoff implementation; it does not establish exact
object bytes, a successful build, `WDT_MODE.EN` in attempt #103, successful
watchdog init/probe on a candidate image, or the cause of the later #103 reset.
That historical #103 kernel explicitly had `CONFIG_WATCHDOG` disabled. No
build, test, boot, device operation, or flash was performed.
