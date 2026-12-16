# `__clk_set_parent_before` Image-to-source review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `clk-set-parent-before-stock-disassembly-20261202.s`

## Entry and ABI

Exact KALLSYMS bounds are `__clk_set_parent_before` at
`0xffffff80086b9b3c` and the next function `__clk_set_parent_after` at
`0xffffff80086b9df4`. Inputs are `x0=struct clk_core *core` and
`x1=struct clk_core *parent`; it returns the old parent pointer. The active
source function has the same signature.

## Image-observed field and call sequence

The Image saves `old_parent = core->parent` from `core+0x28`. If flags bit 12
(`CLK_OPS_PARENT_ENABLE`; byte `core+0x71`, bit 4) is set, it calls
`clk_core_prepare_enable` at `0xffffff80086b7f6c` for the old parent and new
parent. It then checks `prepare_count` at `core+0x80`; if nonzero, it prepares
the new parent once more and calls the enable-lock path for `core` (which
reaches `clk_core_enable` at `0xffffff80086b72b0`). These are the source's
two separate responsibilities: parent-enable protection around the hardware
callback, and migration of an already prepared clock's reference.

The enable lock is acquired while topology is updated. The Image unlinks the
clock's `child_node` at `core+0xc0`, clears `old_parent->new_child` at
`old_parent+0x68` when it points to this core, and inserts the core into
`parent->children` at `parent+0xb8` or the global orphan list when `parent` is
null. It compares old/new orphan state at `+0x78`; when the state changes it
calls `clk_core_update_orphan_status` at `0xffffff80086b9f30` with
`(core, new_parent->orphan)` (or `true` when becoming orphaned). It then stores
`core->parent` at `+0x28`, unlocks, and returns `old_parent`.

## Source comparison

Active `clk_reparent()` and `__clk_set_parent_before()` have the same ordering,
field accesses and branches: optional `CLK_OPS_PARENT_ENABLE` preparation,
prepared-state migration, enable-lock-protected topology update, orphan-state
propagation, and old-parent return. No mismatch was found in this bounded
callee. This review also independently confirms `prepare_count=+0x80`,
`parent=+0x28`, `new_child=+0x68`, `flags=+0x70`, `orphan=+0x78`,
`children=+0xb8`, and `child_node=+0xc0`.

The sibling `__clk_set_parent_after` teardown and surrounding driver callback
are handled by their own paths; this does not prove all `clk_core` fields,
all clock-provider registration paths, compiler/object parity, or whether
the exact parent graph is used in attempt #103. Static only; no build, test,
device operation, or flash.
