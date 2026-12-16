# Factory PSI memstall tick review

> **Active reconstruction status update (2026-12-13):** this report's
> historical statement that the active tree has no `kernel/sched/psi.c` is no
> longer current. The partial file now includes the Image-reviewed
> `record_times()` helper, recovered with the factory `sched_clock()` source;
> it remains unwired and is not yet called by a restored tick/group path.

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Function: `psi_memstall_tick`, KALLSYMS VA `0xffffff80082991fc`, Image offset `0x2191fc`  
Body: `0xffffff80082991fc..0xffffff800829934f`

The saved Ghidra 12.2 project was queried read-only/no-analysis. Pseudocode and
raw instructions are in `psi-memstall-tick-stock-export-20261212.txt` (SHA-256
`6d94a99a2c1ced848cef0377a9778f41d0df7fd2a3834e3e98489dc6c1b4eca3`); xrefs
are in `psi-memstall-tick-stock-xrefs-20261212.tsv` (SHA-256
`236f1ffd855d7caddea909f4cf9dc08152fa5447133e95b2bf04e07873c80c65`).
Factory KALLSYMS resolves its single incoming call at `0xffffff8008269218` to
`scheduler_tick` (`0xffffff80082690d0`); the other incoming reference is data.
Caller lookup is in `psi-memstall-tick-caller-lookup-20261212.txt`.

The body walks the task's cgroup ancestors and global `psi_system`, selects
per-CPU storage using `__per_cpu_offset[cpu]`, brackets updates with the
per-CPU sequence counter, reads `sched_clock`, and advances `state_start`.
It adds elapsed time to active IO-some/IO-full, memory-some, CPU-some and
non-idle buckets. During a memstall tick, when memory pressure is active but
not already full, it adds `min(delta, 4,000,000 ns)` to the memory-full bucket;
when another state flag says memory-full is already active, it uses the full
delta. This is the special PSI reclaim-time sample in `record_times(...,
memstall_tick=true)`.

The code flow matches `psi_memstall_tick()` and `record_times()` in the
available 4.19 comparison at `sources/bl8000-linux-4.19/kernel/sched/psi.c:629–673,794–807`.
The `4,000,000 ns` cap matches one jiffy from the provenance-backed stock
`CONFIG_HZ=250` artifact. The Image body is the authority; the donor source
only helps label the logic. The static caller edge from `scheduler_tick` does
not establish that a memstall tick happened on a particular boot.

The active `linux-4.19.191-stock-reconstruction` tree still has no
`kernel/sched/psi.c`; this function remains to be reconstructed together with
its state and scheduler/cgroup interfaces. No build, test, config generation,
device access, boot, or flash was performed.


## 2026-12-13 source recovery

The previously open tick helper is now restored in active `kernel/sched/psi.c`
using Image-reviewed `iterate_groups()` and factory `sched_clock()`-based
`record_times()`. See `psi-memstall-tick-image-source-recovery-20261213.md`;
the older statement that no active PSI file exists is superseded.
