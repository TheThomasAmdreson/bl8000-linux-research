# Factory `out_of_memory()` selection and kill path review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Ghidra 12.2 saved-project archive SHA-256:
`034185c5f592c2c725ea13e6ab8e2929ed0e91c38d6211cbdf6c169ada3e495a`.  
Factory KALLSYMS: `out_of_memory`, VA `0xffffff8008393f68`, Image offset
`0x313f68`; function body `0xffffff8008393f68..0xffffff8008394217`.  
Active sources: `mm/oom_kill.c` SHA-256
`a53478bcf0fd4e133485eeb05a28804ba389a128e06c577db60c86e669b4e996`,
`mm/memcontrol.c` SHA-256
`8ee0adc2424901316c7d351559ed5c4504033bab721b89f2405244e889b104e5`,
`include/linux/oom.h` SHA-256
`16d4f7574be6ed21714b74b21736713eb369fabb593af7832b4f819c6b810123`.

## Evidence collected

The saved Ghidra project was queried with `analyzeHeadless -readOnly -noanalysis`;
the Image was not re-imported or re-analyzed. The function pseudocode and raw
instructions are in `out-of-memory-ghidra-export-20261212.txt`; incoming
references are in `out-of-memory-ghidra-xrefs-20261212.txt`. Direct helper
bodies/instructions and their incoming references were exported in one batch
to `out-of-memory-helper-chain-ghidra-export-20261212.txt` and
`out-of-memory-helper-chain-ghidra-xrefs-20261212.txt`, then the remaining
selection/kill helpers in one batch to `out-of-memory-kill-chain-ghidra-export-20261212.txt`
and `out-of-memory-kill-chain-ghidra-xrefs-20261212.txt`. Factory symbol
resolution is retained in `out-of-memory-kallsyms-targets-20261212.txt`,
`out-of-memory-helper-targets-stock-20261212.txt`, and
`out-of-memory-kill-targets-stock-20261212.txt`.

The `out_of_memory()` entry xrefs include the allocator call at
`0xffffff8008398ea4` in `__alloc_pages_nodemask()` and five other code
references (six code references total), plus one data reference; the complete saved-project list is in the
xref file. At the allocator call, `__alloc_pages_may_oom()` initializes
`oom_control.memcg = NULL`. The function body also supports memcg callers, so
both compiled paths are recorded below.

## Branch comparison

The factory config used for this comparison is
`diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
It has `CONFIG_MEMCG=y`, `CONFIG_CGROUPS=y`, and `# CONFIG_NUMA is not set`.
The factory `struct oom_control` accesses at offsets `+0x20`, `+0x28`, and
`+0x30` line up with `totalpages`, `chosen`, and `chosen_points` after the
first six pointer/integer fields in `include/linux/oom.h`.

| Factory Image behavior | Active source correspondence | Result |
|---|---|---|
| `0xffffff8008393f88..0x3f9c`: return false immediately when the global OOM-killer-disabled byte is set. | `out_of_memory()`, `mm/oom_kill.c:1069–1070`. | Match. |
| `0x3fa0..0x400c`: for global OOM only, invoke the notifier chain; a positive freed count returns true. | `:1072–1077`; the call target at `0xffffff800825a420` is KALLSYMS `blocking_notifier_call_chain`. | Match. |
| `0x3fac..0x3fd0`: if `task_will_free_mem(current)`, mark current as victim, queue the OOM reaper, and return true. | `:1084–1088`; helpers at `0xffffff8008394218`, `0xffffff8008394334`, and `0xffffff80083944e8` resolve to `task_will_free_mem`, `mark_oom_victim`, and `wake_oom_reaper`. Their exported branches match the task/mm state, `MMF_OOM_SKIP`, `mm_users`, shared-mm scan, victim mark, and reaper-queue sequence at bounded scope. | Match. |
| `0x3fd4..0x4014`: preserve the GFP_NOFS/IO-less early return for a non-memcg OOM, while allowing memcg OOM through; set total-page denominator from global RAM+swap or `mem_cgroup_get_max() ?: 1`. | `:1090–1104` and `constrained_alloc()` `:260–315`; the exported helper at `0xffffff80083f63b8` resolves to `mem_cgroup_get_max()`, with source in `mm/memcontrol.c:1380–1398`. With factory NUMA disabled, the source's policy/cpuset branches after the memcg/global denominator are compiled out; Image constraint values are none (`0`) or memcg (`3`). | Match for captured config. |
| `0x4048..0x4090`: apply `panic_on_oom` policy, skip panic for order `-1` (SysRq), and select “system-wide” versus “compulsory” message. | Inlined `check_panic_on_oom()`, `:1019–1039`; enum none is `0`, memcg `3`. | Match. |
| `0x4094..0x40a8`: optional allocating-task fast path requires global OOM, sysctl enabled, current `mm`, killable current, and `oom_score_adj != -1000`; acquire task reference and kill it with the special message. | `:1109–1116`; the reference-count increment and `oom_kill_process()` call are present in the Image. | Match. |
| `0x40ac..0x40dc`: global OOM scans the process list under RCU and stops when the callback requests abort; memcg OOM delegates to `mem_cgroup_scan_tasks()`. | Inlined `select_bad_process()`, `:372–387`; factory memcg iterator at `0xffffff80083f5b7c` matches the source callback/early-stop protocol in `mm/memcontrol.c:1082–1116`. The direct callback pointer is the factory CFI entry for `oom_evaluate_task`. | Match. |
| `0xffffff8008395848`: skip unkillable candidates; stop with sentinel `chosen = -1` when an existing non-SysRq OOM victim is not reaped; prioritize `oom_task_origin`; otherwise rank by `oom_badness`, keep the highest score, and prefer group leaders on ties. | `oom_evaluate_task()`, `:317–366`; `oom_badness()` at `:205–248`. Factory `oom_badness` at `0xffffff8008393ac0` includes eligibility, task/mm state, `oom_score_adj`, RSS/swap/page-table scoring, and a minimum score of 1. | Match at bounded source-semantic scope. |
| `0x40e0..0x4138`: normalize chosen points by `totalpages`; if no candidate, dump diagnostics and panic only for non-SysRq global OOM; if a real candidate (not null or `-1`) exists, kill it with a global/memcg-specific message; return whether `chosen` is non-null. | Inlined `select_bad_process()` plus `out_of_memory()`, `:1118–1134`; dump helper at `0xffffff800839499c` resolves to `dump_header`. Its captured branches include task/zone diagnostics and optional task dump. | Match. |
| Factory `oom_kill_process()` at `0xffffff8008394668`: exiting candidate gets reserves/reaper handling; otherwise rate-limited header and kill message, eligible child with the greatest badness may replace parent, then selected memcg oom-group is handled. | `oom_kill_process()`, `:928–1014`; factory helper `__oom_kill_process()` is `0xffffff80083954ac`, child scores call `oom_badness()`, memcg-group helpers at `0xffffff80083f6a0c` / `0xffffff80083f6b54` resolve to `mem_cgroup_get_oom_group()` / `mem_cgroup_print_oom_group()`. The exported loop and cleanup/return paths agree at bounded scope. | Match. |
| Factory `oom_kill_memcg_member()` at `0xffffff8008395800`: skip `oom_score_adj == -1000` and global init; otherwise hold a task reference and call `__oom_kill_process()`. | `:918–926`; indirect callback entry is also recorded in the CFI table. | Match. |

`__oom_kill_process()` at `0xffffff80083954ac` includes the source's
`find_lock_task_mm()` handling, mm reference/event accounting, SIGKILL before
victim marking, task diagnostic, killing other user tasks that share the mm,
global-init pin protection, and conditional OOM-reaper wake. This comparison
uses the captured function pseudocode/instructions and the corresponding
source at `mm/oom_kill.c:835–911`; internal implementations of signal delivery,
mm event accounting, and the OOM-reaper worker are outside this bounded pass.

## Result and remaining boundary

No confirmed source discrepancy was found in the factory `out_of_memory()`
decision tree, candidate selection, or the selected-process/memcg-group
dispatch. No source patch was warranted. This closes the Image-to-source
comparison for this function's bounded branches, not the allocator's complete
OOM lifecycle. The next open allocator edges are the `tsk_is_oom_victim()` /
progress retry in `__alloc_pages_slowpath()` at `mm/page_alloc.c:4330–4340`,
the final no-page / `__GFP_NOFAIL` path, and the remaining reclaim/slowpath
callbacks. Whether any branch ran on a phone or reclaimed memory is unknown.
No build, test, generated config, device operation, boot, or flash was done.
