# BL8000 CCF VDD provider source gap

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Current reconstruction inventory

The primary reconstruction tree is
`sources/linux-4.19.191-stock-reconstruction` (per project README and its
`RECONSTRUCTION_STATUS.md`). It contains the reconstructed MT6877 clock
provider files. The generic CCF VDD extension was ported into this primary
tree on 2026-12-02 as a first reconstruction, using the separate `kernel6`
copy as a source reference. It remains uncompiled and incompletely reviewed.
A source scan of primary MT6877 provider
`.c` files found no `.vdd_class`, `num_rate_max`, `rate_max`, or VDD-class
initializer macros. The full provider set reaches generic registration
helpers for PLLs, gates, factors, muxes, and composites; Image-level
init-data evidence is recorded below.

This means the primary CCF now has the generic VDD framework but no
reconstructed provider-side class/rate tables to exercise it. Factory KALLSYMS
contains exported `clk_vote_vdd_level`, `clk_unvote_vdd_level`,
`clk_vote_rate_vdd`, and `clk_unvote_rate_vdd`, proving these APIs are part of
the stock interface, but does not identify their callsites or class objects.
The current search is not evidence that the Image has no providers: class
objects may be local/stripped data, and callers may be in other compiled
subtrees or modules.

## Required Image work

Recover the stock `clk_register` callers that populate non-NULL VDD class and
rate-table init fields; identify their provider descriptors, class objects,
rate ceilings, voltage rows, regulator/callback configuration, and initcall
ordering. Trace these against Image data and KALLSYMS. Xiaomi Ruby may help
interpret the common CCF shapes only; do not copy its SoC/provider values into
BL8000. Until these providers and their dependencies are reconstructed, CCF
VDD framework parity and complete clock initialization remain open. No build,
test, device action, or flash was performed.

## Follow-up source-tree comparison (2026-12-02)

The source comparison also inspected two local structural donors:

* `sources/bl8000-linux-4.19` contains the generic VDD CCF extensions and the
  broader `drivers/clk/mediatek/clk-mt6877*.c` provider set.
* `sources/linux-4.19.191-kernel110-platform-base` also has the broader
  MT6877 provider file set.

Targeted searches for `DEFINE_VDD`, `vdd_class`, `rate_max`, and
`num_rate_max` in the MT6877 provider `.c` files in both trees found no
provider-side VDD class/rate table initializers. The generic VDD framework
being present in a donor therefore does not establish which BL8000 providers
use it, or that these donors have the exact BL8000 clock configuration.

The Image evidence already collected remains stronger: the stock core carries
the VDD metadata in `clk_init_data`/`clk_core`, and the stock MT6877 PLL
registration helper constructs clocks from descriptors with a `0x98` stride.
The reviewed PLL descriptor reconstruction shows ordinary PLL init data, but
does not yet establish whether any Image caller passes VDD metadata for any
provider. Next static work must enumerate all stock `clk_register` callsites
and provider init-data construction paths, then inspect the corresponding
read-only Image data for non-NULL VDD/rate pointers. Donor source may be used
only to label likely structure; it is not evidence for device-specific values.

## PLL path narrowed

The exact Image disassembly of `mtk_clk_register_plls` at
`0x63eeb8` now establishes that its inlined PLL constructor clears the
extended init-data storage, writes only name/ops/parents/flags, then calls
`clk_register` at `0x63efcc`. Thus all 26 APMIXED PLL entries compared in the
clock-table audit have NULL `vdd_class`, NULL `rate_max`, and zero
`num_rate_max`. The instruction-level field note is in
`mt6877-pll-registration-stock-disassembly-20261202.md`.

The retained clock disassembly also has direct calls into `clk_register` at
`0x6400dc`, `0x6403fc`, and `0x640e0c`, in addition to the PLL call. KALLSYMS
places these in `mtk_clk_register_gate`, `mtk_clk_register_cpumuxes`, and
`mtk_clk_register_muxes`, respectively. At each site, the stack init-data
storage is zeroed through the extended fields before ordinary init fields are
written; no later stores reach `vdd_class` (`+0x28`), `rate_max` (`+0x30`), or
`num_rate_max` (`+0x38`). Thus the factory gate, CPU-mux, and mux helper paths
also pass NULL/NULL/0 VDD metadata. The exact instructions are retained in
`clock-evidence/clock-code.s` around those call offsets.

This closes VDD metadata for the four reviewed generic MTK registration
helpers (PLL, gate, CPU mux, mux), not for every clock registration in the
kernel. Other drivers can reach `clk_register` through `devm_clk_register`,
`clk_hw_register`, or other wrappers. Provider VDD parity remains open until
those caller paths and any module-side clients are inventoried against the
Image.

## Fixed-factor and composite provider paths

The MT6877 top clock provider also registers fixed factors and composites.
Their generic Image constructors were checked directly:

* `clk_hw_register_fixed_factor` at Image offset `0x63b300` clears the local
  `clk_init_data` storage through `+0x38`, writes name/ops/flags/parent fields,
  then calls `clk_hw_register` at `0x63b3a4`. The VDD pointer/rate pointer/count
  remain zero.
* `clk_hw_register_composite` at `0x63c7cc` clears the local init-data storage
  through `+0x38`, writes the regular fields, and calls `clk_hw_register` at
  `0x63c9d0`. Its VDD fields likewise remain zero.

The exact instructions are in the factory Image and KALLSYMS identifies both
constructors. This closes VDD metadata for the MT6877 provider paths used by
the reconstructed tables: PLL, gates, factors, muxes, and composites. It
does not prove that no other built-in clock driver or external module creates
a non-NULL class. The exported VDD APIs and the generic core path are present
in the Image; client-side module data/callers remain a separate inventory
item.

The disassembly also exposed a C reconstruction mismatch: in
`sources/linux-4.19.191-stock-reconstruction`, both
`clk_hw_register_fixed_factor()` and `clk_hw_register_composite()` declared
the extended local `struct clk_init_data` without zero initialization, while
the factory Image clears those stack slots and the captured config sets
`CONFIG_INIT_STACK_NONE=y`. Both declarations were corrected to `init = {};`
so the C source explicitly reproduces the Image's NULL/NULL/0 extension
fields. This was a source-only edit; it has not been built or tested.

## Active-source caller sweep (2026-12-02)

A repository-wide C/header search for `clk_vote_vdd_level`,
`clk_unvote_vdd_level`, `clk_vote_rate_vdd`, and `clk_unvote_rate_vdd` in the
primary reconstruction finds references only in `drivers/clk/clk.c` and
`include/linux/clk-provider.h`: core definitions/internal calls and public
declarations. No active in-tree provider or other source caller uses the APIs.
The enabled BL8000 defconfig has `COMMON_CLK_MT6877=y` and `REGULATOR=y`, while
`COMMON_CLK_XGENE` is disabled. This narrows the active source-side VDD gap to
stock Image/module caller attribution rather than a missed current MT6877 C
callsite. It does not prove that the factory Image has no callers, because
these exported symbols may be consumed by omitted vendor sources or modules.
