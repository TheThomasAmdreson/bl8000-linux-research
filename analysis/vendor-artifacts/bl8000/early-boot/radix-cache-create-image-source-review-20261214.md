# BL8000 radix-tree slab cache creation: factory Image/source review

Date: 2026-12-14  
Scope: one static boot-critical allocator edge, `start_kernel()` →
`radix_tree_init()` → `kmem_cache_create_usercopy()` → `create_cache()` →
`__kmem_cache_create()`. Factory Image remains authoritative.

## Evidence identity

- Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Saved Ghidra export JSON SHA-256:
  `b09be809d18104e2bc1bd3a468e15d3db70e28b5f5ec88d29bc95112e813a2f8`
- `kmem_cache_create_usercopy`, exact KALLSYMS symbol at
  `0xffffff80083c28ac`: 137 instructions, 173 recorded incoming references.
- `create_cache`, Ghidra function object `FUN_ffffff80083c2ad4` at
  `0xffffff80083c2ad4`: 147 instructions, 3 recorded incoming references;
  it is a static source helper and has no separate KALLSYMS entry.
- Both exports came from the saved read-only/no-analysis Ghidra project. Raw
  instructions, pseudocode and direct entry-reference TSVs are materialized
  next to this report and linked by Image SHA-256 + VA in
  `image-export-index.json`.

## Factory call and arguments

Factory `radix_tree_init()` at `0xffffff8009c9b2a8` calls the slab API at
`0xffffff8009c9b2b4` and stores its result in
`radix_tree_node_cachep` (`0xffffff800a872af8`). The seven arguments are:

| Argument | Factory value | Source meaning |
|---|---:|---|
| name | `"radix_tree_node"` | cache name |
| size | `0x240` | `sizeof(struct radix_tree_node)` |
| align | `0` | default alignment |
| flags | `0x60000` | `SLAB_PANIC | SLAB_RECLAIM_ACCOUNT` |
| useroffset | `0` | no usercopy range |
| usersize | `0` | no usercopy range |
| ctor | `0xffffff80092622e4` | constructor CFI thunk |

For this call, both usercopy validity checks are false. The Image then tests
`usersize == 0` and attempts `__kmem_cache_alias()` at
`0xffffff80083ef988`; whether an alias is returned is runtime state and is not
inferred here. On the no-alias branch it duplicates the name with
`kstrdup_const()` at `0xffffff80083b6df4`, calculates alignment, and calls
`create_cache()` at `0xffffff80083c2ad4` with the original size, sanitized
flags, zero usercopy bounds, constructor and null memcg/root-cache arguments.

The Image's invalid-flag mask is `0xfb4012ff`; its allowed-bit complement is
`0x04bfed00`. The creation mask tested in the same function is `0x048ee000`.
For the radix call, `0x60000` passes the invalid-flag test and survives the
creation mask unchanged. These constants match the active source expressions
under the captured SLUB/DEBUG_OBJECTS configuration; the captured config is
supporting context, not cryptographic proof that it was the exact Image build
config.

## Confirmed source discrepancy and correction

In the factory `kmem_cache_create_usercopy()` raw listing, the usercopy checks
are at `0xffffff80083c292c–0xffffff80083c2940`. On either warning branch the
Image clears the register holding `useroffset` (`w25`), while leaving the
`usersize` register (`w20`) available for the following `create_cache()` call.
The argument mapping is fixed by the AArch64 entry moves at
`0xffffff80083c28cc–0xffffff80083c28e4`: `w4`/`w25` is `useroffset`, and
`w5`/`w20` is `usersize`. Warning calls target `printk` at
`0xffffff80082a7870`; the branch-local warning BRKs follow the call.

Factory `create_cache()` independently checks
`useroffset + usersize > object_size` at `0xffffff80083c2b18`. If the range is
still invalid, it passes zero effective usercopy bounds to
`__kmem_cache_create()` at `0xffffff80083efadc`. Active source already models
this later normalization in `mm/slab_common.c::create_cache()`.

Before correction, active `kmem_cache_create_usercopy()` combined the checks
and assigned `usersize = useroffset = 0`, moving the `usersize` reset ahead of
the factory's later `create_cache()` check. Split the checks and clear only
`useroffset` in each warning branch. This preserves the factory's two-stage
behavior: wrapper warning/offset clear, then `create_cache()` validation and
normalization. The change is in
`sources/linux-4.19.191-stock-reconstruction/mm/slab_common.c` around lines
480–486. It is a source reconstruction correction based on direct Image
instructions, not a runtime observation.

The factory omits a call to `kmem_cache_sanity_check()` in this function. The
active source's `CONFIG_DEBUG_VM=n` inline implementation returns zero without
emitting code; that is consistent with the Image. The captured resolved config
also has `CONFIG_DEBUG_VM` unset, but its provenance does not independently
bind it to this exact Image.

## `create_cache()` mapping

Factory allocation at `0xffffff80083c2b2c` calls `kmem_cache_alloc()` with
`0x6080c0` (`GFP_KERNEL | __GFP_ZERO`). It sets cache name, object/size,
alignment, constructor and usercopy fields, then calls exact KALLSYMS
`__kmem_cache_create()` at `0xffffff80083efadc`. Success marks the cache
initialized and inserts it into the slab/cache lists; failure cleans memcg
state and frees the descriptor. These selected branches map to active
`mm/slab_common.c::create_cache()` and the allocator API. This is bounded
function mapping, not proof that the allocation or cache creation succeeds at
runtime.

## Limits and disposition

- No result is claimed for the factory alias lookup, allocations, warnings,
  panic branch, cache pointer value, or later boot progress.
- The confirmed invalid-usercopy branch mismatch does not affect the specific
  radix-tree cache call, whose `useroffset` and `usersize` are both zero. It
  matters for faithful reconstruction of this shared API and its other callers.
- Recorded Ghidra entry refs are not a complete computed-xref inventory.
- This closes only the reviewed slab-cache creation slice of row 944; allocator
  slowpath/reclaim breadth, GIC mapping and compiled ABI/layout remain open.
- Static audit only. No build, test, config generation, device access, boot or
  flash was performed.
