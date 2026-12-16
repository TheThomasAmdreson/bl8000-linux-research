# `of_clk_set_defaults()` exact Image/source review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Identity and evidence

- Exact Image KALLSYMS entry: `of_clk_set_defaults` at `0xffffff80086bdda8` (Image offset `0x63dda8`); observed arguments are `(device_node *node, bool clk_supplier)`.
- Saved Ghidra export from existing corrected project, queried `-readOnly -noanalysis`: `of-clk-set-defaults-image-export-20261211.txt`, SHA-256 `2955a9caebd22fd40bd378222c9f035e42825618572135174e017a3eefc14ceb`.
- Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/clk/clk-conf.c` and `drivers/clk/clk.c`.

## Bounded control-flow comparison

The exact Image body is `0xffffff80086bdda8..0xffffff80086be127`. For a NULL node it returns zero. Otherwise the body performs the assigned-clock-parent pass, then the assigned-clock-rate pass only if the first pass returns nonnegative. It returns the first negative error, or zero on success. This is the contract and order of active `of_clk_set_defaults()`.

The inlined parent pass matches active `__set_clk_parents()`:

- Count `assigned-clock-parents` entries using `#clock-cells`; `-EINVAL` is logged and proceeds as the active source does, while a positive count enters the indexed loop.
- Parse each parent specifier; empty (`-ENOENT`) entries are skipped; other parse/get errors stop and propagate, with warnings suppressed for `-EPROBE_DEFER`.
- When `clk_supplier` is false, a self-supplied parent/clock pair stops the pass successfully after releasing any acquired parent clock. For this provider registration call, Image receives `true`, so this self-provider early exit is not taken.
- A successful pair is reparented; a `clk_set_parent()` failure is logged but does not stop the remaining entries. Both acquired clock references are released.

The inlined rates pass matches active `__set_clk_rates()`:

- Iterate `assigned-clock-rates`; zero rates are ignored.
- For nonzero rates, parse the same-index `assigned-clocks` specifier; empty entries are skipped and other errors propagate.
- The `clk_supplier == false` self-supplier case returns success early. With Image's `true`, it instead looks up the clock, calls `clk_set_rate()`, logs rate-setting failure, releases the clock, and continues.
- Missing provider errors propagate; warnings are suppressed for `-EPROBE_DEFER`.

No source-semantic mismatch was found in the outer routine or these inlined branches. The exact call from `of_clk_add_provider()` passes `true`, so a supplier's own assigned clocks can participate before provider registration returns. A negative result triggers the provider rollback described in `clock-of-provider-image-source-review-20261211.md`.

## Closure limit

This closes bounded control-flow parity for the defaults routine, not all its callees: OF property counting/parsing, provider lookup, `clk_set_parent`, `clk_set_rate`, and associated clock-core operations still need their own relevant static coverage. A search of the retained `diagnostics/hardware/device-tree-live.dts` for `assigned-clocks`, `assigned-clock-parents`, and `assigned-clock-rates` found no matching properties in that capture; that does not prove the exact #103 final FDT had none. Preserve exact #103 FDT/provider attribution as open.

No kernel source/config changes, build, test, config generation, phone operation, or flash was performed.

## Same-run post-LK USB-node applicability supplement (2026-12-12)

The focused follow-up
`mtu3-assigned-clock-defaults-final-fdt-crosscheck-20261212.md` checked the
exact 2026-11-25 same-run final FDT rather than inferring from the official
pre-LK merge alone. The MTU3 node, T-PHY parent, and USB2/USB3 children have
no assigned-clock parent/rate/specifier properties. For those nodes, the
platform probe's consumer call takes the empty property-list path and cannot
invoke `clk_set_parent()`/`clk_set_rate()` before the drivers probe. This does
not audit assigned-clock properties on every clock-provider node or establish
runtime provider state.

## Factory-FDT property applicability follow-up (2026-12-11)

Rechecked the shipped factory FDTs rather than relying only on the captured
live `device-tree-live.dts`. `dtc` v1.8.1 decompilation and a property-name
search found zero occurrences of `assigned-clocks`,
`assigned-clock-parents`, or `assigned-clock-rates` in:

- Official factory boot-base FDT `lk-main-dtb-embedded-20261130.fdt`, SHA-256
  `f98edb3ae5b5d973550e7736da13ade7b8dbbaa841d84e51dbd89c49f3b85882`.
- Official factory base merged with the verified A-slot factory DTBO entry,
  `lk-main-dtb-overlay0-20261130.fdt`, SHA-256
  `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
- The retained #103 base-plus-factory-DTBO candidate (not the exact flashed
  #103 FDT), SHA-256
  `f2b49f548f5e9bc904424f0378d08cd54cee071f5fd80e0079468d321d3eaeb1`.

The official base/overlay provenance and their relationship to the firmware
package are established in `boot-dtb-dtbo-provenance-review-20261203.md`.
For these FDT inputs, `of_clk_set_defaults()`'s parent and rate property
passes have no entries; its assigned-clock parser, `clk_set_parent()` and
`clk_set_rate()` callees therefore are not reached from provider registration.
The exact factory `of_clk_add_provider()` call still passes `clk_supplier=true`,
but that cannot create work when the assigned properties are absent.

This closes the assigned-clock-defaults branch for the authenticated stock
base and verified stock base+DTBO inputs, and for the bounded #103 candidate.
It does not prove which final FDT LK passed on #103 or exclude a later LK
mutation that adds such properties. The overall #103 handoff and runtime
provider state remain open. No source/config change, build, test, config
generation, phone operation, boot or flash was done.
