# Factory allocator slowpath local predicates and initial flags

Date: 2026-12-16  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Factory function: `__alloc_pages_nodemask`, VA `0xffffff800839815c`; audited slice `0xffffff8008398410–0xffffff80083984c8`, with later-use checks through `0xffffff8008398964`.  
Saved raw listing SHA-256: `f2e14a75835be8b0e763b57f7c31975dbc84ebd2cd738211b3ce7c425f1af70b`.  
Saved pseudocode SHA-256: `aa3264c657c9c208c70c5a8ca64e8ca648db03be6edeeb1b10997d01773aff61`.

## Evidence and comparison

Reused the retained raw listing and Ghidra pseudocode for the exact factory
Image; no new Ghidra query was needed. The warning/continuation at
`0x8398400–0x8398418` is already documented separately. The current slice
starts at the post-warning GFP-mask clear, constructs slowpath predicates and
initial allocation flags, and stores them in the function frame before
`retry_cpuset`.

| Image evidence | Meaning established from dataflow | Active-source correspondence |
|---|---|---|
| `0x8398410–0x839841c`; saved effective mask at `[sp+0x64]` | When the invalid `__GFP_ATOMIC|__GFP_DIRECT_RECLAIM` combination reaches the warning continuation, clear the atomic bit; otherwise preserve the mask. | `__alloc_pages_slowpath()` warning and mask correction at `mm/page_alloc.c:4160–4166`; matches `gfp_mask &= ~__GFP_ATOMIC`. |
| `[sp+0x0c]`; later read at `0x8398ca4` | `order > 3`, i.e. `costly_order`. | `PAGE_ALLOC_COSTLY_ORDER=3` and `costly_order` declaration at `mm/page_alloc.c:4149`; `include/linux/mmzone.h:32–37`. |
| `[sp+0x10]`; later read at `0x8398c84` | 16 when `order <= 3`, otherwise 4. In `should_compact_retry()`, this is the retry ceiling after dividing `MAX_COMPACT_RETRIES` (16) by four for costly orders. | `MAX_COMPACT_RETRIES=16` at `mm/page_alloc.c:3638`; costly-order reduction and comparison in `should_compact_retry()` at `3698–3740`. |
| `[sp+0x04]`; read at `0x8398684` after first direct-compaction call | Boolean is false only when the order is costly and `__GFP_NORETRY` is set. That is exactly the special case which must inspect `COMPACT_DEFERRED`; otherwise it proceeds to reclaim/retry. | `costly_order && (gfp_mask & __GFP_NORETRY)` handling after first direct compaction at `mm/page_alloc.c:4222–4244`; the result branch is separately reviewed in `page-alloc-noretry-compaction-result-image-source-review-20261212.md`. |
| `[sp+0x44]`; later read at `0x8398960` | Combined no-retry exit predicate: `__GFP_NORETRY` or (`costly_order` and not `__GFP_RETRY_MAYFAIL`). | Sequential early-exit tests at `mm/page_alloc.c:4294–4302`. The Image combines their boolean result before the retry decision. |
| `[sp]`, `[sp+0x18]`, `[sp+0x24]`; selected at `0x83984e8–0x83984f8` and RT arm `0x8398714–0x8398728` | Base `ALLOC_CPUSET | (gfp_mask & __GFP_HIGH)`; RT/non-interrupt arm adds `ALLOC_HARDER`; atomic arm drops `ALLOC_CPUSET` and adds `ALLOC_HARDER` unless `__GFP_NOMEMALLOC` is set. `ALLOC_HIGH` equals `__GFP_HIGH` in this code. | Inlined `gfp_to_alloc_flags()` at `mm/page_alloc.c:3930–3959`; constants in `mm/internal.h:473–496`; this flag construction is also reviewed in the initial-retry report. |
| `[sp+0x28]`; read at `0x839850c` | Encoded GFP migration-class bits used to determine whether to add the CMA allocation flag. | `gfpflags_to_migratetype(gfp_mask) == MIGRATE_MOVABLE` condition in `gfp_to_alloc_flags()` at `mm/page_alloc.c:3961–3965`; `CONFIG_CMA=y` is established by the saved Image-embedded IKCONFIG cited in the initial-retry report. |
| `[sp+0x14]`, `[sp+0x1c]`, `[sp+0x20]` | Stored inputs include `__GFP_RETRY_MAYFAIL`, `__GFP_NOMEMALLOC`, and the no-direct-reclaim/`__GFP_HARDWALL` adjusted mask used by later fallback branches. Only their initialization and identified later uses are recorded here; this report does not rename every compiler spill as a C local. | GFP definitions in `include/linux/gfp.h:29–40`; the no-fail/fallback logic is elsewhere in the function and is covered separately. |

Active source hashes checked:

- `mm/page_alloc.c`: `e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`
- `mm/internal.h`: `06d17ce0239f52f53126cc29fa8e112567c096adb5b83b3805107c93a6ee74f6`
- `include/linux/gfp.h`: `2ecd03d575e90a89a5c9781fd250be7a38b2a98c63cbd343b0cf46a9df4c2108`
- `include/linux/compaction.h`: `7bdca7c9f678eca4e716fff098c016cadd9c3f57e591f0af75635b3bb2bef391`
- `include/linux/mmzone.h`: `c163949562161345056cae63509fe8677eb95c4ad16ef5de3588fb6b5f0de940`

The comparison is consistent with the active source at this bounded control-
and data-flow scope. In particular, the saved frame values are not treated as
source variable names: the identities above are inferred from their bit
expressions, later uses, and the corresponding source conditions. No
confirmed discrepancy or source patch resulted.

## Limits

This does not prove which flags, order, scheduler state, interrupt state,
zone, or branch occurred at runtime. It does not establish full compiled
object/layout parity or complete instruction-to-source coverage for the
1,021-instruction caller. Ghidra xrefs and a new export were unnecessary for
these intra-function straight-line assignments and direct local uses. No
build, test, generated config, device access, boot, or flash was performed.
