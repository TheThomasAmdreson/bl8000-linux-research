# Factory `map_pages()` — Image/source review (2026-12-13)

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `map_pages` to VA `0xffffff80083c5cf8`, Image
offset `0x345cf8`. The saved Ghidra 12.2 project has a Function object at this
entry; one read-only/no-analysis pass exported pseudocode and raw instructions
to `map-pages-stock-export-20261213.txt` (SHA-256
`993948569a54aca1c11f5bed9ea44a18741fdf39779974de7fdd61e6da233926`) and
incoming references to `map-pages-stock-xrefs-20261213.tsv` (SHA-256
`6a25914d6b4be7f2e24309cb0f1767a234d39999ca8d8eb6dca52e00c48222ce`).
Ghidra reports three call references: two in `isolate_freepages_range()` and
one from the `compaction_alloc()` body, plus one data reference with no
containing function. KALLSYMS confirms `isolate_freepages_range` at
`0xffffff80083c5638` and `compaction_alloc` at `0xffffff80083c85b8`.

## Compared behavior

Compared the complete factory function body (`0xffffff80083c5cf8` through
`0xffffff80083c5e37`) with active
`sources/linux-4.19.191-stock-reconstruction/mm/compaction.c:68–87`,
`mm/page_alloc.c:1986–1997` and `2922–2933`, and the `list_del`/`list_add`
implementations in `include/linux/list.h:32–125`.

The factory reads the allocation order from `page_private`, removes each
compound allocation from the isolated list, clears the private order, marks
the head page referenced, invokes `split_page()` only for nonzero order, then
adds each constituent page to a temporary list and splices that list back into
the caller's list. This matches active `map_pages()` and its
`post_alloc_hook(page, order, __GFP_MOVABLE)` call at bounded semantic scope.
The factory instruction sequence for list validation/poisoning also matches
`list_del()` and `list_add()` with the captured config's `CONFIG_DEBUG_LIST=y`.

For `post_alloc_hook()`, the captured stock config
`diagnostics/android-stock-boot-20261130/kernel-config.txt` (SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`)
disables `CONFIG_DEBUG_PAGEALLOC`, `CONFIG_KASAN`, `CONFIG_PAGE_POISONING`,
`CONFIG_PAGE_OWNER`, `CONFIG_INIT_ON_ALLOC_DEFAULT_ON`, and
`CONFIG_INIT_ON_FREE_DEFAULT_ON`. Active source consequently compiles those
hook bodies/branches away for this config; `arch_alloc_page()` is the empty
generic inline. The remaining factory stores correspond to
`set_page_private(page, 0)` and `set_page_refcounted(page)`, followed by the
separate `split_page()` call. No config-dependent difference was found in the
selected map-pages path.

## Disposition and limits

The complete `map_pages()` body matches active source for the captured config;
no discrepancy or source patch is warranted. This closes only the list
normalization/split helper itself. It does not close `split_page()` internals,
the strict-CMA caller branch, callback runtime results, allocator outcomes, or
other compaction/page-migration paths. The stock config is the captured
2026-11-30 configuration; this report does not claim cryptographic identity
between that config and every historical candidate boot. Static only; no
config generation, build, test, or device operation.
