# `clk_core` offsets from orphan-status and parent-cache walks

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

Raw listings:

* `clk-core-update-orphan-status-stock-disassembly-20261202.s`
* `clk-core-evict-parent-cache-stock-disassembly-20261202.s`

## `clk_core_update_orphan_status`

Exact KALLSYMS bounds are `0xffffff80086b9f30..0xffffff80086b9f84`; arguments
are `x0=struct clk_core *core`, `w1=bool is_orphan`, return `void`. The Image
normalizes `w1 & 1`, writes the resulting byte to `core+0x78`, then recursively
walks `core->children` at `+0xb8`, recovering each child from its
`child_node` at `+0xc0` and passing the normalized state. This matches the
active `clk_core_update_orphan_status()` source.

## `clk_core_evict_parent_cache_subtree`

Exact KALLSYMS bounds are `0xffffff80086ba30c..0xffffff80086ba394`; arguments
are `x0=struct clk_core *root`, `x1=struct clk_core *target`, return `void`.
The Image loads `root->num_parents` at `+0x40` and `root->parents` at `+0x38`,
scans each pointer-sized cached parent, and writes zero to entries equal to
`target`. It then recursively visits the same child hlist (`+0xb8`, node
`+0xc0`). This matches the active source loop and recursive walk.

## ABI additions and limits

These exact bodies independently confirm `orphan=+0x78`,
`num_parents=+0x40`, `parents=+0x38`, `children=+0xb8`, and
`child_node=+0xc0`. Together with the prior orphan-hold review, these direct
offsets agree with the active `struct clk_core` declaration. They do not
prove the full object size or every member offset, and they do not establish
the actual parent graph/callback path in attempt #103. Static only; no build,
test, device operation, or flash.
