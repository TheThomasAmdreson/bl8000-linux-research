# Factory `shrink_node()` and memcg/LRU orchestration

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS symbols: `shrink_node` VA `0xffffff80083af724`, Image offset
`0x32f724`; `shrink_node_memcg` VA `0xffffff80083acda4`, offset `0x32cda4`;
`shrink_active_list` VA `0xffffff80083aff30`, offset `0x32ff30`;
`shrink_inactive_list` VA `0xffffff80083b0464`, offset `0x330464`.  
Active source: `mm/vmscan.c` SHA-256
`8941df3077aed8ecefd43fc4ccbab29d7a1aa30fa1f3a24f0bea9f51ef51d3c2`.

## Evidence and call edges

One Ghidra 12.2 read-only/no-analysis batch exported pseudocode and raw
instructions for the four listed functions to
`shrink-node-chain-ghidra-export-20261212.txt`; exact entry xrefs are in
`shrink-node-chain-ghidra-xrefs-20261212.txt`. Factory KALLSYMS identities for
the call chain and helper targets are in
`shrink-node-chain-kallsyms-lookup-20261212.txt`.

The saved xrefs show `do_try_to_free_pages()` calls `shrink_node()` at
`0xffffff80083ac830`; another caller exists at `0xffffff80083ae500`.
`shrink_node()` calls `shrink_node_memcg()` at `0xffffff80083af81c`;
`mem_cgroup_shrink_node()` is a second caller. `shrink_node_memcg()` calls
`shrink_active_list()` three times and `shrink_inactive_list()` twice in its
main LRU scan, then has a final active-list balancing call. `shrink_inactive_list()`
calls `shrink_page_list()` at `0xffffff80083b0738` (Image address from its
retained listing). These are static call edges, not proof of a runtime scan.

Factory config SHA-256 is
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`; it has
`CONFIG_MEMCG=y`, `CONFIG_SWAP=y`, and `CONFIG_COMPACTION=y`. Config does not
prove compiler/object identity.

## Branch comparison

| Factory Image range / evidence | Verified behavior | Active source correspondence |
|---|---|---|
| `shrink_node`, `0x32f724..0x32fb4f` | Initializes per-scan counters, iterates memcgs under the target root, skips hard-protected groups, records soft-protected skips unless low reclaim is enabled, and calls the per-memcg scanner. It accounts slab reclaim and vmpressure, breaks limited reclaim at its target, processes kswapd dirty/writeback/congestion state, sets memcg congestion for the applicable limit-reclaim case, waits on congestion where allowed, loops through `should_continue_reclaim()`, and resets `kswapd_failures` on progress. | `mm/vmscan.c:2685–2859`; helper identities `mem_cgroup_iter`, `mem_cgroup_protected`, `shrink_node_memcg`, `shrink_slab`, `vmpressure`, and iterator break are KALLSYMS-confirmed. `cond_resched()` is configuration-sensitive; its exact runtime effect is not asserted here. |
| `shrink_node_memcg`, `0x32cda4..0x32d6e7` | Inlined scan-count logic builds anon/file active/inactive scan budgets, applies pressure and balance calculations, iterates bounded scan batches, invokes active versus inactive scanners with the LRU type/scan count, adjusts remaining anon/file targets after enough reclaim, and performs final inactive-anon/active balancing. | `get_scan_count()` / `shrink_node_memcg()`, `mm/vmscan.c:2273–2593`; `shrink_list()` dispatch at `:2245–2255`; final balancing at `:2586–2593`. `get_scan_count()` and `shrink_list()` are inlined in this Image body. |
| `shrink_active_list`, `0x32ff30..0x330463`; `shrink_inactive_list`, `0x330464..0x330a7f` | Their full isolation, LRU mutation, page-list call, putback, accounting and cleanup bodies now have a separate bounded comparison. The inactive-list call into `shrink_page_list()` passes `ttu_flags=0`, stats output, and `force_reclaim=false`. | Active-source bodies at `mm/vmscan.c:1893–2001` and `:2071–2169`; see `page-alloc-lru-list-scanners-image-source-review-20261212.md`. |

## Result and limits

The `shrink_node()` memcg orchestration and `shrink_node_memcg()` scan
selection/dispatch match the active source at bounded control-flow scope. No
confirmed discrepancy was found and no source patch was made. This report does
does not cover `shrink_page_list()`; its body has a separate bounded
Image/source review in `page-alloc-shrink-page-list-image-source-review-20261212.md`.
Neither report claims a runtime memcg, reclaim, kswapd, or page-selection event.
Static only; no build, test, config generation, device
operation, boot, or flash.
