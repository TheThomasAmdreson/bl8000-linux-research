# Factory allocator `mm_page_alloc` tracepoint dispatch — Image/source review

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `__alloc_pages_nodemask`, VA `0xffffff800839815c`; selected
return-tail dispatch at `0xffffff80083982a0..0xffffff8008398378`.  
Factory descriptor: `__tracepoint_mm_page_alloc`, VA `0xffffff8009f5da68`.  
Active source: `mm/page_alloc.c:4492–4501`,
`include/trace/events/kmem.h:192–220`, and
`include/linux/tracepoint.h:164–194`.

## Evidence used

No new Ghidra export was needed. The saved complete function export has raw
instructions, pseudocode and entry xrefs in
`page-alloc-nodemask-stock-disassembly-20261212.s`,
`page-alloc-nodemask-stock-pseudocode-20261212.c`,
`page-alloc-nodemask-stock-xrefs-20261212.tsv`, and
`page-alloc-nodemask-image-export-20261212.json` (JSON SHA-256
`f17b5934ce24bdb2c60652ba9c7cbd0593ee65e07d5b0f8acbbb5aa1052efe78`). Factory
KALLSYMS names the descriptor; its exact decoded words and pointed-to name from
the hashed Image are saved in
`mm-page-alloc-tracepoint-descriptor-image-data-20261213.txt`.

## Checked Image branch

The common return path first conditionally charges a non-NULL page to kmem when
the static key and original GFP `__GFP_ACCOUNT` bit are set. A failed charge
frees the page and clears the result before trace dispatch; this prior branch
is recorded in `page-alloc-success-tail-image-source-review-20261212.md`.

At `0xffffff80083982a0..0xffffff80083982e4`, the Image reads the
`mm_page_alloc` tracepoint key at descriptor `+0x8` and skips dispatch when the
key count is not positive or the current CPU is not online. Factory KALLSYMS
resolves the latter gate's data to `cpu_number` at `0xffffff8009d3b028` and
`__cpu_online_mask` at `0xffffff8009d731a0`. When both gates pass, it increments
the current task's preemption/trace recursion count, loads the callback-list
head from descriptor `+0x20`, and
walks 24-byte (`0x18`) `tracepoint_func` records. The callback receives
`(data, page_or_NULL, order, alloc_gfp, migratetype)`. The Image has a CFI
slowpath branch for indirect callback calls. On leaving the list it decrements
the recursion count and calls the reschedule helper only for the pending
reschedule condition at `0xffffff8008398374..0xffffff8008398378`.

The raw descriptor words show `name="mm_page_alloc"`, with initial key,
registration callbacks and function-list pointer all zero. These are Image
initial contents only; later initialization can update key/list state.

## Active-source comparison

Active `mm/page_alloc.c:4499` calls
`trace_mm_page_alloc(page, order, alloc_mask, ac.migratetype)` after memcg
charge cleanup. The event prototype and argument order in
`include/trace/events/kmem.h:192–220` match the Image callback values. The
generic `__DO_TRACE` expansion in `include/linux/tracepoint.h:164–194` checks
the static key, disables preemption, reads the RCU callback list, invokes each
`(data, proto...)` callback, then reenables preemption. Active
`struct tracepoint` at `include/linux/tracepoint-defs.h:30–37` and
`struct tracepoint_func` at `:24–28` match the Image offsets (`key +0x8`,
`funcs +0x20`, 0x18-byte callback entries). Factory descriptor identity is
fixed by the BL8000 Image's own KALLSYMS and pointed-to string, not by a donor
kernel.

## Result and limits

The successful-return tracepoint's factory identity, descriptor layout,
key and CPU-online gates, callback argument order and bounded dispatch/cleanup
flow match the active source: `DECLARE_TRACE()` in
`include/linux/tracepoint.h:397–401` supplies
`cpu_online(raw_smp_processor_id())`, while `__DO_TRACE()` checks the static
key and walks callback records. No source discrepancy or patch was indicated.
The initial zero key/list does not prove what tracepoints are enabled after init
or whether callbacks run. This closes one accounting/trace dispatch sub-edge only; the
allocator/IRQ checklist row remains Partial for remaining slowpath/reclaim
source coverage, lower trace/callback details and runtime outcomes. Static
only; no build, test, generated config, device action, boot or flash.
