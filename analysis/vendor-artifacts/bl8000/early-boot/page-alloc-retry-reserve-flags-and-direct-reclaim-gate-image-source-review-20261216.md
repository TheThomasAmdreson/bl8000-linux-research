# Factory allocator retry reserve flags and direct-reclaim gate

Date: 2026-12-16  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Factory function: `__alloc_pages_nodemask`, VA `0xffffff800839815c`; checked caller slice `0xffffff80083987f4–0xffffff8008398888` (Image offsets `0x3187f4–0x318888`).  
Active source: `mm/page_alloc.c:3987–4003,4248–4279`; flags in `include/linux/gfp.h`.

## Evidence reused

Used the retained factory raw instructions and pseudocode from
`page-alloc-nodemask-stock-disassembly-20261212.s`,
`page-alloc-nodemask-stock-pseudocode-20261212.c`, and
`page-alloc-nodemask-image-export-20261212.json`; no Ghidra session or new
export was needed. Their source is the exact Image above (export JSON SHA-256
`f17b5934ce24bdb2c60652ba9c7cbd0593ee65e07d5b0f8acbbb5aa1052efe78`). The
adjacent retry call to `wakeup_kswapd()` at `0xffffff80083987a0` is already
covered by `wakeup-kswapd-image-source-review-20261214.md`, so this review
starts after that zonelist walk.

Active source hashes checked:

- `mm/page_alloc.c`: `e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`
- `include/linux/gfp.h`: `2ecd03d575e90a89a5c9781fd250be7a38b2a98c63cbd343b0cf46a9df4c2108`

## Factory branch and source comparison

The saved listing shows the retry path loading its current `alloc_flags` at
`0x83987f4`, then applying the following gates:

| Factory Image addresses | Observed branch | Active source correspondence |
|---|---|---|
| `0x83987f8–0x8398840` | `__GFP_NOMEMALLOC` bit 16 suppresses reserve escalation. Otherwise `__GFP_MEMALLOC` bit 13 selects flags `0x04` (`ALLOC_NO_WATERMARKS`). Remaining branches inspect interrupt/softirq state, `PF_MEMALLOC`, and the current task's OOM-victim state; they select `ALLOC_NO_WATERMARKS` (`0x04`), `ALLOC_OOM` (`0x08`), or preserve the prior flags. | Inline `__gfp_pfmemalloc_flags()` and `oom_reserves_allowed()` at `mm/page_alloc.c:3987–4003,3968–3981`; active flag definitions in `include/linux/gfp.h`. This is a static branch comparison; no task state is inferred. |
| `0x8398844–0x8398858` | If the resulting allocation flags lack `ALLOC_CPUSET` (bit 6), or reserve flags replaced the ordinary flags, clear the allocation-context nodemask and recompute its preferred zoneref. A missing zone takes the no-page path at `0x8398c04`. | `retry:` reset in `mm/page_alloc.c:4253–4266`, followed by its `!preferred_zoneref->zone` no-page check. The binary condition is equivalent to `!(alloc_flags & ALLOC_CPUSET) || reserve_flags`. |
| `0x8398860–0x8398878` | Call `get_page_from_freelist(gfp_mask, order, alloc_flags, &ac)`; success joins the common page-return block. | Retry freelist attempt at `mm/page_alloc.c:4268–4271`; the call arguments are visible in the retained raw listing. |
| `0x8398878–0x8398888` | On a miss, branch to no-page if `__GFP_DIRECT_RECLAIM` bit 21 is clear; otherwise branch to no-page if current task has `PF_MEMALLOC`. Only the remaining path proceeds into direct reclaim at `0x839888c8`. | `can_direct_reclaim` and recursion guards at `mm/page_alloc.c:4273–4283`; the following call is separately reviewed in `page-alloc-direct-reclaim-psi-image-source-review-20261212.md`. |

This slice agrees with active source control/data flow. No confirmed
discrepancy was found and no source patch is warranted. The Image and source
both retain distinct `-GFP_NOMEMALLOC`, `GFP_MEMALLOC`, interrupt-context,
PF_MEMALLOC, and OOM-reserve cases; they must not be collapsed into a claim
that the GIC allocation takes any one of them.

## Limits

This closes only the retry reserve-selection, optional nodemask reset,
freelist retry and direct-reclaim eligibility edge. The earlier
`wake_all_kswapds()` loop is covered separately. It does not establish that
the retry path ran, which task/interrupt/OOM flags were set, whether a
zoneref or page was available, or whether direct reclaim occurred. Full
instruction-to-source mapping of `__alloc_pages_nodemask()`, lower allocator
helper/layout parity and GIC allocation/IRQ runtime outcome remain open. No
build, test, generated config, device access, boot, or flash was performed.
