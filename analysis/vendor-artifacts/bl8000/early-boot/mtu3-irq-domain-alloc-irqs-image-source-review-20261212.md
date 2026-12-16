# MTU3 generic hierarchical IRQ allocation — 2026-12-12

## Artifact identity and function identification

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Read-only Ghidra 12.2 DEV export from the existing project using
`-readOnly -noanalysis`: function at VA `0xffffff80082b70c4`, two body ranges,
231 instructions, 4 incoming entry refs, pseudocode present. Ghidra left it
unnamed (`FUN_...`); its seven-argument ABI, call from the hierarchy branch
of `irq_create_fwspec_mapping()` and control flow identify it as
`__irq_domain_alloc_irqs()` in active `kernel/irq/irqdomain.c`.

Export JSON SHA-256:
`e7d74592544b9e47c3c27f0fd23801869565c6d53d84d2ce44db71d594f85688`.
Artifacts: `irq-domain-alloc-irqs-image-export-20261212.json`,
`irq-domain-alloc-irqs-stock-disassembly-20261212.s`,
`irq-domain-alloc-irqs-stock-pseudocode-20261212.c`.

## Checked allocation and rollback path

The factory body and active `__irq_domain_alloc_irqs()` agree at bounded
source-semantic scope:

1. A null domain falls back to the default domain and errors if none exists.
2. Unless a caller requested reuse of a preallocated descriptor range, it
   obtains virq descriptors and returns the allocation error on failure.
3. It allocates per-virq irq_data for the hierarchy, initializes the
   domain-parent chain, and unwinds descriptors if that allocation fails.
4. Under `irq_domain_mutex`, it calls the selected domain ops `.alloc` with
   `(domain, virq, nr_irqs, arg)`. For MTU3 this resolves to the already
   reviewed GIC `gic_irq_domain_alloc` callback at
   `0xffffff80080ba9a8`.
5. On callback success it inserts each hierarchy mapping into the reverse-map
   structures, unlocks, and returns the virq. On callback failure it unlocks,
   frees irq_data and descriptors, and returns the negative error.

This closes the generic hierarchy allocator's main allocation/success/error
branches against active source. It does not show whether any branch succeeded
on a phone boot and does not compare the lower descriptor allocator, irq_data
allocator, revmap helpers, or every called memory/locking helper.

## Limits and next step

For the MTU3 SPI path, `irq_create_fwspec_mapping()` selects the GIC root
domain, translates the three-argument specifier, and on a fresh mapping
reaches this generic allocator and the GIC alloc/map callback. Existing-map
reuse is also part of the Image/source control flow; runtime selection between
reuse and fresh allocation is unknown. No source discrepancy or patch was
found. Exact Linux virq, descriptor allocation success, chip pointer at
runtime, and IRQ delivery remain unknown.

The descriptor allocator at `0xffffff800923bbe4`, sparse descriptor
initializer at `0xffffff80082ac578`, and successful mapping insertion/revmap
branch are now reviewed in `mtu3-irq-desc-alloc-image-source-review-20261212.md`,
`mtu3-irq-alloc-descs-impl-image-source-review-20261212.md`, and
`mtu3-irq-domain-revmap-image-source-review-20261212.md`. Their bounded
control flow matches active source under the captured stock config. The
fresh GIC root mapping path is source-closed at main-CFG semantic scope;
nested memory/radix helpers and runtime allocation result remain outside that
closure. No #103/pstore inference, build, test, config generation, device
access, boot, or flash.
