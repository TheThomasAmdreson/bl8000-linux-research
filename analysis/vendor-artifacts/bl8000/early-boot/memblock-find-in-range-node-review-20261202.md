# `memblock_find_in_range_node`: factory Image review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image offset: `0x00363054..0x0036326b`  
Runtime address: `0xffffff80083e3054..0xffffff80083e326b`  
Exact KALLSYMS symbol: `memblock_find_in_range_node`  
Listing: `memblock-find-in-range-node-stock-disassembly-20261202.s`

## ABI and inputs

The C entry has six arguments: `x0=size`, `x1=align`, `x2=start`, `x3=end`,
`w4=nid`, `w5=flags`. The function has no pointer arguments. It returns the
chosen physical address in `x0`, with zero indicating failure. Its two
internal iterator calls receive the memory type and region-array arguments
from the global `memblock.memory` object; their returned range bounds are
written into this function's stack locals.

## Image control flow

The Image normalizes an accessible end marker to `memblock.current_limit`;
otherwise it retains the caller's end. It clamps the lower bound to at least
`PAGE_SIZE` (`0x1000`), then ensures the effective upper bound is no lower
than the lower bound. The `memblock.bottom_up` global selects one of two
search paths:

- Bottom-up path: invoke the free-range iterator in forward order and try
  aligned starts in each yielded free interval.
- Default top-down path: invoke the reverse free-range iterator and try an
  aligned candidate ending within each yielded interval.

Each yielded interval is clipped to the normalized `[start,end)` window.
Candidates are accepted only when the requested `size` fits wholly within the
clipped free interval. Iterator exhaustion returns zero. The local helper
call targets at `0x00364104` and `0x003642e4` participate in the forward and
reverse iterator paths, respectively. Their address-level names are not
established by the retained exact-symbol extract. The caller arguments and
looping structure match the 4.19 `for_each_free_mem_range()` and
`for_each_free_mem_range_reverse()` source macros used by `mm/memblock.c`.

## Reconstruction comparison and limits

The active `mm/memblock.c::memblock_find_in_range_node()` has the same end
normalization, first-page exclusion, bottom-up/top-down dispatch and zero-on-
failure contract. Its called helpers implement the same aligned candidate
selection in the corresponding direction. No semantic mismatch was found in
this bounded function and its direct control flow.

This review does not establish the exact free intervals for attempt #103:
that still depends on its final LK-edited FDT, command line, and successful
reserved-memory/CMA branches. It also does not claim compiler/object parity
for the iterator helpers or close all memblock allocation helpers. No build,
test, boot, flash, or device operation was performed.
