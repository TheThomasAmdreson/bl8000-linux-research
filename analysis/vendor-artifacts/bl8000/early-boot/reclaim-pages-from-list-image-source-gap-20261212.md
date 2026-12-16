# Factory `reclaim_pages_from_list()` source gap

Date: 2026-12-12  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory KALLSYMS: `reclaim_pages_from_list` at `0xffffff80083abc98`;
`reclaim_pte_range` at `0xffffff800849cde0`.

The retained Ghidra body and incoming-reference export are
`reclaim-pages-from-list-ghidra-export-20261212.txt` and
`reclaim-pages-from-list-ghidra-xrefs-20261212.txt`. Two calls to
`reclaim_pages_from_list()` at `0xffffff800849ce78` and
`0xffffff800849cf6c` originate in factory `reclaim_pte_range()`. The wrapper
counts active/inactive pages on its input list, updates node page-state
counters, invokes `shrink_page_list(page_list, pgdat, &sc, 0x10, NULL, true)`,
puts back retained pages, frees pages whose refcount reaches zero, and reverses
the node-state accounting.

No function with this name or `reclaim_pte_range` was found in the active
`linux-4.19.191-stock-reconstruction` source tree, including `mm/vmscan.c` and
`mm/madvise.c`. The factory helper is an additional madvise/page-table caller;
it is outside the current LK→init→USB/allocator direct-reclaim closure. It is
therefore recorded as a separate source-reconstruction gap, not copied from a
nearby kernel and not patched in this boot-path pass. If later scope expands
to full factory madvise parity, recover the caller and helper together from
Image evidence. No runtime pageout claim is made.
