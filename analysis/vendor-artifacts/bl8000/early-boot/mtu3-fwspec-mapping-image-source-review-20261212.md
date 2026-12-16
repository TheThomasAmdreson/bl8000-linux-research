# MTU3 fwspec mapping core — 2026-12-12

## Artifact identity and export

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Read-only Ghidra 12.2 DEV export from the existing project using
`-readOnly -noanalysis` (no Image re-import, auto-analysis or project write):

- `irq_create_fwspec_mapping` at VA `0xffffff80082b62a8`, three body ranges,
  288 instructions, 4 incoming entry refs, pseudocode present.
- JSON export SHA-256:
  `e989dafb439c05b18b6e0e08dc259b0b8d6e5ea87cd7038ed0ec04f59986051c`.
- Active source: `sources/linux-4.19.191-stock-reconstruction/kernel/irq/irqdomain.c`,
  SHA-256 `4bad585d8755de0649a91ee01661a0720b7ae4821db27f631b3ff3de3ccbfb7b`.

Saved evidence: `irq-create-fwspec-mapping-image-export-20261212.json`,
`irq-create-fwspec-mapping-stock-disassembly-20261212.s`,
`irq-create-fwspec-mapping-stock-pseudocode-20261212.c`.

## Checked Image control flow vs active source

The wrapper conversion and selected root-domain lookup are documented in
`mtu3-of-irq-domain-selection-image-source-review-20261212.md`. This body
continues that path:

1. If a fwnode exists, search `DOMAIN_BUS_WIRED`, then `DOMAIN_BUS_ANY`; with
   no fwnode use the default domain. Missing domain returns zero after the
   warning path.
2. Translate via `.translate` when present; otherwise try `.xlate`; with
   neither, use `param[0]` as hwirq. For the selected GICv3 root domain,
   `.translate` is selected, and the previous review establishes MTU3's
   `<0 0x80 4>` specifier as SPI INTID 160, trigger type 4.
3. Warn and mask any type bits outside `IRQ_TYPE_SENSE_MASK`.
4. Search for an existing hwirq mapping. Reuse it if type is unspecified or
   equal; if the stored type is unset, set it and return; if the nonzero types
   conflict, warn and return zero.
5. If no mapping exists, select hierarchy allocation or legacy mapping
   according to the domain flag. On the hierarchy path the Image calls
   `0xffffff80082b70c4`; the next direct callee/body remains to be mapped.
6. Resolve `irq_data` for the resulting virq; if absent, dispose/free the
   mapping according to hierarchy mode. Otherwise store the trigger type and
   return the virq.

These branches match active `irq_create_fwspec_mapping()` in
`kernel/irq/irqdomain.c` at bounded source-semantic scope. No confirmed
Image/source discrepancy or source patch was found.

## Boundary and next evidence

Factory FDT and Image establish the static input and selected root-domain
route; this does not establish a runtime virq or successful allocation. The
hierarchy allocation function at `0xffffff80082b70c4` and its selected GIC
success/insertion branch are now reviewed in
`mtu3-irq-domain-alloc-irqs-image-source-review-20261212.md` and
`mtu3-irq-domain-revmap-image-source-review-20261212.md`. Main CFG paths
through descriptor allocation, GIC `.alloc`, mapcount/revmap insertion,
rollback and trigger storage match active source at bounded scope. Nested
memory/radix primitives and runtime allocation result remain unknown. Do not
infer runtime allocation, descriptor state, or IRQ delivery. No #103/pstore
claim was used. No build, test, config generation, device access, boot, or
flash occurred.
