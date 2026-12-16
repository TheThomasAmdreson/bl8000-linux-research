# `__clk_set_parent_after` Image-to-source review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `clk-set-parent-after-stock-disassembly-20261202.s`

## Entry, arguments, and observed behavior

Exact KALLSYMS bounds are `__clk_set_parent_after` at
`0xffffff80086b9df4` through `clk_core_update_orphan_status` at
`0xffffff80086b9f30`. Arguments are `x0=clk_core *core`,
`x1=clk_core *parent`, and `x2=clk_core *old_parent`; return is `void`.

The Image reads `core->prepare_count` at `core+0x80`. If nonzero, it calls the
enable-lock-protected disable path for `core` (`clk_core_disable` at
`0xffffff80086b6fac`) and then `clk_core_disable_unprepare(old_parent)` at
`0xffffff80086b8204`. It next tests `CLK_OPS_PARENT_ENABLE` (flags bit 12,
byte `core+0x71` bit 4); if set, it calls `clk_core_disable_unprepare(parent)`
and `clk_core_disable_unprepare(old_parent)` at the same Image address. The
order is therefore prepared-state migration cleanup first, then callback
parent-enable reference cleanup.

## Source comparison and reparent rollback

Active `__clk_set_parent_after()` has the same branches, arguments and call
order. The surrounding `__clk_set_parent()` supplies `(core, parent,
old_parent)` on success and `(core, old_parent, parent)` after a hardware
`.set_parent` error, after restoring topology under the enable lock. The
teardown therefore balances the references established by
`__clk_set_parent_before()` on both outcomes. No mismatch was found in this
bounded teardown path.

This does not prove the full provider callback implementation, complete CCF
object layout, or actual clock-switch execution in attempt #103. Static only;
no build, test, device operation, or flash.
