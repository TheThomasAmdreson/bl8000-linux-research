# `clk_change_rate` Image-to-source review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `clk-change-rate-stock-disassembly-20261202.s`

## Identity and arguments

KALLSYMS identifies `clk_change_rate` at Image VA
`0xffffff80086e8c94` (Image offset `0x638c94`). The function consumes
`x0=struct clk_core *core` and returns an `int` in `w0`. Directly observed
core offsets include `parent=+0x28`, `new_parent=+0x60`, `rate=+0x48`,
`new_rate=+0x58`, `flags=+0x70`, `rpm_enabled=+0x79`, `dev=+0x20`,
`children=+0xb8`, and `child_node=+0xc0`.

## Success path

The function selects the pending parent/rate, obtains runtime PM only when
`rpm_enabled` is true, handles `CLK_SET_RATE_UNGATE`, and reparents using the
provider's `set_rate_and_parent` or `set_parent` callback when applicable.
`CLK_OPS_PARENT_ENABLE` wraps the parent operations. For the rate operation,
the Image calls the provider `.set_rate` callback unless
`set_rate_and_parent` already performed it. It then recalculates and stores the
new cached rate, ungates if requested, drops any enabled parent, emits
POST_RATE_CHANGE when the rate changed, and recursively processes eligible
children plus `new_child`. A child's first error becomes the function result.

## Provider `.set_rate` error path

If `.set_rate` returns nonzero, the Image emits the rate-complete trace and
branches to the common return tail. It does not recalculate/store this clock's
new rate, emit POST, disable the temporary parent enable, or undo the
`CLK_SET_RATE_UNGATE` preparation in this branch. It does release this clock's
runtime-PM reference and returns the provider error. The outer
`clk_core_set_rate_nolock` path emits ABORT notifications and applies its
VDD-safe-vote transaction before cleaning the rate-change list. This behavior
is odd but directly visible in the Image and is reproduced in the primary
source reconstruction; do not silently add cleanup that would change stock
semantics during the reconstruction pass.

## Reconstruction status and limits

The primary `stock-reconstruction` `clk_change_rate()` now returns provider
and runtime-PM errors, propagates child errors, and has the Image's direct
error exit after the completion trace. Its caller `clk_core_set_rate_nolock()`
performs ABORT then VDD-safe handling in Image order. This closes the reviewed
control-flow slice, not generated-object parity, every callback's CFI/type
metadata, or runtime reachability in #103. Provider `.set_rate_and_parent` and
`.set_parent` callbacks have no checked integer error return in this ABI.
No build, test, device operation, or flash was performed.
