# Watchdog platform-driver layout check — 2026-12-01

## Evidence identity

- Factory kernel image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- The runtime addresses below are the linked Image addresses; for these locations the recorded Image offsets are the same numeric offset.

## Direct observations

- KALLSYMS names `mtk_wdt_driver` at `0xffffff8009da3fc0` / Image offset `0x1d23fc0`, `mtk_wdt_driver_init` at `0xffffff8009c27180` / `0x1ba7180`, and `mtk_wdt_dt_ids` at `0xffffff80099f9258` / `0x1979258`.
- The exact 64-bit words at the driver object are: CFI probe pointer at `+0x00`; null callback slots through `+0x20`; name pointer `0xffffff8009770f50` at `+0x28`; null at `+0x30/+0x38/+0x40/+0x48`; **`mtk_wdt_dt_ids` pointer `0xffffff80099f9258` at `+0x50`**; and null from `+0x58` onward, including `+0xa8`. The earlier review incorrectly placed this pointer at `+0xa8`; that was an offset-reading error and is superseded here.
- This is exactly the expected Android 4.19 layout: `platform_driver.driver` begins at object `+0x28`, then `device_driver.of_match_table` is at driver `+0x28`, hence object `+0x50`. The parallel `mtk_disp_pwm_driver` has the same layout: its OF-table pointer is at object `+0x50`.
- `mtk_wdt_driver_init` forms `&mtk_wdt_driver`, passes `x1=0`, and calls `__platform_driver_register` at Image `0x809768`. The wrapper sets bus at object `+0x30`, owner at `+0x38`, and generic callbacks at `+0x60/+0x70/+0x78`, then calls `driver_register` at `0x807f44` with object `+0x28`. CFI targets map these three stores to `platform_drv_probe` (`0x11f26d0`), `platform_drv_remove` (`0x11f27b0`), and `platform_drv_shutdown` (`0x11eb0fc`). Their offsets match the Android `device_driver` layout with `sync_state` inserted after `probe`; the initialized OF-table pointer at `+0x50` is left intact.
- The OF table at `mtk_wdt_dt_ids` has three 0xc8-byte entries, with `compatible` at entry `+0x40`: `mediatek,mt2712-wdt`, `mediatek,mt6589-wdt`, `mediatek,mt8183-wdt`. The `data` field is at `+0xc0`; MT2712 has pointer `0xffffff80099f9578` (integer 11), MT6589 has null, MT8183 has pointer `0xffffff80099f95a8` (integer 19). Factory `toprgu@10007000` has compatibles `mediatek,mt6877-wdt` and fallback `mediatek,mt6589-wdt`.

## Exact platform match path

KALLSYMS identifies the stock `platform_match` clone at Image `0x809f9c`. `platform_bus_type` at `0x1da8e40` contains CFI match pointer `0xffffff8009264180` at object `+0x30`; its jump-table entry at Image `0x11e4180` branches directly to `0x809f9c`. The bounded body is 0xac bytes; raw listing with addresses, machine words, arguments, and tentative field labels is saved as `platform-match-stock-disassembly-20261201.s`. It first checks `dev->driver_override`; absent an override, it loads the second argument's `+0x28` pointer and calls stock `of_driver_match_device` at `0xdf2060`. A successful OF match returns 1 immediately. On OF failure, it loads an ID-table pointer from `x1+0xa8` and scans 32-byte entries; there is no ACPI branch in this stock function body (factory config disables ACPI); if the pointer is null it falls back to matching device and driver names. This offset matches Android 4.19: `sizeof(device_driver)=0xa8`, so the enclosing `platform_driver.id_table` is at `driver+0xa8`, object `+0xd0`. The exact watchdog object has null at `+0xd0`, as expected for its OF-only registration.

For a platform driver, the second argument is the embedded `device_driver` at `mtk_wdt_driver+0x28`; its `+0x28` field is object `+0x50`, where the exact Image stores `mtk_wdt_dt_ids`. Therefore the watchdog's OF table is active and the previous “zero OF pointer” conclusion was false. The fallback compatible `mediatek,mt6589-wdt` matches the second OF record, so `of_device_get_match_data` returns that record's null `.data`. Consequently watchdog platform matching succeeds through OF, while the reset-controller registration condition is false on the stock BL8000 compatible fallback. The MT2712/MT8183 reset callback code remains part of source reconstruction for those table entries, but is not reached for this BL8000 DT match.

`of_device_get_match_data` at `0xdf240c` loads `dev->driver` from `dev+0xa8`, reads `driver->of_match_table` at `driver+0x28`, reads `dev->of_node` at `dev+0x2f8`, then returns matching entry `.data` at `+0xc0`. The OF-table offsets agree with the static driver object and DT table, closing the BL8000 OF-binding question. The post-OF ID-table load at match argument `+0xa8` is also explained by the Android-extended `device_driver` size: `sync_state` plus four 64-bit KABI reserve slots extend the upstream 4.19 structure from `0x80` to `0xa8`. Thus the platform-driver `id_table` offset is object `+0xd0`. The active reconstruction header now restores these fields and reserves.

## Relevant source and binary locations

- `sources/linux-4.19.191-stock-reconstruction/drivers/watchdog/mtk_wdt.c`: driver table near lines 294–315.
- `sources/linux-4.19.191-stock-reconstruction/drivers/pwm/pwm-mtk-disp.c`: OF table and driver initializer near lines 280–296.
- `sources/linux-4.19.191-stock-reconstruction/include/linux/platform_device.h`: `struct platform_driver`.
- `sources/linux-4.19.191-stock-reconstruction/include/linux/device.h`: `struct device_driver`.
- Stock registration wrapper: Image `0x809768`, arguments `x0=&mtk_wdt_driver`, `x1=0`; downstream registration receives `x0=driver_object+0x28`.
- Watchdog object: Image offset `0x1d23fc0`; match-table symbol: `0x1979258`.

The reconstruction watchdog table contains all three stock entries and uses the standard `.driver.of_match_table` field, matching the exact Image pointer at object `+0x50`. Static platform OF matching and the BL8000 fallback match are resolved. The post-OF ID-table offset is reconciled by the Android `device_driver` extension restored in the active header. No kernel build, test, device access, reboot, or flash operation was performed.
