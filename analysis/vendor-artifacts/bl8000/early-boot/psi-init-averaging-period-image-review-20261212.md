# Factory PSI initialization and averaging-period review

Date: 2026-12-12  
Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`

## Exports and address identity

The saved Ghidra 12.2 project was queried read-only with `-readOnly -noanalysis`;
no Image import or whole-program reanalysis was performed.

| Factory symbol / address | Export and observations |
|---|---|
| `psi_init` `0xffffff8009c36624` | `psi-init-stock-export-20261212.txt`: pseudocode/raw, body `...6624–...66b3`; xrefs TSV has 2 incoming refs, direct call from `sched_init` at `...c35e60` plus one data ref. |
| `group_init` `0xffffff8008298bf8` | `psi-group-init-stock-export-20261212.txt`: pseudocode/raw, body `...8bf8–...8d3f`; `psi-group-init-stock-xrefs-20261212.tsv` has 3 refs (2 calls, 1 data). |
| `psi_avgs_work` `0xffffff8008299128` | Exact KALLSYMS symbol is present, but Ghidra has no Function object at or containing that address; a focused pseudocode probe confirmed this. Its pre-existing Listing bytes were exported without disassembly/function creation as the 53-instruction range `...9128–...91fb` in `psi-avgs-work-stock-range-20261212.txt`; xrefs show a CFI jump reference and data reference. Pseudocode remains unavailable in this project. |
| `update_averages` `0xffffff8008299a20` | `psi-update-averages-stock-export-20261212.txt`: pseudocode/raw, body `...9a20–...9beb`; 3 incoming refs (from `psi_show`, `psi_avgs_work`, and data). |
| `psi_trigger_create` `0xffffff8008299bec` | Pseudocode/raw is included as the second entry in `psi-period-consumers-stock-export-20261212.txt`; 3 incoming refs (two calls and data). |
| `collect_percpu_times` `0xffffff80082997a4` | Pseudocode/raw in `psi-collect-percpu-times-stock-export-20261212.txt`; 4 incoming refs. Focused source comparison: `psi-collect-percpu-times-image-source-review-20261212.md`. |
| `psi_memstall_tick` `0xffffff80082991fc` | Pseudocode/raw in `psi-memstall-tick-stock-export-20261212.txt`; 2 incoming refs, with its one call from `scheduler_tick`. Focused source comparison: `psi-memstall-tick-image-source-review-20261212.md`. |

The `psi_period` data xref export records four refs: a write in `psi_init`,
reads in `group_init` and `update_averages`, and one read in `psi_write`.
`psi_enable`, `psi_disabled`, and `psi_system` address refs are separately
retained in `psi-init-*-xrefs-20261212.tsv`. Exact KALLSYMS identities for
`group_init`, `sched_init`, `collect_percpu_times`, and `update_averages` are
in `psi-init-call-target-lookup-20261212.txt`,
`psi-avgs-work-callee-lookup-20261212.txt`, and
`psi-factory-symbol-inventory-20261212.txt`.

## Factory behavior established by the Image

`psi_init` is directly called from factory `sched_init`. It tests the
`psi_enable` byte. On the disabled branch it verifies/enables the
`psi_disabled` static key. On the enabled branch it stores the value `1` to
the factory `psi_period` global and calls `group_init(&psi_system)`. The
branch value for an actual boot is not established by this static review.

`group_init` initializes each possible CPU's task counter, timestamps the
group with `sched_clock`, and sets `avg_next_update` to `now + 0x77729d00`
when `psi_period != 0`, otherwise to `now`. `0x77729d00` is exactly
2,000,000,000 ns. The remaining fields initialize average/trigger locks,
work and list state, poll masks, and counters. This demonstrates that in this
Image the `psi_period` byte is used as a disabled/enabled sentinel at these
points; it is not itself the stored nanosecond interval.

Factory `update_averages` tests `psi_period == 0`, selects either zero or the
fixed constant `0x77729d00`, computes elapsed/missed intervals against that
constant, updates the three fixed-point averages, and returns the next
two-second boundary (or current timestamp when disabled). Factory
`psi_avgs_work` calls `collect_percpu_times`, invokes `update_averages` when
the deadline is reached, and schedules delayed work only when the observed
state mask is non-idle. It uses a fixed multiply/shift conversion for the
next delay. The exact KALLSYMS symbol matches the raw range address, but
pseudocode was not available because Ghidra did not model it as a function.

Factory `psi_write` reads the same `psi_period` value. `psi_trigger_create`
uses the `psi_disabled` key for its disabled return path. These references
are consistent with initialization state gating; they do not prove which
branch or sysfs operation ran on a particular boot.

The next averaging helper, factory `collect_percpu_times()` at
`0xffffff80082997a4`, is also compared in
`psi-collect-percpu-times-image-source-review-20261212.md`. It walks possible
CPUs through `cpumask_next`, snapshots per-CPU PSI buckets under the seqcount,
normalizes time samples by non-idle jiffies, and adds them to group totals.
Its binary `4,000,000` conversion agrees with `nsecs_to_jiffies()` under the
provenance-backed `CONFIG_HZ=250` artifact. This validates the collection
step at bounded scope; it does not change the separate factory difference in
`psi_period` handling.

Factory `psi_memstall_tick()` at `0xffffff80082991fc` is another adjacent
entry in the saved Image. Its scheduler call and per-CPU memstall-time sample
are reviewed in `psi-memstall-tick-image-source-review-20261212.md`; the
4,000,000 ns memory-full sample cap matches the stock 250-Hz config. This
closes that tick helper at bounded scope and does not imply a tick ran.

## Source comparison and confirmed non-portable difference

The available 4.19 comparison files
`sources/bl8000-linux-4.19/kernel/sched/psi.c:172–214,357–408` and
`sources/xiaomi-kernel-ruby/kernel/sched/psi.c:172–214,357–408` define
`psi_period` as an interval, assign `jiffies_to_nsecs(PSI_FREQ)` in
`psi_init`, and use the variable as the divisor/step in `update_averages`.
Factory Image instead writes `1` as the enabled marker and uses the fixed
two-second constant in `group_init` and `update_averages`. These trees are
reference material, not factory authority. The Image proves this specific
behavioral difference, so their `psi_period` logic must not be copied as-is
into the active reconstruction.

The active tree `sources/linux-4.19.191-stock-reconstruction` has no
`kernel/sched/psi.c` at all. No PSI implementation patch is made from this
single reviewed slice: the complete subsystem and its scheduler/cgroup
interfaces are still absent, so a safe complete source correction requires
continuing the Image-led closure beyond these functions. The prior
declaration-only `include/linux/psi.h` and compaction wrappers do not resolve
this gap.

## Limits

This closes only the reviewed `psi_init`/`group_init`/`update_averages` and
the bounded raw `psi_avgs_work` range plus the `psi_period` consumer edges.
It does not close all PSI functions, cgroup setup/free/migration, scheduler
state transitions, workqueue/poll-trigger lifecycle, PSI config/init ordering,
or runtime `psi_enable` state. No build, test, config generation, device
access, boot, or flash was performed.


## 2026-12-13 source-recovery update

The active tree now contains partial PSI source. In addition to the earlier
factory period review, `update_averages()` and the `calc_load_n()` call
interface are restored from the saved factory function and exact callee export.
See `psi-update-averages-image-source-recovery-20261213.md`. The callback and
per-CPU collectors are also now restored in active `kernel/sched/psi.c`;
initialization and remaining interfaces are still open.
