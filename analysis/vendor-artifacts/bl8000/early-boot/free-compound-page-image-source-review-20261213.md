# Factory `free_compound_page()` — Image/source review (2026-12-13)

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS identifies `free_compound_page` at
`0xffffff80083964e8`; the compound-dtor CFI stub at
`0xffffff8009262ed8` branches directly to that address. The body spans
`0xffffff80083964e8..0xffffff800839650f` and was exported once from the saved
Ghidra 12.2 project with `-readOnly -noanalysis`: 10 instructions and two
recorded entry references.

The JSON export SHA-256 is
`6fd384ddee3bdb45760c0b3673978a776ce2e9b82629e5ec0894982e5f7c34a9`.
Raw `.s`, pseudocode `.c` and xrefs `.tsv` sidecars are retained adjacent and
address-indexed. Xref coverage is Ghidra's recorded entry references only.

## Checked branch and source comparison

The factory body tests the compound-head flag, supplies order zero when it is
clear, otherwise reads the compound order from the first tail-page metadata,
then calls `__free_pages_ok(page, order)` at `0xffffff80083966a0`.
This matches active `free_compound_page()` at `mm/page_alloc.c:639–642` and
`compound_order()` at `include/linux/mm.h:713–718`. The downstream
`__free_pages_ok()` and order-sensitive preparation/free path were already
compared against the factory Image in
`free-pages-ok-higher-order-image-source-review-20261212.md` and the adjacent
order-zero review; this report closes only the destructor-to-free dispatch.

No source discrepancy or patch was found. Runtime compound-page state/order,
and the complete behavior of all destructor-table entries remain outside this
edge. No build, test, config generation, device access, boot or flash was
performed.
