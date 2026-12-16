# Factory active and inactive LRU scanner bodies

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS: `shrink_active_list` VA `0xffffff80083aff30`, offset
`0x32ff30`; `shrink_inactive_list` VA `0xffffff80083b0464`, offset
`0x330464`.  
Active source: `mm/vmscan.c` SHA-256
`8941df3077aed8ecefd43fc4ccbab29d7a1aa30fa1f3a24f0bea9f51ef51d3c2`.

## Evidence

Pseudocode, raw instructions, and exact entry xrefs for both functions are in
`shrink-node-chain-ghidra-export-20261212.txt` and
`shrink-node-chain-ghidra-xrefs-20261212.txt`. Their incoming call edges from
`shrink_node_memcg()` are retained in the same xref export. The allocator
selects inactive and active lists according to the scan budgets produced in
`shrink_node_memcg()`; this report compares the called bodies, not which LRU
or page was selected at runtime.

## Branch comparison

| Factory function / branch | Verified behavior | Active source correspondence |
|---|---|---|
| `shrink_inactive_list()` `0xffffff80083b0464` | Checks `too_many_isolated`, allows one 100 ms sleep/recheck, and returns `SWAP_CLUSTER_MAX` on fatal signal; drains pending LRU additions; derives isolate mode from `may_unmap`; isolates under the node LRU lock; updates isolated/recent-scan state and global/memcg PGSCAN counters; returns zero on no pages. | `mm/vmscan.c:1893–1948`. |
| `shrink_inactive_list()` reclaim/putback | Calls `shrink_page_list()` with `ttu_flags=0`, non-null stats, and `force_reclaim=false`; accounts PGSTEAL, puts back retained pages, drops isolated count, unlocks, uncharges/frees leftovers, wakes flushers when all taken pages are dirty and unqueued, copies dirty/writeback/reclaim stats, and emits the inactive-list trace. | `:1950–2001`. Factory callsite to `shrink_page_list()` is `0xffffff80083b0738`; its body is reviewed separately in `page-alloc-shrink-page-list-image-source-review-20261212.md`. |
| `shrink_active_list()` `0xffffff80083aff30` | Drains LRU additions, isolates the requested count with the `may_unmap`-derived mode, updates isolated/recent-scan state and PGREFILL counters, then processes the held pages. Unevictable pages are returned immediately; over-limit buffer heads use the release helper; referenced executable file pages stay active; others are deactivated. | `mm/vmscan.c:2071–2146`. |
| `shrink_active_list()` completion | Under the LRU lock, updates recent-rotated state, moves active/inactive pages to their selected lists, and decrements isolated counts; after unlocking, uncharges/frees unreferenced pages and emits the active-list trace with scanned/activated/deactivated/rotated counts. | `:2148–2169`. |

## Result and limits

Both Image bodies match active `mm/vmscan.c` at bounded control-flow and
argument scope. No confirmed discrepancy was found and no source patch was
made. Runtime isolation counts, LRU choice, page references, buffer-head
state, kswapd/direct-reclaim context, and reclaimed page totals are unknown.
This does not establish object/compiler parity. Static only; no build, test,
config generation, device operation, boot, or flash.
