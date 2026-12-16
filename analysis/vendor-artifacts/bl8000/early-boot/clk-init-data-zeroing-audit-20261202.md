# CCF `clk_init_data` zeroing audit

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Primary source tree: `sources/linux-4.19.191-stock-reconstruction`

## Why the stack stores matter

The factory CCF `clk_register` copies `clk_init_data` offsets `+0x28`,
`+0x30`, and `+0x38` into the VDD class pointer, rate-ceiling pointer, and
rate-ceiling count. The captured stock configuration sets
`CONFIG_INIT_STACK_NONE=y`; these fields must therefore be initialized by the
registration constructor, not assumed zero from compiler stack hardening.

The exact Image constructors listed below clear their local init-data storage
through the extension fields before writing the regular name/ops/parent/flags
fields. They pass NULL/NULL/0 for VDD metadata.

| Image function / offset | Registration path | Clear span / call |
|---|---|---|
| `clk_hw_register_divider` / `0x63af44` | generic divider (including table path) | stack clear at `0x63af94..0x63afa0`; calls `clk_hw_register` at `0x63b03c` |
| `clk_hw_register_fixed_factor` / `0x63b208` | fixed-factor clocks | clear at `0x63b258..0x63b264`; calls `clk_hw_register` at `0x63b2ac` |
| `clk_hw_register_fixed_rate_with_accuracy` / `0x63b6e8` | fixed-rate clocks | clear at `0x63b740..0x63b74c`; calls `clk_hw_register` at `0x63b79c` |
| `clk_hw_register_gate` / `0x63bf14` | generic gate | clear at `0x63bf6c..0x63bf78`; calls `clk_hw_register` at `0x63bfec` |
| `clk_hw_register_mux_table` / `0x63c534` | generic mux/table | clear at `0x63c584..0x63c590`; init data starts at `sp+8`; calls `clk_hw_register` at `0x63c644` |
| `clk_hw_register_composite` / `0x63c7cc` | composite mux/divider/gate | clear at `0x63c82c..0x63c838`; calls `clk_hw_register` at `0x63c9d0` |
| `clk_hw_register_fractional_divider` / `0x63d658` | fractional divider | clear at `0x63d6bc..0x63d6c8`; calls `clk_hw_register` at `0x63d764` |
| `xgene_pllclk_init` / `0x3d280` | X-Gene PLL provider | clears stack init-data range at `0x3d338..0x3d344`; calls CCF at `0x3d3a0` |

The full relevant listings are recoverable from the hash-bound factory Image
with `llvm-objdump`; CCF function names and boundaries are in factory
KALLSYMS. Stock config enables `COMMON_CLK`, `COMMON_CLK_XGENE`, and
`COMMON_CLK_MT6877`, so the generic registration helpers and MT6877 wrappers
are relevant. The separate MTK gate/mux/PLL caller stores are summarized in
`clk-vdd-provider-source-gap-20261202.md`.

## Source corrections

The reconstruction had uninitialized local declarations in these confirmed
Image paths:

* `drivers/clk/clk-divider.c`
* `drivers/clk/clk-fixed-rate.c`
* `drivers/clk/clk-gate.c`
* `drivers/clk/clk-mux.c`
* `drivers/clk/clk-fractional-divider.c`
* `drivers/clk/clk-fixed-factor.c`
* `drivers/clk/clk-composite.c`
* `drivers/clk/mediatek/clk-cpumux.c` (Image-confirmed MTK CPU-mux caller)
* `drivers/clk/clk-xgene.c` (the listed evidence currently confirms the
  `xgene_pllclk_init` path; the other two source declarations still need their
  own Image caller-path confirmation)

They now use `struct clk_init_data init = {};` (retaining the existing local
identifier where applicable). This reconstructs the Image's explicit zero
extension values and avoids reading uninitialized metadata after extending
the Linux 4.19 structure. The edits are source-only; no build or test was run.

The MTK CPU-mux constructor at Image call site `0x6403fc` is especially
important: a whole-tree declaration sweep found `clk-cpumux.c` still had a
bare local `struct clk_init_data init;`, even though the caller audit proved
the factory stack extension is cleared before this `clk_register` call. It is
now explicitly zero-initialized in the primary tree.

## Scope

The audit establishes zero VDD metadata for these generic constructors and
the reviewed MT6877 registration helpers. It does not inventory every
architecture-specific or out-of-tree/module clock provider, prove all
provider probes succeeded, or close the wider boot audit. The four exported
VDD APIs may be used by code outside these constructors.
