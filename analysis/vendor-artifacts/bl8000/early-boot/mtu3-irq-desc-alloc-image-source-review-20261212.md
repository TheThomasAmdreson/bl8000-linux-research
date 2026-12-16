# MTU3 generic IRQ descriptor allocation — 2026-12-12

## Artifact identity

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Read-only Ghidra 12.2 DEV export from the saved project using
`-readOnly -noanalysis`: body at VA `0xffffff800923bbe4`, one contiguous
range, 156 instructions, 12 incoming entry refs, pseudocode present. Ghidra
left the entry unnamed; its arguments, call from the factory hierarchical
allocator, and body correspond to active `__irq_alloc_descs()` in
`kernel/irq/irqdesc.c`.

JSON export SHA-256:
`146bc88ba688a62ed62694b04afe404275c35406d540d991507afacc9dee2290`.
Artifacts: `irq-alloc-descs-image-export-20261212.json`,
`irq-alloc-descs-stock-disassembly-20261212.s`,
`irq-alloc-descs-stock-pseudocode-20261212.c`.

## Checked branch and source comparison

For fresh virq allocation from the MTU3 hierarchy path, the inline
`irq_domain_alloc_descs()` logic reaches this helper with a negative requested
IRQ, one descriptor, NUMA node from the caller, no module owner for this
built-in path, and optional affinity. The Image body:

1. rejects zero count;
2. for a dynamic IRQ, applies `arch_dynirq_lower_bound(from)`; for a fixed IRQ,
   rejects `from > irq` and searches from that IRQ;
3. takes the sparse IRQ lock, searches the allocation bitmap for a contiguous
   free range, rejects a fixed allocation that did not land exactly at the
   requested base, and expands the IRQ limit when required;
4. calls the descriptor initialization helper for the selected range and
   releases the lock on the return path.

The checked branches match active `__irq_alloc_descs()` in
`kernel/irq/irqdesc.c`; no Image/source discrepancy or source patch was found.
For this specific MTU3 request the static caller inputs make `count=1` and
`from` begin at the domain wrapper's lower bound, but bitmap availability,
chosen virq and allocation success remain runtime facts and are not asserted.

## Limits and next step

The called descriptor initializer at `0xffffff80082ac578` is now reviewed in
`mtu3-irq-alloc-descs-impl-image-source-review-20261212.md` against active
`alloc_desc()` using the captured stock config to select sparse-IRQ branches.
Its allocation/init path matches at bounded scope. Next compare the
inlined mapping insertion and reverse-map work already present in
`__irq_domain_alloc_irqs()` to active `irq_domain_insert_irq()` /
`irq_domain_set_mapping()` if not previously closed. This report does not
prove a runtime descriptor, virq, or delivered IRQ. Static only; no
#103/pstore inference, build, test, config generation, device access, boot,
or flash.
