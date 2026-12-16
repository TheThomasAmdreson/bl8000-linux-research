# Factory `idr_alloc_cyclic()` — bounded Image/source review — 2026-12-14

## Evidence identity

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

Factory KALLSYMS resolves `idr_alloc_cyclic` exactly at `0xffffff800922a820`; its Ghidra body is `0xffffff800922a820–0xffffff800922a9ff`. Read-only/no-analysis raw instructions, decompiler output and entry references are retained in `idr-alloc-cyclic-image-evidence-20261214.json`. Exact symbol/direct-target lookup is retained in `idr-alloc-cyclic-kallsyms-targets-20261214.txt`. The kernfs caller `__kernfs_new_node()` is at `0xffffff80084ae5dc`, with the direct `BL idr_alloc_cyclic` at `0xffffff80084ae68c` in `kernfs-new-node-inner-ghidra-export-20261213.txt`.

The implementation is inlined from `idr_alloc_u32()` inside the cyclic wrapper in this optimized factory function. KALLSYMS resolves its allocator and insertion calls as `idr_get_free()` at `0xffffff80092310d4`, `__radix_tree_replace()` at `0xffffff800922fd20`, and `radix_tree_iter_tag_clear()` at `0xffffff8009230360`.

## Branches compared

The active source is `lib/idr.c`: `idr_alloc_u32()` lines 34–59 and `idr_alloc_cyclic()` lines 120–139; supporting definitions are `include/linux/radix-tree.h:48–63,108` and `include/linux/idr.h:19–23,32–40`.

- The Image converts `end` to inclusive `max = end - 1` when `end > 0`, otherwise uses `INT_MAX` (`0xffffff800922a844–0xffffff800922a85c`). This matches the active cyclic wrapper.
- It selects `max(start, idr_next)` using a signed comparison (`0xffffff800922a854–0xffffff800922a868`), matching `if ((int)id < start) id = start`.
- It converts the selected ID and maximum by `idr_base`, clamps an ID below base to radix index zero, then calls `idr_get_free(root, iter, gfp, max - base)` (`0xffffff800922a878–0xffffff800922a8ac`). This matches `idr_alloc_u32()` and the active `idr_base` layout.
- On allocator success, it computes `iter.index + idr_base`, calls `__radix_tree_replace()` with the supplied object, and clears `IDR_FREE` via `radix_tree_iter_tag_clear()` (`0xffffff800922a940–0xffffff800922a96c`). This is the optimized equivalent of `*nextid = iter.index + base`, `radix_tree_iter_replace()`, and tag clear in the active source.
- The first allocation retries from `start` only when `start < selected_cursor` and the error is `-ENOSPC` (`0xffffff800922a8bc–0xffffff800922a8f4`). The retry uses the same inclusive maximum and IDR base transform, matching the active `idr_alloc_cyclic()` condition and second `idr_alloc_u32()` call.
- The return/error path preserves the allocator result; `idr_next` is written as the successful ID plus one only when the status is zero (`0xffffff800922a970–0xffffff800922a9b0`). This matches the active source.

The pointer guard tests low bits equal to 1 (`0xffffff800922a860–0xffffff800922a870`), matching `radix_tree_is_internal_node()` (`RADIX_TREE_ENTRY_MASK=3`, `RADIX_TREE_INTERNAL_NODE=1`). The root guard checks `ROOT_IS_IDR` bit 2 (`0xffffff800922a874–0xffffff800922a88c` and retry check `0xffffff800922a8cc–0xffffff800922a8d4`), matching the active IDR invariant check. Their branch destinations contain `BRK #0x800` instructions at `0xffffff800922a9b4`, `0xffffff800922a9c4`, and `0xffffff800922a9e0`, consistent with the WARN sites. Ghidra's decompiler marks these breakpoint sites as non-returning; the corresponding arm64 WARN/bug-table recovery and exact post-warning continuation are not established by this export, so no claim is made about those exceptional invalid-state branches or runtime `panic_on_warn` behavior.

## Conclusion and limits

The normal allocation, cyclic retry, error propagation, radix-tree insertion/tag clear, and successful `idr_next` update match the active 4.19.191 source at the reviewed control-flow/semantic scope. No confirmed source discrepancy was found; no kernel edit is justified. This closes only the `idr_alloc_cyclic()` helper implementation sub-edge for the kernfs inode allocation path. It does not establish that an allocation succeeds at runtime, resolve allocator internals below `idr_get_free()`, or close global kernfs lifecycle and all `device_add()`/OF-population paths. The #103 runtime observation is not used as a gate.

Static review only. No build, test, generated config, device action, boot, or flash was performed.
