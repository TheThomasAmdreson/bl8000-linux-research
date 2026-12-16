# `clk_calc_subtree` Image-to-source review (partial; vendor delta open)

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `clk-calc-subtree-stock-disassembly-20261202.s`

## Identity and ABI

Exact KALLSYMS bounds are `clk_calc_subtree` at `0xffffff80086b96e4` and
`__clk_set_parent_before` at `0xffffff80086b9b3c`. The source signature
indicates `x0=clk_core *core`, `x1=new_rate`, `x2=new_parent`, `w3=p_index`;
the Image stores these as the expected pending-rate fields in the later
normal path. The Image range is 0x8a0 bytes, much larger than active source's
short helper.

## Confirmed normal-path state updates

The Image stores `new_rate` at `core+0x58`, then (after its additional
preconditions) stores the low 8 bits of `p_index` at `core+0x44`, writes
`new_parent` at `core+0x60`, and clears `new_child` at `core+0x68`. If the new
parent is non-NULL and differs from `core->parent` at `+0x28`, it sets
`new_parent->new_child` at `+0x68` to this core. It then walks children from
`core+0xb8` using `child_node=+0xc0`, computes each child's speculative rate
from its recalc callback and this `new_rate`, and recursively calls itself
with `(child, child_new_rate, NULL, 0)`. The recalc callback is CFI checked
and runtime-PM gated by `rpm_enabled=+0x79`, matching the helper correction
made in the active source during this audit.

## Stock VDD-vote branch and unresolved source structures

Before those updates, the Image checks an additional pointer at `core+0xe0`.
This is the clock's VDD-class metadata: exact KALLSYMS `clk_vote_rate_vdd`
(`0xffffff80086b08ec`) consumes the same `core+0xe0`, rate table at
`core+0x100`, and count at `core+0x108`, then calls exact `clk_update_vdd`
(`0xffffff80086b05f0`). The `clk_register` listing initializes these core
fields from the vendor-extended `clk_init_data` at offsets `+0x28`, `+0x30`,
and `+0x38`. Within the class object, the vote counter array is at `+0x28`,
the level count at `+0x30`, and its mutex begins at `+0x40`. Their source
names and layout have structural corroboration in the Xiaomi reference
header: `vdd_class`, `rate_max`, and `num_rate_max`, at init-data offsets
`+0x28`, `+0x30`, and `+0x38`. The class fields likewise map to `level_votes`,
`num_levels`, and `lock`. These names are cross-source attribution, not proof
that BL8000 shares Xiaomi provider initializers; the Image independently
confirms the offsets and roles.

The Image's VDD selection rounds the requested rate and each direct 64-bit
rate-table value using a reciprocal multiply equivalent to
`(value + 500) / 1000`, selecting the first rate not below the rounded
rate. Missing/out-of-range levels return `-EINVAL`. For a valid level it locks
the VDD mutex, increments that level's user count, calls `clk_update_vdd`,
rolls the count back on error, then unlocks. `clk_calc_subtree` contains the
equivalent inline vote/unvote work as it prepares a new rate. The signed field
at `core+0xec` is the pending `new_vdd_class_vote`; committed
`vdd_class_vote` is at `core+0xe8`. The Image compares the pending vote with a
newly selected level and stores the selected level at `+0xec` after a
successful temporary vote. `clk_set_rate` later discards or commits that
pending vote. The embedded list node begins at
`core+0xf0` and is initialized as an empty self-linked list during
`clk_register`; the global list it joins is exact KALLSYMS
`clk_rate_change_list` at `0xffffff8009e056f0`. The prepared-state gate is now
attributed: the Image loads `ops->is_prepared` at `ops+0x10`; when present it
runtime-PM-wraps and calls that callback with `hw=core+0x10`, and proceeds into
VDD voting only when the callback returns nonzero. When the callback is absent,
it uses `prepare_count=core+0x80` as the fallback and votes only when that
count is nonzero. This matches active `clk_core_is_prepared()`'s contract in
`drivers/clk/clk.c`. The class structures are structurally attributed to
Xiaomi's `clk_vdd_class`; the callback in `clk_update_vdd` is the `set_vdd`
field at class `+0x18`, called only when `num_regulators == 0`. Its
implementation and BL8000 class initializers remain unresolved.

At the time of the original review, active `clk_calc_subtree()` had no
corresponding VDD vote/table scan, `vdd_level` state,
`clk_rate_change_list` bookkeeping, or error/unwind logic. The active source
now has a first reconstruction of the voter, recursive error propagation,
and transaction cleanup. Exact BL8000 behavior for all failure paths and
startup/handoff voting still requires further comparison. A bounded
REA Ghidra request for this single function did not
return within the 450-second client deadline; raw Image evidence remains
available and the request was not repeated. No build, test, device operation,
or flash.

## Source reconstruction progress

The active 4.19.191 tree now declares the Image-attributed `clk_vdd_class`
layout and appends the confirmed `vdd_class`, `rate_max`, and `num_rate_max`
fields to `clk_init_data`. `clk_core` now carries the Image-mapped extension
after `kref`, `clk_register()` copies the three init fields, and registration
initializes `rate_change_node`. These declaration, offset, and registration
steps are supported by the Image. Direct-level vote/unvote helpers,
rate-ceiling selection, regulator update with rollback, prepared-clock
subtree votes, transaction list, safe-voltage error handling, outermost
old-vote cleanup, and integer error returns from `clk_change_rate()` have now
been reconstructed. This is still uncompiled and requires a line-by-line pass
over remaining Image branches, especially startup/handoff voting and nested
failure behavior. Factory layout also depends on stock
`CONFIG_DEBUG_FS=n` so the extension follows the expected `kref` offset. No
compilation was run.

## Primary-tree continuation (2026-12-02)

The reviewed first-pass VDD path has now been ported into the primary
`stock-reconstruction` tree. Comparison of this listing exposed a stock edge
case preserved by that port: when the Image cannot find a rate ceiling,
`clk_calc_subtree` sets the signed level to `-EINVAL`; unless it already equals
the pending level, execution reaches the level-vote code, whose bound check
rejects `level >= num_levels` but does not reject negative levels before
indexing `level_votes[level]`. The port retains this behavior to match the
Image; it is not a safe-input guarantee. The missing provider tables and exact
runtime rate requests determine reachability and remain unknown. No build or
device action was performed.
