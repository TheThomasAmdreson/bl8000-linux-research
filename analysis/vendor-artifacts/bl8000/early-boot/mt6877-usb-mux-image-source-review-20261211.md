# MT6877 USB clock mux Image/source review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active comparison source: `sources/linux-4.19.191-stock-reconstruction/drivers/clk/mediatek/clk-mux.c`, `clk-mux.h`, and `clk-mt6877.c`.

## Snapshot hashes

| Artifact | SHA-256 |
|---|---|
| `clock-evidence/selected-tables.txt` | `56c280d1a1e270bf0afaf5fd74ac643e0f6560b7ad83101fe9be1c14a89b07b6` |
| `clock-evidence/core-clock-table-parity-20261202.json` | `d0a3e7276a73e2f1d9ef48c0feaf5b240c21331748713033597211b5d91ae367` |
| active `clk-mux.c` | `43418d95fcfb466080f8aad85e732dd6024824c3261b8f00bcb48f1dc414367c` |
| active `clk-mux.h` | `e46a70b9f8a5f6b73417a089332488d971b0f325e935dca24ec0707c75b83e83` |
| active `clk-mt6877.c` | `33baf331dbf65439e1900308aa87fa8742fd0db200846e8ac800555270235f98` |

## USB clock route and selected ops

The saved stock-DT clock audit identifies MTU3's four suppliers as `sys_ck`
(IFRAO ID 36), `ref_ck` (APMIXED ID 12), `dma_ck` (IFRAO ID 45), and
`host_ck` (IFRAO ID 51). Exact factory table extraction in
`clock-evidence/selected-tables.txt` shows:

- IFRAO ID 36 `ifrao_ssusb` has parent `fusb_ck`.
- IFRAO ID 51 `ifrao_ssusb_xhci` has parent `fssusb_xhci_ck`.
- Top IDs 154/155 are `usb_sel` / `ssusb_xhci_sel`. Each has parents
  `tck_26m_mx9_ck`, `univpll_d5_d4`, `univpll_d6_d4`, and `univpll_d5_d2`.
- Top factors ID 99 `fusb_ck` and ID 100 `fssusb_xhci_ck` are 1:1 children
  of those muxes.
- The selected factory descriptor records show the muxes share mux register
  `0xa0`, set `0xa4`, clear `0xa8`, update register `0x08`, width 2; USB
  fields are shift/gate/update `0/7/5` and XHCI fields `8/15/6`. `flags=0x4`
  is `CLK_SET_RATE_PARENT`.

The active source defines `MT_CCF_MUX_DISABLE=0`, selecting the `#else`
table in `clk-mt6877.c` and `MUX_GATE_CLR_SET_UPD()` for both USB muxes. That
macro attaches `mtk_mux_gate_clr_set_upd_ops` and `CLK_SET_RATE_PARENT`. Its
ops contain enable, disable, is-enabled, get-parent, set-parent and
disable-unused callbacks. This is the gated op family indicated by the
factory table's gate bits and common ops pointer; the `#if MT_CCF_MUX_DISABLE`
no-gate table is not the active source selection.

## Exact Image callback evidence

Factory KALLSYMS names the callbacks (the `$...` suffix is the compiler's
clone identity):

| Callback | Image VA | Saved export | SHA-256 |
|---|---:|---|---|
| `mtk_clk_mux_get_parent` | `0xffffff80086c0790` | `mtk-clock-mux-get-parent-image-export-20261211.txt` | `cb3cb9876d831a22707e0ea5517eda6fe4450b6f149b1275670287719fa74cd6` |
| `mtk_clk_mux_set_parent_setclr_lock` | `0xffffff80086c082c` | `mtk-clock-mux-set-parent-image-instructions-20261211.txt` | `5aa5ae8523ba67a51cdc890de4e356b52055bf7ee1259a77cd0c89bb46bc8ba6` |
| `mtk_clk_mux_is_enabled` | `0xffffff80086c0a64` | `mtk-clock-mux-is-enabled-image-export-20261211.txt` | `47b806d5639effba20e58efdbb9eed26773cab0014b5366e1a1053842e453026` |
| `mtk_clk_mux_enable_setclr` | `0xffffff80086c0b88` | `mtk-clock-mux-enable-setclr-image-export-20261211.txt` | `d351bf963edb86b75fc0768e67b8616749c2950fd3da9b58bab9e0e21259c250` |
| `mtk_clk_mux_disable_setclr` | `0xffffff80086c0c0c` | `mtk-clock-mux-disable-setclr-image-export-20261211.txt` | `51adb0d1602f9579107fad2f0048ff6885177c0a2a4b78a8186ddfa69be77749` |

The analysis database has decompiler functions for all rows except
`set_parent_setclr_lock`; for that exact KALLSYMS start address,
`InspectGhidraAddress` returned raw instructions. Its instruction range is
`0xffffff80086c082c..0xffffff80086c093c`; the next KALLSYMS function begins
at `0xffffff80086c0940`. The retained 512-instruction inspection naturally
continues into the adjacent function after the target, so only instructions
through `0x86c093c` belong to this callback.

## Bounded source comparison

The Image/source bodies agree on these behaviors:

- `get_parent`: read the mux register, shift/mask by the descriptor's
  `mux_shift`/`mux_width`, compare with `num_parents`, and return `-EINVAL`
  when the encoded selection is out of range. The source's `u8` return makes
  that error appear as the corresponding unsigned byte at the ABI boundary.
- `is_enabled`: if `gate_shift < 0`, report enabled; otherwise read the mux
  register and report enabled when the gate/power-down bit is clear.
- `enable_setclr`: if gated, clear the gate bit by writing `BIT(gate_shift)`
  to the descriptor's clear register; return the `regmap_write()` result.
- `disable_setclr`: if gated, write the bit to the set register and ignore
  the write result, matching the `void` source callback.
- `set_parent_setclr_lock`: take the optional spinlock with IRQ save; read
  the old mux word; if the selected field changes, write its mask to the
  clear register, write the shifted index to the set register, and pulse the
  update register when `upd_shift >= 0`; unlock and return zero. As in source,
  the parent switch callback does not propagate `regmap_read/write` failures.

Descriptor offsets in the Image correspond to the current `struct mtk_mux`
fields (`mux_ofs +0x1c`, `set_ofs +0x20`, `clr_ofs +0x24`, `upd_ofs +0x28`,
`mux_width +0x2d`, `gate_shift +0x2e`, `upd_shift +0x2f`). The read-only
Image/source comparison is at bounded callback scope; the selected factory
descriptor rows independently establish the USB and XHCI values listed above.

## Remaining gaps

This closes only the mux callback semantics and selected source op family.
It does not prove that the MT6877 TOP provider's resources/regmap/probe and
provider registration all succeed at runtime, does not identify #103's final
FDT, and does not prove the mux's hardware parent selection on that run. The
exact #103 DRAM type/PLL parent and runtime state,
clock enable ordering across all four MTU3 handles, remaining provider
dispatch/probe error paths and the full LK watchdog/FDT boot attribution
remain open. No build, test, config generation, phone operation or flash was
performed.

## USB-route rate-callback boundary (2026-12-11 continuation)

The active MTU3 route obtains its clocks and uses `clk_prepare_enable()` /
`clk_disable_unprepare()`; the reviewed `mtu3_plat.c` path has no
`clk_set_rate()` or `clk_set_parent()` call. The reviewed MTK T-PHY clock path
likewise only prepares/enables and disables its `u3phya_ref` and per-instance
`ref` handles. A scoped search of the active MTU3, MTK T-PHY, USB role,
extcon and Type-C source directories found no rate/parent setter calls.
Relevant Image/source control flow is recorded in
`mtu3-probe-startup-route-review-20261202.md`,
`mtk-tphy-probe-review-20261201.md`, and
`mtk-tphy-init-control-flow-analysis-20261201.md`.

For the USB/XHCI top clocks, `fusb_ck` and `fssusb_xhci_ck` are 1:1 fixed
factors over `usb_sel` and `ssusb_xhci_sel`. The active MTK factor registrar
uses `clk_register_fixed_factor(..., CLK_SET_RATE_PARENT, 1, 1)`. The selected
MTK mux ops table contains enable/disable/is-enabled/get-parent/set-parent/
disable-unused callbacks, but no mux `round_rate` or `determine_rate`
callback. The current reviewed USB/T-PHY bring-up therefore does not request
rate selection through these muxes; its required operations are registration,
current-parent/rate reading, gate enable/disable, and the supplier/defer path.
This bounds the necessary static route without claiming that the mux parent
registers had the right values on #103.

Still open are factory runtime parent/register state, provider/resource
success on the exact #103 handoff FDT, and any rate-setting callers outside
the scoped USB/T-PHY route. No build, test, config generation, phone
operation, boot or flash was done.
