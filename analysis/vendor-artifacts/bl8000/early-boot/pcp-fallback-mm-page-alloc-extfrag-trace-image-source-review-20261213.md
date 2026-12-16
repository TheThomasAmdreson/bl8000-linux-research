# Factory PCP fallback `mm_page_alloc_extfrag` tracepoint — Image/source review

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `get_populated_pcp_list`, VA `0xffffff800839d168`, body
`0xffffff800839d168..0xffffff800839e013`.  
Saved pseudocode/listing SHA-256:
`bf1063f535f9b950572a7c8859a445205fb373aaf38665f55f59e17b45cb5e55`.

## Factory tracepoint identity and selected fallback branch

In the fallback-selection path, the Image dispatches a callback list using
five event arguments plus the callback-private data. The saved pseudocode
shows `(data, page, 0, current_order, start_migratetype, fallback_migratetype)`;
the callback CFI hash at the slowpath is `0x26afefd602e75004`. The call follows
the Image's selected fallback/pageblock-steal handling and passes the exact
order/type values held by that branch. Runtime fallback selection is not
asserted.

Factory KALLSYMS resolves descriptor VA `0xffffff8009f5dae0` as
`__tracepoint_mm_page_alloc_extfrag`; exact symbol and adjacent names are in
`trace-mm-page-alloc-extfrag-kallsyms-lookup-20261213.txt`. The Image reads
the key state at descriptor `+0x8` and callback head at `+0x20`, and iterates
24-byte callback records. These match active `struct tracepoint` and
`struct tracepoint_func` in `include/linux/tracepoint-defs.h:30–37` and
`tracepoint-defs.h:24–28`.

## Active-source comparison

Factory active-source counterpart is `__rmqueue_fallback()` in
`mm/page_alloc.c:2492–2517`. Following `steal_suitable_fallback()`, it calls
`trace_mm_page_alloc_extfrag(page, order, current_order,
start_migratetype, fallback_mt)`. Active `include/trace/events/kmem.h:277–288`
declares the same five arguments in that order. Factory callback arguments map
to that prototype: selected page, requested order zero for the PCP refill,
candidate free-area order, requested migration type, and chosen fallback
migration type. The event identity is independently fixed by the factory
KALLSYMS descriptor symbol rather than inferred from a donor tree.

The tracepoint enabled-state gate, callback-list dispatch, CFI check, argument
order and placement after fallback stealing agree with active source at
bounded scope. Whether the event was enabled or had registered callbacks on a
boot remains unknown. No source discrepancy or patch was found. This closes a
second trace-callback sub-edge in the PCP refill path; the broader allocator/
IRQ checklist row remains Partial for remaining slowpath, reclaim/accounting
scope and runtime outcomes. Static only; no build, test, generated config,
device action, boot or flash.
