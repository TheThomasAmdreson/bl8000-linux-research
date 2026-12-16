# Factory `isolate_freepages_block()` — Image/source review (2026-12-12)

## Identity and caller-selected branch

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves VA `0xffffff80083c57d8` (Image offset `0x3457d8`)
to `isolate_freepages_block`; the body ends at `0xffffff80083c5cf7`. The
five-argument ABI is `cc`, `start_pfn *`, `end_pfn`, `freelist`, `strict`.
Saved Ghidra 12.2 read-only export contains the pseudocode/raw instructions,
SHA-256 `7800005048822d1dbdfc80aaf4b515bedbd2887ee1ee23d03752d96ffea8951c`;
the incoming-reference export SHA-256 is
`bc7020c83c0162de87415dbdbfa9695a03efd29db7659d2066633aebb925ab2d`.
Ghidra reports callsites from `isolate_freepages_range()` at
`0xffffff80083c5714` and `compaction_alloc()` at `0xffffff80083c8808`, plus
one data reference without a containing function.

This review covers the non-strict compaction callback branch: `compaction_alloc`
passes `strict=false`. Its raw call at `0xffffff80083c8808` supplies the
`compact_control` address as `freelist`; that is ABI-equivalent to
`&cc->freepages` because `freepages` is the first `compact_control` member at
offset zero in active `mm/internal.h:183–207`. The other caller's strict-CMA
behavior is outside this selected branch.

## Compared source behavior

Compared the factory pseudocode and control-flow through
`mm/compaction.c:433–562`, including `include/linux/mmzone.h` pageblock
constants and the captured factory config (`CONFIG_COMPACTION=y`,
`CONFIG_CMA=y`, `CONFIG_DEBUG_VM=n`).

* The factory loads the start PFN through the pointer and returns zero for an
  empty range. Its scan tests every PFN, periodically drops/checks the zone
  lock for abort/reschedule, rejects invalid PFNs, skips compound-page spans,
  and rejects non-buddy pages, matching the active loop.
* Before isolating, it obtains the zone lock using async trylock or the
  synchronous lock path and rechecks `PageBuddy`. The selected compaction
  caller reaches this helper with non-strict mode. Page order is passed to
  `__isolate_free_page()` (`0xffffff8008397a60`); a successful isolation
  stores the order, increments total and `cc->nr_freepages`, and appends the
  page to the provided list.
* In non-strict mode the factory stops once isolated free pages meet
  `cc->nr_migratepages`, advancing the cursor past the isolated extent. The
  ordinary scan otherwise advances by the isolated size; failed candidates
  continue, while lock abort and no-page outcomes break in the same manner as
  active source.
* On exit it unlocks if needed, clamps the cursor to `end_pfn`, writes the
  cursor back through `start_pfn`, updates pageblock-skip state only when a
  complete block was scanned, adds `total_free_scanned`, emits isolated-page
  accounting, and returns the isolated count. This matches the active helper
  for the selected `strict=false` path.

Factory helper addresses are KALLSYMS-confirmed: `pfn_valid`
`0xffffff800822283c`, `__isolate_free_page` `0xffffff8008397a60`,
`get_pfnblock_flags_mask` `0xffffff8008396510`,
`set_pfnblock_flags_mask` `0xffffff8008396560`, and lock try/lock/unlock
`0xffffff8009242a90` / `0xffffff8009242ba8` / `0xffffff8009242cec`.

## Disposition and limits

The selected non-strict free-page isolation branch matches active source at
bounded semantic scope. No confirmed discrepancy or patch was found. The
strict range/CMA branch, internals of lock/page helpers, callback runtime
results, and whether a free page is available remain unverified. Static only;
no config generation, build, test, or device operation.
