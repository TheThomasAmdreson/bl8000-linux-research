# Factory page-flag layout in migration — Image/source review (2026-12-13)

## Factory identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Captured config SHA-256:
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
The saved Ghidra 12.2 project was queried read-only with `-noanalysis`.

The factory `migrate_page_states()` is at VA `0xffffff80083f34cc` (Image
offset `0x3734cc`); its full body/export is in
`migrate-page-helpers-stock-export-20261213.txt` (SHA-256
`77a56bf8a288b1fceecf6e5538d26ee100fb0d4dd11851bffc616875a6aee3e9`). The
direct-xref export is
`migrate-page-states-stock-xrefs-20261213.tsv` (SHA-256
`18d9b128628766540a5b99b53c6da26b6d70b0cdc5bb453ca66899ac83b95357`).

The inlined `__unmap_and_move()` path in factory `migrate_pages()` at
`0xffffff80083f3a68` (Image offset `0x372a68`) calls `0xffffff8009241a18` at
`0xffffff80083f3da0` with bit index `0xf`. Its saved
Ghidra export is `page-wait-bit-0f-stock-export-20261213.txt` (SHA-256
`2b4381f63c947e658a57d25ae69b68601463f15a4ae357d08ba7152d48070d1c`);
the direct-xref list is `page-wait-bit-0f-stock-xrefs-20261213.tsv` (SHA-256
`406d9459b5ee53567c08f2f1246e3ff4f27366db8bd291faf291f31b88990905`). The
callee's pseudocode uses its second argument to construct `1UL << bit` and
waits until that page flag clears. The exact KALLSYMS name for this helper is
not asserted here.

## Image facts and comparison

Factory `migrate_page_states()` directly tests/copies these page-flag
positions:

| Factory bit | Observed operation | Active-source meaning used for comparison |
|---:|---|---|
| 1 | test source and set destination | `PG_referenced` |
| 2 | test source and set destination | `PG_uptodate` |
| 3 | test source and set destination | `PG_dirty` |
| 5 | active-page transition | `PG_active` |
| 6 | test source and set destination | extra state; adjacent 4.19 comparison source names this `PG_workingset` |
| 8 | test source and set destination | `PG_error` |
| 10 | test source and set destination | `PG_owner_priv_1` / `PG_checked` alias |
| 15 | writeback-state test before `end_page_writeback()` | `PG_writeback` |
| 17 | test source and set destination | `PG_mappedtodisk` |

The `__unmap_and_move()` writeback wait call passes index `15` to the generic
page-bit wait helper. Active `mm/migrate.c` identifies this source operation
as `wait_on_page_writeback(page)`. This independently anchors the factory
`PG_writeback` index at 15. Factory `migrate_page_states()` also copies bit 6,
whereas the active helper previously had no corresponding state transfer.

Before this correction, active `include/linux/page-flags.h` placed
`PG_error=1`, `PG_referenced=2`, `PG_uptodate=3`, `PG_active=6`, and
`PG_writeback=14`, with no `PG_workingset`. Those assignments contradict the
factory migration instructions. The captured config has `CONFIG_MACH_MT6877=y`,
`CONFIG_MMU=y`, `CONFIG_MEMORY_FAILURE=n`, and `CONFIG_IDLE_PAGE_TRACKING=n`.
The existing factory page-preparation audit independently observes the
checked mask `0x7fffff` (bits 0–22); see
`pcp-refill-page-validation-image-source-review-20261212.md`.

`sources/bl8000-linux-4.19/include/linux/page-flags.h` was consulted only as
a nearby-SoC nomenclature cross-check: it has the ordering
`referenced=1`, `uptodate=2`, `workingset=6`, `error=8`, `writeback=15`.
The BL8000 Image independently confirms each of those positions listed above
except the semantic label of bit 6. The active reconstruction therefore uses
`PG_workingset` for bit 6 as a supported 4.19 semantic mapping, while the
factory binary itself proves only that bit 6 is preserved. Bit 22 remains an
unnamed vendor layout slot; no IOMMU-page semantic is claimed from the
comparison tree.

## Source restoration

For `CONFIG_MACH_MT6877`, active `include/linux/page-flags.h` now uses the
Image-confirmed ordering for the mapped flags, adds the bit-6 workingset
accessors, and reserves bit 22 without assigning a semantic name. Generic
non-MT6877 flag ordering is left under its existing branch. The captured
target config then gives indices 0–22 before `__NR_PAGEFLAGS`, so the generic
`PAGE_FLAGS_CHECK_AT_PREP` expression covers the factory-checked 23-bit mask;
the previous special-case `3UL << 21` workaround was removed.

Active `mm/migrate.c::migrate_page_states()` (`:671–729`) now transfers the
bit-6 state before the checked/mapped-to-disk flags, matching Image order,
through `PageWorkingset()` / `SetPageWorkingset()` for the MT6877 build. The
inlined writeback wait is at `mm/migrate.c::__unmap_and_move()`
(`:1027–1049`). The remaining named flag operations in the
state helper now resolve to the factory observed indices above. This is a
source-level restoration; no generated `.config`, compiler-derived layout,
build, or object comparison was run.

Current whole-file SHA-256 values after this edit are
`include/linux/page-flags.h`:
`3a63506234b806164b8e95688c557ad6b46fedbd505532957a4edf8ebdf03ac1`, and
`mm/migrate.c`:
`7f24050003ea24c173a484dda7f678e1fe1015a29f1016f2baff36283711baeb`.
`mm/migrate.c` also contains separately documented earlier `try_to_unmap()`
three-argument-source changes; these whole-file hashes are not a patch-only
digest.

## Disposition and limits

This is a confirmed source discrepancy and a targeted source correction. It
supersedes the earlier `migrate-page-helpers-image-source-review-20261213.md`
statement that the migration state helper had no discrepancy. The available
Image evidence closes only the listed flag positions and the bit-15 wait use;
it does not recover names/semantics for every factory flag or prove all
`struct page`/field offsets. The explicit `PG_workingset` name for bit 6 is
cross-checked against the nearby 4.19 tree, while its copy operation is
directly observed in the BL8000 Image. Static only; no build, test, config
generation, or device operation.
