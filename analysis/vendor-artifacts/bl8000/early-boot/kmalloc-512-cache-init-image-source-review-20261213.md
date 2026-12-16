# Factory GIC descriptor `kmalloc-512` cache initialization — Image/source review

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

This continues the bounded allocation edge in
`irq-desc-kmalloc-sizeclass-image-source-review-20261213.md`: factory
`alloc_desc()` requests size `0x1c0` from slot 9 of `kmalloc_caches`. The
question here is how the Image initializes that cache and enters SLUB size/order
calculation. This review does not claim an allocation attempt occurred at
runtime.

## Factory evidence

Saved Ghidra 12.2 project `vendor-4.19.Image` was queried through `analyzeHeadless`
with `-readOnly -noanalysis`; no import, auto-analysis or project write was
requested. Existing `kmalloc-cache-init-order-ghidra-export-20261213.txt`
contains raw instructions and decompiler output for:

- `create_kmalloc_caches`, `0xffffff8009c44b08`;
- `create_kmalloc_cache`, `0xffffff8009c44a1c`;
- `calculate_sizes`, `0xffffff80083f1688`.

The focused follow-up export adds auto-named helper
`0xffffff8009c44b84`, which the `create_kmalloc_caches()` loop calls for each
cache index/set, `0xffffff8009c4494c`, which initializes the cache object, and
`__kmem_cache_create`, `0xffffff80083efadc`. Direct ReferenceManager xrefs are
saved for these entries and `calculate_sizes`; the loop caller and static
helpers are identified from their direct call sites, not asserted as named
KALLSYMS symbols.

The checked table record is at
`0xffffff8009d312c0 + 9 * 16 = 0xffffff8009d31350` (Image file offset
`0x01cb1350`). Its first 8 bytes point to
`0xffffff80098dec8f`, whose Image string is `kmalloc-512`; the following
32-bit size is `512`. The table dump is retained in
`kmalloc-512-cache-table-image-data-20261213.txt`.

The factory loop iterates cache indices 7 through 13 across two table banks.
For index 9 and bank 0, the direct call sequence selects the ordinary cache
table; the factory call to `create_kmalloc_cache()` then initializes the
cache object and passes it through `__kmem_cache_create()`. That function
calls `calculate_sizes()` at target `0xffffff80083f1688` from the call instruction at `0xffffff80083efb18`, with `forced_order = -1`.
The factory routine rounds/aligned object size, computes candidate slab
orders/object counts, then stores `oo`, `min`, and allocation flags. The
direct outgoing call and xref evidence establish this path. This does not
derive a single runtime order: the result also depends on factory runtime
SLUB tunables, effective cache flags, CPU cache geometry, and any early boot
arguments that change those values.

## Factory caller and cache flags

The saved Ghidra export for factory `kmem_cache_init()` at
`0xffffff8009c471c8` contains `mov w0, wzr` immediately before the call to
`create_kmalloc_caches()` at `0xffffff8009c47264`. KALLSYMS resolves the entry
as `kmem_cache_init`; the incoming Ghidra xref is retained. The creation loop
passes that zero flag word to `new_kmalloc_cache()`, so the ordinary index-9
cache is created with flags zero. This removes cache-flag input as an unknown
for this table entry; it does not resolve `slub_min_order`, `slub_max_order`,
`slub_min_objects`, or CPU geometry.

The factory cache-object initializer starts alignment at `0x80` when the
`SLAB_HWCACHE_ALIGN` bit is clear. Active `kmem_cache_init()` likewise calls
`create_kmalloc_caches(0)`; `create_boot_cache()` seeds alignment from
`ARCH_KMALLOC_MINALIGN`, which is 128 for the active arm64 header. Thus the
ordinary cache's creation flags and baseline alignment agree at this scope.
The factory setup functions and `__setup` records for SLUB min/max order and
min objects exist, but the effective values for the exact factory handoff are
not inferred from unrelated candidate pstore. Direct Image bytes contain the
fallback command line with `slub_max_order=0`, but the factory Image's chosen
callback copies that string only if incoming `bootargs` is empty. The retained
factory embedded base DTB and base-plus-DTBO candidate both have nonempty
`/chosen/bootargs` without SLUB order/min-object tokens; neither proves the
exact final LK property. The precise remaining fact is whether the ordinary
factory LK merge/cmdline assembly preserves or replaces those input args and
whether its final `/chosen/bootargs` includes any SLUB tuning token. See
`slub-cmdline-image-fdt-inputs-20261213.txt`. No unrelated candidate pstore is
used to fill this gap. The official package-derived offline base+DTBO merge
also has nonempty bootargs; its provenance and final-FDT limitation are
recorded in `boot-dtb-dtbo-provenance-review-20261203.md`.

Caller evidence is in `kmem-cache-init-caller-ghidra-export-20261213.txt`,
`kmem-cache-init-caller-xrefs-20261213.txt`, and
`kmem-cache-init-caller-kallsyms-lookup-20261213.txt`; tunable symbol identities
are in `slub-tunables-kallsyms-lookup-20261213.txt`.

## Active source comparison

The corresponding active source is:

- `mm/slab_common.c`: `create_boot_cache()` and
  `create_kmalloc_cache()` at lines 955–1000; `kmalloc_info[]` at 1087–1094;
  `new_kmalloc_cache()` and `create_kmalloc_caches()` at 1151–1197.
- `mm/slub.c`: `calculate_sizes()` at 3494–3613,
  `kmem_cache_open()` at 3615 onward, and `__kmem_cache_create()` at 4316–4333.
- `include/linux/slab.h`: `kmalloc_index()` and kmalloc cache API.

The 512-byte factory record and selected ordinary cache slot correspond to
active `kmalloc_info[9]` / `kmalloc-512`; active `create_kmalloc_caches()`
creates the ordinary cache from that record. The factory path reaches the same
size-calculation algorithm with automatic order selection (`-1`). At this
bounded scope no source discrepancy was established, so no source patch was
made. The direct factory Image data and code are primary evidence; captured
config is not treated as a cryptographic binding to this Image.

## Evidence files and hashes

- `kmalloc-cache-init-order-ghidra-export-20261213.txt` SHA-256
  `70d6dba1d8abbc47cb3ba3f426c89f59c5a138815d77ef5b5b6a9c7d1c14c875`.
- `kmalloc-cache-create-functions-ghidra-export-20261213.txt` SHA-256
  `64c545c769982e8f233cfd033d0c7d4b8b2baa3047c03e0341f9da72250ad709`.
- `kmalloc-cache-create-core-ghidra-export-20261213.txt` SHA-256
  `78ee15abe0e49ada6941127adfb71f88467252a151bd13f21ca2eee0461f121b`.
- `kmalloc-create-caches-xrefs-20261213.txt`,
  `kmalloc-create-kmalloc-caches-xrefs-20261213.txt`,
  `create-kmalloc-cache-xrefs-20261213.txt`,
  `kmalloc-create-cache-init-xrefs-20261213.txt`,
  `kmem-cache-create-xrefs-20261213.txt`, and
  `calculate-sizes-xrefs-20261213.txt` retain focused Ghidra references.
- `kmalloc-cache-init-kallsyms-lookup-20261213.txt` records factory names,
  including `create_kmalloc_cache`, `create_kmalloc_caches`,
  `__kmem_cache_create`, `calculate_sizes`, `slub_min_order`, and
  `slub_min_objects`.
- Caller export SHA-256
  `3be91f47afd3db4fd58eafa70b297a358150a346113fb39e05c9e68182a9e7a2`;
  caller xrefs SHA-256
  `9ed439daa41915242cb171f1a9051d9b7ddd0b4dca3b5fce9536e7cfe53d2dc5`;
  caller KALLSYMS SHA-256
  `49c1fb37db6190bdadafcc47f414c29e2496c01bf73a7df543195d453a2c5762`;
  SLUB tunable KALLSYMS SHA-256
  `8b05bee111e9778ce9c6f0a36ed0f1ba0a5b0f0e539efb2b339f4f4678dfd853`.
- Image/FDT command-line evidence SHA-256
  `8768051d5abee974507f31e63bfce5dc335fe87d5cd29887082ae1a94fa387be`.

Active-source SHA-256 at review time: `mm/slab_common.c`
`0b7fc88d8a1a13d9a2c69007d686a1e7b35618cc0cfe56e8acd40cba68d62249`;
`mm/slub.c`
`1a71b1d01a396e2774a53152fe5cbca717d7c9aa9c6db93f3e2ed49709261cbe`;
`include/linux/slab.h`
`f9fc6670da336e4858efe993e7ffc11ecf44b8aeeeb69b05190c6fedb4876b34`.

Row 845 remains Partial for remaining allocator/reclaim/migration/accounting
work, other branches and unresolved boot-time tunable / CPU geometry inputs.
Static only; no build,
test, config generation, device action, boot or flash.


## Factory initialized `slub_max_order` value — 2026-12-14 correction

The earlier statement that the Image pass did not resolve `slub_max_order` is
refined: the retained KALLSYMS address `0xffffff8009ddaa18` maps to Image file
offset `0x1d5aa18`, where the initialized word is 3. This matches the active
source initializer `PAGE_ALLOC_COSTLY_ORDER` (`3`). Exact bytes and Image SHA
are recorded in `radix-cache-slub-tunables-image-data-20261214.txt`. The
effective value at `calculate_sizes()` remains unknown because the registered
`slub_max_order=` parser may replace the default and the final LK bootargs are
not authenticated. The available FDT inputs do not prove that final property.
No runtime tunable value or exact selected slab order is inferred.
