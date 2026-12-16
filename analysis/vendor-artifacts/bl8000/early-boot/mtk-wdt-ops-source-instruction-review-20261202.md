# MTK WDT ops callbacks: factory Image to reconstruction

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Callback table and ABI

The four functions below are referenced by `mtk_wdt_ops`; their names and
entry addresses come from `vendor-kallsyms-watchdog-20261130.txt`. Raw
instructions are retained in `analysis/vendor-artifacts/bl8000/watchdog-driver.s`.

| Callback | Image offset | Arguments observed | Stock behavior |
|---|---:|---|---|
| `mtk_wdt_stop` | `0xc00e0` | `x0 = watchdog_device *` | Get private data through `wdd+0x80`, read MODE, clear EN, OR key `0x22000000`, write MODE, atomically clear status mask `8` (`WDOG_HW_RUNNING`), return 0. |
| `mtk_wdt_ping` | `0xc012c` | `x0 = watchdog_device *` | Write reload key `0x1971` to private WDT base `+0xa8`, register `+0x08`; emit `[wdtk] kick watchdog`; return 0. |
| `mtk_wdt_set_timeout` | `0xc0164` | `x0 = watchdog_device *`, `w1 = timeout seconds` | Store timeout at `wdd+0x34`; write `0x8 | (timeout << 11)` to WDT `+0x04`; write reload key to `+0x08`; emit the same kick message; return 0. |
| `mtk_wdt_restart` | `0xc01bc` | `x0 = watchdog_device *`; action/data are unused | Repeatedly write software-reset key `0x1209` to WDT `+0x14`, delay 5 ms, and repeat; there is no normal return. |

The candidate implements the same register addresses, keys, timeout formula,
status-bit operation, log site, and restart loop (`mdelay(5)`). In
`mtk_wdt_start`, the stock-compatible sequence invokes timeout programming,
then ORs MODE.EN and key while preserving other MODE bits, then sets
`WDOG_HW_RUNNING`; that callback was separately reviewed in
`mtk-wdt-start-source-review-20261201.md`.

## Result and limits

No semantic mismatch was found in these four callback bodies. Together with
`mtk-wdt-probe-source-instruction-review-20261202.md`, this closes the
MTK WDT driver's probe and watchdog-op behavior at the reviewed source level.
The watchdog core, initcall/runtime success, all other boot-critical drivers,
selected-compiler/object parity, and exact reset attribution for #103 remain
separate open items. No build, test, boot, flash, or device operation was
performed.
