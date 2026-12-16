# Factory page-cache/LRU release helper — Image/source review (2026-12-13)

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The helper is Ghidra auto-named `FUN_ffffff80083a70e8` at
`0xffffff80083a70e8`; the body ends at `0xffffff80083a729b`. No exact local
KALLSYMS name is established in the retained lookup. `__put_page()` calls it
at `0xffffff80083a4280` and `0xffffff80083a4294`; `release_pages()` also calls
the same body.

One Ghidra 12.2 read-only/no-analysis export recorded 109 instructions and six
entry references. JSON SHA-256:
`ae7d527080dcab0e82a849b06ac05280db21ea77ffb61f6bceee6eee0452361b`.
Adjacent `.s`, `.c`, and `.tsv` sidecars retain raw instructions, pseudocode
and xrefs; the xref set is Ghidra ReferenceManager's recorded references.

## Checked branch

The body normalizes a tail page to its compound head before testing PageLRU.
If the head is on LRU, it derives the zone/pgdat and lruvec, takes the zone
LRU lock, clears PageLRU, removes the page from its LRU list using the page's
LRU classification, then unlocks. On both LRU and non-LRU paths it clears
PageWaiters, uncharges the page from memcg, and clears the active page flag
before returning. This is static control flow; it does not establish that
the selected BL8000 page is on LRU or charged to a particular cgroup.

## Active-source comparison and limits

Active `mm/swap.c` SHA-256:
`b6e7ff46e91d8fcd553f22ad4ff95a5da0ab8d7ce8bac215993045312e5e2f85`.
The sequence matches static `__page_cache_release()` at `mm/swap.c:53–75`:
conditional PageLRU lock/removal, waiter clear, then memcg uncharge. Helper
internals (`zone_lru_lock`, lruvec selection/list operations and memcg
uncharge) are not claimed as closed by this report. The exact local symbol
name remains behavior-mapped rather than KALLSYMS-proven. No discrepancy or
source patch was found. No build, test, config generation, device access, boot
or flash was performed.
