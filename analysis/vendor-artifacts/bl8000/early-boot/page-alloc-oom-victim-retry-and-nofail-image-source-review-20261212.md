# Factory allocator OOM-victim retry and final no-page path

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `__alloc_pages_nodemask`, VA `0xffffff800839815c`, Image
offset `0x31715c`; reviewed listing slice `0xffffff8008398ea0..0xffffff8008399160`.  
Active source: `mm/page_alloc.c:3617–3631,4321–4391` and
`mm/internal.h:473–496`; `__alloc_pages_cpuset_fallback()` is at
`mm/page_alloc.c:3526–3543`. Active `mm/page_alloc.c` SHA-256:
`e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`.
Factory config SHA-256:
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.

## Saved evidence used

No new Ghidra export was needed. The previously saved complete
`__alloc_pages_nodemask()` export contains 1,021 instructions, pseudocode,
incoming references and body ranges in
`page-alloc-nodemask-image-export-20261212.json` (SHA-256
`f17b5934ce24bdb2c60652ba9c7cbd0593ee65e07d5b0f8acbbb5aa1052efe78`), with
raw instructions also retained in
`page-alloc-nodemask-stock-disassembly-20261212.s`. Exact helper names for this
slice are in `page-alloc-final-failure-targets-stock-20261212.txt`: the calls
at `0xffffff8008399164`, `0xffffff80083094c8`, and `0xffffff8008397fd0` resolve
to `get_page_from_freelist`, `cpuset_nodemask_valid_mems_allowed`, and
`warn_alloc` respectively. The Image was not re-imported or re-analyzed.

## Checked branch

| Factory Image offsets | Verified behavior | Active source |
|---|---|---|
| `0x318ea0..0x318f30` | After the inline OOM call, a true result sets progress; for `__GFP_NOFAIL` the allocator tries `get_page_from_freelist()` with flags `0x44` then `0x04`, otherwise it records progress and releases `oom_lock`. If OOM returns false, a no-fail request takes the `WARN_ON_ONCE` site. | `__alloc_pages_may_oom()`, `mm/page_alloc.c:3617–3631`; `ALLOC_NO_WATERMARKS=0x04`, `ALLOC_CPUSET=0x40`. This is the same prior OOM fallback reviewed in `page-alloc-oom-guards-image-source-review-20261212.md`. |
| `0x318f34..0x318f78` | If `current->signal->oom_mm` is set, stop retrying only when `alloc_flags == ALLOC_OOM` (`0x08`) or `gfp_mask & __GFP_NOMEMALLOC` is set. Otherwise retry if OOM/reclaim reported progress; with no progress go to the common no-page path. | `__alloc_pages_slowpath()`, `mm/page_alloc.c:4330–4340`; `tsk_is_oom_victim()` is the non-null `signal->oom_mm` check. `ALLOC_OOM=0x08` under factory `CONFIG_MMU`; `__GFP_NOMEMALLOC=0x10000`. |
| `0x318fb8..0x319064` | Common no-page path first checks cpuset/nodemask races. Invalid nodemask is cleared and the allocator retries; a changed cpuset sequence also retries. | `check_retry_cpuset()` call at `mm/page_alloc.c:4343–4345`; the exact helper branch was previously compared in `page-alloc-cpuset-retry-image-source-review-20261212.md`. |
| `0x318fe8..0x319038` | If `__GFP_NOFAIL` is absent, continue to the final `warn_alloc()`/NULL return. With NOFAIL, warn/trap for lack of direct-reclaim ability, `PF_MEMALLOC`, or `order > 3`; then try freelist flags `0x50` (`ALLOC_HARDER|ALLOC_CPUSET`) followed by `0x10` (`ALLOC_HARDER`). | `mm/page_alloc.c:4351–4382`; `__GFP_NOFAIL=0x800`, `ALLOC_HARDER=0x10`, `ALLOC_CPUSET=0x40`, `PAGE_ALLOC_COSTLY_ORDER=3`. The two freelist calls use factory `get_page_from_freelist` at `0xffffff8008399164`. |
| `0x319038..0x319160` | If both NOFAIL fallback attempts fail, the flow returns to the allocator retry loop. `cond_resched()` contributes no call in the captured factory configuration because `CONFIG_PREEMPT=y` and `CONFIG_DEBUG_ATOMIC_SLEEP` is unset; if NOFAIL is not set, `warn_alloc()` receives the GFP mask, nodemask and order-specific message before the NULL return. | `mm/page_alloc.c:4384–4391`; `include/linux/sched.h:1764–1773`; both config facts are in the authenticated factory config. `warn_alloc()` is KALLSYMS-confirmed at `0xffffff8008397fd0`. |

The inline `__alloc_pages_may_oom()` no-fail fallback and the later slowpath
NOFAIL fallback are distinct: the former uses `ALLOC_NO_WATERMARKS` (`0x44`
then `0x04`) after an OOM result; the latter uses `ALLOC_HARDER` (`0x50` then
`0x10`) after reaching the final no-page path. Both argument sequences are
visible in the same factory function export and match the active source.

## Result and limits

The factory OOM-victim retry gate, cpuset recheck, NOFAIL warning guards,
reserve fallback order, retry edge, and ordinary final warning/NULL path match
the active source at bounded scope. No source discrepancy or patch was found.
This does not close the whole 1,021-instruction allocator function: remaining
slowpath branches, full final `warn_alloc()` implementation, allocation
accounting/trace callbacks and reclaim alternatives remain separate items.
No runtime OOM victim, allocation result, or warning is inferred. No build,
test, generated config, device action, boot, or flash was done.
