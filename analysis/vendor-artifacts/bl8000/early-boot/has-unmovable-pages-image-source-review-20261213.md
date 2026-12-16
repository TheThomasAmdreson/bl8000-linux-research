# Factory `has_unmovable_pages()` Image/source review — 2026-12-13

## Identity and evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS: `has_unmovable_pages`, VA `0xffffff800839bbe0`; next symbol `alloc_contig_range` at `0xffffff800839bd84`.
- Raw AArch64 listing: `has-unmovable-pages-stock-disassembly-20261213.txt`, SHA-256 `3f734426b56848570aa954998cbe472d5146e33506156725094af1988ded35e2`.
- Lookup: `has-unmovable-pages-kallsyms-lookup-20261213.txt`.
- Active source: `sources/linux-4.19.191-stock-reconstruction/mm/page_alloc.c:7797–7901`.
- Caller path: inlined `set_migratetype_isolate()` within `start_isolate_page_range()` at `0xffffff80084008ac`; the captured caller passes `count=0`, reloads the requested migratetype into `w3`, and passes `skip_hwpoisoned_pages` in `x4`.

## Bounded comparison

The Image's CMA fast path checks the requested migratetype and the selected pageblock type; when both are CMA it returns “movable” (false for `has_unmovable_pages`). Otherwise it scans one pageblock (`0x400` PFNs), skips invalid PFNs, and classifies reserved pages as unmovable. The movable-zone shortcut applies after the reserved-page check. The ordinary-zone body handles huge pages as a unit: unsupported huge-page migration is unmovable, while supported huge pages skip their tail pages. It skips zero-reference pages, advances across buddy extents, honors the `skip_hwpoisoned_pages` flag, accepts `__PageMovable` pages, and counts referenced non-LRU pages. The threshold is strictly `found > count`; exceeding it returns true, while completing the scan returns false. The warning path for a reserved page in `ZONE_MOVABLE` is present before the true result. These branches correspond to active `mm/page_alloc.c:7797–7901`.

The exact factory body has one direct out-of-line call to `pfn_valid()` at `0xffffff800839bc54`; page flag/refcount/order tests and the movable-zone/CMA logic are compiled inline. Image instructions encode the same loop bound, CMA value, and threshold branch as the active source at this semantic scope. The `start_isolate_page_range()` Image callsite at `0xffffff80084008ac` supplies count zero, so any first non-LRU referenced page exceeds the threshold in that caller path.

## Evidence gap and limits

There was no retained pseudocode or complete incoming-xref export for this address. A one-function REA/Ghidra request was attempted on the exact Image SHA with load base `0xffffff8008080000`. Initial Ghidra import timed out at its configured 330000 ms startup limit. Following the returned remediation, `ghidra.startup_timeout_ms` was raised to 600000 ms and the same request was retried; the client then returned `timed out awaiting tools/call` after 450 seconds, without a REA result. The failed run's process and temporary project were subsequently absent. Thus no Ghidra pseudocode/xrefs are claimed; conclusions here use the retained raw Image listing and KALLSYMS identity, compared with active source. No data table is used.

After that host timeout, a `list_documents` state check also triggered a new full Image import (confirmed by the active `AnalyzeHeadless` command line and Ghidra log); that client call independently timed out at 450 seconds. Its process and temporary project were absent when checked afterward. This confirms that the current REA path reimports/analyzes the whole raw Image for these operations; do not repeat it unchanged. The configured 600000-ms Ghidra startup timeout remains a session-level REA runtime setting for a future, deliberately narrowed operation.

This closes only the ordinary control-flow/source-semantic comparison of this function and the `start_isolate_page_range()` caller edge. It does not prove compiled-object parity, all references, notifier implementation, runtime page states, or allocator/reclaim closure. No source discrepancy was found; no source patch is indicated.
