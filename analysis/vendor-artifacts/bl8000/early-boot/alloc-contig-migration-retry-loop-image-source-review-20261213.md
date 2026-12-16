# Factory `alloc_contig_range()` migration/reclaim retry loop — Image/source review

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The caller is KALLSYMS `alloc_contig_range` at `0xffffff800839bd84`.
The complete raw function listing is
`alloc-contig-range-stock-disassembly-20261213.txt`, SHA-256
`1900a4f7f8aaf101b62cbd600faa207194a910f531224ddd5cc014949fe9176d`.
Focused factory KALLSYMS lookup at
`alloc-contig-migration-helper-kallsyms-lookup-20261213.txt`, SHA-256
`0eec63096468f8404c366e5ae49552737a7d7e60745a2b47335f397a5e5df5e7`,
resolves the direct targets used in this loop: `reclaim_clean_pages_from_list`
at `0xffffff80083aabb0`, `isolate_migratepages_range` at
`0xffffff80083c5e38`, and `migrate_pages` at `0xffffff80083f3a68`. Existing
body reviews cover the latter two helpers' selected internals and reclaim
helper behavior; see the linked reports in the checklist/index.

## Checked branch

The Image's inlined `__alloc_contig_migrate_range()` loop initializes
`compact_control.mode` to `MIGRATE_SYNC` (numeric 2), starts from the requested
PFN, and checks the pending fatal-signal condition. When the migrate list is
empty, it clears `nr_migratepages`, calls `isolate_migratepages_range(cc,
pfn, end)`, treats a zero cursor as `-EINTR`, and resets the retry counter.
When failed pages remain on the list, it increments a retry counter and stops
at five attempts; a negative migration result is retained, otherwise the
terminal result becomes `-EBUSY`.

Each pass calls `reclaim_clean_pages_from_list(zone, &cc.migratepages)`,
subtracts the reclaimed count from `cc.nr_migratepages`, then calls
`migrate_pages()` with the same list, `alloc_migrate_target`, NULL free-page
callback, NULL private argument, mode 2, and reason 6 (`MR_CONTIG_RANGE`).
The Image loops while PFNs remain or the migrate list is nonempty. Negative
terminal results put the remaining movable pages back before returning.
These selected initialization, empty-list/retry split, five-attempt gate,
helper order, arguments, result handling and putback branch match active
`mm/page_alloc.c::__alloc_contig_migrate_range()` at lines 7918–7960 and
`alloc_contig_range()` at lines 7983–8042. `MIGRATE_SYNC=2` and
`MR_CONTIG_RANGE=6` agree with the active enum definitions.

## Disposition and limits

No Image/source discrepancy was confirmed; no source patch is indicated.
This closes the contiguous-allocation migration/reclaim retry loop at bounded
semantic scope. The helper bodies remain separately scoped, and this does not
show that a factory boot requests a contiguous allocation, that reclaim or
migration succeeds at runtime, or that specific PFNs are available. The
inlined caller was decoded from exact Image bytes; no additional Ghidra export
was needed. No build, test, config generation, device operation, boot, or flash
was performed.
