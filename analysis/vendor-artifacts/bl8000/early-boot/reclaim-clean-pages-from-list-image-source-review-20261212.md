# Factory `reclaim_clean_pages_from_list()` caller path

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS: `reclaim_clean_pages_from_list` at VA
`0xffffff80083aabb0`, Image offset `0x32abb0`; body ends at
`0xffffff80083aad83`.  
Active source at review time: `mm/vmscan.c`, SHA-256
`44fee78764888c59beabf4d5d371b89249c1858870b297debb4f81ed5fc00eec`.

## Evidence and route

The saved Ghidra 12.2 project was used read-only with analysis disabled. The
body's raw instructions and pseudocode are retained in
`reclaim-clean-pages-from-list-ghidra-export-20261212.txt`; incoming exact
references are in `reclaim-clean-pages-from-list-ghidra-xrefs-20261212.txt`.
Factory KALLSYMS decoding in
`reclaim-clean-pages-from-list-stock-kallsyms-20261212.txt` resolves the entry
and confirms its only code caller as `alloc_contig_range()` at
`0xffffff800839bd84`, with callsite `0xffffff800839bec4`.

The captured factory config SHA-256 is
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`; it
enables `CONFIG_CMA`, `CONFIG_COMPACTION`, and `CONFIG_MEMORY_ISOLATION`.
That makes this a built-in contiguous-range/compaction code path. It does not
prove that a particular CMA allocation or this helper executed on a boot.

## Bounded source comparison

| Factory Image evidence | Active source correspondence | Result |
|---|---|---|
| Body `0xffffff80083aabb0..0xffffff80083aad83`: initializes an empty clean-page list and scan-control state with GFP_KERNEL, default priority and may-unmap enabled. | `reclaim_clean_pages_from_list()`, `mm/vmscan.c:1509–1522`. | Initial state matches at bounded scope. |
| Iterates the input page list; only file-cache, clean, non-movable, evictable pages are detached. Clears the active flag and moves eligible entries to the temporary list; retains ineligible entries in place. | `mm/vmscan.c:1525–1533`, `page_is_file_cache`, `PageDirty`, `__PageMovable`, `PageUnevictable`, `ClearPageActive`, and `list_move`. | Predicate and list transitions match. No claim is made about runtime page flags. |
| Calls `shrink_page_list()` with `ttu_flags=0x10`, no reclaim-stat output, `force_reclaim=true`; splices leftovers back and subtracts reclaimed count from `NR_ISOLATED_FILE`. | `mm/vmscan.c:1535–1540`; `TTU_IGNORE_ACCESS` is `0x10`. | Arguments, cleanup order, and accounting match at bounded scope. |
| Incoming call from Image `alloc_contig_range` at `0xffffff800839bec4`. | Active `mm/page_alloc.c::__alloc_contig_migrate_range()` calls the helper at `page_alloc.c:7948–7949`. | The compaction/contiguous-allocation caller edge matches by exact factory KALLSYMS identity and direct call xref. Exact runtime caller reason is not established. |

## Result and limits

No source discrepancy was found in this helper or its reviewed caller edge;
no patch was made. This is a separate `alloc_contig_range()` route from the
ordinary order-based allocator request, but it may service CMA users. The
Image/source comparison is bounded to this helper's body and its direct
caller. Isolation/migration outcomes, CMA allocation requests, runtime page
state, and object/compiler parity remain unverified. No build, test, generated
config, device operation, boot or flash was performed.
