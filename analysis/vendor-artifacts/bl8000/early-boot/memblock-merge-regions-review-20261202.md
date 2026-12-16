# `memblock_merge_regions`: inlined factory Image review

Date: 2026-12-02  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Containing Image body: `memblock_add_range`, VA `0xffffff80083e332c`  
Reviewed Image slice: `0xffffff80083e360c..0xffffff80083e36e4`  
Listing: `memblock-add-reserve-remove-stock-disassembly-20261202.s`  
Candidate: `sources/linux-4.19.191-stock-reconstruction/mm/memblock.c::memblock_merge_regions`

There is no standalone KALLSYMS body for this static helper. The reviewed
loop is emitted inline at the successful insertion tail of `memblock_add_range`.
The 24-byte region stride is visible in the index arithmetic.

## Loop behavior matched to source

- Start at region index 0 and continue while there is a following region.
- Compute `this->base + this->size` and compare it to `next->base`.
- If ranges are adjacent, compare their 32-bit flags at region offset `+0x10`.
  Equal flags enter the merge path. The Image body reviewed here does not
  compare a node ID; this is consistent with the emitted path, but does not
  independently establish all related Kconfig symbols.
- Merge by adding `next->size` to `this->size`, then call the Image's
  `memmove` target (`0xffffff800808c400`) to shift the tail left by one
  24-byte record. Decrement `type->cnt` and re-check at the same index, which
  permits a chain of three or more adjacent compatible entries to collapse.
- For non-adjacent entries, advance the index. If the current region ends
  beyond the next region's base, branch to the Image `brk #0x800` path; this
  is the source `BUG_ON(this->base + this->size > next->base)` invariant.
- `type->total_size` is unchanged during a merge because represented bytes
  are unchanged; the Image loop only changes region size/count and moves
  records, matching the source.

No flow mismatch was found in this inlined slice. The exact implementation of
`memmove`, architecture warning/BUG handling, and compiler-level equivalence
are outside the claim. The earlier `memblock_add_range` review's open item
for merge-helper internals is now closed for this body only.

This only concerns normalization of memblock's region list. It does not
reveal the exact FDT, node sequence, or numeric ranges received in #103.
No build, test, boot, flash, or phone operation was performed.
