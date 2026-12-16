# Factory `clk_core_unprepare()` release and parent rollback

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS symbol `clk_core_unprepare`, VA `0xffffff80086b6894`.
- Existing `clk-core-unprepare-image-export-20261211.txt`, SHA-256
  `56ed212e6ee49038b30f0cd5f1289be60734b9c4f860eba70e3dcee301e3d41f`,
  contains raw instructions and Ghidra pseudocode. No table is needed; xrefs
  are not needed to compare this helper's branch and return behavior. The
  MTU3 caller and selected clock path are documented in
  `mtu3-usb-ccf-enable-chain-review-20261211.md`. No Ghidra request was made.
- Active `drivers/clk/clk.c` SHA-256:
  `7a3699dda6d9a6dba34844ff8179055a7612cae51ba76b4281aee2171d87ec12`.

## Branch and source comparison

Image fields and checks map to active `clk_core_unprepare()` as follows:

1. A NULL core returns. A zero `prepare_count` takes the warning path and
   returns; a last reference on a critical clock also warns and returns.
2. `CLK_SET_RATE_GATE` removes rate protection before decrementing
   `prepare_count`. A non-last reference returns without invoking provider
   operations or recursing to the parent.
3. On the last reference, the Image warns if `enable_count` remains nonzero,
   emits the unprepare trace, calls optional `ops->unprepare(hw)`, conditionally
   releases runtime PM, then emits the completion trace.
4. If `vdd_class` exists, it decrements the current `vdd_class_vote` under
   the class lock, restores that vote if the helper reports an error, releases
   the lock, then clears both committed and pending vote fields. Finally it
   recursively calls `clk_core_unprepare(parent)`.

The order and gates match active `drivers/clk/clk.c:842–880`: rate
unprotection, count decrement, last-reference branch, provider callback,
runtime-PM put, completion trace, VDD vote release/state clear, and parent
recursion. The existing source review had recorded this flow but still marked
the lifecycle branch review incomplete; this addendum verifies it against the
current active-tree file hash.

## Limits

This verifies the helper's bounded release/rollback logic and source order;
it does not establish that a failed USB clock operation caused this cleanup
on a boot. The selected provider cores' runtime-PM, vote-class and provider
callback branches are constrained separately by their factory registration
and callback reviews. No discrepancy or source patch was found. No build,
test, config generation, device access, boot, or flash was performed.
