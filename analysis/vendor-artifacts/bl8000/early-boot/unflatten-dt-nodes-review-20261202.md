# BL8000 `unflatten_dt_nodes` review

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact KALLSYMS entry: `unflatten_dt_nodes` VA `0xffffff8008e769b4`; raw Image offset `0xdf69b4`.
- Ghidra 12.1.4 evidence: `ev_da079f5d0fec1dd8c9d7609cc48694b5d5db0f4143cc433e62bf4f780ac78261`.
- Image listing: `unflatten-dt-nodes-stock-disassembly-20261202.s`; decompiler output (not compilable source): `unflatten-dt-nodes-stock-pseudocode-20261202.c`.
- Direct named targets: `fdt_get_name` VA `0xffffff8009227314`; `fdt_next_node` VA `0xffffff8009226684`. Exact local targets: `reverse_nodes` VA `0xffffff8008e76d40`; `populate_properties` VA `0xffffff8008e76da4`.

## ABI and recovered flow

Arguments: `blob=x0`, working memory `mem=x1`, parent device node `dad=x2`, output root pointer `nodepp=x3`. If `nodepp` is non-NULL it is cleared before traversal. When `dad` is supplied, both `depth` and `initial_depth` start at 1; otherwise they start at 0. The `nps[64]` stack stores the parent at the current depth.

The loop gets each node name/length from `fdt_get_name`, reserves aligned space for a `device_node` (Image size `0xf0`, alignment 8) and its full path, then populates node metadata/properties. The Image's node parent/child/sibling fields include `child` at offset `+0x70`; children are initially linked by head insertion. For the first pass (`mem == NULL`) the allocation helper only advances the size cursor. For the second pass it initializes `device_node`, copies the path, links parent/child nodes, calls the exact KALLSYMS `populate_properties` at `0xffffff8008e76da4`, resolves `name` and `device_type`, and substitutes `"<NULL>"` when either is absent. The `populate_node()` wrapper logic is inlined into this walker by the stock compiler.

The first successfully populated node is stored through `nodepp`; when no parent was supplied it becomes the root used for the final reversal. After each node the function calls `fdt_next_node` and tracks its depth. `-FDT_ERR_NOTFOUND` is the normal end; another negative iterator result logs the error and returns `-EINVAL`. A failed `fdt_get_name`/populate operation returns the current size cursor delta. On a normal completed second pass the recursive `reverse_nodes` helper restores child order to match DTS traversal order; the dry-run pass does not mutate a tree.

## Depth guard clarification

At depth `>= 64`, the Image executes `brk #0x800` at raw offset `0xdf6bec`; the following instruction branches to the loop-advance block at `0xdf6ba4`. This is the emitted `WARN_ON_ONCE(depth >= FDT_MAX_DEPTH)` plus source `continue` path. Ghidra's pseudocode models the `brk` instruction as a nonreturning software breakpoint and omits that post-break continuation, so pseudocode alone would misleadingly suggest the loop body proceeds only on the in-range path. The exact instruction listing resolves the source control-flow: on a warning return, the out-of-range node is skipped and iteration advances.

Factory `CONFIG_OF_KOBJ=y` confirms the source conditional `!IS_ENABLED(CONFIG_OF_KOBJ) && !of_fdt_device_is_available(...)` is compiled out; the Image has no availability-filter call in this loop. This is a device-specific config conclusion grounded in `diagnostics/android-stock-boot-20261130/kernel-config.txt`, not inferred from the Xiaomi donor.

## Source parity and limits

The active `drivers/of/fdt.c::unflatten_dt_nodes` matches the Image's argument roles, depth stack, per-node allocation/traversal, parent/root recording, error mapping, continue semantics, conditional availability gate, and second-pass reverse ordering. No source edit was needed for this function. This does not establish which nodes/properties were present in the exact #103 final FDT, nor runtime allocator success. No build, test, device operation, or flash was performed.
