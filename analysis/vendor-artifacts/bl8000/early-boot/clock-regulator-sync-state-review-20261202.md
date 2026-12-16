# BL8000 clock and regulator sync-state slice

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Clock provider state

Exact KALLSYMS identifies `clk_sync_state` at VA `0xffffff80086b139c` (raw Image offset `0x63139c`), next symbol `clk_unprepare_disable_dev_subtree` at `0xffffff80086b14e8`; that worker ends before `clk_core_round_rate_nolock` at `0xffffff80086b155c`. Bounded listings are `clk-sync-state-stock-disassembly-20261202.s` and `clk-unprepare-disable-dev-subtree-stock-disassembly-20261202.s`.

The callback takes provider `struct device *` in `x0`, locks the global clock prepare lock, traverses root and orphan clock trees, then unlocks. The recursive worker walks `clk_core.children` via list head at `core+0xb8`, converts each embedded child node back to `clk_core` by subtracting `0xc0`, and recurses before checking the current node. It compares `clk_core.dev` at `+0x20` with the callback device, then tests `need_sync` byte at `+0x7a`; matching held clocks call exact KALLSYMS `clk_core_disable_unprepare` at VA `0xffffff80086b8204`.

The observed `need_sync=+0x7a` offset constrains the source layout: `num_parents` and `new_parent_index` occupy 32-bit slots, and `rpm_enabled`, `need_sync`, `boot_enabled` follow the orphan flag. Active `clk_core` fields were adjusted to that sequence. The active source now has the exact donor logic for `clk_sync_state` (325 bytes, SHA-256 `3ab60e08c60c0c846b3742398c5c582e052083737b240a906fdd4265458b044c`), its recursive worker (364 bytes, `10a6cd721246adba3891a0739057d93d58360de7ccc4b399bd02d43829751b80d`), `clk_core_hold_state` (280 bytes, `8d70774884d09a1f49633a8836c51746fd4361fde7a2853914b7617091e7aada`) and orphan helper (263 bytes, `bf86b9035ca93af2d52313c1681534e1c260bd1e273e0558af3adc2064cffb55`). It adds `CLK_DONT_HOLD_STATE` (`BIT(14)`), skips unused-clock shutdown for eligible providers, records boot-enabled state, holds those clocks at registration, and revisits former orphans after reparenting.

## Regulator callback

Exact KALLSYMS identifies `regulator_sync_state` at VA `0xffffff80086f4fc4` (raw offset `0x674fc4`), ending before `regulator_sync_supply` at `0x674ff0`. Listing: `regulator-sync-state-stock-disassembly-20261202.s`. ABI is `device *` in `x0`; it passes the regulator class, null start, provider device as callback data, and CFI entry `regulator_sync_supply$6629cc4c82f69051148526b8fceb9ba0.cfi_jt` at VA `0xffffff8009267d78` to exact `class_for_each_device` at `0xffffff80088884e0`.

The active source now implements the callback and helper as in the donor: only regulator devices whose parent equals the supplier are considered; absent proxy state is a no-op; present proxy requests are unregistered and the pointer cleared. Active helper/callback slices match the donor (134 bytes, SHA-256 `1df981fb53f9dddf1dde9e73fe759c1e5cc5ff81cef33da6aaf043a1b6df21d7` for the public callback). The saved stock config has `CONFIG_REGULATOR_PROXY_CONSUMER` unset, so the proxy API compiles to its inline no-op implementation; the callback symbol and class walk still exist in the Image.

## Limits

These are bounded source-path restorations. The rest of `clk_core` layout and the many non-sync clock changes have not been proven against Image instructions; clock/provider registration callers and exact runtime callback selection remain open. Regulator proxy registration and its conditional implementation are not fully audited. Exact #103 provider graph and callback execution are unavailable. No build, test, device operation, or flash was performed.
