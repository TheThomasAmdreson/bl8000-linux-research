# Factory `check_for_migration()` EAS bit-26 candidate scan

Factory artifact: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Evidence

- Function: `check_for_migration`, Image range
  `0xffffff8008274384..0xffffff8008275a77`.
- Decompiled listing: `check-for-migration-image-pseudocode-20261206.c`.
- Raw AArch64 listing: `check-for-migration-image-disassembly-20261206.s`.
- Candidate scan's bit-26-set route starts at `0xffffff80082751c4`; scan and
  candidate bookkeeping continue through `0xffffff80082757f8`.
- Common energy selection: `0xffffff8008275800..0xffffff8008275a74`.

## Confirmed path shape

1. The caller reaches the EAS block only after the migration wake-balance
   gates. It updates the task entity load average through the call at
   `0xffffff8008274d8c` (`0xffffff80082904d0`), derives a nonzero task
   utilization from task fields at `+0x270/+0x278`, clears the per-CPU
   candidate bitmap at `TPIDR_EL1 + 0x9d3c998`, and tests feature bit 26 at
   `0xffffff8008274dcc..0xffffff8008274dd4`.
2. With bit 26 clear, the Image follows the separate perf-domain spare-capacity
   scan beginning `0xffffff8008274dd8`. The shipped initial feature mask
   `0x067e573b` sets bit 26, so the bit-26-set routine at `0x82751c4` is the
   factory-default migration route. When bit 26 is clear, the inline scan
   `0x8274dd8..0x8275130` matches the regular selector's bit-24-clear scan
   `0x82762e8..0x82766dc`: both call `cpumask_next_and()` with the
   performance-domain CPU mask and selected scheduler-domain span, then walk
   each perf domain's `next` pointer. Their filters, task-arrival utilization,
   UCLAMP/capacity-margin screen, per-domain spare-capacity choice,
   prefer-idle/exit-latency selection, and empty-set fallback correspond to
   active `select_cpu_candidates()`.
3. Bit-26-set is an inline copy of the regular wake selector's group scan, not
   a new selection algorithm. Its group-list walk, `cpumask_next_and()` CPU
   iteration, online/isolation/RT-throttle filters, utilization arithmetic,
   idle/cstate tie rules, target/backup roles and trace callback map to the
   regular selector's `0xffffff8008276708..0xffffff8008276d58` block. The
   control-flow and fields are materially the same; the different code range
   reflects the compiler inlining the selection logic into both callers.
4. The chosen candidate roles are inserted into the per-CPU bitmap with
   `__ll_sc_atomic_or` (`0xffffff800864e840`). When the trace callback list is
   enabled, callbacks are invoked from `0xffffff8009f5c778`; the callback
   block is `0xffffff800827574c..0xffffff80082757b4`. Argument roles are
   cross-checked against the matching regular selector callback and event
   prototype below.
5. The common selector counts the candidate bitmap and handles its singleton
   shortcut. If there is exactly one non-isolated CPU and it is either the
   previous CPU or a prefer-idle CPU that is currently idle, it returns that
   CPU without energy calls (`0x8275804..0x8275900`). Otherwise it computes
   the previous-CPU baseline with `compute_energy` at `0xffffff8008275940`
   when that CPU is allowed, then evaluates remaining non-isolated candidates
   with `compute_energy` at `0xffffff80082759dc`. The replacement rule is
   instruction-confirmed at `0xffffff80082759e0..0xffffff8008275a40`: lower
   energy wins; on equal energy, a candidate with no greater
   `cpu_capacity_orig` wins directly; a greater-capacity candidate replaces
   the current best only for an energy reduction strictly greater than
   `max(1, best_energy >> 4)`.
6. Final comparison selects the candidate if the previous CPU is unavailable,
   previous energy is higher, or energies tie and candidate original capacity
   is lower (`0x8275894..0x82758f0`). Otherwise it returns the negative
   sentinel. If EAS produces a negative/sentinel CPU, control branches to the
   non-EAS migration route at `0xffffff8008274588` (`0x82758f8`). A valid
   result is tagged with `0x10000` and joins the common return path.

## Symbol and parameter map

| Image address | Exact KALLSYMS symbol | Use and observed arguments |
| --- | --- | --- |
| `0xffffff80082904d0` | `__update_load_avg_blocked_se` | Called with `x0 = *(task + 0x218) + 0x80`, `x1 = task + 0xc0`; interpretation of the first object's member names is still offset-based. |
| `0xffffff80082654ec` | `uclamp_task` | Called with `task`; return stored at stack `+0x70` in the bit-26 path. |
| `0xffffff8008295408` | `schedtune_prefer_idle` | Called with `task`; result stored at stack `+0x48`. |
| `0xffffff800826558c` | `uclamp_boosted` | Called with `task`; combined with prefer-idle to initialize a policy flag. |
| `0xffffff8009225af8` | `cpumask_next_and` | Iterates `p->cpus_allowed` intersected with the current `sched_group` span; first call uses `cpu=-1`. |
| `0xffffff8009225ad0` | `cpumask_next` | Walks the constructed candidate bitmap during energy selection; first call uses `cpu=-1`. |
| `0xffffff800828567c` | `is_rt_throttle` | Called with candidate CPU after the rq RT-running word at `rq+0x8d0` is nonzero. A false result skips that CPU. |
| `0xffffff8008264c8c` | `idle_cpu` | Called with candidate CPU for idle-candidate and singleton decisions. |
| `0xffffff800827de7c` | `compute_energy` | Common path passes `(task, cpu, perf_domain_list)` in `x0/x1/x2`; called once for allowed previous CPU and for each remaining candidate. |
| `0xffffff800864e840` | `__ll_sc_atomic64_or` | Called with one CPU bit and pointer to its word in the per-CPU bitmap. |
| `0xffffff8008661f44` | `__sw_hweight64` | Counts the first bitmap word; its result gates the no-candidate/singleton/general energy paths. |

The bit-26 route calls `uclamp_task`, `schedtune_prefer_idle`, and
`uclamp_boosted` in that order. The `prefer_idle && boosted` condition
initializes its target-capacity direction. The initial local state includes
sentinels (`-1`/`INT_MAX`/`ULONG_MAX`-like values) for several distinct CPU
roles; it is not one best-CPU accumulator. Keep those roles separate when
translating the stack locals to named C variables.

The callback at `0xffffff800827577c` follows the dynamic tracepoint callback
ABI (a leading private-data pointer). The Image argument sequence after that
pointer matches the local event declaration
`TRACE_EVENT(sched_find_best_target, task, prefer_idle, min_util, best_idle,
best_active, target, backup)` in `include/trace/events/sched.h:776`. Thus
`min_util` is the `uclamp_task(task)` result, and the remaining four CPU
values are four separate roles. The normal selector's matching callback
sequence at `0xffffff8008276cc4..0xffffff8008276cec` closes the stack-to-role
mapping: the event carries `(task, prefer_idle, min_util, best_idle,
best_active, target, backup)`.

The instruction sequence around `0x82753bc..0x82754ac` builds a candidate
utilization from task `util_avg`/packed `util_est`, CPU rq `util_avg`, and,
when feature bit 21 is enabled, rq `util_est`. For the task's current CPU and
the additional task-state conditions tested by the Image, it subtracts the
task's utilization from the rq values before evaluating placement. It caps the CPU-side value at
`cpu_capacity_orig`, adds task utilization, floors that result at
`uclamp_task(task)`, and rejects a candidate when the resulting utilization
exceeds current CPU capacity. These operations match `cpu_util_without()` and
the active `find_best_target()` candidate-util formula: task departure is
accounted when CPU equals `task_cpu(p)` and the task's `se.avg` is initialized;
with UTIL_EST, the queued-task or current-task predicate subtracts
`_task_util_est(p) | UTIL_AVG_UNCHANGED` from rq util-est. The exact
instructions are `0x82753a8..0x8275424` and `0x8275604..0x8275624`.

For non-prefer-idle tasks the scan also enforces
`new_util * capacity_margin <= cpu_capacity_orig * 1024` (global margin
load at `0xffffff8009dbf4e4`, instructions `0x8275530..0x8275544`), then
prefers a lower original-capacity class and greater spare capacity within an
equal class. Prefer-idle tasks rank idle candidates by original capacity,
using the boosted direction, with cstate-aware tie breaking; if there is no
idle candidate, active candidates track both a spare-capacity target and a
best-active fallback. The selected target and backup are exported as separate
bitmap bits before the common energy comparison.

Per-candidate direct offsets include rq `+0xa38` and `+0xa30` (factory
`cpu_capacity_orig` and `cpu_capacity`, respectively, supported by the
separate `update_group_capacity` writer audit), rq `+0x1b0/+0x1b8`, idle
state index at rq `+0xc38`, and task `+0x270/+0x278`. Existing Image-backed
SchedTune analysis identifies task `+0x270/+0x278` as `se.avg.util_avg` and
`se.avg.util_est`; the latter packs `enqueued` and `ewma`. The rq reads at
`+0x1b0/+0x1b8` match `cfs.avg.util_avg` and `cfs.avg.util_est.enqueued` in
the active 4.19 layout; the existing comparison vmlinux places `rq.cfs` at
`+0x100`, `cfs.avg` at `+0x80`, and `sched_avg.util_avg/util_est` at `+0x30/+0x38`,
so these exact offsets match. Image feature bit 21 gates the rq estimate.
The member names are source/DWARF corroboration; Image offsets remain
authoritative, and active compiler layout has not yet been verified.

## Active reconstruction gap

`kernel/sched/fair.c::check_for_migration()` now calls
`factory_eas_select_cpu(..., migration=true, ...)`. That helper chooses
`find_best_target()` with migration feature bit 26 and keeps bit 24 for
ordinary wake selection. Bit-26-set maps to the Image's inlined group scan.
The bit-26-clear migration route is wired to `select_cpu_candidates()` based
on the matching Image code block and matched perf-domain/scheduler-domain
mask intersection, task-arrival utilization, UCLAMP/margin policy, idle
selection and fallback. Feature bit 26 and bit 24 choose the same two source
helpers in their separate callers. The candidate-source mapping is closed at
the C logic level; generated object/structure parity remains unverified. The
common energy comparator is independently instruction mapped and
source-matched.

The bit-26 label `SCHED_MTK_EAS` is comparison-tree terminology, not a
factory symbol proved by this Image. The bit position is direct evidence; its
semantic name is corroborated by the source comparison only.

## Common selection tail: preference, trace, RCU, migration and rotation

The raw listing and saved pseudocode were checked against the source after the
EAS/non-EAS candidate routes join. The Image's direct call and branch evidence
is in `check-for-migration-image-disassembly-20261206.s` at
`0x82746d8..0x8274938`; the exact named helper addresses are in
`check-for-migration-helper-symbol-map-20261206.txt`.

1. CPU preference is applied by `select_task_prefer_cpu_fair`
   (`0xffffff800829b2f8`), with `(task, &cpu_result)` in `x0/x1`. Its saved
   0x60-byte function disassembly proves the order: call `cpu_prefer(task)` at
   `0xffffff800829d4a4`; read the low 16-bit CPU; call
   `task_prefer_match(task, cpu)` at `0xffffff800829af94`; if unmatched, call
   `select_task_prefer_cpu(task, cpu)` at `0xffffff800829b074`; preserve a
   negative result and an unchanged CPU; otherwise store `new_cpu | 0x100000`.
   This matches the active wrapper's control flow and tag.
2. The following trace callback list is entered only when its tracepoint gate
   and current-CPU mask permit it (`0x8274754..0x8274858`). Its callback ABI
   includes the leading private pointer; the event arguments after it map to
   `(task, tagged cpu_result, previous_cpu, selected_cpu, task_util_est,
   uclamp_task, prefer_idle > 0, 0)` at the callback setup
   `0x82747e0..0x8274804`. This matches the active
   `trace_sched_select_task_rq()` call and its declaration in
   `include/trace/events/sched.h:654`. As in the factory event, the stored
   fields called `policy`/`prev_cpu` name trace payload slots; the callsite
   values and argument positions are the evidence for their actual roles.
3. RCU lifetime was a source mismatch and is now corrected in active
   `check_for_migration()`: Image acquires an outer read section at
   `0xffffff8008274508` after the migration lock, holds it through preference
   and trace callbacks, and drops it at `0xffffff800827485c`. The
   domain-selector nested section uses `0x8274624/0x82746c4`; the EAS perf-domain
   section uses `0x8274c04/0x8275890`, and its missing-pd/overutilized fallback
   releases that nested section at `0x8274c1c`. Active EAS/non-EAS helpers
   already own their inner sections. Added the missing outer
   `rcu_read_lock()` immediately after `migration_lock`, an unlock after
   preference/trace and before capacity inspection, and an unlock on the
   invalid-CPU route. Thus this section does not extend into rotation or task
   migration.
4. The post-trace migration gate at `0x8274860..0x82748a0` loads source and
   target `cpu_capacity_orig` at rq `+0xa38`; only a strictly greater target
   capacity proceeds, and the source root domain's `overutilized` word at
   `rq+0xa20 -> rd+0x2c` must be zero. Otherwise the Image calls
   `task_check_for_rotation(rq)` at `0x82748a8` while still holding
   `migration_lock`, then unlocks it with `_raw_spin_unlock` at
   `0xffffff8009242cac` (`0x82748b4`). This matches active source ordering.
5. On the success route the Image releases `migration_lock` at
   `0x82748ef..0x82748f4`, increments the task reference (`__ll_sc_atomic_add`
   at `0xffffff800864dfb8`, address argument `task+0x30`), calls
   `migrate_running_task(dst_cpu, task, src_rq)` at
   `0xffffff800829a74c`, and decrements the reference with
   `__ll_sc_atomic_sub_return` at `0xffffff800864e0f0`. A zero result calls
   `__put_task_struct` at `0xffffff8008228e80`. The callback list for
   `sched_big_task_migration(pid, src_cpu, dst_cpu)` is then dispatched under
   its tracepoint gate (`0x8274938..0x8274a40`), matching the active wrapper
   and `TRACE_EVENT` declaration.
   The callee dossier at `migrate-running-task-image-pseudocode-20261206.c`
   confirms its ABI `(dst_cpu, task, src_rq)` in `w0/x1/x2`. Direct field
   accesses map `src_rq->cpu` `+0xa88`, `active_balance` `+0xa58`,
   `push_cpu` `+0xa5c`, stop-work item `+0xa60`, task `state` `+0x20`,
   `task_cpu` `+0x4c` and usage/refcount `+0x30`. The per-CPU migration-task
   pointer is the KALLSYMS object `migrate_task` at
   `0xffffff8009d3cc40`. This agrees with active `migrate_running_task()`;
   the Image pseudocode also shows its failure cleanup clearing both the
   reference and active-balance publication.
6. The rotation helper is separately present in the Image as
   `task_check_for_rotation` (`0xffffff8008273e20..0xffffff8008274383`). Its
   saved pseudocode and helper dossier confirm the enable gate, heavy-task
   threshold of four, current source CPU as the most-waiting eligible
   misfit/min-capacity CPU, destination selection among higher-capacity fair
   tasks with at most one runnable task, and the strict `run > 5,999,999 ns`
   check. The latter is equivalent to the six-millisecond source constant.
   The helper predicates map to per-rq `active_balance` (`0x829bf84`), the
   root-domain minimum original-capacity class (`0x829bfac`), and the
   1024-capacity maximum class (`0x829c00c`). Its worker
   `task_rotate_work_func` (`0x829c0f0`) calls `migrate_swap`, updates UCLAMP
   only on success, emits the rotation event, releases both task refs, and
   clears both active-balance fields under double-rq locking; active source
   follows the same sequence.

The C-level common tail and rotation fallback are now source-mapped, including
the previously missing outer RCU scope. The active reconstruction also defines
`HEAVY_TASK_NUM=4` and `TASK_ROTATION_THRESHOLD_NS=6000000` under the matching
config guard; those names were previously referenced without definitions in
the active tree. The count is directly visible in Image pseudocode, while the
time threshold follows its strict `5999999 < run` test. Comparison-source
headers corroborate the names/values but do not establish factory behavior.
This is static source reconstruction only;
generated object/layout parity and whole-Image boot equivalence remain open.
No build, test, device action or flash was performed for this review.

## Remaining reconstruction work

- After source reconstruction, compare generated AArch64/object code and
  structure offsets. No build, test, device action or flash was performed for
  this review.
