# `memblock_isolate_range` and removal semantics: factory Image review

Date: 2026-12-02  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image function: `memblock_isolate_range`, VA `0xffffff80083e4540`, offset `0x364540`  
Listing: `memblock-isolate-range-stock-disassembly-20261202.s`  
Candidate: `sources/linux-4.19.191-stock-reconstruction/mm/memblock.c`

## ABI and bounds

The function receives `x0=memblock_type *`, `x1=base`, `x2=size`,
`x3=&start_rgn`, `x4=&end_rgn`. It first caps size against address overflow,
forms an exclusive end, writes zero to both output indices, and returns 0
for an empty range (`0x364560..0x36457c`). This matches
`memblock_cap_size()` and the source's initialization order.

Before splitting it ensures capacity for at most two new regions while
`type->cnt + 2 > type->max`; each resize calls
`memblock_double_array(type,base,size)`. A negative result returns `-ENOMEM`
(`0x364590..0x3645b8`). This is the capacity guarantee documented by the
4.19 source.

## Region scan and splits

The loop uses 24-byte region records and sorted half-open intervals. It stops
once a region begins at/after the request end, skips regions ending at/before
the request base, and otherwise handles one of three cases:

- **Overlap from below:** if a region begins before the requested base, the
  Image advances that region's base to the request base, shortens its size,
  subtracts the removed prefix from `type->total_size`, then inserts that
  prefix as a separate region immediately before it. The inserted record
  keeps the original flags. The loop revisits the adjusted region.
- **Overlap from above:** if a region extends beyond the request end, the
  Image moves the original record's base to the request end, shortens its
  size, subtracts the removed suffix from total size, inserts the old lower
  piece before it with the original flags, and backs up the index so the
  selected piece is processed as contained.
- **Fully contained:** the first such region sets `start_rgn`; each one
  advances `end_rgn` to one past its index. Regions outside the request are
  not included in this interval.

Insertion shifts the tail with the Image `memmove` target at
`0xffffff800808c400`, writes the split piece, increments count, and adds its
size back to total size. Thus the net `total_size` reduction is only the
portion excluded from the selected interval. The flow and field updates
match `memblock_isolate_range()` and `memblock_insert_region()` in source.

The `memblock_remove_range()` caller then walks from `end_rgn - 1` down to
`start_rgn`, removing selected records. Reverse order preserves the remaining
indices. Consequently a `no-map` range that covers only part of one RAM
region first splits that region at the requested boundaries, then removes
only the intersecting portion from `memblock.memory`; the outside pieces
remain represented. This is generic algorithm behavior, not evidence of the
exact ranges or overlap shape in #103.

No semantic mismatch was found in the reviewed function. The Image's
out-of-line helper `memblock_remove_region` and lower-level `memmove` body,
whole compiler CFG parity, #103's final FDT, and numeric runtime map remain
outside this review. No build, test, boot, flash, or phone operation was
performed.
