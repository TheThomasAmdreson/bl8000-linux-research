# Factory SLUB allocation on the GIC radix reverse-map path

Date: 2026-12-12  
Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Active source: `sources/linux-4.19.191-stock-reconstruction/mm/slub.c`

## Evidence captured

The saved Ghidra 12.2 project `analysis/vendor-artifacts/bl8000/ghidra-project/bl8000-vendor-4.19-corrected.gpr`, program `vendor-4.19.Image`, was opened with `-readOnly -noanalysis`. No re-import or full analysis was run. The two missing function exports are:

| Factory symbol/address | Image offset | Body | Ghidra references | Export JSON SHA-256 |
|---|---:|---:|---:|---|
| `kmem_cache_alloc`, `0xffffff80083ecaa8` | `0x36caa8` | 205 instructions | 273 incoming (272 calls, 1 data) | `6e269dfbc8cb3943a768c61daf5c86c008bece315b0e9d7d815173d49e298a17` |
| `___slab_alloc`, `0xffffff80083ee160` | `0x36e160` | 339 instructions, three body ranges | 5 calls, 1 data | `612eb3feee45f0c4c8f497d61a16f7d38e06f86cd44c26a34ea53db5ae68416f` |

Each JSON has adjacent `.s`, `.c`, and `.tsv` files. Exact factory KALLSYMS names and offsets are retained in `radix-slab-allocator-kallsyms-20261212.txt`; `___slab_alloc` call targets are resolved in `slub-___slab_alloc-call-targets-20261212.txt`.

The checked caller edge is `__radix_tree_create()` at `0xffffff800922f640`: its raw instructions call `kmem_cache_alloc` at `0xffffff800922f77c` and `0xffffff800922f7c8`. Correction to the initial reading: the first call is not the selected nonblocking path for the GIC reverse-map tree. Factory `__irq_domain_add()` at `0xffffff80082b5010` initializes `domain->revmap_tree` with `GFP_KERNEL`: its Image instructions store zero `rnode` and `0x006000c0` at root offsets `+0x80/+0x84`, matching active `kernel/irq/irqdomain.c`'s `INIT_RADIX_TREE(&domain->revmap_tree, GFP_KERNEL)`. In `__radix_tree_create()`, that mask has `__GFP_DIRECT_RECLAIM` set, selecting the blocking `kmem_cache_alloc(radix_tree_node_cachep, root_gfp_mask(...))` branch at `0xffffff800922f77c`. The `GFP_NOWARN`/preload logic is a generic alternative for a nonblocking root and is not selected by this statically traced GIC input. This establishes the branch from factory initialization, not whether allocation succeeded on a particular boot.

## Image/source comparison

The `kmem_cache_alloc` Image body folds the SLUB allocation fast path into the exported function. Its zero-cache error return, per-CPU freelist/page/tid handling, cmpxchg retry, transition to the slowpath when the object/page is unavailable, zeroing/post-allocation handling, and trace/return tail correspond to active `slub.c` `kmem_cache_alloc()`, `slab_alloc()`, and `slab_alloc_node()` at lines 2659–2760. The Image slowpath call at `0xffffff80083ecd70` targets `___slab_alloc` at `0xffffff80083ee160`; DAIF save/restore surrounds the call. The Image computes and passes the current per-CPU cache pointer.

The exported `___slab_alloc` body maps to active `slub.c:2525–2625`. Its checked branches cover an absent CPU page, node compatibility, pfmemalloc eligibility, current freelist refill, partial freelist acquisition, CPU-partial reuse, and the fallback through `new_slab_objects()`. A null freelist returns null after the out-of-memory hook; a usable freelist takes the normal or debug-handling return branch. Calls resolved by factory KALLSYMS include `gfp_pfmemalloc_allowed`, `deactivate_slab`, `put_cpu_partial`, and `new_slab`. The selected Image control flow agrees with the active source at bounded semantic scope.

The next direct edge, `new_slab()` at `0xffffff80083f0ed0`, was then exported (295 instructions, 3 incoming references; JSON SHA-256 `91cc53dd9c78c1743aa944d0f263106c5348f526bc7318ec639de3eb1b554c96`). The body includes the active source's `new_slab()` flag-mask warning/dump path and the inlined `allocate_slab()` / `alloc_slab_page()` logic from `slub.c:1450–1464,1578–1673`. Image control flow applies the GFP masks, tries the preferred order and then the minimum order, returns null on allocation failure, uncharges/frees pages when the memory-cgroup charge fails, initializes slab metadata and the freelist, and updates node page-state accounting. The direct page-provider boundary is factory `__alloc_pages_nodemask()` at `0xffffff800839815c`. To preserve the next step, its complete function was also exported from the same saved project (1,021 instructions, five discontiguous body ranges, 99 incoming references; JSON SHA-256 `f17b5934ce24bdb2c60652ba9c7cbd0593ee65e07d5b0f8acbbb5aa1052efe78`) with raw listing, pseudocode and xrefs. Its body has not yet been compared with `mm/page_alloc.c`; this report therefore stops at that call boundary. Other resolved `new_slab()` calls include `memcg_kmem_charge_memcg`, `__free_pages`, `__mod_node_page_state`, and `__stack_chk_fail`.

The Image's internal call ABI for `___slab_alloc` is shorter than the five-parameter C declaration in this source tree: at the `kmem_cache_alloc` call site, the computed per-CPU pointer is in `x2`. This is an internal static helper, and the function body/source data flow agree; the retained config's provenance does not establish which interprocedural optimizer produced this lowered ABI. Therefore this observation alone is not treated as a source discrepancy and no ABI-specific source change was made.

## Boundary and remaining work

This closes the reviewed SLUB flow through slab initialization and identifies the next factory function for source comparison. `__alloc_pages_nodemask()` and its page-watermark/reclaim internals remain open despite the retained export. The selected cache state, per-CPU freelist state, page-allocation success, actual Linux virq, and interrupt delivery remain runtime unknowns. Full boot-critical source closure remains open. No source discrepancy or patch was found. No build, test, config generation, device access, boot, or flash was performed.

## Factory page-allocation arguments and selected radix-root GFP branch

Factory `new_slab()` at `0xffffff80083f0ed0` calls `__alloc_pages_nodemask()` at `0xffffff800839815c` first with the preferred slab order and then, on failure, with the minimum order. In the first request, Image dataflow constructs `(flags | __GFP_NOWARN | __GFP_NORETRY) & ~__GFP_NOFAIL`; under the higher-order/direct-reclaim condition it additionally sets `__GFP_NOMEMALLOC` and clears reclaim/nofail bits. The retry uses the original allowed/cache allocation flags. Both calls pass a null nodemask and normalize node `NUMA_NO_NODE` to preferred node 0 in the Image. This matches active `mm/slub.c:1578–1614,1663–1674` at the argument/control-flow level. It does not establish factory CONFIG_NUMA provenance or runtime node selection. Details and limits are in `page-alloc-nodemask-entry-image-source-review-20261212.md`.

The GIC radix-tree root's `GFP_KERNEL` initialization is directly visible in factory `__irq_domain_add()` at `0xffffff80082b5010` and matches `kernel/irq/irqdomain.c:215`. Consequently `__radix_tree_create()` takes its blocking cache-allocation branch (`kmem_cache_alloc` at `0xffffff800922f77c`); its `GFP_NOWARN`/preload branch is only a generic nonblocking alternative. This corrects the earlier sentence above. The first freelist result, allocator slowpath/reclaim, and final allocation success remain open. No source discrepancy or kernel edit. Next resume from `__alloc_pages_nodemask()` context/first-attempt continuation using the retained export, or choose another higher-priority partial checklist row; keep the scope bounded to static Image/source evidence.

