# Generic PHY core callback path in the factory Image

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
KALLSYMS entries: `phy_init` `0x6041fc`, `phy_exit` `0x60431c`, `phy_power_on` `0x604440`, `phy_power_off` `0x604580`, `phy_set_mode_ext` `0x604678`.  
Raw instructions: `generic-phy-core-stock-disassembly-20261201.s` (`phy_set_mode_ext` tail also in `phy-mode-api.s`).  
Source candidate: `sources/linux-4.19.191-stock-reconstruction/drivers/phy/phy-core.c`.

## Object layout and callback ABI

The wrappers load `phy->ops` at `phy+0x3c0`; ops slots are init `+0`, exit `+8`, power_on `+0x10`, power_off `+0x18`, set_mode `+0x20`. The mutex is at `phy+0x3c8`, init reference count `+0x3e8`, power reference count `+0x3ec`, and optional regulator `pwr` at `+0x3f8`. All four lifecycle callbacks have ABI `int callback(struct phy *)`, with CFI type ID `0x7fd06733b9cd884f`. `phy_set_mode_ext(phy, mode, submode)` calls its callback with `(x0=phy, w1=mode, w2=submode)` and CFI ID `0xbaabfb55bb03c162`; on zero return it stores `mode` in `phy->attrs.mode` at `phy+0x3f4`. The callbacks are protected by `phy->mutex` where state/counters are manipulated.

The stock CFI thunks include `mtk_phy_init` `0x11e6a20`, `mtk_phy_exit` `0x11e69f8`, `mtk_phy_power_on` `0x11e6a0c`, and `mtk_phy_power_off` `0x11e69dc`. The wrapper range-checks function pointers before indirect calls and sends non-thunk targets through `__cfi_slowpath` (`0x2f2bc8`) with the callback's type hash.

## Lifecycle state and failure behavior

### `phy_init` / `phy_exit`

- Null `phy` is a successful no-op. Runtime-PM get uses `__pm_runtime_resume(phy, 4)` when runtime PM is active; errors other than `-ENOTSUPP` return before the PHY mutex/callback. The matching runtime-PM put uses `__pm_runtime_idle` with the observed state argument.
- Under the mutex, `ops->init` is called only when `init_count` (`+0x3e8`) is zero. A missing callback still permits the count to increment. A negative callback return logs an error and does not increment.
- `phy_exit` calls `ops->exit` only when the count is exactly one and the callback exists. A missing callback decrements normally; a negative callback return leaves the count unchanged. Successful exit then performs the runtime-PM put.

### `phy_power_on` / `phy_power_off`

- `phy_power_on(NULL)` returns zero. If `pwr` is present, `regulator_enable` (`0x66f8ac`) runs first and can fail immediately. Runtime-PM get follows. Under the mutex, `ops->power_on` runs only when `power_count` (`+0x3ec`) is zero; success (or absent callback) increments the count. A callback failure logs, unlocks, balances runtime PM with the sync put path, disables `pwr` (`regulator_disable`, `0x66fa90`), and returns the error without incrementing.
- `phy_power_off(NULL)` returns zero. Under the mutex, `ops->power_off` runs only at count one. If it fails, the wrapper returns immediately without decrementing, runtime-PM put, or regulator disable. Otherwise it decrements, unlocks, puts runtime PM, disables `pwr` if present, and returns zero.
- Thus the API intentionally reference-counts shared consumers; a single callback invocation may serve multiple `phy_init`/power users. A failed final `power_off` preserves the powered reference for the caller to handle.

## Connection to the BL8000 MTU3 path

The MTU3 reconstruction uses `phy_init`/`phy_exit` in `ssusb_phy_init/exit`, `phy_power_on/off` in the SSUSB PHY helpers, and `phy_set_mode_ext` from `ssusb_phy_set_mode`. The role-switch audit establishes that a configured PHY receives DEVICE mode (`mode=6`, `submode=0`) before the DEVICE-role power-on path; this is a mode operation, not an implicit `phy_init` or `phy_power_on`. Factory config enables `CONFIG_PHY_MTK_TPHY`, `CONFIG_USB_MTU3_DUAL_ROLE`, and the USB gadget/ACM pieces (see `mtk-tphy-probe-review-20261201.md`). The generic-core wrapper behavior now closes the callback ABI, reference-count gates, PM/regulator error unwind, and mode-store semantics for the T-PHY callbacks.

This is static Image-path evidence plus comparison to the reconstructed API source. It does not prove an exact probe or role transition occurred in attempt #103; the #103 controller configuration was USB2 peripheral mode while the saved stock live DT is OTG/SuperSpeed, and those observations remain separate.
