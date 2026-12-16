# `cma_declare_contiguous`: factory Image review

Date: 2026-12-02  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image function: `cma_declare_contiguous`, VA `0xffffff8009c483c0`, offset `0x1bc83c0`; next KALLSYMS `cma_activate_area` at `0x1bc86fc`  
Listing: `cma-declare-contiguous-stock-disassembly-20261202.s`  
Candidate: `sources/linux-4.19.191-stock-reconstruction/mm/cma.c`

## ABI

The Image body uses the Linux source argument order:
`x0=base`, `x1=size`, `x2=limit`, `x3=alignment`, `w4=order_per_bit`,
`w5=fixed`, `x6=name`, and `x7=res_cma`. It returns an `int` in `w0`.
The exact helper calls resolve `memblock_end_of_DRAM`,
`memblock_is_region_reserved`, `memblock_reserve`, `memblock_alloc_range`,
`cma_init_reserved_mem`, and `memblock_free`.

## Validation and placement flow

The bounded Image flow matches `mm/cma.c`:

- It computes the memory end and the first byte after `high_memory`; the
  latter accounts for direct-map versus vmalloc-range kernel addresses.
- It rejects a full CMA-area table with `-ENOSPC` (Image compares
  `cma_area_count` with 8), then rejects zero size with `-EINVAL`.
- A nonzero requested alignment must be a power of two. Effective alignment
  is at least 4 MiB (`0x400000`, matching arm64 `PAGE_SIZE <<
  max(MAX_ORDER-1,pageblock_order)`). A fixed base must satisfy it.
- It aligns base and size upward, limit downward, and clears `fixed` when the
  resulting base is zero. It rejects sizes incompatible with `order_per_bit`.
- A fixed interval crossing `highmem_start` is rejected. A zero or
  out-of-range limit is normalized to `memblock_end_of_DRAM`; a base+size
  beyond the resulting limit is rejected.
- For fixed placement, an already-reserved range or failed reservation maps
  to `-EBUSY`. Otherwise it reserves exactly `(base,size)`.
- For movable placement crossing the low/high-memory boundary, it first
  tries `memblock_alloc_range` in high memory and then falls back below the
  boundary. Other movable placements use the selected base/limit directly.
  Failed allocation returns `-ENOMEM`; successful physical allocation is
  passed to `kmemleak_ignore_phys`.
- It calls `cma_init_reserved_mem(base,size,order_per_bit,name,res_cma)`.
  On failure after an allocation/reservation, it releases the interval with
  `memblock_free`; on success it reports the final base/size and returns 0.

No mismatch was found across the reviewed validation, fixed/movable
allocation, CMA initialization, and rollback branches. The exact source
compiler CFG and bodies of called helpers are not claimed equivalent here.
The function's output CMA area and success are runtime-dependent; the Image
does not prove which branch #103 took. The exact #103 FDT/cmdline and final
numeric CMA base remain unknown. No build, test, boot, flash, or device
operation was performed.
