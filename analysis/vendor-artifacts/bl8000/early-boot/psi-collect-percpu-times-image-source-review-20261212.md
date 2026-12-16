# Factory PSI per-CPU aggregation review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Function: `collect_percpu_times`, KALLSYMS VA `0xffffff80082997a4`, Image offset `0x2197a4`  
Body: `0xffffff80082997a4..0xffffff8008299a1f`

The saved Ghidra 12.2 project was queried read-only/no-analysis. Pseudocode and
raw instructions are in `psi-collect-percpu-times-stock-export-20261212.txt`
(SHA-256 `d70716f341b80cecf09e5271c7b44aa14276230f35a8a45fe323bc7580e75e32`);
incoming references are in `psi-collect-percpu-times-stock-xrefs-20261212.tsv`
(SHA-256 `1ab1cd5b0ba41504a9192425d2f3e4a1479d339c89d40ee2fabbfcd0660c29f2`).
Ghidra reports 4 incoming references: calls from `psi_show`, `psi_avgs_work`,
and `psi_poll_work`, plus a data reference. The exact direct callee for
possible-CPU iteration is `cpumask_next`; each per-CPU read uses `sched_clock`
and the seqcount retry pattern.

The Image accumulates per-CPU changes for six PSI states, updates the
per-CPU time bucket, derives a changed-state mask, weights each CPU's time
sample by non-idle jiffies, divides by `max(total_nonidle, 1)`, and adds the
normalized values to the selected aggregator's group totals. The binary
multiplies/divides non-idle nanoseconds by `4,000,000`, which agrees with
`nsecs_to_jiffies()` for the provenance-backed stock `CONFIG_HZ=250` in
`stock-config-exact-autoconf-20261205.h` (SHA-256
`905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`).
The `changed_states` output is optional and receives the union of per-CPU
state changes when non-null.

This maps to `collect_percpu_times()` at
`sources/bl8000-linux-4.19/kernel/sched/psi.c:302–355` and the corresponding
Xiaomi reference implementation. The factory body confirms the reviewed
dataflow, including the 250-Hz conversion. These reference trees remain
corroborating source material only. No `kernel/sched/psi.c` exists in the
active `linux-4.19.191-stock-reconstruction` tree, so this is not yet a source
restoration. It does not resolve other PSI functions, scheduler/cgroup
integration, or the remaining boot-critical audit. No build/test/config
generation/device/boot/flash was performed.


## 2026-12-13 source-recovery correction

The earlier donor-match wording above is superseded for the timestamp source:
the donor `get_recent_times()` uses `cpu_clock(cpu)`, while the factory inline
sequence calls `sched_clock()`. Active reconstruction now uses factory
`sched_clock()` in the recovered `get_recent_times()` helper. See
`psi-collect-percpu-times-image-source-recovery-20261213.md`.
