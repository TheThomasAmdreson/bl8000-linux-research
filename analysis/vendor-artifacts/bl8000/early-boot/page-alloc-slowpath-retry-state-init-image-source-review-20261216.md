# Factory allocator retry-state initialization

Date: 2026-12-16  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Factory function: `__alloc_pages_nodemask`, VA `0xffffff800839815c`; checked state-entry slice `0xffffff80083986e0–0xffffff800839875c`.  
Raw listing SHA-256: `f2e14a75835be8b0e763b57f7c31975dbc84ebd2cd738211b3ce7c425f1af70b`; pseudocode SHA-256: `aa3264c657c9c208c70c5a8ca64e8ca648db03be6edeeb1b10997d01773aff61`.

## Factory flow and source mapping

The retained pseudocode and raw listing show the failed first direct-compaction
result converging on `0x8398744` before the retry loop. The Image initializes
its saved retry state as follows:

| Image branch / state | Reconstructed meaning | Active source |
|---|---|---|
| `0x83986e0–0x83986ec`, and the default arm through `0x8398744` | Zero initial progress/retry counters and set compaction priority to `1` (`DEF_COMPACT_PRIORITY`, `COMPACT_PRIO_SYNC_LIGHT`). This path includes skipped direct compaction and ordinary non-costly/non-`NORETRY` completion of the initial compaction decision. | `__alloc_pages_slowpath()` initializes `compaction_retries=0`, `no_progress_loops=0`, `compact_priority=DEF_COMPACT_PRIORITY` at `mm/page_alloc.c:4168–4171`; enum values in `include/linux/compaction.h:9–16`. |
| `0x8398700–0x8398710` into `0x8398744` | Set compaction priority to `2` (`INIT_COMPACT_PRIORITY`, `COMPACT_PRIO_ASYNC`) after a costly-order `__GFP_NORETRY` first compaction that did not return `COMPACT_DEFERRED`. The deferred case at `0x8398694–0x83986b0` exits instead. | The `costly_order && __GFP_NORETRY` handling at `mm/page_alloc.c:4222–4244`: deferred result goes to `nopage`, otherwise priority becomes `INIT_COMPACT_PRIORITY`. The branch itself is separately reviewed in `page-alloc-noretry-compaction-result-image-source-review-20261212.md`. |
| `0x8398744–0x8398758` | Writes the selected compact priority and zeroed retry counters into the stack locals; enters common retry label `0x839875c`. The locals flow as `compaction_retries`, `compact_priority`, and `no_progress_loops`; compiler stack names are inferred from assignments and later read/update sites, not asserted as debug metadata. | Retry loop begins at `retry:` after the initial compaction handling; the reset semantics and enum are at `mm/page_alloc.c:4168–4171`. |
| `0x839875c` | Tests `__GFP_KSWAPD_RECLAIM`; false skips the wake walk, true enters the zonelist/pgdat walk and calls `wakeup_kswapd()`. | `wake_all_kswapds()` at `mm/page_alloc.c:3914–3926`; caller at `0x83987a0` and helper behavior are already reviewed in `wakeup-kswapd-image-source-review-20261214.md`. The next instruction at `0x83987f4` enters the separately reported reserve-selection path. |

Active source hashes checked:

- `mm/page_alloc.c`: `e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`
- `include/linux/compaction.h`: `7bdca7c9f678eca4e716fff098c016cadd9c3f57e591f0af75635b3bb2bef391`

This completes only the selected state initialization and its transition into
the retry loop. It is consistent with the active source; no discrepancy or
patch was found. The `0x839875c–0x83987f4` wake path and `0x83987f4` onward
reserve/retry gates are cited from existing reports rather than re-audited.

## Limits

No task GFP flags, compaction result, priority, retry count, kswapd state, or
runtime branch is inferred. This does not close the full caller, helper
internals outside the cited reports, or compiled-object/layout parity. The
saved raw instructions and pseudocode were sufficient; no new Ghidra query,
build, test, generated config, device access, boot, or flash was needed.
