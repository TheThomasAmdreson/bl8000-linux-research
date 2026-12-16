# Factory direct-reclaim begin/end tracepoints — Image/source review

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `try_to_free_pages` at `0xffffff80083ac1e8`; both tracepoint
dispatch bodies are inlined.  
Active factory-reconstruction source: `mm/vmscan.c`, SHA-256
`8941df3077aed8ecefd43fc4ccbab29d7a1aa30fa1f3a24f0bea9f51ef51d3c2`.

## Evidence and missing facets

The saved factory export
`try-to-free-pages-ghidra-export-20261212.txt` already includes raw
instructions and pseudocode for both `try_to_free_pages()` and
`do_try_to_free_pages()`, with function-entry xrefs retained separately in
`try-to-free-pages-ghidra-xrefs-20261212.txt`. The missing facets were exact
event field xrefs and the factory descriptors/names. A read-only Ghidra 12.2
ReferenceManager pass against the saved project established callsite reads
for both keys and funcs fields; see
`try-to-free-pages-tracepoint-xrefs-20261213.txt`. Factory KALLSYMS and the
descriptor words decoded from the hashed Image are in
`try-to-free-pages-tracepoint-kallsyms-lookup-20261213.txt` and
`try-to-free-pages-tracepoint-image-data-20261213.txt`.

## Factory callsites and arguments

Factory KALLSYMS identifies `__tracepoint_mm_vmscan_direct_reclaim_begin` at
`0xffffff8009f5d658` and `__tracepoint_mm_vmscan_direct_reclaim_end` at
`0xffffff8009f5d6d0`.

For begin, the branch checks the key at descriptor `+0x08`
(`0xffffff8009f5d660`) at callsite `0xffffff80083ac464`; if enabled and the
CPU-mask gate passes, it loads funcs at `+0x20`
(`0xffffff8009f5d678`) at `0xffffff80083ac4b8`. The callback receives
`(data, order, may_writepage, gfp_flags, classzone_idx)`. The inlined
`do_try_to_free_pages(zonelist, &sc)` executes after that callback walk.

For end, the key read is at `0xffffff80083ac55c` from descriptor `+0x08`
(`0xffffff8009f5d6d8`); funcs at `+0x20`
(`0xffffff8009f5d6f0`) are loaded at `0xffffff80083ac5a0`. The callback
receives `(data, nr_reclaimed)`, where the value comes from the just-returned
`do_try_to_free_pages()` result. Both walks use 24-byte callback records,
perform the indirect-call CFI slowpath check, update the trace recursion
counter, restore it on exit and honor the pending-reschedule condition.

Each factory descriptor consists of its name pointer followed by initial zero
static-key storage, regfunc, unregfunc and funcs fields. The decoded strings
are exactly `mm_vmscan_direct_reclaim_begin` and
`mm_vmscan_direct_reclaim_end`. Initial key/list contents do not establish
post-init tracepoint state.

## Active-source comparison

Active `mm/vmscan.c:3243–3259` emits
`trace_mm_vmscan_direct_reclaim_begin(order, sc.may_writepage, sc.gfp_mask,
sc.reclaim_idx)`, calls `do_try_to_free_pages()`, then emits
`trace_mm_vmscan_direct_reclaim_end(nr_reclaimed)`. The observed factory
callback values and ordering match.

Active `include/trace/events/vmscan.h:106–173` defines the begin template's
four fields and the end template's `unsigned long nr_reclaimed` field.
`include/linux/tracepoint-defs.h:24–37` supplies the matching descriptor and
callback-record layout; `include/linux/tracepoint.h:164–194,397–401` supplies
the callback-list walk, prepended data pointer and CPU-online condition. The
factory descriptor offsets, callback stride, gates, argument order and
begin/reclaim/end ordering match these source definitions at bounded scope.

## Result and limits

No source discrepancy or patch was found. This closes the two
direct-reclaim trace dispatch sub-edges within checklist row 845; the overall
allocator/migration/IRQ row remains Partial. The exact KALLSYMS addresses of
`cpu_number` and `__cpu_online_mask` occur in the factory pseudocode, but the
Ghidra xref pass was scoped to the descriptor key and funcs fields; indirect
per-CPU/online-mask data relationships are therefore not claimed as separate
ReferenceManager edges. Initial zero key/list does not prove runtime enablement,
registered callbacks, branch execution, or #103 attribution. Static only; no
build, test, generated config, device action, boot or flash.
