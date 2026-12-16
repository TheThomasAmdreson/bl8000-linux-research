# Factory GIC IRQ descriptor kmalloc size-class edge — Image/source review

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory descriptor initializer: auto-named `alloc_desc` at
`0xffffff80082ac578`.  
Active files: `kernel/irq/irqdesc.c`, `include/linux/slab.h`,
`mm/slab_common.c`, and `include/linux/gfp.h` in the reconstructed tree.

## Evidence and missing facets

The saved factory `alloc_desc()` export already had instructions, pseudocode
and xrefs in `irq-alloc-descs-impl-stock-disassembly-20261212.s`,
`irq-alloc-descs-impl-stock-pseudocode-20261212.c`, and
`irq-alloc-descs-impl-image-export-20261212.json`. The remaining facet for the
GIC descriptor allocation consumer was identifying the exact kmalloc size
class selected by the Image's cache-table load. A read-only Ghidra 12.2
ReferenceManager export links the load at `0xffffff80082ac594` to
`0xffffff8009b90290`; the result is in
`irq-desc-kmalloc-cache-slot-xrefs-20261213.txt`. Factory KALLSYMS resolves
the table base and allocator target in
`irq-desc-kmalloc-cache-kallsyms-lookup-20261213.txt`.

## Factory Image branch

At `0xffffff80082ac58c`, the Image forms the page-relative table address; at
`0xffffff80082ac594` it loads the pointer stored at
`0xffffff8009b90290` into argument `x0`. KALLSYMS identifies
`kmalloc_caches` at `0xffffff8009b90248`, so the loaded slot is exactly
`kmalloc_caches + 0x48`, or 9 eight-byte entries from the table base. The
following instructions pass flags `0x6080c0` and size `0x1c0` to
`kmem_cache_alloc_trace` at `0xffffff80083ecddc`; KALLSYMS confirms that
callee identity.

The already reviewed source caller is active `alloc_desc()` at
`kernel/irq/irqdesc.c:386–395`, which requests
`kzalloc_node(sizeof(*desc), GFP_KERNEL, node)`. The Image has a 0x1c0-byte
descriptor request. With the captured stock config's
`# CONFIG_NUMA is not set`, active `include/linux/slab.h:380–401,543–557,713–722`
inlines the node form to the ordinary kmalloc cache and trace allocation path.
The factory's absent node argument and direct `kmem_cache_alloc_trace`
call agree with that active branch.

For `size = 0x1c0` (448 bytes), active `kmalloc_index()` at
`include/linux/slab.h:314–343` selects index 9 (`size <= 512`); active
`mm/slab_common.c:1087–1094` identifies `kmalloc_info[9]` as `kmalloc-512`.
The resulting table address `base + 9 * sizeof(pointer)` is `+0x48`, exactly
the factory slot loaded at `0xffffff8009b90290`. Active GFP definitions give
`GFP_KERNEL | __GFP_ZERO = 0x6080c0` for this tree, matching the Image's flags.

## Result and limits

The factory-selected `kmalloc_caches[9]` slot, descriptor size, zeroing GFP
flags, and allocator wrapper match active `alloc_desc()` / kmalloc source at
bounded semantic scope. This confirms that the GIC sparse-IRQ descriptor
consumer reaches the `kmalloc-512` class at the slab API boundary. No source
discrepancy or patch was found.

The slot's runtime pointer/cache geometry, whether the object comes from an
existing slab or causes `new_slab()`, the resulting page order, and allocation
success remain unknown. The captured config is provenance evidence, not a
cryptographic binding to the Image; the direct Image call/slot/flags/size are
independent factory evidence. This review does not close row 845. Static only;
no build, test, generated config, device action, boot or flash.
