# Factory PCP refill page-validation path — 2026-12-12

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory config: `diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`; the derived captured autoconf is `stock-config-exact-autoconf-20261205.h`.
- Caller `get_populated_pcp_list`: VA `0xffffff800839d168`; invalid-page call at `0xffffff800839df68`, Image offset `0x317f68`.
- Related direct `get_page_from_freelist` validation call: VA `0xffffff8008399fec`, Image offset `0x319fec`.
- Callee `bad_page`: VA `0xffffff800839c71c`, Image offset `0x31471c`; body ends `0xffffff800839c87b`.
- Saved evidence: existing `get-populated-pcp-list-stock-export-20261212.txt`, `get-page-from-freelist-stock-export-20261212.txt`, and new focused `bad-page-stock-export-20261212.txt` / `bad-page-stock-xrefs-20261212.tsv`.

The new Ghidra export reused the saved project in `-readOnly -noanalysis`
mode and exported only the missing `bad_page` body and incoming references.
It did not import or reanalyze the Image and did not modify the project.

## Verified caller branch

In the factory PCP refill body, a selected buddy page is accepted only when
its mapcount/type word is `-1`, mapping is null, reference count is zero,
the page-preparation flag check is clear, and its memcg pointer is null. A
valid page is linked onto the requested PCP list and increments the accepted
count. An invalid page chooses the corresponding reason string, passes the
page, reason, and bad-flags mask to `bad_page()`, and is not placed on the PCP
list. The refill iteration still contributes to the number removed from the
buddy allocator; only accepted pages contribute to `pcp->count`. This matches
active `check_pcp_refill()` → `check_new_page()` → `check_new_page_bad()` and
`rmqueue_bulk()` in `mm/page_alloc.c:1846–1925,2494–2534` under the captured
stock config (`CONFIG_MEMCG=y`, `CONFIG_DEBUG_VM` unset). The direct
`get_page_from_freelist()` caller has the same check-and-reject shape before
its retry path.

## Confirmed flag-mask discrepancy and source restoration

The factory caller tests the low 23 bits of `page->flags` and passes
`0x7fffff` as `bad_flags`. The authenticated captured config has
`CONFIG_ARCH_MEDIATEK=y`, `CONFIG_MACH_MT6877=y`,
`CONFIG_MEMORY_FAILURE` unset,
`CONFIG_IDLE_PAGE_TRACKING` unset, and no `CONFIG_ARCH_USES_PG_UNCACHED`.
Under those gates, the active generic enum has `NR_PAGEFLAGS == 21` (bits
0–20), so the prior active `PAGE_FLAGS_CHECK_AT_PREP` expression checked only
`0x1fffff`; it omitted bits 21 and 22 relative to the factory Image.

Restored the observed check range in
`include/linux/page-flags.h`: for `CONFIG_MACH_MT6877` with memory-failure
support disabled, `PAGE_FLAGS_CHECK_AT_PREP` additionally includes bits 21 and 22.
This changes no named flag definitions and makes the captured BL8000
configuration's checked mask `0x7fffff`, matching the Image. The meanings of
those two factory-checked bits are not established here; no names or semantics
are assigned to them.

## Factory `bad_page()` failure handling

The exported body implements a 60-message burst limit with suppressed-message
count and a 15,000-jiffy quiet interval (the captured stock `CONFIG_HZ=250`
makes this 60 seconds). On the reporting path it records current task and PFN,
emits the reason/page dump, intersects the supplied bad-flags mask with the
page flags, emits owner/module/stack diagnostics, resets the page mapcount to
`-1`, and calls the taint path with `(5, 1)`. This matches active
`mm/page_alloc.c:535–576` at bounded semantic scope, including the stock
rate-limit constants and final BAD_PAGE taint. Some internal factory call
targets remain unnamed in this report; their call ordering and argument flow
are retained in the raw export.

## Disposition and limits

The flag-range discrepancy is confirmed and the narrow source correction is
applied. The selected PCP refill validation/rejection path and `bad_page()`
caller-level behavior now match active source at bounded scope. This does not
close all allocator page preparation hooks, page-owner implementation, all
trace/stat callback paths, slowpath/reclaim/OOM, or runtime allocation
outcomes. No build, test, config generation, or device operation was
performed.
