# MTK WDT probe: factory Image to reconstruction

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Reviewed range and interface

The complete probe body is Image offset `0xbfbf4..0xbfe70` in
`analysis/vendor-artifacts/bl8000/watchdog-driver.s`. AArch64 ABI input is
`x0 = struct platform_device *pdev`; the candidate body is
`sources/linux-4.19.191-stock-reconstruction/drivers/watchdog/mtk_wdt.c`.

The Image allocates a zeroed `0x110`-byte private object through the device
allocator (`pdev->dev`, size `0x110`, flags `0x6080c0`), stores it as platform
driver data at `pdev+0xc8`, obtains MEM resource 0, and maps it with
`devm_ioremap_resource`. It stores the WDT base at private `+0xa8`. The
embedded `watchdog_device` begins at private `+0`; observed fields include
`info +0x18`, `ops +0x20`, `timeout +0x34`, `min_timeout +0x3c`,
`max_hw_heartbeat_ms +0x48`, `parent +0x08`, `driver_data +0x80`, and
`status +0x90`. These agree with the candidate structure and 4.19 headers.

The probe installs the stock watchdog info/ops, defaults timeout to 31,
minimum timeout to 1 and maximum hardware heartbeat to 31,000 ms; then calls
`watchdog_init_timeout`, `watchdog_set_nowayout`, and
`watchdog_set_restart_priority(...,128)`, and stores the private pointer in
`wdt_dev->driver_data`. The candidate has the same setup and ordering.

## DT, inherited timer and registration branches

The Image checks `pdev->dev.of_node` before reading
`mediatek,rg_dfd_timeout`. It updates `WDT_LATCH_CTL2` only when that read
succeeds and the mapped base is non-null. Candidate `mtk_wdt_parse_dt()` has
both guards and uses the observed register/key/mask operations.

Next the Image reads `WDT_MODE.EN`. If set, it atomically ORs mask `8` into
`wdd->status` (`WDOG_HW_RUNNING`), writes `0x8 | timeout<<11` to
`WDT_LENGTH`, writes reload key `0x1971` to `WDT_RST`, and emits the existing
`[wdtk] kick watchdog` message through the timeout helper. If clear, it
atomically ORs mask `4` (`WDOG_STOP_ON_REBOOT`). Both branches converge on
that stop-on-reboot status update before `devm_watchdog_register_device`.
The candidate expresses this as `mtk_wdt_init()` followed by the unconditional
`watchdog_stop_on_reboot()`, matching the two Image paths.

On successful watchdog registration, the Image emits the stock
`Watchdog enabled (timeout=%d sec, nowayout=%d)` device message, then obtains
OF match data. Null match data returns success without reset-controller
registration; non-null data initializes/registers the reset controller and
propagates its error after the stock informational message. For BL8000 the
matched `mediatek,mt6589-wdt` entry has null data, so the reset-controller
branch is skipped. Candidate ordering, messages, return paths and conditional
reset registration agree with the Image and the separate reset-controller
review.

## Result and limits

No semantic mismatch was found in this probe slice. This is a static
source-to-instruction review, not proof of object-byte parity, successful
candidate compilation, actual execution on BL8000, or completion of the wider
boot audit. No build, boot, flash or device operation was performed.
