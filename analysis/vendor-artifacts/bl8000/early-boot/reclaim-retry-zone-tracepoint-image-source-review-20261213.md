# Factory allocator `reclaim_retry_zone` tracepoint — Image/source review

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `__alloc_pages_nodemask` at `0xffffff800839815c`; the
slowpath and `should_reclaim_retry()` are compiler-inlined.  
Tracepoint descriptor: `__tracepoint_reclaim_retry_zone` at
`0xffffff8009f5d478`.  
Active tree: `mm/page_alloc.c` SHA-256
`e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`;
`include/trace/events/oom.h` SHA-256
`7c9cb2f2be10bdf5b1932f5fc7bb94dd26624a1b226edf80fbe8a5ab9de2a47a`.

## Evidence and missing facets

The saved complete factory function export already contained raw instructions,
pseudocode and incoming function xrefs:
`page-alloc-nodemask-stock-disassembly-20261212.s`,
`page-alloc-nodemask-stock-pseudocode-20261212.c`,
`page-alloc-nodemask-stock-xrefs-20261212.tsv`, and
`page-alloc-nodemask-image-export-20261212.json` (1,021 instructions; export
JSON SHA-256 `f17b5934ce24bdb2c60652ba9c7cbd0593ee65e07d5b0f8acbbb5aa1052efe78`).
The missing facets for this edge were exact data xrefs to the tracepoint's key
and callback-list fields and an event-specific factory descriptor/name
decode. A single Ghidra 12.2 `-readOnly -noanalysis` pass against the saved
project supplied xrefs to descriptor `+0x08` and `+0x20`; its output is
`reclaim-retry-zone-tracepoint-xrefs-20261213.txt`. Ghidra 12.1.4 could not
open the newer saved project; no project conversion, import or analysis was
performed.

The factory KALLSYMS lookup and descriptor bytes are retained in
`reclaim-retry-zone-kallsyms-lookup-20261213.txt` and
`reclaim-retry-zone-tracepoint-image-data-20261213.txt`.

## Checked factory branch

At `0xffffff8008398a48`, the inlined branch reads the tracepoint static-key
storage at descriptor `+0x08`, compares the count with 1 and skips the
callback path when it is below 1. The next gate at
`0xffffff8008398a58..0xffffff8008398a80` uses the per-CPU offset and a bit test
to gate dispatch on CPU membership, matching the
`cpu_online(raw_smp_processor_id())` condition in active `DECLARE_TRACE()`.
When both gates pass, the code increments the current task's trace recursion
counter, loads the callback-list pointer from descriptor `+0x20` (confirmed
by the Ghidra reference at `0xffffff8008398a94`), walks 24-byte
`tracepoint_func` records, and makes each indirect callback through the CFI
slowpath. The recursion count is decremented on the common exit; the pending
reschedule condition takes the reschedule helper.

The callback argument registers at `0xffffff8008398abc..0xffffff8008398ad8`
carry `(data, zoneref, order, reclaimable, available, min_wmark,
no_progress_loops, wmark_check)`. This is the generic tracepoint callback
form, with `data` prepended to the seven event parameters. KALLSYMS names the
descriptor and its pointer/name metadata for this exact factory Image.

The descriptor's five words are at offsets `+0x00..+0x20`: name pointer,
static key, registration callback, unregistration callback, and callback-list
pointer. The Image initially stores the string `reclaim_retry_zone` and zero
in the latter four fields. These bytes do not establish later registration or
runtime tracing state.

## Active-source comparison

Active `mm/page_alloc.c:4055–4070` computes each zoneref's
`reclaimable = zone_reclaimable_pages(zone)` and
`available = reclaimable + NR_FREE_PAGES`, evaluates
`__zone_watermark_ok(...)`, then calls `trace_reclaim_retry_zone(z, order,
reclaimable, available, min_wmark, *no_progress_loops, wmark)`. The argument
order matches the factory callback registers.

Active `include/trace/events/oom.h:32–72` defines the same seven-argument
`TRACE_EVENT`, stores the zoneref-derived node and zone, and records order,
reclaimable, available, minimum watermark, no-progress loop count and the
watermark result. `include/linux/tracepoint-defs.h:24–37` defines the
`tracepoint_func` function/data/priority fields and `tracepoint` name/key/
registration/unregistration/functions layout. `include/linux/tracepoint.h:164–194`
walks callback records with `data` prepended and brackets dispatch with
notrace preemption disable/enable; `DECLARE_TRACE` at `:397–401` adds the
CPU-online condition. The factory field offsets, callback record stride,
argument sequence, static-key gate, CPU-online gate and dispatch/cleanup flow
match these active definitions at this bounded scope.

## Result and limits

No source discrepancy or patch was found. This closes the event-specific
factory call/descriptor dispatch edge within row 845; row 845 remains Partial
for other allocator, migration and accounting paths, object/layout parity and
the remaining GIC descriptor-allocation consumer path. The Image's initial
zero key/list does not prove post-init state, trace enablement, callback
execution, zone state, or whether the branch ran on attempt #103. The Ghidra
xref export explicitly links this function to the descriptor's key and funcs
fields. It does not return exact ReferenceManager edges from this body to the
KALLSYMS addresses of `cpu_number` or `__cpu_online_mask`; those names are
corroborated by the same Image's KALLSYMS and the active trace macro, while the
local per-CPU/bit-test sequence supports the semantic match. Computed
references not represented in ReferenceManager remain outside the result.
Static only; no
build, test, generated config, device action, boot or flash.
