# MTU3 sparse IRQ descriptor initialization — 2026-12-12

## Artifact identity and factory config

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Read-only Ghidra 12.2 DEV export from the saved project using
`-readOnly -noanalysis`: body at VA `0xffffff80082ac578`, one contiguous
range, 100 instructions, 3 incoming entry refs, pseudocode present. Ghidra
left the function unnamed. Its call from `__irq_alloc_descs()` and compiled
operations correspond to active `alloc_desc()` in `kernel/irq/irqdesc.c`.

Export JSON SHA-256:
`5d11c86477f909a664e45ebf856851622bd76bdc88ee78a7703e4119b7ba2ce7`.
Factory config evidence is the stock-boot capture
`diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
It identifies Linux/arm64 4.19.191 and has `CONFIG_SPARSE_IRQ=y`,
`CONFIG_SMP=y`, `CONFIG_GENERIC_IRQ_EFFECTIVE_AFF_MASK=y`, with `CONFIG_NUMA`
unset. `CPUMASK_OFFSTACK` and `GENERIC_PENDING_IRQ` are also unset there, so
the relevant source branches do not allocate off-stack masks or a pending
mask for this descriptor.

Artifacts: `irq-alloc-descs-impl-image-export-20261212.json`,
`irq-alloc-descs-impl-stock-disassembly-20261212.s`,
`irq-alloc-descs-impl-stock-pseudocode-20261212.c`.

## Checked allocation/init path vs active source

The Image's `alloc_desc()` body matches the active sparse-IRQ source at
bounded semantic scope:

- allocate a zeroed descriptor object; the Image requests 0x1c0 bytes;
- allocate per-CPU IRQ statistics and release the descriptor if that
  allocation fails;
- initialize request mutex and IRQ-data/common fields, status/handler/depth
  defaults, owner, and per-CPU counter storage;
- initialize the descriptor's kobject and return it to `alloc_descs()`.

With `CONFIG_NUMA` disabled, the source's node field assignments compile out;
with CPUMASK_OFFSTACK and GENERIC_PENDING_IRQ disabled, `alloc_masks()` has no
dynamic mask allocation and pending-mask setup is absent. The observed
per-CPU storage and initialization branches are consistent with this config
and active `alloc_desc()` / `desc_set_defaults()`.

No source mismatch was confirmed and no patch is warranted. This is a
control-flow/field-semantic comparison; it does not claim compiled-object
byte parity or successful descriptor allocation at runtime.

## Limits and next step

The generic IRQ-domain allocator has no parent on the selected GIC root tree
(`gic_data.domain` is created with `irq_domain_create_tree()`), so its
`irq_data` chain contains only the descriptor-embedded root entry on this
path. The Image still conditionally loops parent domains in its generic
allocation body; with this selected root, that loop has no parent iteration.
Actual chosen virq, allocator success, object address, and later IRQ delivery
are unknown.

Next: inspect saved Image code for the mapping insertion/reverse-map branch
and compare to `irq_domain_insert_irq()` / `irq_domain_set_mapping()` if its
current export does not already close those inlined operations. No
#103/pstore inference, build, test, config generation, device access, boot, or
flash occurred.
