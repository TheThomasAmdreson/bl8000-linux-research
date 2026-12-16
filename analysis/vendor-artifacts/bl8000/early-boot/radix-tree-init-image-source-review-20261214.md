# Factory radix-tree cache and early initialization — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Active source: `lib/radix-tree.c`, `include/linux/radix-tree.h`,
`include/linux/slab.h`, `include/linux/cpuhotplug.h`.

## Selected boot-critical edge

The previous `reclaim_pages_from_list()` gap review identifies that helper as a
`CONFIG_PROCESS_RECLAIM`/madvise route outside the MTU3→IRQ allocation path.
For row 944, this review instead follows the factory startup call that creates
the radix-node slab cache used later by GIC reverse-map insertion.

Factory KALLSYMS names `radix_tree_init()` at `0xffffff8009c9b2a8`,
`radix_tree_init_maxnodes()` at `0xffffff8009c9b328`, and the BSS pointer
`radix_tree_node_cachep` at `0xffffff800a872af8`. The saved `start_kernel()`
listing calls `radix_tree_init()` at `0xffffff8009c2a78c`; the same startup
audit places that call before `early_irq_init()` and `init_IRQ()`. The direct
GIC reverse-map allocator later selects
`kmem_cache_alloc(radix_tree_node_cachep, root_gfp_mask(...))` from the
factory `__irq_domain_add()` `GFP_KERNEL` root, as recorded in
`radix-slab-allocator-image-source-review-20261212.md`.

## Ghidra export coverage

The retained corrected Ghidra 12.2 project was opened with
`-readOnly -noanalysis`; no import, full analysis, function creation or project
write occurred. One exact-entry export supplied raw instructions, pseudocode
and entry references for `radix_tree_init()` (31 instructions, two entry
references). One batched export supplied the same facets for its
`radix_tree_init_maxnodes()` callee (47 instructions, two entry references)
and the cache constructor (13 instructions, two entry references).
The constructor's Ghidra object is auto-named; its factory KALLSYMS identity is
`radix_tree_node_ctor$8c2c15f1224109d751ed12fa78e3a0ab` at
`0xffffff80092314a4`. The callback argument uses its CFI entry
`0xffffff80092622e4`. The data table `height_to_maxnodes` is KALLSYMS-named at
`0xffffff8009d7b408`. Exact symbol lookups and entry-reference scope are in
`radix-tree-init-kallsyms-lookup-20261214.txt` and the three xrefs TSV files.

## Image/source comparison

| Factory Image evidence | Active-source correspondence | Result |
|---|---|---|
| `radix_tree_init()` at `0xffffff8009c9b2a8` calls `kmem_cache_create_usercopy` at `0xffffff80083c28ac` with name `radix_tree_node`, size `0x240`, alignment `0`, flags `0x60000`, usercopy offset/size `0/0`, and constructor CFI entry `0xffffff80092622e4`; returned pointer is stored at `radix_tree_node_cachep` (`0xffffff800a872af8`). | `lib/radix-tree.c:2280–2283` calls `kmem_cache_create("radix_tree_node", sizeof(struct radix_tree_node), 0, SLAB_PANIC | SLAB_RECLAIM_ACCOUNT, radix_tree_node_ctor)`. `kmem_cache_create()` in `mm/slab_common.c:526–532` forwards zero usercopy bounds to `kmem_cache_create_usercopy()`. The flags are `0x40000 | 0x20000 = 0x60000`. The active arm64 structure fields in `include/linux/radix-tree.h:92–105` yield `0x240`: four one-byte counters, two pointers, a 16-byte list/RCU union, 64 eight-byte slots, and three eight-byte tag words. | Arguments, destination global and callback identity agree. The size is confirmed from the source definition/layout; no compiler-object parity is claimed. |
| Cache constructor at `0xffffff80092314a4` zeroes `0x240` bytes, then stores `node + 0x18` to both list links at `+0x18/+0x20`. | `radix_tree_node_ctor()` at `lib/radix-tree.c:2223–2228` does `memset(node, 0, sizeof(*node))` and `INIT_LIST_HEAD(&node->private_list)`. The union starts at `+0x18` under the source field layout. | Constructor body and relevant field offsets agree. |
| `radix_tree_init_maxnodes()` at `0xffffff8009c9b328` builds a 12-entry local max-index array for six-bit radix steps, then accumulates each `height_to_maxnodes[i]` from entries `j-1` for `j=i..1`; the destination table is `0xffffff8009d7b408`. | `radix_tree_init_maxnodes()` and inline `__maxindex()` at `lib/radix-tree.c:2231–2254` implement the same `RADIX_TREE_MAX_PATH + 1` loops and recurrence. | Table construction and iteration order agree; this checks static initialization logic, not the later runtime table contents. |
| The tail calls `__cpuhp_setup_state` at `0xffffff800822f2f8` with state `0x1c`, name `lib/radix:dead`, `invoke=false`, null startup, the CFI entry for `radix_tree_cpu_dead`, and `multi_instance=false`. For a negative result it emits the factory cut-here warning string through `printk` at `0xffffff80082a7870`, then executes the warning BRK. | `cpuhp_setup_state_nocalls(CPUHP_RADIX_DEAD, "lib/radix:dead", NULL, radix_tree_cpu_dead)` at `lib/radix-tree.c:2285–2286` forwards those values through the wrapper in `include/linux/cpuhotplug.h:219–232`; `WARN_ON(ret < 0)` follows at line 2287. The enum and `WARN_ON` expansion provide the state and diagnostic path. | Call arguments and error-warning branch agree. No hotplug callback execution is inferred. |

The exact factory `radix_tree_init()` and `radix_tree_init_maxnodes()` xrefs
confirm the direct startup-to-init edge and the max-node helper call. The
constructor's exact CFI entry is separately confirmed by same-Image KALLSYMS.
These are direct-reference results, not proof against computed aliases.

## Disposition and limits

No confirmed source discrepancy was found; no source patch was made. This
closes the cache creation and max-node table initialization sub-edge before
the MTU3/GIC reverse-map consumer. It does not prove `kmem_cache_create()`
succeeds on a boot, establish the later slab/page allocator outcome, close all
radix-tree callers, or prove rebuilt compiler/layout parity. The separate
`reclaim_pages_from_list()` source gap remains outside this boot-path result.
Static only; no build, test, config generation, device access, boot, or flash.
