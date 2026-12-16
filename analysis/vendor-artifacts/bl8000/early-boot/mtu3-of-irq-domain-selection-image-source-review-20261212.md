# MTU3 OF interrupt to factory GIC domain selection — 2026-12-12

## Artifact identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Saved read-only export: `mtu3-of-irq-domain-selection-image-export-20261212.txt`.
Reviewed symbols/addresses:

- `irq_find_matching_fwspec` body `0xffffff80082b5788` (raw instructions,
  pseudocode, 18 incoming Ghidra refs in the retained export).
- `irq_create_of_mapping` wrapper `0xffffff80082b6a0c` (raw instructions,
  pseudocode, 8 incoming refs).
- `gic_irq_domain_select` body `0xffffff80080b9c94` (raw instructions,
  pseudocode, 2 incoming refs).
- Selected root GICv3 ops table `0xffffff80099d5600`; its `.select` CFI
  thunk at `0xffffff800924f574` resolves to `gic_irq_domain_select`.

The authenticated factory FDT's MTU3 interrupt tuple is `<0 0x80 4>` with
three arguments, as recorded in `platform-of-irq-resolution-review-20261202.md`.
Existing factory init evidence identifies the root GICv3 domain and the
selected ops table; this is static registration/dataflow evidence, not proof
of runtime domain registration.

## Checked control flow and active source

`irq_create_of_mapping()` copies the OF node's fwnode, argument count and
argument words into a local `irq_fwspec`, then calls the fwspec mapping core.
This matches active `kernel/irq/irqdomain.c::of_phandle_args_to_fwspec()` and
`irq_create_of_mapping()`.

The retained Image `irq_find_matching_fwspec()` listing walks the domain list
under `irq_domain_mutex`. For a domain with `.select` and a nonzero parameter
count it invokes `.select`; otherwise it follows `.match`, or the fwnode and
bus-token equality fallback. It stops at the first positive selector/match,
unlocks, and returns that domain. Those main-CFG branches match active
`kernel/irq/irqdomain.c::irq_find_matching_fwspec()`.

The selected factory GIC selector first requires `fwspec->fwnode ==
d->fwnode`. Non-OF exact-fwnode candidates match directly. For OF input, only
a four-or-more-argument PPI (`param[0] == 1`) with nonzero partition argument
uses the partition domain; other OF specifiers select `gic_data.domain`.
MTU3 has three arguments and SPI type `param[0] == 0`, so its candidate path
selects the root GIC domain. This matches active
`drivers/irqchip/irq-gic-v3.c::gic_irq_domain_select()` and the ops-table
initializer.

**Bounded result:** OF argument conversion, list search and selected GIC root
domain choice agree with active source. No source discrepancy or patch was
found.

## Still open on the same mapping chain

The next internal callee, factory `irq_create_fwspec_mapping()` at
`0xffffff80082b62a8`, has no saved body/xref export in the retained file.
That helper decides domain fallback, translation, virq allocation/reuse,
hierarchy allocation and trigger setup. Therefore this review does not prove
a Linux virq, successful GIC map, descriptor/chip contents at runtime, or
MTU3 probe success. Next read-only evidence request should target that one
function (instructions, pseudocode and direct xrefs) from the existing
Ghidra project; do not re-export already retained functions. No pstore or
#103 observation was used. No build, test, config generation, device access,
boot, or flash occurred.

## Correction — `irq_create_fwspec_mapping()` export exists

The preceding “Still open” paragraph is historical and superseded. The
factory body at `0xffffff80082b62a8` has a saved 288-instruction raw listing,
pseudocode and xref evidence in
`irq-create-fwspec-mapping-stock-disassembly-20261212.s`,
`irq-create-fwspec-mapping-stock-pseudocode-20261212.c`, and
`irq-create-fwspec-mapping-image-export-20261212.json`. Its existing-vs-fresh
mapping, translation, hierarchy/legacy choice, trigger-type, and cleanup
branches were compared with active `kernel/irq/irqdomain.c` in
`mtu3-fwspec-mapping-image-source-review-20261212.md`. The selected GIC
hierarchy allocator and radix insertion continuations are covered by
`mtu3-irq-domain-alloc-irqs-image-source-review-20261212.md` and
`mtu3-irq-domain-revmap-image-source-review-20261212.md`. No new Ghidra export
is needed for this edge. Static mapping control flow is closed at the stated
source-semantic scope; Linux virq/runtime allocation and compiled-object
parity remain unproven.
