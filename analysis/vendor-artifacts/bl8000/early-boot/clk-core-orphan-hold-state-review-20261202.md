# `clk_core` layout evidence from orphan hold-state traversal

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `clk-core-orphan-hold-state-stock-disassembly-20261202.s`

## Entry and ABI

Exact KALLSYMS symbol `__clk_core_update_orphan_hold_state` begins at
`0xffffff80086ba244` (Image offset `0x0063a244`) and ends at
`clk_core_evict_parent_cache_subtree`, `0xffffff80086ba30c`. It takes
`x0 = struct clk_core *core` and returns `void`. The helper calls itself for
each child clock; `clk_reparent()` also reaches it for clocks whose parent is
resolved from the orphan list.

## Direct field offsets and behavior

| `clk_core` field/use | Image offset | Evidence in this function |
|---|---:|---|
| `dev` | `+0x20` | Passed to the inline sync-state callback-presence check. |
| `flags` | `+0x70` | Byte at `+0x71`, bit 6 tests 64-bit flag bit 14 (`CLK_DONT_HOLD_STATE`). |
| `orphan` | `+0x78` | Nonzero skips state holding for this node. |
| `need_sync` | `+0x7a` | A successful hold is stored here as a byte. |
| `boot_enabled` | `+0x7b` | Only boot-enabled clocks are eligible to be held. |
| `parents` | `+0x38` | Confirmed separately by parent-cache eviction walk. |
| `num_parents` | `+0x40` | Confirmed separately by parent-cache eviction walk. |
| `children` (`hlist_head`) | `+0xb8` | Loaded to begin recursive traversal. |
| `child_node` (`hlist_node`) | `+0xc0` | Child pointer is recovered by subtracting this container offset. |

For an eligible non-orphan node that is boot-enabled, not already marked
`need_sync`, has a provider device with a `sync_state` callback, and does not
set `CLK_DONT_HOLD_STATE`, the Image calls `clk_core_prepare_enable(core)` at
`0xffffff80086b7f6c`. It stores `need_sync = (return == 0)`, then visits
children. The inline device check tests `dev->driver->sync_state` first and
then `dev->bus->sync_state`; the observed callback offsets are `driver+0x40`
and `bus+0x48`, reached via device pointers at `dev+0xa8` and `dev+0xa0`.
These match active `dev_has_sync_state()`.

The recursive child walk uses an `hlist_head` at `core+0xb8` and `hlist_node`
at `core+0xc0`, consistent with the active `clk_core` declaration. This is
direct field-layout evidence from machine instructions; fields outside the
observed subset are not claimed as fully Image-verified. In particular, this
does not establish the complete `clk_core` size or every rate/parent/list/debug
field offset.

## Source comparison and limits

Active `drivers/clk/clk.c::{clk_core_hold_state,__clk_core_update_orphan_hold_state}`
follows the instruction-observed conditions, child recursion and prepare-enable
result handling. The earlier review of `clk_sync_state` independently
confirmed its provider match at `core+0x20`, child-list walk and `need_sync`
test. No mismatch was found in this bounded source path.

This extends the `clk_core` ABI map only for fields used by orphan hold-state
and sync-state paths. Complete `clk_core` layout, registration/reparenting
caller parity, provider initialization and exact attempt #103 runtime graph
remain open. Static only; no build, test, device operation, or flash.

Follow-up exact bodies independently confirm that `clk_core_update_orphan_status`
stores `orphan` at `+0x78` and that `clk_core_evict_parent_cache_subtree`
uses `parents=+0x38`, `num_parents=+0x40`, and the same child-list offsets.
See `clk-core-reparent-layout-review-20261202.md` and its two raw listings.
