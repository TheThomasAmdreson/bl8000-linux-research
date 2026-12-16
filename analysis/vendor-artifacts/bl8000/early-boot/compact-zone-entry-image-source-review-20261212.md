# Factory `compact_zone()` entry and scanner setup — 2026-12-12

## Identity and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves VA `0xffffff80083c7ab4` (Image offset `0x347ab4`)
to `compact_zone`; the saved Ghidra body ends at `0xffffff80083c85b7`. This is
not a standalone `compact_zone_order` body: that wrapper is inlined into the
caller. One Ghidra 12.2 `-readOnly -noanalysis` export contains the full raw
listing/pseudocode in `compact-zone-order-stock-export-20261212.txt` (SHA-256
`9efabe354b1585331b016daf23de33eda5160c1f690fd25e40171c99227a3432`). Its
xrefs are in `compact-zone-order-stock-xrefs-20261212.tsv` (SHA-256
`47b03369b836de31c05ad061c228568d5f65f743db2d67137a32a333d392ae72`): six
references, including the direct call from `try_to_compact_pages()` at
`0xffffff80083c6cdc`, a `kcompactd` callsite, three calls without containing
function attribution, and one data ref.

## Checked branch and active-source correspondence

Compared the Image entry/setup through the `migrate_prep_local()` call against
active `mm/compaction.c:1536–1603`, `mm/internal.h:183–212`,
`include/linux/gfp.h:315–326`, and `mm/migrate.c:77–81`:

* Initialize free/migrate page counters, total scan counters, and both list
  heads; derive `cc->migratetype` from `cc->gfp_mask`. The factory global at
  `0xffffff8009d73880` resolves by KALLSYMS to
  `page_group_by_mobility_disabled`; the Image forces `MIGRATE_UNMOVABLE`
  when it is set, matching `gfpflags_to_migratetype()`.
* Call factory `compaction_suitable()` at `0xffffff80083c67a4` with the zone,
  order, alloc flags and classzone index. The helper is independently reviewed
  in `compaction-suitable-image-source-review-20261212.md`. Its
  `COMPACT_SKIPPED`/`COMPACT_SUCCESS` returns leave `compact_zone()` directly;
  other return states proceed to the `COMPACT_CONTINUE` assertion, which is
  compile-time absent for captured `CONFIG_DEBUG_VM=n`.
* The inlined `compaction_restarting(zone, order)` selector matches active
  `mm/compaction.c:194–201`: compare failed order, maximum defer shift 6 and
  the 64-attempt considered threshold, then call exact factory
  `__reset_isolation_suitable()` at `0xffffff80083c5510` when restarting.
* For `whole_zone`, initialize migrate PFN to zone start and free PFN to the
  pageblock-aligned final PFN. Otherwise read cached migrate/free positions,
  replace out-of-range values and write the repaired zone caches; if the
  migrate cursor is at zone start, set `whole_zone`. The sync selector is
  derived from `cc->mode != MIGRATE_ASYNC`, matching the captured caller's
  async priority path and active source's cached cursor selection.
* Clear `last_migrated_pfn`, emit `mm_compaction_begin(start_pfn,
  migrate_pfn, free_pfn, end_pfn, sync)`, and invoke
  `migrate_prep_local()`. The Image's direct call is the source helper's
  `lru_add_drain()` operation, matching `mm/migrate.c:77–81`.

## Disposition and limits

The entry, early-result, restart-reset, cached-scanner setup, and begin/drain
call sequence match the active source at bounded scope. No source discrepancy
or patch was indicated. The remainder of the factory `compact_zone()` body—
`compact_finished`, migration/free-page scanning, page migration, drain
retry, cleanup and completion accounting—has not yet been compared as a whole;
the full export is retained for that next pass. Runtime zone cursors,
watermarks, page migration result, allocation success and Linux virq remain
unknown. Static only; no build, test, generated config, device operation, boot
or flash.
