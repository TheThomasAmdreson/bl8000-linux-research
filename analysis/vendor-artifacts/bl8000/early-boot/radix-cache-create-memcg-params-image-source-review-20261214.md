# BL8000 slab cache creation: memcg parameter initialization slice

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Scope: inlined `init_memcg_params()` behavior in factory Ghidra function object
`FUN_ffffff80083c2ad4` (`create_cache()` source helper), using the already
saved `radix-cache-create-chain-image-evidence-20261214.json`. No new Ghidra
export was needed: the function already has raw instructions, pseudocode and
entry-reference listing; only a data-value table for the referenced counter
is absent, and no runtime value is claimed here.

## Factory control flow

At `0xffffff80083c2b60`, the factory checks the `root_cache` argument.

- Non-NULL branch (`0xffffff80083c2b64–0xffffff80083c2b7c`): stores the root
  cache and memcg argument at cache descriptor offsets `+0x100/+0x108`, then
  initializes the two list heads at `+0x110/+0x118` and `+0x120/+0x128`.
  This matches the child-cache branch of active
  `mm/slab_common.c::init_memcg_params()`.
- NULL branch (`0xffffff80083c2be0–0xffffff80083c2c24`): clears `+0x100` and
  `+0x108`, initializes the root cache's `children` list at `+0x120/+0x128`,
  and clears the `dying` byte at `+0x130`. It then reads a 32-bit count from
  data address `0xffffff800a173f6c`. A zero count skips the optional array
  allocation. A nonzero count is extended to a byte size by shifting left
  three and adding `0x10`, then passed with flags `0x6080c0` and node `-1` to
  factory call target `0xffffff80083b74f4`; the returned pointer is stored at
  descriptor offset `+0x108`.
- If that allocation returns NULL, the function takes the `-ENOMEM` cleanup
  path. Otherwise it continues to factory `__kmem_cache_create()` at
  `0xffffff80083efadc`. On later creation failure, a root cache's optional
  array is freed through `0xffffff80083b7198`, and the descriptor is released
  through `kmem_cache_free()` at `0xffffff80083ed114`.

After `__kmem_cache_create()` succeeds, the selected code inserts the cache
into the ordinary slab cache list and dispatches root/child linkage. The
observed list operations match the source-level `list_add()` plus
`memcg_link_cache()` portion of active `create_cache()`.

## Active source comparison

Active `mm/slab_common.c:146–170` has the same two branches in
`init_memcg_params()`: child caches store `root_cache` and `memcg`, initialize
child list heads, and return; root caches call `slab_init_memcg_params()`, then
skip allocation if `memcg_nr_cache_ids` is zero or allocate a zeroed
`memcg_cache_array` sized as `sizeof(struct memcg_cache_array) + count *
sizeof(void *)`, publish it through `memcg_caches`, and return `-ENOMEM` on
allocation failure. `create_cache()` calls this helper before
`__kmem_cache_create()` and performs matching cleanup on error. The factory
`+0x10 + count * 8` size expression corresponds to the active array header
(`struct rcu_head`, 16 bytes) plus pointer entries.

The data address `0xffffff800a173f6c` is not named by the retained export and
is not in the existing address index as a data-table record. The control-flow
and size shape support the source mapping to `memcg_nr_cache_ids`, but that
name/address association is treated as a source-semantic mapping, not a
KALLSYMS-confirmed data symbol. Its value for the relevant runtime call is
unknown. Therefore this review does not choose the zero-count or nonzero-count
branch as the one actually taken during boot.

No source discrepancy was established in this slice; no patch was made.

## Limits and next step

This closes only the source-level mapping of the root/child memcg parameter
initialization within `create_cache()`. It does not prove the count's runtime
value, whether the optional array allocation occurred or succeeded, cache
creation success, actual pointer/list state, or compiled structure offsets.
The row 944 allocator/reclaim/GIC closure remains Partial. Next select another
uncovered factory-backed boot edge after checking the refreshed address index.
Static only; no build/test/config/device/boot/flash.
