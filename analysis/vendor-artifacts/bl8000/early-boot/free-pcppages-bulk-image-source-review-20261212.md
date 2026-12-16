# Factory `free_pcppages_bulk()` Image/source review — 2026-12-12

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `free_pcppages_bulk()` to
`0xffffff800839c87c`; body ends at `0xffffff800839cf0f` (421 instructions).
One Ghidra 12.2 read-only/no-analysis pass against the saved project produced
`free-pcppages-bulk-ghidra-export-20261212.{json,s,c}` and
`free-pcppages-bulk-ghidra-xrefs-20261212.tsv` (six incoming refs). Active
source `mm/page_alloc.c` SHA-256:
`e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`.
Captured factory config has `DEBUG_VM=n`, `PAGE_OWNER=n`,
`PAGE_POISONING=n`, `DEBUG_PAGEALLOC=n`, `KASAN=n`, and `TRACEPOINTS=y`.

This function is called by the already-reviewed order-zero
`free_unref_page_commit()` when the per-CPU high count is reached; it also has
other factory callers, which this report does not attribute to a runtime
allocation.

## Checked branch and source correspondence

The Image's main phases correspond to active `free_pcppages_bulk()` at
`mm/page_alloc.c:1168–1248`:

1. Clamp the requested batch to the current PCP count. Select PCP lists in
   round-robin migratetype order, increase the batch allowance while lists are
   empty, remove pages from the list tail and decrement `pcp->count`.
2. Run the bulk page-free validator. Bad pages are diagnosed and excluded;
   valid pages are linked on a temporary list. Prefetch the buddy only for the
   first `pcp->batch` pages.
3. Acquire the zone lock and snapshot whether the zone has isolated
   pageblocks. Walk the temporary list safely, use the stored PCP migratetype,
   and re-read the pageblock type where isolation can have changed.
4. The source's inlined `__free_one_page()` logic updates free-page accounting,
   checks/merges buddies subject to pageblock/isolate constraints, updates the
   free-area lists and order counters, then dispatches
   `trace_mm_page_pcpu_drain(page, 0, migratetype)` for each released page.
   Finally release the zone lock.

Factory call targets corroborate `bad_page()` at `0xffffff800839c71c`,
`__mod_zone_page_state()` at `0xffffff80083b816c`, list validation helpers,
and the raw zone lock/unlock calls. Factory `CONFIG_DEBUG_VM=n` removes the
source assertion against an isolated PCP page; the isolate-aware pageblock
selection/merge logic remains in the compiled path. The source event prototype
is `include/trace/events/kmem.h:173–190`.

The factory body and active source agree at bounded control-flow/data-flow
scope; no confirmed source discrepancy was found and no patch was made.

## Limits and next edge

This checks PCP extraction, validation, temporary batching, zone locking,
isolate-aware free-area return and drain trace arguments. It does not audit the
internals of `bad_page()`, `pfn_valid()`, list corruption reporters or trace
callback registration, and it does not prove runtime PCP contents or isolate
state. The separate higher-order `__free_pages_ok()` and `free_one_page()`
paths are subsequently reviewed in
`free-pages-ok-higher-order-image-source-review-20261212.md` and
`free-one-page-image-source-review-20261212.md`. The larger allocator/boot
audit remains open. No build, test, generated config, device operation, boot
or flash was performed.
