# MT6877 PLL provider registration helper

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Function identity and argument map

KALLSYMS identifies `clk_mt6877_pll_registration` at Image offset
`0x00641900`, VA `0xffffff80086c1900`. Its AArch64 entry ABI, corroborated
by the callsites in `clk_mt6877_apmixed_probe`, is:

| Register | C parameter | Use observed in Image |
|---|---|---|
| `w0` | `enum subsys_id id` | saved in `w20`; used as an index multiplied by 8 for two global pointer stores |
| `x1` | `const struct mtk_pll_data *plls` | saved in `x19`; passed to PLL registration and saved globally |
| `x2` | `struct platform_device *pdev` | resource lookup argument; `pdev->dev` observed at `pdev + 0x10`; `pdev->dev.of_node` load at `pdev + 0x308` |
| `w3` | `int num_plls` | saved in `w23`; passed to clock-data allocation and PLL registration |

The body is bounded by the next KALLSYMS function at `0x00641b34`. Exact
instructions are preserved in `clock-evidence/clock-code.s` lines around
`0x641900..0x641a20`; focused Ghidra evidence was collected from an exact
hash-guarded raw slice of the Image, mapped at the corresponding VA. The
slice SHA-256 is `ae585d7922cbf5a66bdaa18ffa8b2cbd13e33c038aaefbea1f2cc0aa61a0f908`.

## Recovered control flow and calls

1. Load `node = *(pdev + 0x308)` and retain `plls`, `id`, `num_plls`.
2. Call `platform_get_resource(pdev, IORESOURCE_MEM, 0)` at Image offset
   `0x00808d38` (`x0=pdev`, `w1=0x200`, `w2=0`).
3. Emit the `%s init begin` notice.
4. Call `devm_ioremap_resource(&pdev->dev, resource)` at `0x005e17f4`
   (`x0=pdev+0x10`, `x1=resource`). If the returned pointer is an error,
   emit the mapping-failure log and return its low 32-bit errno. No later
   allocation, provider registration, or global pointer store occurs on this
   error branch.
5. Call the clock-data allocator at `0x0063e590` with `num_plls`; pass
   `(node, plls, num_plls, clk_data)` to the PLL registrar at `0x0063eeb8`.
   These semantic names are supported by the matching source callsites and
   donor implementation; the numeric targets in this raw slice are exact,
   while independent symbol-name resolution for these generic helper targets
   has not yet been completed.
6. Call `of_clk_add_provider(node, of_clk_src_onecell_get, clk_data)` at
   `0x00635cfc`. The callback address loaded into `x1` is
   `0xffffff800924f628`; the return value is retained as the helper result.
7. If provider registration returns nonzero, emit the error log. Regardless
   of that result, store `plls` and the mapped MMIO `base` in two global
   pointer arrays indexed by `id`, emit the `%s init end` notice, and return
   the provider return value.

The two store bases are materialized at Image offsets `0x02104cc8` and
`0x02104cd8` (`ADRP` page `0x02104000` plus `0xcc8`/`0xcd8`), corresponding
to VAs `0xffffff800a184cc8` and `0xffffff800a184cd8`. Each indexed store uses
`id * 8`. The first array receives the `plls` pointer; the second receives the
mapped MMIO base. Their two-entry sizing/names are reconstructed from
`PLL_SYS_NUM = 2` and the observed access; array consumer cross-references
remain to be identified.

## Source reconstruction change

The previous candidate omitted both arrays and left `id` unused. The active
`clk-mt6877.c` now declares candidate per-subsystem arrays
`plls_data[PLL_SYS_NUM]` and `plls_base[PLL_SYS_NUM]`, matching the BL8000
structural donor identifiers, then stores `plls` and `base` after the
provider-error log and before the final notice. This matches the observed
unconditional store ordering and preserves the provider status as the return
value. The Image stores prove the array roles and indices; donor identifiers
are not recovered Image symbols.

## PLL table consumer: exact helper semantics

The exact factory Image helper `mtk_clk_register_plls` begins at Image offset
`0x63eeb8` (VA `0xffffff80086beeb8`); its raw disassembly is in
`clock-evidence/clock-code.s` around lines 593–749. Its observed ABI is
`(node, plls, num_plls, clk_data)` in `x0`, `x1`, `w2`, and `x3`; it returns
`void`. The active reconstruction is
`sources/linux-4.19.191-stock-reconstruction/drivers/clk/mediatek/clk-pll.c`
around lines 661–695.

The helper maps register resource zero with `of_iomap(node, 0)`. A NULL mapping
is logged and exits the helper. It reads optional `pwr-regmap`; an invalid
lookup is normalized to NULL. It then walks descriptors at the observed
`0x98`-byte stride. The source-level `mtk_clk_register_pll(pll, base,
pwr_regmap)` body is inlined into this loop in the exact Image: the loop
allocates and initializes each PLL object, then calls the code at Image offset
`0x633c48` with `x0=0` and `x1` pointing at the object's `clk_hw`. Full factory
KALLSYMS resolves this exact target as `clk_register` at VA
`0xffffff80086b3c48`; the next symbol is `clk_hw_register` at
`0xffffff80086b4bb4`. This matches the source-level
`clk_register(NULL, &pll->hw)` call. The corrected exact 4 KiB slice analysis
records the function at that VA (slice SHA-256
`49b92b0ef56b46855cc1d1c747024f4f82d073f3ccdd81db9cf42bdffd330f08`, Ghidra
Evidence `ev_90786d447b05341eee6b867b40f68aba1d2ccb3c1fe290ad171d87b232e9726d`).
Individual registration errors are logged and skipped;
successful clock pointers are stored in `clk_data->clks[id]`. Consequently
these failures are not returned to the enclosing subsystem routine. That
routine can still call `of_clk_add_provider` and return its provider result; a
zero return does not establish that the MMIO mapping or every PLL registration
succeeded.

### Inline PLL object construction: Image field map

The descriptor loads in the inline loop align with the 28-field
`struct mtk_pll_data` reconstruction. The Image uses the descriptor stride
`0x98`; for each row it allocates a zeroed `0x88`-byte PLL object, builds its
register pointers, prepares stack-local `clk_init_data`, and then calls the
KALLSYMS-resolved `clk_register`.

| Descriptor offset | Reconstructed input | Result observed in PLL object / init data |
|---:|---|---|
| `+0x08` | `name` | `clk_init_data.name` |
| `+0x10`, `+0x14`, `+0x28`, `+0x68` | `reg`, `pwr_reg`, `pd_reg`, `pcw_reg` | `base_addr`, `pwr_addr`, `pd_addr`, `pcw_addr` |
| `+0x18`, `+0x70`, `+0x48` | `en_reg`, `pcw_chg_reg`, `rst_bar_reg` | `en_addr`, `pcw_chg_addr`, `rst_bar_addr`, each with the source-defined fallback when zero |
| `+0x2c`, `+0x30` | `tuner_reg`, `tuner_en_reg` | optional `tuner_addr`, `tuner_en_addr` |
| `+0x1c`, `+0x20`, `+0x24` | `en_mask`, `iso_mask`, `pwron_mask` | object offsets `+0x68`, `+0x6c`, `+0x70`, with defaults `1`, `2`, `1` |
| `+0x3c` | `flags` | `CLK_IS_CRITICAL` when `PLL_AO` is set |
| `+0x80`, `+0x88` | `parent_name`, `pwr_stat` | `clk_init_data.parent_names` (fallback `clk26m`), object `pwr_stat` at `+0x78` |
| helper argument | `pwr_regmap` | object offset `+0x80` |
| descriptor `+0x00` | `id` | onecell store at `clk_data->clks[id]` on success |

The Image also reads `tuner_en_bit` (`+0x34`) and `pll_en_bit` (`+0x90`), plus
`pd_shift`, `fmin`, `fmax`, `pcwbits`, `pcwibits`, `pcw_shift`, and
`div_table`, through the saved `data` pointer at PLL object offset `+0x60` in
clock operations. This table records the construction slice and does not
claim all registration error, CFI, or clock-core branches are source-equivalent.

The enclosing routine also obtains a managed resource mapping and retains that
base for the force-off arrays, while this helper independently maps the node
with `of_iomap`. This double mapping is visible in the reconstructed call
flow; runtime mapping success and exact #103 FDT resource state remain open.

## Global-array consumer: force-off routines

The same Image contains two adjacent routines:

| Image offset / VA | Reconstructed role | Observed ABI |
|---|---|---|
| `0x641a24` / `0xffffff80086c1a24` | `pll_force_off_internal` | `x0=PLL descriptor table`, `x1=MMIO base`; returns void |
| `0x641af4` / `0xffffff80086c1af4` | `pll_force_off` | no arguments; returns void |

At `0x641a24`, the loop checks the descriptor name, skips entries with
`PLL_AO` (`flags & BIT(1)`), conditionally clears reset-bar (`HAVE_RST_BAR`,
`flags & BIT(0)`), clears `en_mask` at `en_reg`, sets `iso_mask` at `pwr_reg`,
then clears `pwron_mask` at `pwr_reg`. The descriptor stride in the loop is
`0x98` bytes. Raw instructions and focused Ghidra decompilation match the
BL8000 donor's `pll_force_off_internal` body at the MMIO-operation level.

At `0x641af4`, the routine loads two table/base pairs from the global arrays
and calls the internal routine for indices 0 and 1. BL8000 source associates
those indices with `APMIXEDSYS` and `GPU_PLL_CTRL`; its GPU driver calls
`clk_mt6877_pll_registration(GPU_PLL_CTRL, ...)`. The exact Image helper
stores are therefore consumed by the force-off routine. The exact external
call path and when this no-argument routine is invoked remain unproven; the
donor comment says “for suspend LDVT only,” which is not established by these
Image instructions alone.

## PLL descriptor ABI correction

The table bytes and the `0x98` iteration stride exposed a serious gap in the
previous kernel110-based candidate header: its `struct mtk_pll_data` was only
`0x70` bytes and omitted fields present in the Image (`en_reg`, isolation and
power-on masks, reset register, minimum frequency and PCW-change register).
The exact BL8000 header has the matching 28-field LP64 layout, with offsets
`id=0`, `name=8`, `reg=0x10`, `pwr_reg=0x14`, `en_reg=0x18`, `en_mask=0x1c`,
`iso_mask=0x20`, `pwron_mask=0x24`, `pd_reg=0x28`, `flags=0x3c`,
`rst_bar_reg=0x48`, `rst_bar_mask=0x4c`, `fmin=0x50`, `fmax=0x58`,
`pcwbits=0x60`, `pcwibits=0x64`, `pcw_reg=0x68`, `pcw_shift=0x6c`, and
`pcw_chg_reg=0x70`; total size is `0x98`. The active reconstruction now uses
this extended field order, initializes `en_reg` and `fmin` in the PLL macro,
and restores both force-off functions. The parity script now validates the
source structure's LP64 field offsets/size and requires the formerly omitted
initializers before comparing all 26 records. The hash-guarded comparison
passes with zero mismatches. This closes descriptor layout/initializer parity
for the reviewed fields; generic PLL helper instruction parity and the force-
off routine's caller/trigger remain open.

No kernel build, test, device operation, or flash was performed. The matching
descriptor tables are independently recorded in
`clock-evidence/core-clock-table-parity-20261202.json`; helper consumer
cross-references, complete PLL helper parity, and the rest of the boot audit
remain open.

## PLL runtime helper review and platform selector

The active `clk-pll.c` is byte-identical to the BL8000 donor
(`78ba87523848dbb84180a87cd30d0a81a0555b2f4dcc3183ed6a54a209def793`). A
focused Image disassembly review at the KALLSYMS entries for
`mtk_pll_prepare` (`0x63f12c`) and `mtk_pll_unprepare` (`0x63f2c4`) confirms
the donor's power-on → isolation-clear → enable → tuner/reset-bar prepare
sequence and reset-bar/tuner/enable/isolation/power-off unprepare sequence.
`mtk_pll_is_prepared` (`0x63f5b4`) reads the optional power-status regmap
fields before testing `en_mask`, consistent with the donor's
`is_subsys_pwr_on()` path. The Image also contains the
`mtk_pll_unprepare_unused` function at `0x63f6d0`.

This is a partial semantic comparison, not full helper parity: the rate
calculation/register-write and registration/error paths still need a complete
address-bounded review. The `mtk_pll_ops` data object at Image offset
`0x19d62b0` is now decoded against the exact `struct clk_ops` field order:
`prepare=CFI(0x11eab08)`, `unprepare=CFI(0x11e3570)`,
`is_prepared=CFI(0x11eab40)`, `unprepare_unused=CFI(0x11e3554)`,
`recalc_rate=CFI(0x11deb50)`, `round_rate=CFI(0x11e9320)` and
`set_rate=CFI(0x11dc998)`. The unused fields in that object are zero, including
`enable`, `disable`, `is_enabled` and `disable_unused`. Each nonzero CFI slot
resolves to the matching implementation in the exact KALLSYMS map. This
confirms the active source's MT6877 `clk_ops` initializer shape.

The bounded raw bodies at `0x63f708` (`recalc_rate`), `0x63f7b4`
(`round_rate`) and `0x63f8e4` (`set_rate`) were also compared against the
active donor-based source. The observed recalculation reads post-divider and
PCW using the descriptor shifts/width, uses `pcwibits` with the 7-bit default,
rounds fractional remainder upward, then divides by the post-divider. The
round/set paths inline the same calculation helper: clamp to `fmax`, use the
optional divider table or select a power-of-two divider against `fmin` (the
1 GHz default), then form PCW from `freq * postdiv * 2^fraction_bits / fin`.
The set-rate body disables an already-enabled tuner, updates post-divider and
PCW (writing separately when the registers differ), writes tuner value `PCW +
1`, asserts bit 31 in the post-divider register, restores the tuner state and
delays 20 microseconds. These reviewed operations align with the active
`CONFIG_MACH_MT6877` branch in `clk-pll.c`; exact compiler-level parity of
every arithmetic/error edge is not claimed.

The Image function `pll_force_off` at `0x641af4` has only the two observed
internal calls to `pll_force_off_internal` in its body; no external caller or
trigger has yet been established.

The active `arch/arm64/Kconfig.platforms` now declares `MACH_MT6877`, and
`arch/arm64/configs/bl8000_initramfs_defconfig` selects it alongside
`ARCH_MEDIATEK` and `COMMON_CLK_MT6877`. This makes the MT6877-specific PLL
branch selectable. The donor's full `MACH_MT6877` block has 65 `select`
entries, and 39 of those symbols are still undefined in the reconstructed
tree. Those unresolved selects were not copied; the complete stock platform
configuration remains open.
No Kconfig generation or kernel build was run.

### Whole-Image reference scan correction

A read-only instruction scan over all 32,860,160 Image bytes decoded every
aligned AArch64 `BL` immediate and found no direct call to
`pll_force_off` at offset `0x641af4`. The apparent absolute-pointer hit at file
offset `0x1228650` is not a callback table: it is the exact KALLSYMS address
array (`address_table_offset=0x1202400`), whose sorted entry at that offset is
the symbol value for `pll_force_off`. A whole-Image search for the canonical
64-bit function VA found that same KALLSYMS entry only; an ADRP scan found no
instruction references to text page `0x641000`. The function has no separate
KALLSYMS CFI-jump-table symbol. These observations rule out a visible direct
call and common absolute/ADRP materializations, but do not rule out every
computed or indirect call form. The external trigger remains unresolved.

## CCF VDD init-data fields for PLL clocks

In the inlined PLL constructor, the stack area passed as `clk_hw.init` is
cleared before the constructor writes the name, ops, parent pointer/count, and
flags. The clear spans the extended `clk_init_data` slots at offsets `+0x28`
(`vdd_class`), `+0x30` (`rate_max`), and `+0x38` (`num_rate_max`); the
constructor has no later stores to those slots before calling
`clk_register` at Image offset `0x63efcc`. For this PLL registration path,
the factory therefore supplies NULL/zero VDD metadata. The active source's
`struct clk_init_data init = {};` is consistent with this observation, but
the Image stack stores, not the donor initializer, are the evidence.

This closes the VDD metadata question for the 26 reviewed APMIXED PLL table
entries only. It does not establish metadata values for the other stock CCF
registration callsites or for peripheral clock providers.
