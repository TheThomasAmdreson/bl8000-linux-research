# Factory PCP refill `mm_page_alloc_zone_locked` tracepoint — Image/source review

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `get_populated_pcp_list`, VA `0xffffff800839d168`, body
`0xffffff800839d168..0xffffff800839e013`.  
Saved export SHA-256:
`bf1063f535f9b950572a7c8859a445205fb373aaf38665f55f59e17b45cb5e55`;
incoming-xref SHA-256
`920511ccb720b4bbd2cf7422d8206c77e8f47f7b0e7c6bfe4e55d471e89e4517`.

## Factory tracepoint identity and branch

The saved pseudocode/listing shows the selected-page refill path dispatching a
tracepoint callback through a linked `tracepoint_func` list. The four callback
arguments are `(data, page, 0, migratetype)`: order is zero for this PCP refill
path. The callsite is at Image VA `0xffffff800839ddb8..0xffffff800839ddc8`,
with the CFI slowpath edge at `0xffffff800839ddd8..0xffffff800839ddec`.

Factory KALLSYMS resolves the containing descriptor at
`0xffffff8009f5da90` as exact symbol `__tracepoint_mm_page_alloc_zone_locked`;
the lookup and adjacent symbols are retained in
`trace-mm-page-alloc-zone-locked-kallsyms-lookup-20261213.txt`. The Image reads
the descriptor's key state at `+0x8` and callback head at `+0x20`; these offsets
match active `struct tracepoint` in `include/linux/tracepoint-defs.h:30–37`.
Each callback record advances by `0x18`, matching active
`struct tracepoint_func` fields (`func`, `data`, `prio`). The branch also
brackets callback iteration with the preemption/recursion count and performs
the normal pending-reschedule check after leaving the callback loop.

## Active-source comparison

Active `mm/page_alloc.c:2530–2541` calls
`trace_mm_page_alloc_zone_locked(page, order, migratetype)` in `__rmqueue()`
after buddy removal/fallback and before returning the page to the batch refill
caller. The event prototype in `include/trace/events/kmem.h:247–251` is
`(page, unsigned int order, int migratetype)`. The factory inline branch
occurs after selected buddy removal/splitting and passes page, order zero and
the selected migratetype, matching this event and call position. The event's
shared record/print definition is adjacent in `kmem.h`; no other event table
or hardware-specific behavior is inferred.

The static-key and callback-list gates, event identity, argument order and
placement match active source at bounded scope. Whether the tracepoint is
enabled or has callbacks at runtime is unknown. This closes one trace callback
sub-edge only; PCP refill validation, accounting and other allocator paths
remain covered by their separate reports and the allocator/IRQ checklist row
remains Partial. No source discrepancy or patch was found. No build, test,
config generation, device action, boot or flash was performed.
