# Factory `compute_energy` UPower and frequency mapping

Factory artifact: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Correction to the earlier source comparison

The local candidate's `compute_energy()` calls generic `em_pd_energy()`. The
factory Image does not. It has an inlined MTK-specific calculation using the
energy-domain table together with the UPower table and CPUFreq OPP lookup.
Candidate code is useful for type and API naming; it is not the factory body.

## Function and data map

| Factory item | Address / offset | Evidence and interpretation |
|---|---:|---|
| `compute_energy` | `0xffffff800827de7c..0xffffff800827e447` | Saved pseudocode and raw listing |
| `upower_get_core_tbl` | `0xffffff80088f4274` | Exact KALLSYMS name; called with the domain's first CPU |
| `mt_cpufreq_get_cpu_freq` | `0xffffff80088f9224` | Exact KALLSYMS name; called with CPU and chosen OPP index |
| `capacity_margin` | `0xffffff8009dbf4e4` | Exact KALLSYMS data symbol; multiplies max utilization before `>> 10` |
| `cpu_scale` | `0xffffff8009d47018` | Exact KALLSYMS data symbol; per-CPU scale used by fallback energy calculation |
| `runqueues` | `0xffffff8009d48380` | Per-CPU runqueue base; Image loads `cpu_capacity_orig` at rq `+0xa38` in this function |
| `nr_cpu_ids` | `0xffffff8009d732f8` | Exact KALLSYMS bound for the `cpumask_next_and()` iteration |

Pseudocode: `compute-energy-image-pseudocode-20261206.c`, SHA-256
`9abe5b84f8334ea0854ad27e3831bc8cfb8344a1c45a0b7d47f870035ce5b855`. Raw
instructions: `compute-energy-image-disassembly-20261206.s`, SHA-256
`da4aeb0f06c5165e552a34214336afdfa65867b56b1037788c10ec63c485ca12`.

## Recovered operation

The third argument is a linked performance-domain list. Image offsets show each
node begins with an energy-domain pointer at `+0` and a next pointer at `+8`.
The referenced domain has a table pointer at `+0`, state count at `+8`, and
CPU-mask bits beginning at `+0x10`. These names follow the 4.19 Energy Model
layout; the offsets are what the Image establishes.

## Per-CPU predicted utilization before the energy lookup

The first half of the same Image function is the inlined equivalent of the
candidate tree's `mtk_cpu_util_next(cpu, p, dst_cpu, &util_energy)` helper.
That helper is a comparison aid; the following behavior is established by the
Image pseudocode and raw instructions, not by importing its source:

1. Read the CPU's current CFS utilization and form two predictions. If the task
   currently runs on this CPU and is moving away, subtract its `util_avg`,
   flooring at zero. If it is moving onto this CPU, add its `util_avg`. Other
   CPUs retain their current CFS utilization.
2. When the Image's scheduler-feature bit 21 is set, fold the runqueue's
   enqueued util-estimate into the utilization prediction. On the destination
   CPU, include the task's util-estimate as if already enqueued. The separate
   energy prediction starts from the larger of CFS `util_avg` and the
   runqueue's enqueued util-estimate; on the destination CPU it adds the task's
   util-estimate. With the feature clear, the destination energy prediction
   adds task `util_avg` instead.
3. Cap the energy and frequency predictions independently by that CPU's
   `cpu_capacity_orig`. Feed the energy prediction to
   `schedutil_cpu_util(..., ENERGY_UTIL, NULL)`, sum the result across online
   CPUs, and feed the frequency prediction to
   `schedutil_cpu_util(..., FREQUENCY_UTIL, p)` only on the destination CPU.
   The maximum returned frequency utilization selects the domain OPP.

The feature test is a direct read of byte `sysctl_sched_features + 2`, bit 5,
that is, feature index 21. The exact stock config has `SMP=y` and
`IRQ_WORK=y`; the active 4.19 feature header consequently includes
`RT_PUSH_IPI`, placing its `UTIL_EST` entry at index 21. The Image's initial
mask (`0x067e573b`) also has bit 21 set. This strongly corroborates the
`UTIL_EST` mapping, and the active helper below now uses that feature. The
Image does not retain a direct feature-name string/table export in the saved
evidence, so label attribution remains source-structure corroboration rather
than a direct Image name. The factory `schedutil_cpu_util` body and its call
arguments have separate Image-level reviews; see
`uclamp-source-recovery-review-20261206.md`.

The exact C member names for the current CFS average and enqueued estimate are
not encoded in the Image. Their mapping to `cfs.avg.util_avg` and
`cfs.avg.util_est.enqueued` comes from the 4.19 source structures and matches
the observed reads/add/subtract behavior. The active source now contains the
guarded `mtk_cpu_util_next()` implementation following these Image operations;
its function name is comparison-derived because the Image inlines the body.
It is not yet called from an active `compute_energy()` path.

For each linked domain, the function scans its CPUs that are online. Per CPU it
predicts post-migration CFS utilization and util-est, calls
`schedutil_cpu_util()` in ENERGY_UTIL mode for the sum and FREQUENCY_UTIL mode
for the maximum, and caps each frequency estimate at that CPU's original
capacity. The exact two calls are at `0xffffff800827e0b4` and
`0xffffff800827e0d4`.

After the CPU scan, the Image selects a UPower OPP using
`(capacity_margin * max_util) >> 10`. `upower_get_core_tbl(cpu)` returns a
table whose row stride is `0x30` and whose `row_num` field is at `+0x304`.
Both facts match the MT6877 header's 16 rows and 48-byte aligned row layout:
each row has a 64-bit capacity, three 32-bit values and six 32-bit leakage
values, rounded to 8-byte alignment. This is a layout cross-check; the Image
loads and increments the row fields directly.

The selected UPower row index is passed to `mt_cpufreq_get_cpu_freq()`. The
resulting frequency is matched against the domain's energy-state table, with
the state index bounded by the table count. The raw Image then accumulates:

- when the selected UPower row capacity is valid and nonzero: energy-state
  power multiplied by domain `sum_util`, divided by that UPower row capacity;
- on the fallback path: energy-state cost multiplied by `sum_util`, divided
  by per-CPU `cpu_scale`, or zero when that scale is zero.

`power` and `cost` field names come from the comparison 4.19 Energy Model
structure; offsets `+8` and `+16` and the arithmetic are visible in the Image.
Tracepoint callback dispatches report per-CPU estimates and final per-domain
energy on gated paths.

## Reconstruction limits

The active tree now has the generic Energy Model API/table definitions and
`perf_domain`/`root_domain::pd` layout scaffolding. An Image-derived
`compute_energy()` source candidate has been added to active `kernel/sched/fair.c`
and connects the already restored utilization helpers to UPower and the EM
table. It is not yet wired into either factory caller, and it has not been
compiled or validated against a compiler-produced layout. The implementation
uses defensive handling for empty/missing tables; these error cases are not
claimed to reproduce the Image's behavior, which appears to rely on valid
factory registration invariants. Remaining checks include exact root-domain
list publication/lifetime, OPP/state boundary corner cases, tracepoint gate
parity, and the two caller control flows. Do not replace the Image-specific
UPower mapping with generic `em_pd_energy()`. No build, test, or device
operation was run.

## Active source candidate added — 2026-12-06

`fair.c` now has a guarded `compute_energy()` candidate that follows the
factory body: online CPUs are predicted after task migration; energy and
frequency utilization are accumulated separately; the domain maximum is
mapped through `capacity_margin` and the UPower rows; `mt_cpufreq_get_cpu_freq`
selects an EM state; and energy uses `power * sum_util / upower_cap`, falling
back to `cost * sum_util / cpu_scale` when the selected capacity is zero.
Trace calls are guarded by `CONFIG_MTK_SCHED_EXTENSION`, matching the local
tracepoint definitions.

This source is an implementation pass over saved Image evidence, not a closed
parity result. In particular, row/state invalidity behavior is only defensively
handled, the active topology path still does not construct/publish `pd`, and no
Image caller has yet been connected to this function. Do not build or boot it
before the static audit gate is explicitly closed.

## EAS domain-list handoff and root-domain offsets

The saved `select_task_rq_fair` Image listing supplies the missing ownership
chain for the list argument. At `0xffffff8008275cac` it loads a pointer from
`root_domain + 0x728`, and at `0xffffff8008275cb4` it reads a 32-bit field at
`root_domain + 0x2c`. The function checks the latter before entering the EAS
path, saves the list pointer, and later passes that list as `compute_energy()`
argument three at `0xffffff8008276ebc` and `0xffffff8008276f5c`. The saved
`select-task-rq-fair-image-disassembly-20261206.s` bounds these instructions;
`compute-energy-callers-image-20261206.txt` records the two call edges.

The field meanings are corroborated by the existing MTK development ELF
DWARF, not established by Image debug types: `root_domain.overutilized` is at
`+0x2c`, and `root_domain.pd` is at `+0x728`. The ELF SHA-256 is
`813f7c76524f3f70184ee342fd920fd0a4373c3f3c0c4be22484ceae0419e121`; its
`pahole -C root_domain` output matches both direct Image offsets. The active
`kernel/sched/sched.h` now has the corresponding `int overload`,
`int overutilized`, `perf_domain` forward declarations/list node and trailing
`root_domain::pd` pointer. This restores the member order suggested by factory
and comparison anchors, but the active struct's compiled offset is not
verified. The exact perf-domain node shape is supported by `compute_energy`
reading the energy-model pointer at node `+0` and the next node at `+8`;
`rcu_head` remains comparison-derived.

The Ghidra `sched_init_domains` requests timed out without results, so how the
Image allocates, intersects, publishes and tears down this list is still
unresolved. Do not copy the candidate `build_perf_domains()` implementation
without an Image-level comparison.

## Active-source supersession — 2026-12-06

The earlier implementation-status paragraphs describe prior checkpoints and
are superseded by the current tree. `fair.c` now contains `compute_energy()`
and calls it from the factory EAS source candidate used by both
`select_task_rq_fair()` and `check_for_migration()`. The domain list is
published/reused through the active `partition_sched_domains()` candidate;
its member offsets and compiled layout remain unverified. The current EAS
energy comparator has a separate bounded Image comparison in
`select-task-rq-fair-source-gap-review-20261206.md`. This correction does not
close the full group-scan expressions, ordinary wake fallback, callback
registry provider, all domain-list lifetime edge cases, or compiler/object
parity. Current `fair.c` SHA-256:
`98131079b751879a3401e9a4d6164442926e6c6088300141bbe4bf1139c6dc7e`.
No build, test, device, reboot, or flash was performed.

## Correction: performance-domain list ownership was recovered later

The earlier paragraph above saying the list allocator/publication/teardown
remained unresolved is stale. A focused read-only Ghidra export and raw
disassembly for `sched_init_domains` were saved in
`sched-init-domains-image-source-review-20261206.md`; they establish the
factory entry ABI, one-partition setup, housekeeping-mask intersection,
`build_sched_domains()` call, and sysctl registration. A separate raw-byte
review of `partition_sched_domains` is in
`partition-sched-domains-eas-image-review-20261206.md`; it follows perf-domain
allocation from `em_cpu_get()`, list linking, successful release publication
to `root_domain::pd +0x728`, replacement retirement through RCU, failure
cleanup/NULL publication, and `sched_energy_present` enable/disable.

Active `kernel/sched/topology.c` now contains the bounded source candidate for
these paths. Its function/control-flow mapping is recorded, but active C member
offsets and generated object parity are still unverified. The earlier Ghidra
timeouts are historical; the saved targeted artifacts supersede the claim
that this ownership chain is unknown. The callback-registry wording in the
older correction above is also superseded by the standard tracepoint mapping
in the selector review. No build/test/device/boot/reboot/flash was performed.
Current active source hashes (the earlier hashes in historical entries above
are checkpoint values): `kernel/sched/topology.c` is
`f431e8291b781bdb8dd5d39b089ddec6f1bd439b8ee9f82c43eb9cd0dd2f1d0c` and
`kernel/sched/fair.c` is
`b3685a917d7abf1e348d73a3a51c9ec57efed4fb955a728c47fbc40a890cbc9a`.
