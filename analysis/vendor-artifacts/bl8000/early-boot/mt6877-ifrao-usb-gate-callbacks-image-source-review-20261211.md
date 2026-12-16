# MT6877 IFRAO USB gate callbacks: Image/source review

Date: 2026-12-11. Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/clk/mediatek/clk-mt6877.c` and `drivers/clk/mediatek/clk-gate.c`.

## Exact factory descriptors

The decoded exact-Image table is retained in `clock-evidence/tables.json` and
`clock-evidence/selected-tables.txt`. The hash-guarded table audit
`clock-evidence/ifrao-gate-parity-20261201.json` reports 63 factory and 63
source descriptors with zero mismatches. The USB entries are:

| DT clock | IFRAO id/name | Parent | IFRAO bank | status/set/clear offsets | Bit | Ops pointer offset | flags |
|---|---|---|---|---|---:|---|---:|
| `sys_ck` | 36 `ifrao_ssusb` | `fusb_ck` | 2 | `0xa4 / 0xac / 0xa8` | 1 | Image offset `0x19d6380` | 0 |
| `dma_ck` | 45 `ifrao_apdma` | `axi_ck` | 2 | `0xa4 / 0xac / 0xa8` | 18 | Image offset `0x19d6380` | 0 |
| `host_ck` | 51 `ifrao_ssusb_xhci` | `fssusb_xhci_ck` | 2 | `0xa4 / 0xac / 0xa8` | 31 | Image offset `0x19d6380` | 0 |

The offset tuple is recorded in the table extractor as `(set, clear, status)`
`(0xac, 0xa8, 0xa4)`. It matches active `ifrao2_cg_regs` and the
`GATE_IFRAO2` entries in `clk-mt6877.c`. All three descriptors use the same
factory `mtk_clk_gate_ops_setclr` object (table pointer Image offset
`0x19d6380`, VA `0xffffff8009a56380`);
`ref_ck` is a separate APMIXED PLL path and is not covered by these callbacks.

## Callback entry points and observed behavior

Factory symbols in `clock-evidence/symbols.txt` identify:

- `mtk_cg_enable` at `0xffffff80086bfba0`;
- `mtk_cg_disable` at `0xffffff80086bfbd0`;
- `mtk_cg_is_enabled` at `0xffffff80086bfbfc`;
- `mtk_cg_disable_unused` at `0xffffff80086bfc74`.

Their exact instruction ranges are retained in `clock-evidence/clock-code.s`.
The selected ops object at VA `0xffffff8009a56380` points to the set/clear callback family. Image
`mtk_cg_enable(hw)` loads the gate regmap from `mtk_clk_gate+0x18`, clear
offset from `+0x24`, and bit from `+0x2c`; it forms `BIT(bit)`, calls the
common write helper at Image offset `0x82891c`, then returns zero. Image
`mtk_cg_disable(hw)` uses set offset `+0x20` and the same bit, invokes the same
helper and returns void. These offsets match active `struct mtk_clk_gate`
(`regmap`, `set_ofs`, `clr_ofs`, `sta_ofs`, `bit`) and
`clk-gate.c::mtk_cg_enable/mtk_cg_disable`: enable writes the clear register
to open the gate; disable writes the set register to close it. The Image
`is_enabled` path reads the status register and tests the selected bit with
the active-low polarity used by source (`bit cleared` means enabled), subject
to the subsystem-power check. The `disable_unused` callback also exists in
the factory ops object; its broader helper chain and actual late-init behavior
are not asserted as runtime facts here.

## Scope and remaining unknowns

This closes exact descriptor mapping and the bounded factory callback/source
semantics for the three USB IFRAO gates. It does not show that #103 received
these exact factory provider slots, that a factory gate callback ran, or the
factory gate/register state at that attempt. Separate full-pstore evidence
shows the #103 custom USB clock-subset provider probes succeeded, but its
direct-MMIO callbacks are not factory CCF callbacks; see
`usb103-clock-provider-runtime-crosscheck-20261211.md`. Exact #103
provider-list/slot state and final LK handoff FDT remain unknown. The earlier
implication that this IFRAO provider's failed entry leaves a NULL onecell slot
is superseded by
`mt6877-ifrao-gate-onecell-slot-error-image-source-review-20261214.md`:
`mtk_alloc_clk_data()` initializes slots to `ERR_PTR(-ENOENT)`, and an
individual failed gate registration leaves that sentinel in place. Generic
CCF can still preserve a NULL slot supplied by another provider. Generic
regmap/MMIO operations are covered only by the separately bounded reports;
this is not runtime MMIO evidence. No build, test, config generation, phone
operation, boot, or flash was performed.
