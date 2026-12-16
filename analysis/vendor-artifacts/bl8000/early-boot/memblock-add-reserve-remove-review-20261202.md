# memblock add/reserve/remove: factory Image review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw Image listing: `memblock-add-reserve-remove-stock-disassembly-20261202.s`  
Active source: `sources/linux-4.19.191-stock-reconstruction/mm/memblock.c`

## Entry points and ABI

The factory KALLSYMS map identifies `memblock_add_range` at Image offset
`0x36332c`, `memblock_add_node` at `0x363aec`, `memblock_add` at
`0x363b14`, `memblock_remove` at `0x363bac`, `memblock_remove_range` at
`0x363c40`, `memblock_free` at `0x363d54`, and `memblock_reserve` at
`0x363de8`. The shared Image VA base is `0xffffff8008080000`.

`memblock_add_range(type, base, size, nid, flags)` receives
`x0=type`, `x1=base`, `x2=size`, `w3=nid`, `w4=flags`. The wrapper
`memblock_reserve(base,size)` selects `memblock.reserved`, `MAX_NUMNODES`,
and zero flags. `memblock_add(base,size)` selects `memblock.memory` with
the same node/flags. `memblock_add_node` supplies its requested node ID.
`memblock_remove(base,size)` calls `memblock_remove_range` on
`memblock.memory`; `memblock_free` uses `memblock.reserved`.

## Recovered `memblock_add_range` behavior

The instruction flow agrees with Linux 4.19.191 `memblock_add_range`:

- It caps `size` to the non-wrapping extent `PHYS_ADDR_MAX - base`, forms
  an exclusive end, and returns success for a zero-sized result. The
  initial `mvn`/compare/conditional-select sequence at `0x36334c..0x363360`
  implements this cap before any region-table access.
- The one-entry empty-array case installs base, size, flags, node ID and
  total size directly, then returns zero (`0x363540..0x363570`).
- Otherwise it scans sorted regions, skipping those ending before the new
  range and stopping at/after its exclusive end. Existing covered bytes
  are retained; only uncovered gaps are inserted. Adjacent/overlapping
  compatible regions are coalesced by `memblock_merge_regions`.
- For a gap split by an existing region, the Image compares requested flags
  (`w4`) with the existing region's flags. A mismatch reaches the stock
  warning path at `0x3633fc..0x363494`; it does not silently relabel the
  existing bytes. The reviewed body does not consume the incoming `nid`
  argument (`w3`), so this Image slice does not support claiming an active
  NUMA-node consistency check here.
- It first counts required entries; when the region array lacks capacity,
  it calls `memblock_double_array(type, base, size)`, returns `-ENOMEM` on
  failure, then repeats the insertion pass. Successful insertions update
  count/total size and invoke the merge pass.

The visible fields and branches line up with the active source's
`memblock_cap_size`, empty-array special case, two-pass insertion,
`memblock_double_array`, and `memblock_merge_regions`. This review is
semantic/source-flow matching, not compiler-byte or whole-function CFG
equivalence. The inlined merge loop is separately reviewed in
`memblock-merge-regions-review-20261202.md`; the array allocator is reviewed
in `memblock-double-array-review-20261202.md`. Their `memmove` and allocator
helper internals remain outside those bounded claims.

## Range removal

`memblock_remove_range(type,base,size)` calls `memblock_isolate_range`
with output indices, propagates a nonzero error, then removes isolated
regions in reverse index order. The Image's loop and calls at
`0x363c40..0x363d50` match the 4.19 source. `memblock_isolate_range` uses
the same exclusive end and splits intersecting regions at requested
boundaries; the source body is at `mm/memblock.c` and its Image entry is
`0x364540` (KALLSYMS VA `0xffffff80083e4540`). `memblock_remove` removes
from the memory map, while `memblock_free` frees only reservations and
also invokes `kmemleak_free_part_phys`, matching their distinct source
contracts.

For early DT reservations, this establishes the generic effect of the
previously reviewed callers: `memblock_reserve` adds to the reserved
collection, and a `/reserved-memory` `no-map` range reaches
`memblock_remove` on the memory collection. This does not identify which
nodes/ranges were in #103's final FDT or establish their numeric runtime
effects.

## Open limits

No numeric #103 memblock map is reconstructed here. Array-resize allocation,
region-merge internals, warning/assertion reachability in the factory tree,
and full transitive compiler/source parity remain open. No build, test,
boot, flash, or phone operation was performed.
