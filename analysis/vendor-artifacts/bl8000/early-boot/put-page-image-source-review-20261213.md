# Factory `__put_page()` — Image/source review (2026-12-13)

## Identity and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Exact KALLSYMS identity: `__put_page` at `0xffffff80083a425c`; selected
`drop_buffers()` call is at `0xffffff8008457700`, reached only after the
factory page-reference decrement at `0xffffff80084576ec` returns zero.

One Ghidra 12.2 read-only/no-analysis function export recorded 39 instructions
and 606 entry references. Export JSON SHA-256:
`28f16132ce6425b93817e99edf5ddf0d4177d9e39b67430a0bcd294b8042db9a`.
Adjacent `.s`, `.c`, and `.tsv` sidecars retain raw instructions, pseudocode,
and the ReferenceManager result. The selected compound-page destructor table
was separately exported read-only at `0xffffff8009a18f50`, length 32 bytes;
its evidence SHA-256 is
`8ab7a4aa3e6663da0e071b7f6eed682a3a02616a02fe50630eb2ddd7648ec49c`.
The nonzero second slot points to CFI stub `0xffffff8009262ed8`; a focused
read-only range export shows its branch to `free_compound_page` at
`0xffffff80083964e8`. This target's exact KALLSYMS identity is retained in
`isolate-free-page-kallsyms-lookup-20261213.txt`. Stub listing SHA-256:
`340f67629ec390b04294c1dbe49b00db1fdb6e165e25f4e2ea896e30b92f664e`.

## Checked branch and source comparison

The caller supplies the page whose refcount decrement reached zero. Factory
`__put_page()` checks the compound/tail-page state. For the ordinary-page
branch it calls the page-cache/LRU release helper and then
`free_unref_page()` at `0xffffff80083974dc`. For the compound branch it performs
the page-cache release helper, loads the destructor pointer from the table at
`0xffffff8009a18f50 + page[1].compound_dtor * 8`, validates the indirect call
through the CFI gate, then invokes that destructor. These routes match active
`mm/swap.c:77–115` and the `get_compound_page_dtor()` accessor in
`include/linux/mm.h:681–708` at bounded control-flow scope.

The captured config text has `CONFIG_TRANSPARENT_HUGEPAGE` and
`CONFIG_HUGETLBFS` disabled and no `CONFIG_ZONE_DEVICE` assignment. Those
settings would remove corresponding table entries/device-page handling if
they are the config used for this Image; that provenance is not cryptographically
bound to the loaded factory kernel. The first 16 table bytes therefore match
the active two-entry `compound_page_dtors[]` initializer (`NULL`,
`free_compound_page`) under the captured config. The table boundary at 16 bytes
is inferred from this config/source correspondence, not directly marked in
Ghidra. Do not infer a runtime page type or destructor execution.

No source discrepancy or patch was found in the checked dispatch. Deeper
cache-release internals and runtime page state remain open. No build, test,
config generation, device access, boot or flash was performed.
