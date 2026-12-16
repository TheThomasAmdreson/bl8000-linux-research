# `memblock_mem_limit_remove_map` / `memblock_cap_memory_range`: factory Image review

Date: 2026-12-02  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image functions: `memblock_cap_memory_range` at `0xffffff8009c466f8`,
`memblock_mem_limit_remove_map` at `0xffffff8009c4681c`  
Listing: `memblock-cap-memory-range-stock-disassembly-20261202.s`  
Candidate: `sources/linux-4.19.191-stock-reconstruction/mm/memblock.c`

## `memblock_cap_memory_range(base,size)`

The Image returns immediately for size zero. Otherwise it calls
`memblock_isolate_range(&memblock.memory,base,size,&start_rgn,&end_rgn)`;
a nonzero result skips the remaining modifications. On success:

- It walks memory regions at and above `end_rgn` in descending index order.
  It reads flags at region `+0x10`; entries without `MEMBLOCK_NOMAP` (bit 2)
  are removed through `memblock_remove_region`. NOMAP entries are retained.
- It then walks entries below `start_rgn`, again descending, applying the
  same NOMAP condition. Descending order means shifted entries do not
  invalidate the yet-to-be-processed lower indices.
- It calls `memblock_remove_range(&memblock.reserved,0,base)`, then
  `memblock_remove_range(&memblock.reserved,base+size,PHYS_ADDR_MAX)`.
  Thus the reserved list is clipped to the requested window, while eligible
  NOMAP memory entries outside the window remain in the memory map.

These are the same operations and order as source. The `memblock_remove_region`
callee at `0xffffff80083e4714` is an LTO-specialized helper for the global
`memblock.memory` type: its caller passes only the region index, and its body
updates memory `total_size`, shifts the tail, decrements count, and restores
the empty dummy record when necessary. It is called from these two loops.

## `memblock_mem_limit_remove_map(limit)`

The emitted body iterates the sorted memory array, subtracting each region's
size from `limit`. If the remaining limit fits inside a region, it computes
`region.base + remaining_limit` and calls `memblock_cap_memory_range(0,max)`.
If all represented memory is consumed first, it returns without changing the
map. A zero limit also returns immediately. This is equivalent to the active
source calling `__find_max_addr(limit)` followed by the cap operation when a
bounded address was found; ThinLTO folded the small helper into the entry.

The parent `arm64_memblock_init` invokes this path only on the configured
memory-limit branch. Static flow does not establish that the parameter was
set in #103 or what ranges it selected. No mismatch was found in these
bounded paths. Exact FDT/numeric #103 maps, the low-level move helper, and
whole compiler CFG parity remain open. No build, test, boot, flash, or phone
operation was performed.
