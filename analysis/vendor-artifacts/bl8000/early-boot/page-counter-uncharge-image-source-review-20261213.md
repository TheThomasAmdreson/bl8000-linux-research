# Factory page-counter hierarchical uncharge — Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Ghidra auto-named body `FUN_ffffff80083f4c50`, range
  `0xffffff80083f4c50..0xffffff80083f4c87` (14 instructions); exact KALLSYMS
  identity is not established by retained exports.
- Saved-program Ghidra 12.2 export used `-readOnly -noanalysis` without Image
  re-import or program mutation. Evidence:
  `page-counter-uncharge-ghidra-evidence-20261213.json`, SHA-256 recorded in
  the address index.
- Active `mm/page_counter.c` SHA-256:
  `f247f14149092899b06ed6ea69a222e02cc5ea879cc1b1585bad6bf744a31395`.

## Checked branch

At `0xffffff80083fa530`, factory `uncharge_batch()` calls this function with
the memory counter at `memcg + 0x118` and the computed total
`nr_anon + nr_file + nr_kmem`. The same function is called for conditional
memsw and kmem counters at `0xffffff80083fa55c` and `0xffffff80083fa7d4`.

The body returns for a null counter; otherwise it loops from the current
counter, calls `0xffffff80083f48c4` with `(counter, nr_pages)`, advances through
the parent pointer at counter offset `+0x20`, and repeats until null. This
matches active `page_counter_uncharge()` at `mm/page_counter.c:155–161`,
including null termination and hierarchical parent traversal. The child
`page_counter_cancel()` body at `0xffffff80083f48c4` is not covered by this
wrapper review.

Ghidra records 18 incoming references: 17 direct calls and one data
reference; computed or unrecorded references are not excluded. The behavior
mapping is supported by the exact counter/amount caller arguments and parent
loop, not by an asserted KALLSYMS identity.

## Disposition and limits

No discrepancy or source patch was found for this wrapper. Its child atomic
counter update/watermark behavior remains open for separate Image/source
review, as do the other nested memcg accounting and allocator/reclaim paths.
Static only; no config generation, build, test, device operation, boot or flash
was performed.
