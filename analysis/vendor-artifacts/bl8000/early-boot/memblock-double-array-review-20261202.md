# `memblock_double_array`: factory Image review

Date: 2026-12-02  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image function: `memblock_double_array`, VA `0xffffff80083e36e8`, offset `0x3636e8`  
Listing: `memblock-double-array-stock-disassembly-20261202.s`  
Candidate: `sources/linux-4.19.191-stock-reconstruction/mm/memblock.c`

## Function flow and source match

The Image body matches the two allocation modes and common resize sequence in
Linux 4.19.191 `memblock_double_array()`:

1. It reads `memblock_can_resize` at `0xffffff800a173dc0`; if false, returns
   `-1` immediately (`0x36372c..0x3637b0`).
2. It computes old region-array bytes as `type->max * sizeof(region)` (the
   Image uses a 24-byte stride), doubles that amount, and page-aligns the new
   allocation size. The previous array size is retained for copy/free.
3. It chooses `memblock_memory_in_slab` or
   `memblock_reserved_in_slab` based on `type == &memblock.memory` versus the
   other memblock type, matching the active source.
4. If slab is available, the Image calls the allocator with new byte size
   and `GFP_KERNEL`, converts the returned pointer to a physical address, and
   converts a vmalloc-range pointer through the vmemmap/vmalloc mapping path
   before proceeding. If the allocation returns null, it enters the common
   failure log and returns `-1`.
5. Before slab is available, it searches memblock for a page-aligned range
   below `memblock.current_limit`. For growth of `memblock.reserved`, the
   pending range `(new_area_start,new_area_size)` is excluded from the first
   search; if that search fails and the pending range is nonempty, a second
   search is made below `min(new_area_start,current_limit)`. For other arrays,
   the pending range is cleared before searching. This preserves the source
   contract that the new reserved-array storage cannot overlap the incoming
   reservation not yet recorded.
6. On success, the Image copies the old array, zeroes the newly added half,
   updates `type->regions` and doubles `type->max`. It frees an old dynamic
   array according to its allocator provenance, while preserving either
   static initial region array. For a memblock-backed new array, it calls
   `memblock_reserve(addr,new_alloc_size)` and traps if that reservation
   fails. It finally updates the selected `*_in_slab` flag and returns zero.

No semantic mismatch was found against the active source's
`memblock_can_resize` guard, page-aligned sizing, slab/memblock allocation,
reserved-range exclusion/retry, array copy/zero/update, prior-array release,
and reservation of new memblock-backed storage. The raw listing also shows
the relevant call arguments at the two `memblock_find_in_range_node` sites
and the `memblock_reserve` site. This is a bounded source-flow comparison;
it does not claim compiler-byte equivalence or parity for the allocator,
`memblock_find_in_range_node`, `memblock_free`, `memcpy`, or `memset` bodies.

## Early-boot ordering consequence

In the active arm64 source, `arm64_memblock_init()` scans FDT reservations,
reserves crashkernel/ELF core header, performs `dma_contiguous_reserve()`, and
only then calls `memblock_allow_resize()` (`arch/arm64/mm/init.c`, near the
function tail). Its exact standalone Image body at `0xffffff8009c468f4` is a
one-byte store of 1 to the `memblock_can_resize` global followed by return.
In `arm64_memblock_init`, ThinLTO emits that same byte store inline at
`0xffffff8009c2ff14..0xffffff8009c2ff20`, immediately after the
`dma_contiguous_reserve` call at `0xffffff8009c2fefc`; thus the ordering is
visible directly in the caller listing, not inferred from the standalone
symbol.

Therefore `memblock_double_array()` cannot grow a table during the preceding
FDT reservation and CMA-reservation phases: it returns `-1` while resizing
is disabled. The factory reserved-memory save table is separately fixed at
64 records; it does not use this dynamic memblock region array. This ordering
is a static fact about control flow, not evidence that #103 reached a resize
attempt or encountered table exhaustion. The exact #103 FDT and numeric
memblock ranges are still unknown.

No build, test, boot, flash, or phone operation was performed.
