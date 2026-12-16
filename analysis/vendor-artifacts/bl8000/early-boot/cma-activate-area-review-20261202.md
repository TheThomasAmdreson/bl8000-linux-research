# CMA activation and core initcall: factory Image review

Date: 2026-12-02  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
KALLSYMS: `cma_init_reserved_areas=0xffffff8009c4820c`,
`cma_activate_area=0xffffff8009c486fc`  
Listings: `cma-init-reserved-areas-stock-disassembly-20261202.s`,
`cma-activate-area-stock-disassembly-20261202.s`  
Candidate: `sources/linux-4.19.191-stock-reconstruction/mm/cma.c`

## Initcall order and iteration

The initcall descriptor inventory records `cma_init_reserved_areas` as a
level-1 (`core_initcall`) entry at `0x01cb8090`, after
`dma_init_reserved_memory` at `0x01cb8060`. Its Image body returns zero when
`cma_area_count` is zero; otherwise it loops from index 0 through
`cma_area_count - 1`, passing each 72-byte `struct cma` entry to
`cma_activate_area`. The first nonzero result returns immediately; later
areas are not activated after a failure. This matches active source.

## `cma_activate_area` source flow

ABI: `x0 = struct cma *`. The Image reads `base_pfn` at `+0x00`, `count` at
`+0x08`, `order_per_bit` at `+0x18`, and stores the bitmap pointer at `+0x10`.
The name pointer used by the activation failure log is at `+0x40`. The
72-byte stride in the caller and fields match the candidate structure layout.

The function computes `BITS_TO_LONGS(cma_bitmap_maxno(cma))*sizeof(long)`,
allocates a zeroed bitmap with `GFP_KERNEL`, and stores it. Allocation failure
sets `cma->count=0` and returns `-ENOMEM`. It checks the first PFN and obtains
its zone. For each pageblock in the CMA area it checks every PFN is valid and
belongs to that same zone, then calls `init_cma_reserved_pageblock` on the
block's first page. A zone mismatch logs the CMA name, frees the bitmap,
clears count and returns `-EINVAL`. On success it initializes the CMA mutex
and returns zero. These guards, loop order, offsets, helper call and unwind
match active `cma_activate_area()`.

The `cma_init_reserved_areas` caller thus treats a failed activation as a
nonzero core-initcall result and stops activating the remainder of its CMA
array. It does not make `start_kernel`'s initcall loop fatal by itself. This
is static control flow only: the exact #103 CMA entries, PFN validity/zones,
and actual activation result are unknown.

The `pfn_valid`, page-to-zone lookup, pageblock initialization, slab allocator
and mutex helper internals are outside this bounded parity review. No build,
test, boot, flash, or device operation was performed.
