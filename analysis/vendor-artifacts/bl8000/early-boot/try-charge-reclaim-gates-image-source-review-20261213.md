# Factory `try_charge()` reclaim gates — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory symbol: `try_charge`, VA `0xffffff80083f738c`, range
`0xffffff80083f738c–0xffffff80083f7d73`.  
Active source: reconstructed `mm/memcontrol.c` and Linux headers listed below.

## Evidence and branches checked

Used the already retained read-only Ghidra export for the whole function:
`try-charge-ghidra-evidence-20261213.s`, `.c`, `.json`, and
`try-charge-ghidra-evidence-20261213-xrefs.tsv`. The Image hash above was
rechecked. No new Ghidra operation was needed: the existing export contains the
raw instructions, pseudocode, and entry-xref inventory for this address.

At `0xffffff80083f751c–0xffffff80083f7548`, after the counter attempts and
batch retry, Image takes the force-charge branch for GFP bit 19. Active
`include/linux/gfp.h` defines `___GFP_ATOMIC=0x80000`, the same bit. The
remaining tests in this block correspond to the gates in active
`should_force_charge()` (`mm/memcontrol.c:251–255`): OOM-victim status,
fatal-signal state, and `PF_EXITING`; the combined task-flags test also includes
`PF_MEMALLOC` (`include/linux/sched.h:1444,1452`, values `0x4` and `0x800`,
combined mask `0x804`). The branch destination is the function's force-charge
tail. The Image accesses task/signal fields by offsets; this comparison does
not independently recover a complete `task_struct` layout.

At `0xffffff80083f754c–0xffffff80083f7554`, absence of GFP bit 21 or a nonzero
task memcg-OOM pointer branches to the no-memory path. This agrees with active
`gfpflags_allow_blocking()` (`include/linux/gfp.h:330–333`,
`___GFP_DIRECT_RECLAIM=0x200000`) and `task_in_memcg_oom()`
(`include/linux/memcontrol.h:544–547`).

For the remaining path, Image emits the `MEMCG_MAX` event update and notification
before calling `try_to_free_mem_cgroup_pages()` at
`0xffffff80083ad6e8` from `0xffffff80083f7584`. The factory function identity
is independently listed in the retained Image/KALLSYMS caller index
`cpu-isolation-xref-function-index-20261206.txt`. The call arguments
are the selected over-limit memcg, `nr_pages`, `gfp_mask`, and the one-bit
`may_swap` state. This matches the active call at `mm/memcontrol.c:2262–2265`
and the event helper at `include/linux/memcontrol.h:770–775`. This establishes
the call edge and argument mapping; it does not assert reclaim progress or a
runtime counter value.

After the call, the Image compares the available memory margin with `nr_pages`;
when legacy memsw accounting is active it takes the smaller memory/memsw
margin, with over-limit counters yielding zero. That matches
`mem_cgroup_margin()` at `mm/memcontrol.c:1231–1251`. A sufficient margin
retries the charge. Otherwise, a not-yet-drained local state triggers one
call to `drain_all_stock()` at `0xffffff80083fb794` (caller
`0xffffff80083f7994`) and retries, matching `mm/memcontrol.c:2270–2274`;
the helper identity is independently listed in the retained Image/KALLSYMS
caller index `cpu-isolation-xref-function-index-20261206.txt`. Next, GFP bit 12
(`___GFP_NORETRY=0x1000`,
`include/linux/gfp.h:31`) skips further retry and enters `nomem`. If reclaim
reported pages and the request is at most 8 pages, Image retries; the threshold
matches `nr_pages <= (1 << PAGE_ALLOC_COSTLY_ORDER)` with
`PAGE_ALLOC_COSTLY_ORDER=3` (`include/linux/mmzone.h:37`, active source
`mm/memcontrol.c:2275–2288`). The following task-account-move wait and retry/OOM
logic are outside this review.

## Result and limits

The force/no-reclaim gates, direct reclaim call ABI, post-reclaim margin test,
one-time stock drain, `__GFP_NORETRY` exit, and small-request reclaim retry
match active source at bounded semantic scope. No confirmed discrepancy was
found and no source patch was made. This does not close `try_charge()` or
check its remaining task-move wait, retry exhaustion, memcg-OOM, force-charge,
and restock branches. It also does not prove that the selected GIC allocation
executes this memcg path, nor infer runtime task flags, counters, stock,
reclaim progress, or OOM state. Static only; no build, test, config generation,
device operation, boot, or flash.
