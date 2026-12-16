# BL8000 radix-tree node cache: SLUB object sizing input review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Scope: factory `radix_tree_init()` cache arguments through `create_cache()` and
`__kmem_cache_create()` into `calculate_sizes()`; no runtime slab-order claim.

## Evidence and exact symbols

Reused indexed Ghidra 12.2 read-only/no-analysis exports; no new query was
needed. Factory `__kmem_cache_create` is KALLSYMS at
`0xffffff80083efadc`. Its `BL` instruction at
`0xffffff80083efb18` calls `calculate_sizes()` at the exact KALLSYMS target
`0xffffff80083f1688` with `forced_order = -1`. This corrects the older
`kmalloc-512-cache-init-image-source-review-20261213.md` wording that called
the call-site address the callee address. The factory `calculate_sizes`
function body is retained in `kmalloc-cache-init-order-ghidra-export-20261213.txt`
(SHA-256 `70d6dba1d8abbc47cb3ba3f426c89f59c5a138815d77ef5b5b6a9c7d1c14c875`);
the `__kmem_cache_create` body is in
`kmalloc-cache-create-core-ghidra-export-20261213.txt`. The upstream chain
inputs are in `radix-cache-create-chain-image-evidence-20261214.json`
(SHA-256 `b09be809d18104e2bc1bd3a468e15d3db70e28b5f5ec88d29bc95112e813a2f8`).

Factory `radix_tree_init()` at `0xffffff8009c9b2a8` calls
`kmem_cache_create_usercopy()` at `0xffffff8009c9b2b4` with size `0x240`,
alignment 0, flags `0x60000`, zero usercopy bounds and a non-NULL constructor
CFI thunk `0xffffff80092622e4`. The wrapper rounds the zero alignment to 8
before `create_cache()`; its descriptor fields flow into `__kmem_cache_create()`.

## Checked sizing branch and source mapping

At factory `calculate_sizes()` (`0xffffff80083f1688`), the Image:

1. Loads `object_size` from cache descriptor `+0x1c`, rounds it to an 8-byte
   boundary, and writes the initial in-use size at `+0x48`.
2. Tests `(flags & 0x80800) != 0 || ctor != NULL`. For this cache the flags
   are `0x60000`, so the constructor makes the branch true: it writes
   `offset = 0x240` at `+0x20` and adds one pointer word. The resulting
   allocation slot size is `0x248` (584 bytes).
3. Aligns by descriptor `+0x4c` (8), storing `size = 0x248` at `+0x18`.
4. Since `forced_order = -1`, enters the automatic order-selection path. It
   writes `oo`, `min`, and `allocflags` to the descriptor. For the fixed
   584-byte request, the minimum order is 0 and the minimum object count is
   7; the selected `oo` remains input-dependent.

The sequence matches active `mm/slub.c::calculate_sizes()` at lines
3494–3608: word rounding; `s->inuse`; constructor/free-pointer offset; object
slot size alignment; automatic `calculate_order()` for negative forced order;
`oo`/`min` formation; and `__GFP_COMP` / DMA / reclaimable allocflag mapping.
Active `mm/slab_common.c::calculate_alignment()` returns the default
`ARCH_SLAB_MINALIGN` of 8 for this request: no `SLAB_HWCACHE_ALIGN` bit is set
and the architecture minimum is the 8-byte alignment of `unsigned long long`.

The factory body has no emitted SLUB-debug red-zone/poison/store-user path or
KASAN-size adjustment. The captured resolved configs disable `CONFIG_SLUB_DEBUG`
and `CONFIG_KASAN`, consistent with the body; those configs are supporting
context and are not independently cryptographically bound to this Image.

## Deliberately unresolved values

The Image data word for `slub_max_order` is now checked separately: KALLSYMS
maps `0xffffff8009ddaa18` to file offset `0x1d5aa18`, whose bytes are
`03 00 00 00`, matching active source's `PAGE_ALLOC_COSTLY_ORDER` default.
See `radix-cache-slub-tunables-image-data-20261214.txt`. The effective value
at cache creation can still be overridden by the registered
`slub_max_order=` bootarg parser; the final LK `/chosen/bootargs` for the
relevant boot is not established. The minimum-order/minimum-object globals
are not initialized bytes in this raw Image file and their effective values
are not inferred here. Automatic order also depends on effective page/CPU
geometry. This report therefore does not assert a particular selected slab
order, object count per selected slab, allocation success, or runtime cache
creation. It does establish the fixed constructor-driven size and order-0
minimum consumed by the factory sizing algorithm, and its correspondence to
active source.

No source discrepancy was found in this sizing slice; no source patch was
made. This remains a bounded row-944 sub-edge. No build, test, generated
config, device access, boot or flash was performed.
