# MT6877 PLL callbacks: factory Image to active source

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Bounded Image instructions: `clock-evidence/clock-code.s`, SHA-256
  `84ae117e856c9022d2bd7425b9ad723ebda5d9ad85ae8c43dd405955fc694f8f`.
- Exact KALLSYMS map: `clock-evidence/symbols.txt`, SHA-256
  `e3b6486fa4e781851010a67d63c2c407a1941e4f5aaa6f32b8c2af9db56597b8`.
- Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/clk/mediatek/clk-pll.c`, SHA-256
  `78ba87523848dbb84180a87cd30d0a81a0555b2f4dcc3183ed6a54a209def793`.
- Active `struct clk_ops`: `include/linux/clk-provider.h`, SHA-256
  `af95145588799c3a703428ffbd21379f4a179ddf112addc27a5a175974b58b93`.
- Captured stock config and checked-in active defconfig both set
  `CONFIG_MACH_MT6877=y`. The selected callbacks therefore use the MT6877
  branches in `clk-pll.c`; the alternative `CONFIG_MACH_MT6779`-style ops
  branch is not selected.

## Callback table and ABI

Factory `mtk_pll_ops` is at Image VA `0xffffff8009a562b0` (Image offset
`0x019d62b0`). Its nonzero pointer slots are:

| `struct clk_ops` offset | Factory CFI callback | Body VA / Image offset | Active field |
|---:|---|---|---|
| `+0x00` | `0xffffff800926ab08` | `0xffffff80086bf12c` / `0x63f12c` | `prepare` |
| `+0x08` | `0xffffff8009263570` | `0xffffff80086bf2c4` / `0x63f2c4` | `unprepare` |
| `+0x10` | `0xffffff800926ab40` | `0xffffff80086bf5b4` / `0x63f5b4` | `is_prepared` |
| `+0x18` | `0xffffff8009263554` | `0xffffff80086bf6d0` / `0x63f6d0` | `unprepare_unused` |
| `+0x40` | `0xffffff800925eb50` | `0xffffff80086bf708` / `0x63f708` | `recalc_rate` |
| `+0x48` | `0xffffff8009269320` | `0xffffff80086bf7b4` / `0x63f7b4` | `round_rate` |
| `+0x68` | `0xffffff800925c998` | `0xffffff80086bf8e4` / `0x63f8e4` | `set_rate` |

All other inspected `clk_ops` slots are zero. This agrees with the active
header's field order and offsets, including `set_rate` at `+0x68`; the raw
object bytes rule out a callback-layout mismatch. The ordinary C ABIs are
preserved: prepare/unprepare/is-prepared take `hw`; recalc takes `hw,parent`;
round takes `hw,rate,parent_rate*`; set takes `hw,rate,parent_rate`.

## Bounded behavior comparison

- `mtk_pll_prepare` (`0x63f12c..0x63f2c0`): sets the PLL power-on mask,
  clears isolation, sets the enable mask, enables either the separate tuner
  enable bit or tuner bit 31, waits 20 microseconds, then asserts reset-bar
  when the flag requests it. The sequence and field destinations match the
  active MT6877 branch.
- `mtk_pll_unprepare` (`0x63f2c4..0x63f5b0`): when flags request repeated
  reset-bar handling, performs three clear/set pulses with 1-microsecond
  delays; then clears reset-bar, disables the selected tuner control, clears
  the PLL enable mask, sets isolation, and clears power-on. This matches the
  active `HAVE_RST_BAR_4_TIMES`, `HAVE_RST_BAR`, tuner, enable, isolation and
  power-mask branches.
- `mtk_pll_is_prepared` (`0x63f5b4..0x63f6cc`): if subsystem power-status
  metadata and regmap exist, checks the configured power-status locations;
  a failed subsystem-power condition returns false. Otherwise it tests the
  PLL enable mask. The source has the same optional checks and status path.
- `mtk_pll_unprepare_unused` (`0x63f6d0..0x63f704`): logs
  `disable_unused - <clock name>` and calls `mtk_pll_unprepare`; matches the
  active wrapper.
- `mtk_pll_recalc_rate` (`0x63f708..0x63f7b0`): extracts the three-bit
  post-divider, reads/masks the PCW, and computes output from parent rate and
  the per-PLL fractional/integer PCW widths. Active source uses the same
  `pcwibits` fallback and rounded division logic.
- `mtk_pll_round_rate` (`0x63f7b4..0x63f8e0`): clamps requested frequency to
  `fmax`; chooses a divider-table entry or the first power-of-two post-divider
  satisfying `fmin`; calculates PCW from requested rate, post-divider, PCW
  width and parent rate; returns the recalculated rate. This matches
  `mtk_pll_calc_values()` plus `__mtk_pll_recalc_rate()`.
- `mtk_pll_set_rate` (`0x63f8e4..0x63fb9c`): calculates PCW/post-divider;
  on the selected MT6877 path, temporarily disables the tuner, updates
  post-divider and PCW, asserts the PCW-change bit, updates the tuner value if
  present, restores its enable state, and waits 20 microseconds. The source's
  MT6877 `mtk_pll_set_rate_regs()` path has the same ordering. The
  frequency-hopping callback branch is not selected for this configuration.

The seven bounded callback bodies and the dispatch object have no observed
source-semantic mismatch for the selected MT6877 configuration. Registration
is reviewed below. Other PLL consumers, generic callee internals, the
peripheral clock-block source graph, generated candidate link order, and
runtime provider/gate success remain outside this callback-body closure.
No build, test, config generation, phone operation or flash was performed.

## USBPLL `ref_ck` selected callback path (2026-12-11 continuation)

This narrows the generic callback review above to the MTU3 `ref_ck` consumer
(`clock-consumer-provider-lookup-image-source-review-20261211.md` maps it to
APMIXED ID 12, `usbpll`). Evidence:

- Factory descriptor extraction `clock-evidence/tables.json`, SHA-256
  `087d8b0cc39c8bca329f4d4eaa421114b8342675a232792bbb705ed50fabe8a7`, has
  `usbpll` in both `lp5` (`0x19d77a0`) and `other` (`0x19d7f58`) arrays.
  Both records have ID 12, base/enable register `0x318`, enable mask `1`,
  power register `0x324`, zero `iso_mask` and `power_mask`, PCW/postdivider
  register `0x31c`, postdivider shift 24, PCW width 22/integer width 8,
  `flags=0`, `reset_reg=0`, `reset_mask=1`, and no tuner. Their descriptors
  are identical for the fields relevant to this path; the selected DRAM table
  need not be inferred to establish this parity.
- Active `clk-mt6877.h` sets `MT_CCF_PLL_DISABLE=0`, hence
  `PLL_CFLAGS=(0)`. `PLL()` ORs this with the descriptor `_flags`; the
  `usbpll` initializer supplies `_flags=0`. With captured factory config and
  active defconfig selecting `CONFIG_MACH_MT6877`, effective `data->flags`
  has neither `PLL_AO` nor `HAVE_RST_BAR` for this entry.
- The extracted `0x98`-byte factory `usbpll` rows have zero pointer bytes at
  descriptor `+0x80` (`parent_name`) in both variants. The bounded Image
  registration reconstruction at
  `mt6877-pll-registration-stock-disassembly-20261202.md` maps that field to
  `clk_init_data.parent_names` and records the fallback literal `"clk26m"`;
  active `mtk_clk_register_pll()` uses the same fallback. Thus the PLL's CCF
  parent is the 26 MHz root clock, independent of the selected DRAM table.
  The separate init-order review records the factory `fixed-clock` DT provider
  registration route for that root; it still does not prove #103 runtime
  parent resolution.
- The full `0xb0`-byte factory `clk_fixed_rate_ops` object at VA
  `0xffffff8009a55778` (Image offset `0x019d5778`) was read directly from the
  hash-identified Image.
  Its `struct clk_ops` slots are zero at `prepare` `+0x00`, `unprepare` `+0x08`,
  `enable` `+0x20`, and `disable` `+0x28`; the only nonzero operational
  pointers are `recalc_rate` `+0x40` → CFI thunk
  `0xffffff800925eb30` and `recalc_accuracy` `+0x78` → CFI thunk
  `0xffffff800925eb40`. The exact KALLSYMS excerpt resolves these to
  `clk_fixed_rate_recalc_rate` / `clk_fixed_rate_recalc_accuracy`; their
  bodies at Image offsets `0x63b6d8` / `0x63b6e0` each load a 64-bit field at
  `hw+0x18` (`fixed_rate`) / `hw+0x20` (`fixed_accuracy`) and return. This
  matches active `clk-fixed-rate.c::clk_fixed_rate_ops` (source SHA-256
  `c3377fe2d7ab51059276de814720a7dd33b2af245e8e2aeeb9cc7e27c6dcc508`; only
  `.recalc_rate` and `.recalc_accuracy` are set). Thus CCF prepare/enable recursion through
  `clk26m` changes the framework counters but invokes no hardware
  prepare/enable callback on that fixed-clock parent; likewise its
  disable/unprepare recursion has no hardware callback. The raw pointer
  inspection used Image SHA-256
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35` and
  symbol-excerpt SHA-256
  `ba31458882eb84798bcf6472d58e259ea8770bd21b2cee8d3dc9a9cb28143b7a`.
- `clk-pll.c::mtk_clk_register_pll()` defaults zero iso/power masks to
  `CON0_ISO_EN=BIT(1)` and `CON0_PWR_ON=BIT(0)`. Zero `rst_bar_reg` selects
  `base + REG_CON0` (`0x318`) as `rst_bar_addr`, but the absent
  `HAVE_RST_BAR` flag means the callback does not use it. The descriptor's
  `reset_mask=1` is therefore inert for prepare/unprepare.

For a successful `clk_prepare_enable(ref_ck)` that reaches this registered
PLL, the selected MT6877 `mtk_pll_prepare()` reads/sets power bit 0 at
`base+0x324`, delays 1 us, reads/clears isolation bit 1 at `base+0x324`,
delays 1 us, reads/sets enable bit 0 at `base+0x318`, delays 20 us, and
returns 0. It has no tuner and skips reset-bar assertion. CCF then performs
its enable phase; `mtk_pll_ops` has no `.enable` callback, so that phase is
CCF bookkeeping for this PLL. On last unprepare, `mtk_pll_unprepare()` skips
reset pulses and reset clearing, skips tuner control, clears enable bit 0 at
`base+0x318`, sets isolation bit 1 at `base+0x324`, then clears power bit 0
there. The callbacks retain their documented CCF parent-first prepare and
child-first unprepare ordering.

This closes the descriptor-selected PLL callback operations for the bounded
`ref_ck` route, and shows that a reset-bar write is not part of this source
path. It does not show that the AP-MIXED node mapped, PLL registration and OF
provider addition succeeded, the `ref_ck` lookup resolved, the kernel invoked
prepare in attempt #103, or that its final LK handoff register state matched
this reconstruction. Those runtime/handoff questions remain open. No source
change, build, test, config generation, phone operation, boot or flash was
performed.

## PLL provider registration path cross-check

The exact factory `clk_mt6877_pll_registration` body at Image
`0x641900..0x641a20` was compared with active `clk-mt6877.c`:

1. It gets resource 0, maps it with `devm_ioremap_resource`, and returns the
   mapping error after logging if mapping fails.
2. It allocates onecell clock slots for `num_plls`, calls the PLL-table
   registration path with `(node, plls, num_plls, clk_data)`, then adds the OF
   clock provider.
3. It logs provider-add failure, stores both the PLL table and mapped base in
   their indexed globals even when provider-add returns an error, prints the
   configured end notice, and returns that provider-add status.

This agrees with active `clk_mt6877_pll_registration()`, including the
otherwise easy-to-miss unconditional global stores after `of_clk_add_provider()`.
The factory instructions contain the bring-up notices; active source has
`MT_CCF_BRINGUP=1`.

The factory then has one bounded inlined registration body at Image
`0x63eeb8..0x63f128`, matching active `mtk_clk_register_plls()` plus its static
`mtk_clk_register_pll()` helper. It calls `of_iomap(node, 0)` and returns after
the matching error log if the mapping is null; obtains `pwr-regmap`, converting
an error pointer to NULL; loops over the requested descriptor count with
`0x98`-byte `mtk_pll_data` stride; allocates and zeroes a `0x88`-byte PLL
object; derives register pointers/default masks, associates the descriptor and
regmap, fills the stack `clk_init_data` (name, flags, ops, one parent and
parent count), then calls `clk_register(NULL, &pll->hw)`. On registration
failure it frees the PLL object, logs the descriptor name/error and continues;
on success it stores the returned clock at `clk_data->clks[pll->id]`. These
steps and the continue-on-per-clock-error behavior match the two active source
functions and their structure layouts. The exact dispatch table at
`0xffffff8009a562b0` also supplies the ops object installed in each
`clk_init_data`.

This closes the bounded MT6877 wrapper and per-entry PLL-registration source
semantics, in addition to the callback bodies above. The generic callees
(`devm_ioremap_resource`, `of_iomap`, `syscon_regmap_lookup_by_phandle`,
`clk_register`, allocation/free and OF provider registration) retain their
own cross-subsystem coverage requirements. Runtime success of the AP-MIXED
provider and its PLL consumers is still not established for #103 or a current
candidate. No build, test, config generation, phone operation or flash was
performed.
