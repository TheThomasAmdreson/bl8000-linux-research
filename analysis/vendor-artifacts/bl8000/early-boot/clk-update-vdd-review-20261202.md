# `clk_update_vdd` Image review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `clk-update-vdd-stock-disassembly-20261202.s`

## Identity and class layout

KALLSYMS bounds this function at `0xffffff80086b05f0..0xffffff80086b083c`.
The function consumes `x0=VDD class *`; it has no observed use of `x1`.
Image offsets below are direct from this function's loads/stores. Semantic
field names have structural corroboration in Xiaomi's available
`include/linux/clk-provider.h`; the BL8000 Image independently uses the same
offsets. Xiaomi is only a type/logic cross-check, not proof of BL8000 provider
initializers or processor setup.

| Class offset | Observed use |
|---|---|
| `+0x08` | regulator handle array (`regulator`) |
| `+0x10` | regulator count (`num_regulators`) |
| `+0x18` | optional CFI-checked callback (`set_vdd`) |
| `+0x20` | signed voltage table (`vdd_uv`) |
| `+0x28` | per-level vote counters (`level_votes`) |
| `+0x30` | number of voltage levels (`num_levels`) |
| `+0x34` | byte-sized handoff option (`skip_handoff`; not read here) |
| `+0x38` | current applied level (`cur_level`) |
| `+0x40` | mutex (confirmed in helper reviews) |

The voltage lookup index is `level * regulator_count + regulator_index`, so
the table is observed as a level-major matrix, one voltage per regulator per
level. Each entry is passed as the minimum to `regulator_set_voltage()` with
`INT_MAX` as the maximum. The exact signedness/units and whether source declares
this as a flat array or matrix still require vendor type evidence.

## Selection and regulator sequence

The function scans vote counters from the highest level toward zero and picks
the highest level whose count is nonzero. If all counters are zero, the
selected level is zero. If it matches the applied level at `+0x38`, it returns
success without touching regulators or callback.

For each regulator, target level zero takes the `regulator_disable()` path
directly. For a nonzero target, the function first applies that regulator's
target voltage. If the old applied level was zero or `num_levels`, it then
calls `regulator_enable()`. On each successful regulator, it advances through
the level-major voltage table. The applied level at `+0x38` is committed only
after the full operation/callback path succeeds. Xiaomi initializes
`cur_level` to the `num_levels` sentinel, but BL8000's actual class initializer
has not yet been identified; do not treat that cross-device default as a
BL8000 fact.

If a voltage/enable/disable operation fails, the function returns that error.
When earlier regulators in the same pass were already changed, a reverse
walk restores their old-level voltages and enable state according to the
recorded old and requested levels. This per-regulator unwind is separate from
the caller's vote-counter rollback documented in
`clk-vote-rate-vdd-review-20261202.md`.

An optional callback at class `+0x18` is CFI-checked and receives
`(class, selected_level)` only when `num_regulators == 0`; its return value
becomes the function result. This matches the `set_vdd`/zero-regulator
condition in the Xiaomi structural reference and the BL8000 Image branch on
`class+0x10`. Its implementation and BL8000 class initializers remain
unknown.

## Relevance to reconstruction

Together with `clk_vote_rate_vdd` and `clk_set_rate`, this establishes that
clock voltage is an aggregate of per-level references, translated into a
multi-regulator voltage row, and updated with rollback at both hardware and
reference-count layers. The active Linux 4.19.191 source does not contain this
factory extension in its original state; a first implementation has since
been added. The class field mapping and flat `unsigned long *` rate table are
corroborated, but BL8000 regulator/class initializers, callback implementation,
and full list lifecycle remain open. In rate selection, `0x1f4` is the
immediate value 500, not a record offset. This is static Image analysis only;
no build, test, device action, or flash was performed.

## Source reconstruction update

The active kernel6 `clk.c` now contains a first C implementation of this
Image flow, including the zero-target direct-disable branch, voltage-before-
enable ordering, conditional class callback, applied-level commit, and
reverse unwind. This is source reconstruction, not verified parity: the code
has not been compiled, and callback-failure, unusual `cur_level` sentinel,
and multi-regulator error paths still need instruction-by-instruction review.

## 2026-12-14 current-tree error-unwind correction

The earlier “active kernel6” paragraph is historical and does not identify the active reconstruction tree. The active file is `sources/linux-4.19.191-stock-reconstruction/drivers/clk/clk.c`. A focused recheck of the retained exact-Image body found that `restore_current` must attempt the old voltage for the current regulator when `regulator_disable()` fails at target level 0; the old source guard `if (level && i < num_regulators)` suppressed that Image behavior. Removed only the `level` guard. The separate `regulator_set_voltage()` failure edge already jumped directly to `restore_previous` and matched Image; it was not changed. Current full comparison and source hash are recorded in `clk-update-vdd-image-source-correction-20261214.md`. The optional zero-regulator callback/class initializer and runtime regulator outcomes remain open.

## Active-tree provenance correction — 2026-12-14

Any “active kernel6” wording above refers to an intermediate historical source snapshot and is not the active target for this audit. The active reconstruction is `sources/linux-4.19.191-stock-reconstruction/drivers/clk/clk.c`, SHA-256 `a0ad9404dd6fcd1a3639f0f29bc3cd2f1b703ac1c3b65916b59961524f7d0c75` after the focused `clk_update_vdd()` Image correction. Do not use the historical `kernel6` path as the current source of truth.
