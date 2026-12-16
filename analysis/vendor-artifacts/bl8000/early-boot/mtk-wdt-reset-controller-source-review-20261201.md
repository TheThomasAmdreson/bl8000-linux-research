# MTK watchdog reset-controller reconstruction — 2026-12-01

## Authority and source bounds

- Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- The matching DT evidence is the embedded factory `analysis/vendor-artifacts/bl8000/lk-main-dtb-embedded-20261130.fdt`; compatible list for `toprgu@10007000` includes `mediatek,mt6877-wdt` and fallback `mediatek,mt6589-wdt`.
- Xiaomi/other local MTK source is comparison material for names and API shape only. The behavior and constants below were checked against the factory Image.

## OF data records

`mtk_wdt_dt_ids` is at runtime `0xffffff80099f9258`, Image offset `0x1979258`. Its three records are `0xc8` bytes apart. The compatible strings sit at entry `+0x40` and the `data` pointer at entry `+0xc0`:

| Entry offset | compatible | data pointer / first int | Meaning if match data is returned |
|---|---|---|---|
| `+0x000` | `mediatek,mt2712-wdt` | `0xffffff80099f9578`; int `11` | Reset count passed to reset-controller registration |
| `+0x0c8` | `mediatek,mt6589-wdt` | null | Probe skips reset-controller registration when match data is null |
| `+0x190` | `mediatek,mt8183-wdt` | `0xffffff80099f95a8`; int `19` | Reset count passed to reset-controller registration |

The active reconstruction restores these compatible strings and `.data` assignments, and includes the MT2712/MT8183 reset binding headers. The raw data values `11` and `19` match the binding constants. The factory DT's `mt6877` node matches the `mt6589` fallback entry, whose `.data` is null; the driver OF-table pointer is active at object `+0x50`, so watchdog matching succeeds but reset-controller registration is skipped for this BL8000 match.

## Probe branch and object layout

At Image `0xbfd90` the probe calls the match-data accessor with `x0 = &pdev->dev`; null return skips reset setup. Non-null return is the one-int data record above. The accessor at Image `0xdf240c` loads `dev->driver` from `dev+0xa8`, reads `driver->of_match_table` from `driver+0x28`, and obtains the node from `dev+0x2f8`. Probe then loads the watchdog-private pointer from `pdev+0xc8`, reads the reset count from `data[0]`, initializes the in-struct spinlock, fills a `reset_controller_dev` at private-object offset `+0xb8`, and calls the managed reset registration routine at Image `0x67aac4` with `x0=&pdev->dev`, `x1=&mtk_wdt->rcdev`.

Accessor instruction sequence: `0xdf2414 ldr x9,[x0,#0xa8]` (`dev->driver`), `0xdf241c ldr x0,[x9,#0x28]` (`driver->of_match_table`), then `0xdf2424 ldr x1,[dev,#0x2f8]` (`dev->of_node`) and call `0xdf06b4`; if a match entry is returned, `0xdf2434 ldr x0,[entry,#0xc0]` returns its `.data`. These offsets are direct stock Image evidence and demonstrate that the OF table pointer is read from object `+0x50` for this platform driver.

The exact driver object contains `mtk_wdt_dt_ids` at object `+0x50`. Since the embedded `device_driver` starts at `+0x28`, this is `driver.of_match_table` at `driver+0x28`, matching both the stock accessor and standard 4.19 layout. The prior report of a pointer at object `+0xa8` was an offset-reading error and is superseded. Stock `platform_match` at Image `0x809f9c` checks this OF table before ACPI/ID/name matching and returns true for the DT fallback `mediatek,mt6589-wdt`. The subsequent `of_device_get_match_data` returns the matched entry's null `.data`, so the reset-controller conditional is skipped on BL8000. The exact object bytes and platform-match sequence are documented in `platform-driver-layout-watchdog-review-20261201.md`.

The `reset_controller_dev` assignments observed from stores are: `ops` at `rcdev+0x00`, null owner at `+0x08` (built-in `THIS_MODULE`), `nr_resets` at `+0x50`, and `of_node` at `+0x38`. Probe writes the zero initial lock word at private `+0xb0`. Combined with WDT base at private `+0xa8`, this matches:

```c
struct mtk_wdt_dev {
        struct watchdog_device wdt_dev; /* size/next member offset 0xa8 */
        void __iomem *wdt_base;         /* +0xa8 */
        spinlock_t lock;                /* +0xb0 */
        struct reset_controller_dev rcdev; /* +0xb8 */
};
```

This field-offset reconstruction is direct arithmetic from the Image. The watchdog core field layout and `reset_controller_dev` field labels were checked against the active 4.19 headers.

## Callback table, CFI entries, arguments and semantics

The reset operations table begins at Image offset `0x1979628`; it contains three function pointers and a null status callback:

| ops field | CFI entry pointer | CFI branch target in Image | Args | Observed operation |
|---|---:|---:|---|---|
| `reset` | `0xffffff8009259418` | `0xbfe74` | `x0=rcdev`, `x1=id` | Lock, read TopRGU `base+0x18`, set bit `1<<id`, OR key `0x88000000`, write/unlock; repeat under lock clearing bit and writing key. Implements assert pulse then deassert. |
| `assert` | `0xffffff800925941c` | `0xbff40` | `x0=rcdev`, `x1=id` | Lock, read `base+0x18`, set `1<<id`, OR `0x88000000`, write/unlock. |
| `deassert` | `0xffffff8009259420` | `0xbffc4` | `x0=rcdev`, `x1=id` | Lock, read `base+0x18`, clear `1<<id`, OR `0x88000000`, write/unlock. |
| `status` | null | — | — | No status callback in table. |

The CFI jump table is at Image offset `0x11d9418`; its 4-byte branch entries resolve to the three callback bodies above. Each callback derives the lock from `rcdev-8` and WDT base from the pointer at `rcdev-0x10`, confirming private offsets `+0xb0` and `+0xa8`. Each returns 0. The reconstruction now implements these operations via a shared `toprgu_reset_update()` helper, retaining the observed lock, register, mask and key semantics.

## Source corrections

- Added platform data to the MT2712 and MT8183 match entries and restored their reset-count binding headers.
- Extended `struct mtk_wdt_dev` with the spinlock and reset-controller object at the Image-derived offsets.
- Added `toprgu_reset_update`, assert/deassert/pulse ops and conditional managed reset-controller registration after successful watchdog registration.
- Removed the previously reconstructed platform shutdown callback: `mtk_wdt_driver` has null at its shutdown slot in the factory Image.
- Gated suspend/resume and `.driver.pm` by both `CONFIG_PM_SLEEP` and `CONFIG_MEDIATEK_WATCHDOG_PM`; factory config has `CONFIG_MEDIATEK_WATCHDOG_PM` disabled and the driver object has no PM pointer.
- Added `CONFIG_RESET_CONTROLLER=y` to the reconstruction defconfig, matching factory config.

## Follow-up: probe DFD guards and stock log set

Re-read `mtk_wdt_probe` at `0xbfbf4..0xbfe70` against the active reconstruction after inspecting its exact branch and string references. The DFD path first checks `pdev->dev.of_node`, calls `of_property_read_u32("mediatek,rg_dfd_timeout", ...)`, rejects a negative return, then checks the mapped watchdog base before touching `WDT_LATCH_CTL2` at `base+0x48`. The active `mtk_wdt_parse_dt()` had omitted the mapped-base guard; it now restores the BL8000 donor's `np`/private-data checks and the Image-confirmed `wdt_base && !ret` condition.

The reconstruction had also added `inherited watchdog active; handing off to watchdog core` and `watchdog inactive at probe` messages. Neither literal exists in the complete Image string inventory, and the exact stock path's visible message on the active branch is the driver's existing `[wdtk] kick watchdog` log from `mtk_wdt_set_timeout()`; those two reconstructed-only messages were removed. This narrows the active source to supported behavior rather than explanatory prose. Factory Image and donor source agree on the retained DFD and inherited-WDT logic; no build or runtime validation was performed.

## Still open

This closes the conditional watchdog reset-controller behavior and storage offsets. Stock BL8000 matches `mediatek,mt6589-wdt` with null `.data`, so the watchdog binds but reset-controller registration is skipped. The BL8000 OF-binding path and post-OF ID-table layout are resolved. Android `device_driver` has `sync_state` plus four KABI reserve slots, giving size `0xa8`; the active reconstruction header now mirrors this ABI. No build, test, or device operation was run.
