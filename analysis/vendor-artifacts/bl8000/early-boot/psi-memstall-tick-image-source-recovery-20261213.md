# Factory `psi_memstall_tick()` source recovery

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory function: `psi_memstall_tick`, `0xffffff80082991fc..0xffffff800829934f`  
Saved export SHA-256: `6d94a99a2c1ced848cef0377a9778f41d0df7fd2a3834e3e98489dc6c1b4eca3`; xrefs SHA-256: `236f1ffd855d7caddea909f4cf9dc08152fa5447133e95b2bf04e07873c80c65`.

Recovered the function in active `kernel/sched/psi.c` using the existing Image-reviewed `iterate_groups()` and `record_times()` helpers. The factory body walks the task's non-root cgroup ancestry and global `psi_system`, selects per-CPU storage by the passed CPU, wraps each update in the group's seqcount, and samples `sched_clock()`. `record_times(..., true)` adds active IO, memory, CPU and NONIDLE times, and caps an incomplete MEM_FULL sample to 4,000,000 ns (one jiffy at captured HZ=250), while an already-full bucket receives the full delta. The exact direct caller from factory KALLSYMS is `scheduler_tick` at `0xffffff80082690d0`, call at `0xffffff8008269218`; this proves a static call edge, not runtime execution.

The earlier `psi-memstall-tick-image-source-review-20261212.md` statement that active `psi.c` was absent is superseded. Active file SHA-256: `c74ea04d97b36448fe6c24294db1eb85985ab5580479f6b8318aa4b5d1825d9d`. This closes only the tick helper; no particular tick or #103 runtime is inferred. No build/test/config/device/boot/flash.
