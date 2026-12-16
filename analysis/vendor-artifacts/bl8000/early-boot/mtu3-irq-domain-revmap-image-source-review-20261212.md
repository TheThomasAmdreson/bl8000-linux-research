# MTU3 GIC root-domain mapping insertion — 2026-12-12

## Evidence and scope

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
This continues the retained raw instructions/pseudocode for factory
`__irq_domain_alloc_irqs()` at `0xffffff80082b70c4` in
`irq-domain-alloc-irqs-image-export-20261212.json`; no additional Ghidra
export was needed. The GICv3 root-domain initialization at
`0xffffff8009c22d40` passes zero linear-map size to the domain-add path, and
the selected FDT specifier has hwirq 160. Active source compared:
`kernel/irq/irqdomain.c` and `drivers/irqchip/irq-gic-v3.c`.

## Checked success branch

After the selected GIC `.alloc` callback succeeds, the Image loops over the
allocated `irq_data` chain. For each data node it increments that domain's
mapcount and inserts the hwirq mapping. The Image checks the domain's linear
reverse-map size; when the hwirq is outside that range it locks the radix
tree, inserts the `(hwirq, irq_data)` entry, then unlocks. It assigns a
previously unset domain name from `irq_data.chip->name` and clears
`IRQ_NOREQUEST` before returning the virq.

For the selected GIC tree domain, the linear size is zero, so the static
INTID-160 branch uses radix-tree mapping. This matches active
`irq_domain_insert_irq()` / `irq_domain_set_mapping()` in `kernel/irq/irqdomain.c`.
The root-domain initialization and GIC `irq_data` setup match the preceding
reports. No confirmed source discrepancy or patch was found.

## Limits

This closes the Image/source main CFG for fresh hierarchical mapping through
mapping insertion at bounded semantic scope. It does not show whether the
runtime chose a fresh or existing mapping, whether memory allocation and the
radix insertion succeeded, which Linux virq was selected, or whether the
interrupt was delivered. Nested radix-tree, allocator and locking primitives
are not individually byte-compared. No #103/pstore inference, build, test,
config generation, device access, boot, or flash occurred.

Next: return to the remaining USB/T-PHY and boot-handoff checklist items;
this IRQ mapping chain's static control flow is source-closed at the stated
scope.

## Nested insert helper follow-up — 2026-12-12

The previously open radix insertion primitive was exported and compared in
`radix-tree-insert-image-source-review-20261212.md`. Image
`__radix_tree_insert()` at `0xffffff800922fa50` matches active source for
order-zero wrapper arguments, tree-create return handling, occupied/empty
slot branches, node counters, tag assertions and success/error return. A
second focused review, `radix-tree-create-extend-image-source-review-20261212.md`,
then checked `__radix_tree_create()` at `0xffffff800922f640` and
`radix_tree_extend()` at `0xffffff800922f864`, including inlined radix-node
allocation branches and `-ENOMEM` unwinds. These radix-tree control flows now
match active source at bounded scope up to generic `kmem_cache_alloc()`.
Runtime allocation success remains unproven.


## SLUB allocation continuation — 2026-12-12

Factory `kmem_cache_alloc()` and `___slab_alloc()` were exported from the retained Ghidra project and compared with active `mm/slub.c`; report `radix-slab-allocator-image-source-review-20261212.md`. Their per-CPU allocation fast path, slowpath selection, freelist/page/node checks, partial-slab paths and null/error handling match at bounded semantic scope through `new_slab_objects()` / `new_slab()`. No confirmed source discrepancy or patch. Slab creation/page allocation internals and runtime allocation state remain open.

The same continuation exported factory `new_slab()` at `0xffffff80083f0ed0` (295 instructions, 3 refs). Its validation/fallback and slab setup match active `mm/slub.c` through the call to `__alloc_pages_nodemask()`. That generic page allocator is now the next unchecked edge; no runtime allocation outcome is inferred.

The next API, `__alloc_pages_nodemask()` at `0xffffff800839815c`, now has a focused partial review in `page-alloc-nodemask-entry-image-source-review-20261212.md`: `MAX_ORDER` guard, `gfp_allowed_mask`, first freelist call and null-to-fallback edge match active source. The rest of page allocation remains open.
