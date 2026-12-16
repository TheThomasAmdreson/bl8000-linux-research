# Factory radix-tree create/extend path — Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Active source: `lib/radix-tree.c:378–432,620–653,811–860`, SHA-256
`59ff26dd544b3f59574178be724ee3ca8f92fe52e1d48bf0394765e181a9a30d`.

## Evidence

The saved `__radix_tree_insert()` export at VA `0xffffff800922fa50` calls
`__radix_tree_create()` at VA `0xffffff800922f640`. That body calls
`radix_tree_extend()` at VA `0xffffff800922f864`; direct factory KALLSYMS
resolves the target names. Reused the retained Ghidra 12.2 project in
read-only/no-analysis mode for only these two missing functions, with no
Image re-import or full analysis.

* `__radix_tree_create()` at VA `0xffffff800922f640`: 137 instructions,
  4 incoming references. JSON SHA-256
  `f17d14635b8bdb9a820e2eb04e571bb3d244047d12e8800c976308079f3859a4`.
* `radix_tree_extend()` at VA `0xffffff800922f864`: 123 instructions,
  3 incoming references. JSON SHA-256
  `c407760ffd4c55aa0054e152bb82523597bb0ac15ac0bcbc7990dc74e80a3d44`.

Both JSON exports have companion raw listing, pseudocode and xrefs TSV files
beside this report.

## Checked control flow

`__radix_tree_create()` matches the source wrapper: load root/range state,
compute `max = index | ((1 << order) - 1)`, extend only when `max` exceeds the
current root capacity, propagate extension errors, descend by six-bit radix
indices, allocate missing child nodes, link them into the tree, and return the
resolved node/slot. A null node allocation returns `-ENOMEM`.

`radix_tree_extend()` matches active source's height calculation and root
growth loop. It computes the necessary `maxshift`; the empty non-IDR root
branch skips root wrapping and returns the new shift. When an existing root
entry or IDR free-tag state requires wrapping, it allocates nodes, propagates
root tags or exceptional-entry state, updates parent/slot-zero/root pointers,
and increments shift. Allocation failure returns `-ENOMEM`.

The inlined `radix_tree_node_alloc()` path matches active source's
`kmem_cache_alloc()` selection, GFP_NOWARN/cache-first attempt for the
nonblocking non-interrupt case, per-CPU preload fallback, `-ENOMEM` result,
internal-entry assertion, and node-field initialization. The actual slab
allocator internals are a separate generic subsystem edge and are not claimed
closed here.

For `__radix_tree_create()` called by `__radix_tree_insert()`, the arguments
come from `radix_tree_insert(root, hwirq, irq_data)`: order zero, index equal
to the hardware IRQ, and the `irq_data` entry. The MTU3 path reaches this only
after the caller chooses fresh hierarchical insertion and the GIC domain's
radix reverse map (`revmap_size == 0`). Whether the root is empty at that
runtime moment is not inferred here; the Image covers both empty and existing
root branches.

## Result and limits

The create, extend and inlined radix-node setup control flows match active
source at bounded semantic scope. No source discrepancy or patch was found.
This closes the prior open radix-tree helper body for the IRQ reverse-map
chain, up to the generic `kmem_cache_alloc()` implementation. It does not
prove which root-state branch ran, whether memory allocation succeeded, the
selected virq, or interrupt delivery. No build, test, config generation,
device action, boot, or flash was performed.
