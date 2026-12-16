# Factory `get_populated_pcp_list()` source-mapping gap — 2026-12-12

## Identity and saved evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

Factory KALLSYMS names `0xffffff800839d168` as
`get_populated_pcp_list` (Image offset `0x31d168`, base
`0xffffff8008080000`). Ghidra's saved function body is
`0xffffff800839d168..0xffffff800839e013`.

* `get-populated-pcp-list-stock-export-20261212.txt` contains pseudocode and
  full instructions; SHA-256 is recorded in the address index.
* `get-populated-pcp-list-stock-xrefs-20261212.tsv` records three incoming
  references: two calls from `get_page_from_freelist()` at
  `0xffffff800839932c` and `0xffffff8008399340`, and one data reference at
  `0xffffff8009294950` without a containing function.

The export was made against the retained Ghidra project using
`-readOnly -noanalysis`; it did not import the Image or modify the project.

## What the Image establishes

The two caller instructions pass a zone pointer, a per-CPU allocation/list
context pointer, and a migration-type value. At the containing
`get_page_from_freelist()` callsite, the factory first tries migration type 3
for the selected movable/CMA condition, then requests the selected ordinary
migration type if the first helper call returns null. A nonempty returned list
is consumed by unlinking its first page entry.

The callee first returns the requested PCP list if it is already populated.
Otherwise, its body executes a refill loop bounded by the per-CPU batch count.
The disassembly/pseudocode also contains direct or inlined paths for selecting
free-area lists, migration-type fallback, `__rmqueue_cma` at
`0xffffff800839cf10`, pageblock migration updates through
`move_freepages_block` at `0xffffff8008396e94`, buddy splitting/list insertion,
zone page-state updates through `__mod_zone_page_state` at
`0xffffff80083b816c`, and page validation via `bad_page` at
`0xffffff800839c71c`. This is a description of static body contents; it does
not assert that any one branch executes on boot.

## Confirmed caller-policy restoration; callee mapping remains open

The saved `get_page_from_freelist()` callsite independently confirms a
GFP-bit-24 + `MIGRATE_MOVABLE` branch that requests PCP type 3 (CMA) before
retrying the original type. The active reconstruction previously lacked the
bit-24 GFP definition and CMA-first PCP selection. This bounded discrepancy
has been restored in `include/linux/gfp.h` and `mm/page_alloc.c`; details and
exact branch bounds are in
`gfp-cma-pcp-priority-image-source-review-20261212.md`.

## Remaining source mapping

The same-named helper in `sources/xiaomi-kernel-ruby/mm/page_alloc.c` and
`sources/bl8000-linux-4.19/mm/page_alloc.c` is a short PCP-list refill wrapper.
That name helps locate the API role but does not explain the much larger
factory body. The active reconstruction source has related logic split among
`get_populated_pcp_list()`'s absence, `__rmqueue_pcplist()`, `rmqueue_bulk()`,
`__rmqueue()`, `__rmqueue_fallback()`, and pageblock helpers. The factory body
may represent compiler-inlined composition of those routines, a vendor delta,
or both. The current export is enough to identify this unresolved call edge,
but not enough to claim an exact mismatch or to safely replace a source block.

## Bounded outer refill comparison

The saved entry instructions now close the helper's outer PCP/refill shell
against the active composition:

* The requested list head is `pcp + 16 + 16 * migratetype`. A nonempty list
  returns that list immediately (`0xffffff800839d190..0xffffff800839d1bc`).
  An empty list enters refill.
* Refill uses `pcp->batch` (`pcp+8`), takes `zone->lock` via factory
  `_raw_spin_lock` at `0xffffff800839d1d8`, and skips the loop for a zero batch.
* At loop completion, the Image adjusts `NR_FREE_PAGES` by the number removed
  from buddy lists, unlocks through `_raw_spin_unlock` at
  `0xffffff800839dfbc`, adds the accepted page count to `pcp->count`, and
  returns the list only if it is now nonempty.

These are the roles of active `__rmqueue_pcplist()`/`rmqueue_bulk()` in
`mm/page_alloc.c:2956–2977,2494–2535`, with consumption of the first list page
performed by the active PCP helper rather than by this factory list-returning
wrapper. The factory `_raw_spin_lock`/`_raw_spin_unlock` identities are
corroborated by the same-Image KALLSYMS lookup in
`mtu3-gadget-link-callback-symbols-20261203.txt`. This closes the list-empty,
batch-count, lock/accounting and return shell at bounded semantic scope.

Still open inside the batch loop: exact buddy-list selection, fallback
migratetype/pageblock stealing, CMA handling, block splitting, per-page
validation and callback/stat paths. The loop may be compiler-inlined active
`__rmqueue()`/`__rmqueue_fallback()` composition, so compare those branches
before declaring a further source delta.

## Factory fallback-order table cross-check

The function reads its fallback ordering from a 96-byte table at Image VA
`0xffffff8009a18f60` (Image offset `0x1998f60`). The raw bytes are saved in
`get-populated-pcp-fallback-table-image-bytes-20261212.hex`. Its four relevant
rows decode as:

* UNMOVABLE: RECLAIMABLE, MOVABLE, sentinel `MIGRATE_TYPES`.
* MOVABLE: RECLAIMABLE, UNMOVABLE, sentinel `MIGRATE_TYPES`.
* RECLAIMABLE: UNMOVABLE, MOVABLE, sentinel `MIGRATE_TYPES`.
* CMA: sentinel `MIGRATE_TYPES` (no fallback).
* HIGHATOMIC: zero-initialized row; the helper does not use it as an ordinary
  fallback row.
* ISOLATE: sentinel `MIGRATE_TYPES`.

These match active `mm/page_alloc.c:2002–2012` and its `enum migratetype` in
`include/linux/mmzone.h:39–68`. The sentinel value 6 and the final isolate row
are consistent with the enum's CMA and isolate entries plus `MIGRATE_TYPES`;
the Image's direct CMA helper path independently corroborates the CMA row.
This closes fallback ordering only; it does not close fallback selection,
pageblock stealing or the batch-loop allocator.

Next compare factory fallback selection and pageblock suitability against
active `find_suitable_fallback()`, `__rmqueue_fallback()` and
`move_freepages_block()`. Do not copy the Xiaomi implementation without that
factory-grounded comparison.

## Fallback selection and pageblock-steal heuristic

The saved factory pseudocode closes these policy branches at bounded
control-flow scope against active `mm/page_alloc.c:2132–2151,2161–2229,
2237–2265,2398–2464`:

* After the fallback-order table cross-check above, the Image scans free areas
  from the largest eligible order down, skips empty areas/lists, and chooses
  the first nonempty fallback list in table order. For a small MOVABLE request
  that cannot steal and has a larger candidate order, it searches upward from
  the requested order for the smallest candidate, matching
  `__rmqueue_fallback()`'s `find_smallest` route.
* The Image resolves `0xffffff8009d73880` as
  `page_group_by_mobility_disabled` using factory KALLSYMS; the exact lookup is
  saved in `page-group-mobility-disabled-kallsyms-lookup-20261212.txt`. Its
  `can_steal` condition reduces to mobility-disabled, UNMOVABLE/RECLAIMABLE,
  or order greater than 4; the large-order path starts at order 10. This
  matches the active `can_steal_fallback()` gates when the pageblock order is
  10 (`MAX_ORDER - 1` for the active non-HUGETLB source path).
* The selected block's migration type is read before stealing. HIGHATOMIC
  blocks take the single-page route. Large-order candidates retype the
  covered pageblock range. Smaller stealable candidates call factory
  `move_freepages_block` at `0xffffff800839dab8` with
  `(zone, page, requested_migratetype, &movable_pages)`, matching the active
  call in `steal_suitable_fallback()`.
* Returned free/movable counts feed the same allocation compatibility test:
  MOVABLE uses `movable_pages`; a non-MOVABLE allocation falling back from a
  MOVABLE block uses `pageblock_nr_pages - (free_pages + movable_pages)`;
  other cases count zero alike pages. The Image claims the block when at least
  half its pages are free or compatible, or mobility grouping is disabled;
  otherwise it moves only the selected free page. This matches the bounded
  policy in active `steal_suitable_fallback()`.

No discrepancy was found in these fallback-choice and pageblock-policy
branches, so no additional source change was made. This does not close
`move_freepages_block()` internals, pageblock-flag atomic updates, the buddy
page removal/split/expand path, page validation or vendor trace/stat callbacks.

## Selected buddy removal and split

The factory selected-page path at the end of the batch loop also matches the
active `__rmqueue_smallest()`/`expand()` composition at bounded semantic scope:

* The selected buddy entry is removed from its free list after a factory call
  to `__list_del_entry_valid` at `0xffffff8008663c64`; list poisoning and
  metadata updates follow. The containing free area's `nr_free` is decremented.
* For each split order, the Image inserts the unused buddy into the matching
  lower-order free list after `__list_add_valid` at `0xffffff8008663b9c`,
  increments that area's `nr_free`, and records the buddy/order state. This
  matches active `expand()` at `mm/page_alloc.c:1819–1844` after
  `__rmqueue_smallest()` decrements the source area at `1980–1991`.
* The selected page is linked onto the requested PCP list; the accepted count
  is accumulated. The CMA-specific zone counter is decremented for CMA pages,
  consistent with active `rmqueue_bulk()` at `mm/page_alloc.c:2519–2534`.

Factory KALLSYMS for both list-validation helpers and the pageblock atomic
primitive are saved in `allocator-list-and-pageblock-atomic-kallsyms-lookup-20261212.txt`.
No source discrepancy was found in the selected-page removal/split sequence;
no patch was made. This is source-semantic mapping, not byte parity.

Still open: `move_freepages_block()` body at `0xffffff8008396e94`,
pageblock-flag atomic/setter internals (including factory cmpxchg helper
`0xffffff800864eba8`), per-page validation and trace/stat callback paths.
Next export the focused `move_freepages_block()` and pageblock atomic helper
from the saved project, then compare their source call chain.

No build, test, config generation, device access, boot, or flash was performed.


## Correction: block helpers and PCP page validation closed (2026-12-12)

The later focused comparison in `move-freepages-block-image-source-review-20261212.md`
closes the previously listed `move_freepages_block()` body and selected pageblock
cmpxchg edge. The selected buddy removal/split path above is also closed at
bounded semantic scope; its earlier “still open” wording is superseded.

The saved refill caller pseudocode and new read-only `bad_page()` export close
the selected `check_pcp_refill()` validation/reject/diagnostic route against
active `mm/page_alloc.c`. A confirmed mask difference is restored: factory uses
`0x7fffff`, while the captured config and old generic enum resolved to
`0x1fffff`. The MediaTek/no-MEMORY_FAILURE case now checks bits 21 and 22 as
well; their names/meanings remain unknown. Details: `pcp-refill-page-validation-image-source-review-20261212.md`.

Still open inside the broader allocator path: page-preparation hooks and
remaining accounting/trace callback variants, full slowpath/reclaim/OOM, and
runtime allocation outcomes. The bad_page export and xrefs are indexed under
Image SHA plus VA `0xffffff800839c71c`.

## Correction: PCP refill static subpath follow-up (2026-12-13)

The preceding open-item list is superseded for the checked PCP batch path by
the following focused reports:

* `move_freepages_block-image-source-review-20261212.md` closes the helper and
  selected pageblock cmpxchg/update edge.
* `pcp-refill-page-validation-image-source-review-20261212.md` closes the
  `bad_page()` validation/reject/diagnostic route; bits 21 and 22 are checked
  by the factory mask but their vendor names/meanings remain unknown.
* `pcp-refill-page-alloc-zone-locked-trace-image-source-review-20261213.md`
  and `pcp-fallback-mm-page-alloc-extfrag-trace-image-source-review-20261213.md`
  close the two identified refill/fallback trace dispatch edges.
* `mm-page-alloc-tracepoint-image-source-review-20261213.md` closes the
  successful allocation return trace dispatch; this is outside the PCP helper
  body but part of its `__alloc_pages_nodemask()` caller chain.
* `page-preparation-success-tail-image-source-review-20261213.md` closes the
  previously open `prep_new_page()` success-tail mapping from the caller.

Accordingly, the listed static PCP refill batch mechanisms—fallback selection,
pageblock movement, buddy removal/split, selected-page validation, vmstat
adjustment, and the two identified trace dispatches—are now mapped to active
source at bounded semantic scope using the retained Image exports. Do not treat
the earlier “still open inside the batch loop” sentence above as current for
those branches. Remaining limitations are the unnamed mask bits, config/runtime
state, any branch not covered by the cited focused reports, and the much wider
`__alloc_pages_nodemask()` slowpath/reclaim/OOM/helper closure. This does not
close checklist row 845 or assert a runtime allocation outcome.
