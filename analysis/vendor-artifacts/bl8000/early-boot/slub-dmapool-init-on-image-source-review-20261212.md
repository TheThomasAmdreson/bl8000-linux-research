# SLUB and DMA-pool `init_on_alloc` / `init_on_free` review — 2026-12-12

## Identity and scope

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Ghidra base: `0xffffff8008080000`  
Captured factory config: `diagnostics/android-stock-boot-20261130/kernel-config.txt`,
SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.

This continues the page-allocator zeroing review. The captured config leaves
both `CONFIG_INIT_ON_ALLOC_DEFAULT_ON` and
`CONFIG_INIT_ON_FREE_DEFAULT_ON` unset. A final factory boot command line is
not part of this comparison, so the effective runtime key state is unknown.

## Evidence and branches checked

The saved global xrefs contain 17 references to `init_on_alloc` at
`0xffffff800a1721e4` and 23 to `init_on_free` at `0xffffff800a1721e8`.
Read-only exports of the missing callers were made in one batch from the saved
Ghidra 12.2 project; a second one-function export filled `report_meminit()`.
No Image import or reanalysis was run.

| Factory symbol and VA | Confirmed branch | Active source mapping |
|---|---|---|
| `dma_pool_alloc`, `0xffffff80083ec430` | After taking a free block, clear `pool->size` bytes when `__GFP_ZERO` or `init_on_alloc` is active; return the DMA handle and block. | `mm/dmapool.c:382–383`; previous source only tested `__GFP_ZERO`. |
| `dma_pool_free`, `0xffffff80083ec6e0` | For a valid pool block, `init_on_free` clears `pool->size` bytes before decrementing the in-use count and writing the freelist link into the block. | `mm/dmapool.c:432–433`; this zeroing branch was absent. |
| `kmem_cache_alloc`, `0xffffff80083ecaa8`; `__kmalloc`, `0xffffff80083ee900`; `__kmalloc_track_caller`, `0xffffff80083f01c8` | The single-object fast/slow allocation paths clear the freelist pointer on reuse when free-zeroing is enabled. They clear the object when alloc-zeroing is enabled and the cache is eligible; otherwise `__GFP_ZERO` applies according to the Image branch. | `mm/slab.h:532–551`; `mm/slub.c:2648–2653,2744–2747`. The wrappers enter the shared SLUB path. |
| `kmem_cache_alloc_bulk`, `0xffffff80083edf3c` | Each returned object has its freepointer cleared as needed; eligible objects are zeroed after leaving the IRQ-disabled loop when alloc-zeroing or `__GFP_ZERO` requires it. | `mm/slub.c:3129–3184`; both key-dependent branches were absent. |
| `kmem_cache_free`, `0xffffff80083ed114`; `kmem_cache_free_bulk`, `0xffffff80083ed738`; `kfree`, `0xffffff80083eee54` | The Image reads the freelist link before clearing an eligible object and its non-redzone metadata, then reconstructs the free list. | `mm/slub.c:1393–1434` through `slab_free_freelist_hook()`; the active code previously compiled this traversal out when debug hooks were disabled. |
| `report_meminit`, `0xffffff8009c2aee0` | Reports stack/heap auto-init states and prints the extra “clearing system memory” message when free-zeroing is active. | `init/main.c:513–545`; the function and its call after `page_ext_init_flatmem()` were missing. |

KALLSYMS identities for the selected addresses are in
`slub-init-on-callers-kallsyms-20261212.txt` and
`init-on-all-callers-kallsyms-20261212.txt`. The full pseudocode and raw
instructions for the eight SLUB/DMA-pool callers are in
`slub-init-on-callers-stock-export-20261212.txt`; `report_meminit()` is in
`slub-init-on-setup-debug-stock-export-20261212.txt`. Global xref exports are
`init-on-alloc-global-xrefs-20261212.tsv` and
`init-on-free-global-xrefs-20261212.tsv`.

The cache eligibility branch observes the factory predicates corresponding
to a null constructor and a clear `0x80800` cache-flag mask. The source helper
uses the corresponding `ctor`, `SLAB_TYPESAFE_BY_RCU`, and `SLAB_POISON`
fields. Their compiled member offsets have not been independently measured in
this pass. The captured config has `CONFIG_SLUB=y`, `CONFIG_SLUB_DEBUG` unset,
and KASAN/page-poisoning unset; this supports the selected ordinary factory
branches but does not prove runtime key values.

## Source restoration

Restored the shared SLUB eligibility helpers in `mm/slab.h`, the free-object
and freelist-pointer clearing branches in `mm/slub.c`, the bulk allocation
path, DMA-pool block zeroing in `mm/dmapool.c`, and `report_meminit()` with its
`mm_init()` call in `init/main.c`. The page allocator's keys and early
parameters were restored in the preceding report
`page-init-on-alloc-free-image-source-review-20261212.md`.

Active-source hashes at review time:

* `mm/slab.h`: `e479748625da8ae1b40bac31be926720067eee11a99ff3998e6d0f70fdcd33b6`
* `mm/slub.c`: `1a71b1d01a396e2774a53152fe5cbca717d7c9aa9c6db93f3e2ed49709261cbe`
* `mm/dmapool.c`: `5b34c5307b4b6f699c09428c553214da9b6baf4faf09a1520f4db543e205a9ef`
* `init/main.c`: `212bea9a753440e292a54299bc670fc2022151545942e8e6e735645a7d4c3eb1`

The exact xref exports show no other direct global users in this Image query,
but dynamic/computed references are not excluded. `mm/slab.c` was not restored:
the captured config selects SLUB. No build, test, generated config, device
operation, boot, or flash was performed, so compiler offsets, linked object
parity, and runtime command-line behavior remain unverified.
