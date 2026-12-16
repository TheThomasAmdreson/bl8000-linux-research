# Factory GFP_CMA PCP priority — Image/source review (2026-12-12)

## Factory evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

The saved `get_page_from_freelist()` export records the branch at VA
`0xffffff8008399314..0xffffff8008399344` (Image offset `0x319314..0x319344`).
When GFP bit 24 is set and the current migration type is `MIGRATE_MOVABLE`
(value 1 in this Image), the caller first invokes
`get_populated_pcp_list(zone, pcp, 3)`, where type 3 is the factory CMA PCP
list; if no page is obtained, it retries with the original migration type.
The same function export shows the returned list's first page is removed before
the common page-validation/preparation path. Evidence is retained in
`get-page-from-freelist-stock-export-20261212.txt` and
`get-page-from-freelist-stock-xrefs-20261212.tsv`.

This is static caller behavior. The value 1 for movable and value 3 for CMA
are checked against the Image's `MIGRATE_CMA` helper/data flow and the same
numeric enum definitions present in the candidate sources; no archived config
is used to establish a runtime branch outcome.

## Confirmed active-source gap and minimal restoration

Before this change, active `include/linux/gfp.h` had no bit-24 `___GFP_CMA` /
`__GFP_CMA` definition and used a 23/24-bit GFP mask. Active
`rmqueue_pcplist()` passed only the requested migration type into
`__rmqueue_pcplist()` and ignored its `gfp_flags`, so it could not express the
factory's CMA-first path.

The active tree now restores the factory-required flag representation in
`include/linux/gfp.h:47,61,222–228`: bit `0x01000000`, a 25-bit mask, and the
existing `NOLOCKDEP` exclusion when lockdep is disabled. In
`mm/page_alloc.c:2981–3007`, the order-0 PCP allocation now tries
`MIGRATE_CMA` first only when both `__GFP_CMA` and `MIGRATE_MOVABLE` apply,
then falls back to the requested migration type. The CMA list branch is
guarded by `CONFIG_CMA`. Success accounting and IRQ restoration remain shared
after either attempt.

The patch is supported by the factory caller branch and its CMA helper path.
The same-named short helper in the Xiaomi and older BL8000 comparison source
was used only as a naming/API cross-check, not as evidence for device-specific
behavior.

## Remaining limits

The factory `get_populated_pcp_list()` body at `0xffffff800839d168` is much
larger than the donor wrapper. It includes refill, fallback, pageblock,
buddy-split and page-validation logic. Its complete semantic composition
against active `__rmqueue_pcplist()`/`rmqueue_bulk()`/`__rmqueue()` remains
open; see `get-populated-pcp-list-image-source-gap-review-20261212.md`.
This patch restores only the independently confirmed CMA-first caller policy,
not the entire callee body. No compile, generated config, test, device access,
boot, or flash was performed.
