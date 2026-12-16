# Factory compaction migration callbacks — Image/source review (2026-12-12)

## Factory identities and callback routing

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved Ghidra project has no Function object at the factory KALLSYMS entry
`compaction_alloc` `0xffffff80083c85b8` (Image offset `0x3485b8`), so the
read-only range exporter retained every instruction from that entry through
the byte before `compaction_free` at `0xffffff80083c8858`. Its raw range file
SHA-256 is
`9d5342853d8ce4f826eea20c0eb1e4fb4bbb29c598231dc8bf932d7e0a490c5b`.
`compaction_free` has a normal Ghidra function object; combined pseudocode/raw
export SHA-256 `f65286054040b4499148285ee608679a0203e192a01c9d439ee6d566761773c7`.

Factory callback descriptor/thunk inspection, SHA-256
`1f138c19769f349228df888cf0b310e9b96f34c9e3359811fc7e94da48f7c6fc`, proves
the `migrate_pages()` callback slots branch as follows:

| Callback | CFI entry | Factory body | Factory source mapping |
|---|---:|---:|---|
| get-new-page | `0xffffff8009258b10` | `0xffffff80083c85b8` | `compaction_alloc(struct page *, unsigned long)` |
| put-new-page | `0xffffff8009251a80` | `0xffffff80083c8858` | `compaction_free(struct page *, unsigned long)` |

The slots are supplied by the factory `compact_zone()` call to
`migrate_pages()` at `0xffffff80083c805c`; the function checks the free-callback
descriptor before invoking it. KALLSYMS confirms both body names. Incoming
xrefs for both bodies are retained in `compaction-alloc-stock-xrefs-20261212.tsv`
(SHA-256 `91ed1d62948dbc6d77191c0753b9a6e3278faa30e26f475679fe226665fef9ed`)
and `compaction-free-stock-xrefs-20261212.tsv` (SHA-256
`d32ea362e691c77a8004a6cbabc0f42fb9c641b0b6238ef10bd7ce0da0801b7b`).

## Compared behavior

Compared the factory `compaction_alloc` instruction range and
`compaction_free` pseudocode/raw listing against active `mm/compaction.c`
lines 1168–1207, `isolate_freepages()` at 1078–1164, and
`struct compact_control` in `mm/internal.h:183–207`.

* `compaction_alloc` ignores the migrate-page value and uses the callback data
  as `cc`. If `cc->freepages` is nonempty, it removes the first page and
  decrements `cc->nr_freepages`. If empty and not contended, it runs the
  inlined free scanner; if the list remains empty (or `cc->contended` already
  blocks scanning), it returns NULL. This matches the active callback.
* The inlined free scanner starts from `cc->free_pfn`, rounds to pageblock
  boundaries, and stops at the pageblock after `cc->migrate_pfn`. It checks
  abort/reschedule, PFN validity, suitable migration-target flags and recent
  isolation failure state; it calls factory `isolate_freepages_block()` with
  non-strict mode, then stops when enough free pages are isolated or
  contention occurs. The cached free cursor is stored for the next attempt.
  The loop and its selected `strict=false` behavior match active
  `isolate_freepages()`.
* The raw factory call passes `cc` as the fourth argument to
  `isolate_freepages_block()`, while active C spells that argument
  `&cc->freepages`. This is not a mismatch: active `struct compact_control`
  declares `freepages` as its first member at offset zero, so the two pointers
  have the same address. The Ghidra xref at
  `0xffffff80083c8808` and the CFI/data records corroborate the call target.
* After isolation the factory invokes `map_pages()` on the free list before
  handing a page to migration, matching the active helper's list mapping
  step. `compaction_free` adds a returned page's LRU link to the same list and
  increments `cc->nr_freepages`, matching active source.

## Disposition and limits

The two callback boundaries and the selected inlined free-scanner flow match
active source at bounded semantic scope. The apparent fourth-argument
difference is resolved by the first-member offset in `compact_control`; no
source change is warranted. `map_pages()` internals and unrelated
`isolate_freepages_block()` strict-CMA behavior are not closed by this report.
No physical page result or runtime allocation is inferred. Static only; no
config generation, build, test, or device operation.
