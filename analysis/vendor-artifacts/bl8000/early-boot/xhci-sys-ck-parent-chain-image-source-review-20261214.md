# Factory xHCI `sys_ck` parent chain — Image/table/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Authenticated merged base+overlay FDT SHA-256:
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.  
Factory clock-table extraction: `clock-evidence/tables.json`, SHA-256
`087d8b0cc39c8bca329f4d4eaa421114b8342675a232792bbb705ed50fabe8a7`; selected
table excerpt `clock-evidence/selected-tables.txt`, SHA-256
`56c280d1a1e270bf0afaf5fd74ac643e0f6560b7ad83101fe9be1c14a89b07b6`.  
Active `drivers/clk/mediatek/clk-mt6877.c` SHA-256:
`33baf331dbf65439e1900308aa87fa8742fd0db200846e8ac800555270235f98`.

## Factory consumer input

The authenticated factory FDT child `/usb0@11201000/xhci0@11200000` requests
only `sys_ck = <0x45 0x33>`. Phandle `0x45` resolves to the IFRAO provider;
clock ID `0x33` is decimal 51, `ifrao_ssusb_xhci`.

## Factory CCF parent chain and source mapping

The hashed exact-Image tables give this name-resolved chain:

| Factory clock | Provider/ID | Parent | Factory descriptor |
|---|---|---|---|
| `ifrao_ssusb_xhci` | IFRAO ID 51 | `fssusb_xhci_ck` | set/clear gate, bit 31, offsets status/set/clear `0xa4/0xac/0xa8` |
| `fssusb_xhci_ck` | TOP ID 100 | `ssusb_xhci_sel` | factor 1/1 |
| `ssusb_xhci_sel` | TOP ID 155 | four mux parents below | `CLK_CFG_9`, shift 8, width 2, gate bit 15, update bit 6 |

The four selector parents in factory order are `tck_26m_mx9_ck`,
`univpll_d5_d4`, `univpll_d6_d4`, and `univpll_d5_d2`. The active source maps
ID 51 and its parent at `clk-mt6877.c:2101–2102`, ID 100 at `424–425`, and ID
155 in `top_muxes[]` at `1279–1283`; `clk_mt6877_top_probe()` registers
`top_muxes[]` (`line 2489`). The active top probe registers factors before
muxes. The generic `clk_register()` Image/source comparison includes orphan
parent tracking and reparenting, which is the CCF mechanism relevant when a
factor is registered before its named mux parent.

The factory `mtk_clk_register_gate()` body and active source were compared
separately in `mtk-clk-register-gate-image-source-review-20261214.md`. The
constructor ORs `CLK_SET_RATE_PARENT | CLK_OPS_PARENT_ENABLE` (`0x1004`) into
the IFRAO gate flags. This establishes the source-level CCF parent-enable
configuration; it does not establish a successful clock handle or a gate
callback at runtime.

## Factory mux callback applied to ID 155

The saved callback export for factory `mtk_clk_mux_get_parent()` at
`0xffffff80086c0790`, together with the selected ID 155 descriptor, means the
callback extracts `(CLK_CFG_9 >> 8) & 3`. The descriptor has four parents, so
every representable two-bit selector value `0..3` is a valid parent index;
the callback's `index >= num_parents` error branch is unreachable for this
descriptor. Active `clk-mux.c` implements the same shift/mask/bounds check,
and the active source hashes for `clk-mux.c`, `clk-mux.h`, and `clk-mt6877.c`
match the previously recorded mux callback review.

The selected gated mux ops report enabled when gate bit 15 in the readback
word is clear. Enabling writes `BIT(15)` to the clear register at `0xa8`; it
does not modify the selector field. The parent-set callback is a separate
path that writes the selector field through set/clear and pulses update bit 6
at register `0x08`. The scoped MTU3/xHCI startup route uses prepare/enable and
has no `clk_set_parent()` call, so no explicit selector rewrite is attributed
to that route. This still cannot reveal the live selector or gate values.

## Composition with xHCI enable order

Factory `xhci_mtk_clks_enable()` calls prepare/enable in order `ref_clk`, then
`sys_clk`, then optional `mcu_clk` and `dma_clk`. Thus the `sys_ck` parent
chain is reached on the second handle, after the reference-clock path. The
already compared generic CCF flow prepares parents first; on the first enable
reference it enables the TOP mux parent before enabling the IFRAO gate.
`fssusb_xhci_ck` is a 1:1 fixed factor with no gate callback. If the mux or
IFRAO core already has a nonzero enable count, CCF increments the count and
skips that core's hardware callback. If the IFRAO gate callback fails, CCF
disables a parent it enabled on this attempt; xHCI then unprepares the failed
`sys_clk` and unwinds its earlier `ref_clk` per the saved helper listing.
This is conditional source-flow composition, not proof of callback
execution, initial enable counts, or rollback on a boot.

## Bounds

This closes the exact static xHCI clock-name → IFRAO ID 51 → TOP factor ID 100
→ TOP mux ID 155 mapping and checks those table entries against the active
source. It does not determine the live selector value in `CLK_CFG_9[9:8]`,
the selector's gate bit or parent rate, provider probe success, ID 51 slot
contents, actual enable state, or LK register/FDT fixups. The captured FDT has
no `assigned-clocks` / `assigned-clock-parents` entry for this xHCI selector;
that absence does not reveal the hardware mux value. Runtime provider/clock
state and the first xHCI defer remain unclaimed. Static only; no build, test,
config generation, device access, boot, flash, or #103 attribution.
