# Factory add-to-swap and swap-cache insertion — Image/source review

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS identifies `add_to_swap()` at
  `0xffffff80083e5dac`; body range `0xffffff80083e5dac..0xffffff80083e5e5b`
  (44 instructions). The direct reclaim caller is `shrink_page_list()` at
  `0xffffff80083ab6b8`, passing the page after the dirty/IO-permission gate.
- Two helper bodies were behavior-mapped from retained-program exports:
  `FUN_ffffff800922f5cc` (`0xffffff800922f5cc..0xffffff800922f63f`, 29
  instructions) to `radix_tree_maybe_preload_order()`, and
  `FUN_ffffff80083e5b74` (`0xffffff80083e5b74..0xffffff80083e5c97`, 73
  instructions) to `__add_to_swap_cache()`.
- The three focused JSON exports are `add-to-swap-ghidra-evidence-20261213.json`,
  `radix-tree-maybe-preload-order-ghidra-evidence-20261213.json`, and
  `add-to-swap-cache-ghidra-evidence-20261213.json`; their hashes, references
  and paths are indexed by factory Image SHA and address.
- All were queried from saved `vendor-4.19.Image` with Ghidra 12.2
  `-readOnly -noanalysis`; no Image import, reanalysis or project mutation.
- Captured config SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`
  (`CONFIG_SWAP=y`, `CONFIG_DEBUG_VM` unset,
  `CONFIG_TRANSPARENT_HUGEPAGE` unset). Active source hashes:
  `mm/swap_state.c` `82d6a89f1888eb4763d16d9c30bc22127df44643f8c3b84297ccd7193a33d1d3`;
  `lib/radix-tree.c` `59ff26dd544b3f59574178be724ee3ca8f92fe52e1d48bf0394765e181a9a30d`.

## Checked branch

Factory `add_to_swap()` follows active `mm/swap_state.c:208–257` at bounded
control-flow scope:

1. Call `get_swap_page(page)` and return zero if no swap entry is available.
2. Derive the page order and call the preload helper with GFP mask `0x10220`.
   This is exactly `__GFP_HIGH | __GFP_NOMEMALLOC | __GFP_NOWARN` in the active
   `include/linux/gfp.h`; the order byte comes from the compound-head metadata.
3. If preload reports failure, release the reserved swap entry and return zero.
   Otherwise call the swap-cache insertion body and leave its preload/preempt
   context after that call.
4. On insertion failure, return the swap entry and return zero. On success,
   dirty the page and return one.

The preload helper tests the direct-reclaim bit. Because `0x10220` does not
include `__GFP_DIRECT_RECLAIM`, the selected factory branch increments the
preemption nesting state and skips radix-node preallocation, returning success
to continue. Its blocking-GFP branch calculates the order-dependent node count
and enters `__radix_tree_preload()`; that alternate branch is present in the
function but is not selected by this caller's constant GFP mask. This matches
active `lib/radix-tree.c:559–598`.

The behavior-mapped swap-cache body increments the page reference, sets the
swap-cache flag, derives swap address-space/index, takes the IRQ-safe tree
lock, writes the swap entry to page-private, and inserts the page at order
zero. Success increments address-space/node/cache accounting. Failure clears
page-private and swap-cache state and undoes the page reference before
unlocking. This matches `__add_to_swap_cache()` at
`mm/swap_state.c:114–157` for the captured THP-disabled configuration, where
the source's multi-page loop specializes to one page. The source debug
assertions are absent from the Image consistently with `CONFIG_DEBUG_VM=n`.

## Disposition and limits

No confirmed Image/source discrepancy or source patch was found. The selected
GFP mask means the Image does not preload radix nodes on this path; the later
radix insertion may still fail, and the failure cleanup is retained in the
factory body. This does not prove swap-space availability, insertion success,
page dirty state at runtime, or device-specific reclaim occurrence. The exact
factory KALLSYMS identities for the two auto-named helper bodies are not
asserted; they are mapped by caller arguments, body operations and active
source. Their nested radix insertion, swap-entry allocation/release, atomic
and event-counter helper internals remain separately scoped. Static only; no
config generation, build, test, device operation, boot or flash was performed.
