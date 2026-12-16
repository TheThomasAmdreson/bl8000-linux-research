# Factory `select_task_rq_fair` source gap review

Factory artifact: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Evidence retained

- Image function range: `0xffffff8008275a78..0xffffff8008277003`.
- Ghidra pseudocode: `select-task-rq-fair-image-pseudocode-20261206.c`,
  SHA-256 `0178453e883d212df337e07727afe2a138660cf40651847b65793a9dc63e9574`.
  It carries a warning that type propagation did not settle; use it for control
  flow discovery, then validate field widths and conditions against raw
  instructions.
- Raw Image listing:
  `select-task-rq-fair-image-disassembly-20261206.s`, SHA-256
  `f829563d0ad5dfd9fdba8cb055f21867354ba87372de8b155ad4244436707047`.
- `compute_energy` call map:
  `compute-energy-callers-image-20261206.txt`, SHA-256
  `da1822fd756bcf46b5b50cffd7b151a991da198c14e48f92cf2bc245b6352337`.

## Confirmed Image behavior

1. The function ABI has five arguments: task, previous CPU, balance flags,
   wake flags, and sibling-count hint. The fifth argument is consumed by the
   wake-wide logic, consistent with the separate wakeup ABI recovery.
2. The EAS path reads the current root-domain performance-domain list at
   `root_domain + 0x728`, and checks the overutilized word at `+0x2c` before
   proceeding. It also checks task/CPU masks and factory isolation state.
3. EAS traverses the performance-domain list and candidate CPUs. Exact Image
   calls to `compute_energy(task, cpu, pd)` are present at
   `0xffffff8008276ebc`, `0xffffff8008276f5c`, and, in the migration-check
   function, `0xffffff8008275940` / `0xffffff80082759dc`.
4. The candidate-energy update is now instruction-mapped. For a candidate
   whose energy is no greater than the current best, the Image compares
   `cpu_capacity_orig` at rq `+0xa38`. It accepts a candidate with capacity no
   greater than the current best immediately. If the candidate has greater
   capacity, it accepts it only when the energy saving is strictly greater
   than `max(1, best_energy >> 4)` (more than one sixteenth, with a one-unit
   minimum). The compare/update instructions are at
   `0xffffff8008276f60..0xffffff8008276fc8`.
5. After candidate scanning, the Image selects the best candidate when the
   previous CPU is unusable or its energy is greater than the candidate's.
   For an energy tie, it selects the candidate only when that CPU has lower
   original capacity than the previous CPU; otherwise it retains the previous
   CPU. This is visible in
   `0xffffff8008276df0..0xffffff8008276e70`. The previous-CPU energy baseline
   is only computed when that CPU remains in the task's allowed mask.
6. After candidate generation, the Image counts bits in the local candidate
   bitmap. An empty set takes the ordinary fallback. A singleton candidate
   that is not isolated skips energy calculation when it is either the
   prefer-idle task's idle CPU or the previous CPU
   (`0xffffff8008276d9c..0xffffff8008276de0`). Otherwise the selector computes
   the previous-CPU baseline when allowed, scans non-isolated candidates, and
   calls `compute_energy`. On selecting an EAS CPU, it tags the CPU result with
   `0x10000` before the common return (`0xffffff8008276e64..0xffffff8008276e70`);
   this is the Image counterpart of the donor's `LB_EAS` return tag, with that
   symbolic name remaining donor corroboration.

## Active reconstruction comparison

The active `kernel/sched/fair.c` wires the Image-backed selector through
`select_task_rq_fair()`. It gates EAS on the scheduler static key and bit-25
prefer-idle policy, handles the sync-hint shortcut, checks
`root_domain::pd`/`overutilized` under RCU, selects the asymmetric scheduler
domain, chooses either the bit-24-clear perf-domain candidate builder or the
bit-24-set group-scan source candidate, compares `compute_energy()`, and then
falls back to generic wake-affine/idlest/idle-sibling placement if EAS returns
no CPU.

Both feature branches now have source candidates, but this is not full parity:
their branches still require instruction-by-instruction comparison, the
energy return metadata/previous-CPU baseline requires closure, and the
ordinary fallback has not been fully audited. Exact Image evidence below
shows every route must pass through the CPU-preference post-selection hook and
low-16-bit result mask. The current active EAS route reaches that common exit
through `goto select_cpu_result`; see the correction below. Factory initial mask
`0x067e573b` leaves bit 24 clear, so the perf-domain route is the boot default.

## Correction: active wake-selector common exit (2026-12-06)

The opening summary and the earlier preference-dependency section below
contain stale claims that a successful EAS result bypasses the CPU-preference
hook and low-16-bit return. In current active `select_task_rq_fair()`, a
successful `factory_eas_select_cpu()` stores `new_cpu | 0x10000` in
`cpu_result` and jumps to `select_cpu_result`. That label invokes
`select_task_prefer_cpu_fair()`, emits `trace_sched_select_task_rq()` with the
tagged result, and returns `cpu_result & 0xffff`. This control-flow mismatch
is therefore closed at source level. Remaining parity gaps include exact
preference policy/provider/config dependencies, the Image's
post-selection-utilization/callback tail, and instruction/object/layout
comparison.

The older local tree's `fair.c` and the Xiaomi Ruby tree's `fair.c` are
byte-identical (SHA-256 `e6a101881c04f84dbc89283fc0fba3e8708dd239cfdd7b782b244485c4f925d9`).
They contain a named `find_energy_efficient_cpu()` and candidate-selection
helpers, but this coincidence is not factory proof. Use their organization as
a checklist only; preserve factory-specific isolation, UCLAMP, wake, threshold,
and tie-break behavior whenever the Image differs.

The active target's scheduler-feature table was missing entries after
`UTIL_EST`, making the Image-backed bit-24/25 gates impossible to express with
`sched_feat()` and shifting the feature ABI. Restored slots 22-26 in
`kernel/sched/features.h` with the comparison-tree labels
`UTIL_EST_FASTUP`, `UCLAMP_LAZY_UPDATE`, `FIND_BEST_TARGET`,
`EAS_PREFER_IDLE`, and `SCHED_MTK_EAS`; changed `RT_RUNTIME_SHARE` default to
false to match the factory initial mask. The names are donor-correlated where
they are not direct Image symbols. Given the already established stock
`HAVE_RT_PUSH_IPI` condition, the source defaults now encode the factory
initial mask `0x067e573b` by feature position. This was a source-only edit;
no preprocessing/build was run, so generated mask equality and config
resolution remain to be checked later.

## EAS entry gates resolved from the Image

- Entry argument mapping is corroborated by raw accesses: argument 3 is the
  scheduler-domain balance mask (`bit 4` gates the wake-balance/EAS portion),
  argument 4 bit 0 is `WF_SYNC`, and argument 5 is the wake-wide sibling-count
  hint consumed by the ordinary wake-affinity check. The sync boolean is
  cleared when `current` has task flag bit 2 set (the donor names this
  `PF_EXITING`); exact instructions are `0xffffff8008275ac8..0xffffff8008275ae0`.
- On the wake-balance route, the Image updates current-task wakee history
  before trying EAS: it decays the flip counter using `jiffies_64`
  (`0xffffff8009d66980`), records the new wakee pointer, and increments the
  counter when the pointer changes (`0xffffff8008275af0..0xffffff8008275b30`).
  The current-task field offsets in this sequence are `+0x58` timestamp,
  `+0x50` flip counter and `+0x60` wakee pointer, matching the comparison
  layout; these identities are offset-backed, while source member names are
  comparison-derived.
- The EAS static-key gate is only reached after that wakee-history update.
  If it is disabled, or prefer-idle policy is excluded by feature bit 25 while
  the wake is not synchronous, execution continues into the ordinary wake
  selection path. The EAS selection path is only entered for the wake-balance
  bit, not fork/exec balance flags.

- The EAS selection block is reached only for flag bit 4 in argument three
  (`0x8275ae4`); this corresponds to the wake-balance route by the scheduler
  flag ABI. Other paths continue into the ordinary selection/fallback blocks.
- A positive word at `0xffffff800a0e4e78` gates the energy-aware block
  (`0x8275b34..0x8275b40`). It has static-key-like behavior; the exact symbol
  identity is not directly established here.
- `schedtune_prefer_idle(task)` is called at `0xffffff8008275c04` and resolved
  by exact KALLSYMS to `0xffffff8008295408`. When it is true, the block tests
  feature-mask bit 25 (`sysctl_sched_features & 0x02000000`) and the sync hint;
  if the feature bit is clear and the path is not synchronous, it skips EAS.
  The feature's exact factory name is not proven. The local donor calls the
  corresponding bit `EAS_PREFER_IDLE`, which remains a comparison hypothesis.
  The factory's initial feature mask `0x067e573b` has bit 25 set.
- A synchronous-wakeup shortcut is guarded by a nonzero data word at
  `0xffffff8009dbf4c8`; exact factory KALLSYMS resolves this word as
  `sysctl_sched_sync_hint_enable` (adjacent symbol:
  `sysctl_sched_cstate_aware` at `0xffffff8009dbf4cc`). When the wake is
  synchronous, affinity permits the current CPU, and that CPU is not isolated,
  control bypasses the domain candidate search and proceeds via the common
  selected-CPU return path.
- The regular EAS route reads `root_domain::pd`, requires it to be non-NULL,
  and requires `root_domain::overutilized == 0`. It also requires a scheduler
  domain/candidate context from per-CPU state. Failure releases the RCU read
  lock and enters the ordinary selection path.
- The selector calls `uclamp_boosted(task)` at `0xffffff800826558c` in its
  candidate preparation. The KALLSYMS identity is exact; the surrounding
  branches still need instruction-level type/condition mapping.

The bit-24-clear candidate path is now instruction-mapped further. For each
RCU-protected performance domain, the selector iterates CPUs from the
intersection of that domain's EM CPU mask and the current scheduler-domain
span (`cpumask_next_and`, `0xffffff8009225af8`). It then filters against the
task affinity mask, factory isolated-CPU mask, online state and RT-throttle
state. The per-CPU scratch bitmap at `TPIDR_EL1 + 0x9d3c998` collects selected
CPUs using `__ll_sc_atomic64_or`.

The factory initial `sched_features` mask is `0x067e573b`; bit 24
(`0x01000000`) is clear. Therefore the boot-default EAS candidate path is the
perf-domain route above. The bit-24-set group-scan algorithm is a runtime
feature alternative, so it remains relevant for source parity and for any
runtime feature override but is not the initial default.

The bit-24-clear path has a strong structural match to the comparison tree's
`select_cpu_candidates()` helper: per-performance-domain CPU iteration,
per-CPU predicted utilization/spare-capacity calculations, UCLAMP/capacity
margin screening, prefer-idle idle-CPU choice, and max-spare fallback
candidate insertion. This maps the broad helper role and default route, but
does not yet prove every arithmetic expression or fallback identity in the
Image. The Image-specific branches remain controlling evidence.

The other path is selected when scheduler-feature bit 24 is set. Its inlined
Image logic begins at `0xffffff8008276708`; it calls exact-symbol
`uclamp_task`, `schedtune_prefer_idle` and `uclamp_boosted`, then walks the
current scheduler-domain group's span intersected with `p->cpus_allowed`.
Candidates are checked for online/isolation/RT-throttle state, task fit and
spare capacity. The subsequent branches separately track idle and active
choices, use `sysctl_sched_cstate_aware` (`0xffffff8009dbf4cc`) in idle tie
handling, and apply distinct rules for prefer-idle/boosted tasks. At the end,
one or two selected CPUs are inserted into the same local candidate bitmap;
the bitmap is then consumed by the common energy comparison. This structure
closely matches the comparison tree's `find_best_target()` helper. The
factory Image inlines the logic and does not provide that helper's symbol
name; bit-24's donor label `FIND_BEST_TARGET` is therefore a strong structural
correspondence, not an independently proven factory feature name. The exact
Image listing and pseudocode remain authoritative for implementation details.

Exact factory KALLSYMS independently resolves
`sysctl_sched_sync_hint_enable`, removing the earlier donor-only naming caveat.
Factory KALLSYMS also resolves `sysctl_sched_cstate_aware` at
`0xffffff8009dbf4cc`; its adjacent initializer word and the sync-hint word at
`0xffffff8009dbf4c8` both contain little-endian `1` in the exact Image data
(`file offset 0x1d3f4c8`). Image strings retain `sched_sync_hint_enable` and
`sched_cstate_aware`, confirming the user-visible sysctl names. Active source
now defines both globals with initial value 1 and adds their debug sysctl
entries; these restore identified factory globals, while runtime sysctl
behavior still requires later source/runtime comparison.

The RCU bracket around root-domain/domain-list inspection uses
`__rcu_read_lock`/`__rcu_read_unlock` at `0xffffff80082c0a54/0xffffff80082c0a68`,
resolved in the existing start-kernel entry audit. Candidate mask formation
is now mapped at the broad control-flow level for both feature-bit routes;
exact condition-to-source translation, candidate ordering and fallback
metadata remain open.

## Factory per-CPU asym-capacity domain pointer

Factory KALLSYMS names the per-CPU pointer `sd_asym_cpucapacity` at
`0xffffff8009d3ca18`; the selector reads it through `TPIDR_EL1` before
searching for a scheduler domain that covers `prev_cpu`. Its writer is in the
exact factory `cpu_attach_domain` body
`0xffffff800828f974..0xffffff8008290117`, saved as
`cpu-attach-domain-image-disassembly-20261206.s` (SHA-256
`dfbca92320d3528a15a3cc75c8aec60ad82eda116bd254e7606d387d00bcc22e`). At
`0xffffff800828fd6c..0xffffff800828fd98`, the Image starts from the attached
CPU's scheduler-domain pointer, follows parent links while the low flags byte
lacks bit 6 (`SD_ASYM_CPUCAPACITY`), then release-stores the first matching
domain into that CPU's slot; if no parent matches, it stores NULL. This is the
Image-level equivalent of `lowest_flag_domain(cpu, SD_ASYM_CPUCAPACITY)`.

## `check_for_migration()` static-key-off selector CFG

The saved exact Image pseudocode and AArch64 listing were followed by branch
target rather than address order. The non-EAS branch begins at
`0xffffff8008274588` after wakee-history update and is not a call to the normal
`select_task_rq_fair()` entry point. Its control flow is:

1. Read the current and target task wakee flip counts and per-CPU LLC size.
   If `wake_wide()` says the pair is wide, the Image clears `w25` and skips
   wake-affine; otherwise it continues through the capacity/affinity gates
   (`0x8274588..0x82745f0`). When asym-capacity scheduling is enabled, compare
   source and current CPU capacities and task utilization against the
   `capacity_margin` gate (`0x82745f4..0x8274600`,
   `0x8274c58..0x8274c9c`).
2. With asym-capacity disabled, test whether the current CPU is in the task's
   allowed mask. In either route, acquire the RCU read lock and walk the
   current CPU's scheduler-domain chain from `rq + 0xa28`. The Image filters
   on domain flags and checks the previous CPU bit in a domain span. A match
   on the relevant wake-affine domain mask branches forward to
   `0x82749f8`; that non-linear target is the inline wake-affine decision,
   not an epilogue (`0x8274624..0x82746a4`).
   The boolean carried in `w25` is equivalent to `want_affine`: it remains
   clear when wakee history says the pair is wide; on the non-asym route it
   then comes from the current CPU's allowed-mask bit; on the asym route the
   capacity/UCLAMP (`wake_cap`) gate can leave it clear before the mask test. The loop
   stops at a domain without `SD_LOAD_BALANCE`; it continues when either
   `w25` is set or `SD_BALANCE_WAKE` is set. It remembers a fallback domain
   only when `SD_BALANCE_WAKE` is set, and that retained-domain exit uses
   tag `0x40000` and bypasses the `recent_used_cpu` store.
3. If the walk does not choose an affine CPU, call
   `___select_idle_sibling(p, prev_cpu, prev_cpu)` at `0x827d9e4`, release
   RCU, and mark the result with `0x80000` (`0x82746a4..0x82746cc`). A
   separate route using the retained domain pointer calls the same helper and
   tags `0x40000` (`0x8274c2c..0x8274c44`). These tags are observed result
   metadata; their symbolic names are not asserted here.
4. The ABI registers establish `w22 = cpu_number` (the waking/current CPU)
   and `w27 = task_cpu(p)` (the previous CPU). Equal CPUs go straight to
   `___select_idle_sibling(p, prev_cpu, prev_cpu)`. Otherwise bit 18 of
   `sched_features` gates the idle shortcut: it tests `available_idle_cpu`
   for the waking CPU, `cpus_share_cache(this_cpu, prev_cpu)`, and then idle
   state on the previous CPU (`0x82749f8..0x8274a64`). If that yields no
   CPU, bit 19 gates the weighted path. The instruction sequence resolves to
   this candidate equation (names follow the target tree's scheduler
   helpers):

   ```text
   task_load = task_h_load(p)
   this_load = target_load(this_cpu, sd->wake_idx) + task_load
   prev_load = source_load(prev_cpu, sd->wake_idx) - task_load
   if feature_bit_20:
       this_load *= 100
       prev_load *= 100 + (sd->imbalance_pct - 100) / 2
   this_eff = this_load * capacity(prev_cpu)
   prev_eff = prev_load * capacity(this_cpu)
   target = this_cpu if this_eff < prev_eff else sentinel_8
   ```

   The bit-8 branch selects max(`rq->cpu_load[wake_idx-1]`, weighted load)
   for `target_load`, and min(...) for `source_load`, matching the two helper
   directions. The Image directly calls `task_h_load` and reads the domain
   wake index/imbalance and runqueue load/capacity slots. Target-tree
   `struct sched_domain` field order resolves the domain reads exactly:
   `imbalance_pct` at `+0x2c`, `wake_idx` at `+0x40`, and `flags` at `+0x50`,
   matching the Image instructions. `rq + 0x1a8` is now semantically
   resolved as the current weighted runnable load: exact `cpu_load_update_active`
   at `0xffffff8008272b38` reads this scalar, feeds it into the five-entry
   `rq->cpu_load[]` update, and calls exact `cpu_load_update` at
   `0xffffff800827d4b8`. This matches target Linux 4.19's
   `weighted_cpuload(rq)` source helper, which returns
   `cfs_rq_runnable_load_avg(&rq->cfs)`. Indexed loads in the selector are
   addressed from rq base at
   `+8 + 8*(wake_idx-1)`. Unlike the generic
   wakeup helper, this migration call has no synchronous-wakeup adjustment.
   With `sync=0`, active `wake_affine_idle()` and `wake_affine_weight()` have
   the same conditions and formulas: idle shortcut (bit 18), weighted
   fallback (bit 19), LB_BIAS max/min load choice (bit 8), WA_BIAS scaling
   (bit 20), opposite-CPU capacity weighting, and signed strict
   `this_eff < prev_eff`.
   The generic wrapper also increments the same three `SCHEDSTATS` counters
   that the Image reaches through out-of-line blocks (`0x8275190/51a0/51b0`)
   when `sched_schedstats` is enabled. It is therefore a viable source helper
   only at the Image's affine-attempt point (after domain/flag gates and when
   `this_cpu != prev_cpu`); calling it for skipped attempts would introduce
   extra stats. The selected CPU or sentinel 8 then feeds
   `___select_idle_sibling`. These bit positions are direct Image evidence;
   the names `WA_IDLE`, `WA_WEIGHT`, `LB_BIAS`, and `WA_BIAS` match the 4.19
   source feature order. The factory initial `sched_features` mask
   `0x067e573b` has bits 8, 18, 19, and 20 set, so all four controls are on
   at boot.
5. Both this path and the EAS path converge on
   `select_task_prefer_cpu_fair(p, &result)` at `0x82746d4` or the EAS
   convergence at `0x82746cc`. The common tail then computes raw and clamped
   utilization, obtains prefer-idle state and conditionally dispatches the
   `sched_select_task_rq` tracepoint before its migration/rotation decision.
   This is why the current `check_for_migration()` candidate is materially
   incomplete: it calls only `factory_eas_select_cpu()` and skips the
   Image's wakee update, non-EAS domain/wake-affine/idle-sibling selection,
   exact result metadata, and the shared callback/utilization tail on several
   routes.

The key branch evidence is in
`check-for-migration-image-disassembly-20261206.s` at
`0x8274588..0x82746cc`, `0x82749f8..0x8274ba8`, and
`0x8274c2c..0x8274c44`; the Ghidra pseudocode is useful for data-flow but has
compiler-generated labels that obscure this non-linear CFG. The
static-key-off selector's helper boundaries and argument/result semantics
are now closed sufficiently to reuse `wake_affine(..., sync=0)` at its exact
gated attempt. The surrounding domain walk, tags, and common tail still need
source restoration.

Helper identities cross-checked against the saved exact KALLSYMS nearest-symbol
map: `idle_cpu` (`0x8264c8c`), `uclamp_eff_value` (`0x8264e98`),
`cpus_share_cache` (`0x8267b1c`), `available_idle_cpu` (`0x826abfc`),
`___select_idle_sibling` (`0x827d9e4`), `task_h_load` (`0x827e448`),
`schedtune_prefer_idle` (`0x8295408`), and
`select_task_prefer_cpu_fair` (`0x829b2f8`). Each is an exact start-address
match in `check-for-migration-helper-symbol-map-20261206.txt`; these names are
not inferred from donor code. Raw instructions establish the call sites and
register arguments. The wake-affine calculation is now mapped to its
instruction-backed load equation below; scheduler-domain offsets, scalar
load semantics, and comparison signedness are resolved. The Image uses a
signed `lt` comparison for the final effective loads, matching the active
helper's `s64 this_eff_load` / `s64 prev_eff_load` types even though the
inputs and capacities are unsigned. The bit names below are corroborated by
the 4.19 source feature order; factory evidence proves their numeric
positions and initial mask.

The domain flag byte tests can be resolved against the target tree's
`include/linux/sched/topology.h` ABI: `sd->flags & 0x1` is
`SD_LOAD_BALANCE`, `0x10` is `SD_BALANCE_WAKE`, `0x20` is `SD_WAKE_AFFINE`,
and `0x40` is `SD_ASYM_CPUCAPACITY`. The Image's `0x8274664..0x82746a0`
sequence tests load-balance first; when its capacity/affinity precondition is
true, it tests wake-affine and whether the domain span contains the previous
CPU; it then continues through the wake-balance/affinity domain conditions.
Thus those domain-flag identities are ABI-backed. The feature-mask tests in
the Image are numeric; corresponding names come from the 4.19 feature order,
and the Image's initial mask independently shows which are enabled at boot.

The migration asym-capacity gate updates the detached entity load average,
computes `max(util_avg, max(util_est.ewma, util_est.enqueued))`, clamps that
value between `uclamp_eff_value(p, UCLAMP_MIN)` and
`uclamp_eff_value(p, UCLAMP_MAX)`, and compares `util * capacity_margin` with
`min(capacity_orig(prev_cpu), capacity_orig(this_cpu)) * 1024`. The sequence
is at `0x8274c58..0x8274d10` and calls exact `__update_load_avg_blocked_se`
(`0x82904d0`) and `uclamp_eff_value` (`0x8264e98`). Therefore the restored
migration gate needs the Image-backed `factory_migration_wake_cap()` helper.
The generic wake-selector `wake_cap()` had the same util_avg-only mismatch;
its body has now been updated to use `task_util_est()` bounded by UCLAMP, as
confirmed independently by the ordinary selector's `0x8276150..0x82761f8`
instructions below. The non-asym migration route bypasses this capacity gate
and only performs the allowed-mask test after wake-wide logic.
The generic `wake_wide(p, 0)` also needs a factory guard: Image clears
`w25` immediately when `sd_llc_size < 2` (`0x82745c4..0x82745ec`), while
Linux 4.19's helper can return non-wide for a one-CPU LLC and zero wakee
flips. A faithful migration predicate is therefore
`factor >= 2 && !wake_wide(p, 0)`, followed by the factory capacity test and
current-CPU mask test.

### `rq + 0x1a8`: weighted runnable-load identity

The exact KALLSYMS symbol `cpu_load_update_active` starts at
`0xffffff8008272b38`. Its Image pseudocode and raw listing load the scalar at
`rq + 0x1a8`, then update the five `cpu_load[]` slots at offsets
`+0x8/+0x10/+0x18/+0x20/+0x28`; on the NOHZ path it passes the same scalar to
exact `cpu_load_update` at `0xffffff800827d4b8`. This is the weighted
runnable-load input used by Image `check_for_migration` at
`0xffffff8008274a90` and `0xffffff8008274ae4`. The target Linux 4.19 source
equivalent is `weighted_cpuload(rq)`, implemented as
`cfs_rq_runnable_load_avg(&rq->cfs)`; use that helper in reconstructed source
instead of hardcoding the factory offset. Evidence:

- `cpu-load-update-active-image-disassembly-20261206.s`
  (SHA-256 `4e61ee50b71e93125f0e1d1f5cdb7ec4c65766d702b718f54d1c93e83548e04c`)
- `cpu-load-update-image-pseudocode-20261206.c`
  (SHA-256 `bad9339ffa37ef46bd18b27c5e01affd7dd3b099584d9b35158dd61a9d7b2237`)
- `check-for-migration-rq-load-helper-symbols-20261206.txt`
  (SHA-256 `183604c97d3d56ab5903796a820f3ef3785c8346e6fa0a4039fe84f5085be15c`)
- `check-for-migration-rq-1a8-displacement-map-20261206.txt`
  (SHA-256 `c20f51fe8b7c9985ce6d0028b66853ad2b1aa98cb1937bf8f99d7256b0facbe6`)

Correction to the earlier source-reuse caveat: exact stock config has
`CONFIG_SCHEDSTATS=y`, and the active `wake_affine()` wrapper updates
`p->se.statistics.nr_wakeups_affine_attempts`, `sd->ttwu_move_affine`, and
`p->se.statistics.nr_wakeups_affine` through `schedstat_inc()`. Although the
linear inline migration range (`0x82749f8..0x8274ba8`) has no counter stores,
branches at `0x8274b70`, `0x8274b88`, and `0x8274b94` reach the out-of-line
blocks at `0x8275190`, `0x82751a0`, and `0x82751b0` within the same Image
function. These blocks increment the same three counters under the
`sched_schedstats` static key at `0xffffff800a0e4b44`; saved-project xrefs
place the key reads at `0x8274b80` and `0x8274b8c` in `check_for_migration`.
Consequently, matching stats side effects do not rule out using
`wake_affine(..., sync=0)`. Its calculation and branch context still need
instruction-level comparison before source integration. Exact evidence is in
`check-for-migration-image-disassembly-20261206.s`,
`check-for-migration-schedstats-kallsyms-20261206.txt`, and
`check-for-migration-schedstats-xrefs-20261206.txt` (SHA-256 values recorded
in `SESSION_CONTEXT.md`).

Correction to the earlier `recent_used_cpu` interpretation: the store of
`w22` (`cpu_number`) to task `+0x68` at `0xffffff80082746bc` is controlled by
`w25`, which matches Linux 4.19's `want_affine` gate:
`factor >= 2 && !wake_wide(p, 0) &&
(!sched_asym_cpucapacity || !factory_wake_cap()) &&
cpumask_test_cpu(this_cpu, &p->cpus_allowed)`
(with the capacity gate compiled/active only for asym-capacity scheduling).
It does not mean wake-affine selected the current CPU: the store follows the
ordinary `0x80000` path when `want_affine` is true even if the inline affine
calculation yields no current-CPU target. The separate retained-domain
`0x40000` path jumps around this store. The field is `recent_used_cpu` by member order after the
mapped wakee-history fields at `+0x50/+0x58/+0x60`; the active
`select_task_rq_fair()` has the corresponding assignment. Preserve the store
on the `0x80000` path when `w25` is true. Evidence is the branch at
`0x82746b8..0x82746c4`, the two entry paths that define `w25`, and target task
field order.

Wake-affine reconstruction call contract (derived from the Image ABI):

| Item | Image/source mapping | Evidence |
|---|---|---|
| Task | `x19` = `p` | `check_for_migration` prologue and repeated task-field accesses |
| Domain | `x24` = current `sched_domain *sd` | domain fields `wake_idx +0x40`, `imbalance_pct +0x2c`, `flags +0x50` |
| Current/waking CPU | `w22` = this CPU (`cpu_number`) | per-CPU `cpu_number` read and affine return / `recent_used_cpu` store |
| Previous CPU | `w27` = `task_cpu(p)` | entry mapping and idle-sibling call arg |
| Wake-affine gate | `w25` = `want_affine` | `factor >= 2 && !wake_wide(p, 0) && (!sched_asym_cpucapacity || !factory_wake_cap()) && cpumask_test_cpu(this_cpu, &p->cpus_allowed)` |
| Affinity helper | active `wake_affine(sd, p, this_cpu, prev_cpu, 0)` | formula and three stats side effects match when called only at the gated Image attempt |
| Idle-sibling helper | Image `___select_idle_sibling` at `0xffffff800827d9e4`; args `(p, prev_cpu, affine_cpu_or_prev_cpu)` | calls at `0x8274ba4`, `0x82749f8` path join, and `0x8274c2c` |
| No-affinity result | sentinel `nr_cpumask_bits` in C; Image's local sentinel is `8` | `cmp w8,#8`, then `w2=prev_cpu` before sibling selection |
| Statistics gate | `sched_schedstats` at `0xffffff800a0e4b44` | reads `0x8274b68/80/8c`; counter blocks `0x8275190/51a0/51b0` |
| Current-CPU history side effect | `p->recent_used_cpu = this_cpu` on the `0x80000` fast route when `want_affine` (`w25`) is true; this does not require the affine formula to select this CPU | Image `0x82746b8..0x82746c4`; `0x40000` route bypasses it |

This contract intentionally does not claim that the entire fallback is
restored: the source still needs exact ordinary candidate selection, fallback
and result tags. The current domain traversal and branch guards, gated
`wake_affine` call, recent-used CPU store, sibling call, common preference
hook, and tracepoint tail are present at source level, with the
`wake_cap()` utilization logic corrected below; full instruction/object
parity remains open.

### Factory `___select_idle_sibling()` dependency

The exact three-argument Image helper `___select_idle_sibling(p, prev,
target)` is at `0xffffff800827d9e4`; its pseudocode is saved in
`select-idle-sibling-image-pseudocode-20261206.c` (SHA-256
`e6edad7637760fdd64ec92fc1a55dd249853fff2d47421b72f00733978640c0e`), with
raw instructions in `select-idle-sibling-image-disassembly-20261206.s` (SHA-256
`28a78f9fc269d7c8976beb96edcaa67a6fd6988267ac740aca10a37cf37e9762`). It
reads/writes task `recent_used_cpu` at `p+0x68`, checks idle/cache affinity,
then searches the LLC domain. Feature bit 18 selects a factory-specific path:
it calls exact `schedtune_prefer_idle(p)` and then
`find_best_idle_cpu(p, prefer_idle)` at `0xffffff8008272f7c`. That helper
iterates exact `perf_order_domains` at `0xffffff8009dc1ba8`, filtering task
affinity, isolated CPUs and RT-throttled CPUs, then returns an idle candidate
according to the prefer-idle/capacity branch. Its exact decompilation is in
`find-best-idle-cpu-image-pseudocode-20261206.c` (SHA-256
`8c6826738f0940f576ab7201869f9c0b51dde7c98f06a35a5c89d300b38604e8`).

Before the source pass below, active `select_idle_sibling()` only had the
generic idle-target, previous-CPU and `recent_used_cpu` paths. The Image's
initial scheduler feature mask `0x067e573b` has bit 18 set, so that omission
affected the factory default route.
The helper's list-ready gate at `0xffffff800a0e7794` is the aliased KALLSYMS
global `pod_ready` (also linker aliases `group_init.__key` and
`psi_trigger_create.__key`). Read-only saved-project xrefs show its only
WRITE at `0xffffff800829ad5c`, inside exact `init_perf_order_domains`
(`0xffffff800829abc8`); that store occurs after sorting `perf_order_domains`
and filling per-CPU domain pointers. The helper checks this flag before
reading per-CPU domain membership. Thus the active tree's ready flag and
initialization ordering have a direct factory counterpart. Xrefs are saved in
`pod-ready-xrefs-20261206.txt`; init pseudocode is in
`perf-order-init-image-pseudocode-20261206.c`. Active `fair.c` now has a
WA_IDLE branch with the recovered ordered-domain search and LLC fallback
described below. It is an Image-backed source candidate; it has not been
compiled or object-compared. Exact symbols are saved in
`select-idle-sibling-helper-symbols-20261206.txt`.

### `find_best_idle_cpu()` candidate walk and fallback inputs

The saved raw listing `find-best-idle-cpu-image-disassembly-20261206.s`
(SHA-256 `2e03c3034aa9db2c9f4fe70e5b262eb8a9e44960ef51c4cccf3bb11222f9b6a9`)
closes the helper's candidate filters. It walks `perf_order_domains` from
`head.next`; within each domain it accepts only CPUs that are online, not in
`__cpu_isolated_mask`, allowed by `p->cpus_allowed`, and either have no
runqueue RT tasks or are not RT-throttled. The final tests call exact
`is_rt_throttle` (`0xffffff800828567c`) and `idle_cpu`
(`0xffffff8008264c8c`); the latter returns true when `rq->curr == rq->idle`,
`nr_running == 0`, and the wake list is empty. The exact helper pseudocode is
`idle-cpu-image-pseudocode-20261206.c` (SHA-256
`5395b7df4acaf519d4c7fb2e047979222b04543006075bbff00b3fb91f1f60e6`).

Its continuation flag is set only when `prefer_idle` is true and the task's
`se.avg.util_avg` (Image `p+0x270`) exceeds CPU 0's `cpu_capacity_orig` (Image
`runqueues + __per_cpu_offset[0] + 0xa38`). If false, it returns the first idle
CPU encountered; if true, it keeps scanning and replaces the saved candidate
for each idle CPU. If `pod_ready` is clear or the ordered-domain list is empty,
it returns `-1`. The comparator is exact `perf_domain_compare` at
`0xffffff800829aa94`, included in `perf-order-init-image-pseudocode-20261206.c`.
Keep the iteration direction explicit when translating this continuation to
C.

After this helper returns `-1`, the caller first checks the task's `wake_cpu`
(`p+0x4c`): when it differs from target, shares cache, is idle, and is not
isolated, it returns that CPU. Otherwise it builds the target LLC mask,
intersects task affinity, and scans online/nonisolated/non-RT-throttled CPUs.
It returns an idle CPU immediately; for busy candidates it tracks the largest
spare capacity and then returns that CPU or falls back to `wake_cpu`. The
dataflow at `0x827dd00..0x827dd60` is `max(cpu_capacity -
min(max(util_avg, util_est_if_feature_21), cpu_capacity_orig) -
task_util_avg, 0)`. Image feature bit 21 is enabled by mask `0x067e573b` and
aligns with `UTIL_EST` in the active feature order. The Image's rq-relative
loads are at `+0x1b0/+0x1b8`; their member-level mapping to `cfs_rq.avg` and
compiler-produced target layout is not yet verified. Active `fair.c` expresses
the semantic calculation with `cpu_util()`, `capacity_orig_of()` and
`capacity_of()`. This source candidate remains uncompiled and must be checked
against compiler layout/object output later. Full caller xrefs are in
`select-idle-sibling-xrefs-20261206.txt`.

### Feature-bit-18-clear LLC scan

When feature bit 18 is clear, the Image follows the target/previous/recent-CPU
fast paths and then performs the budgeted `select_idle_cpu` scan. The active
Linux 4.19 helper already matches the Image's `SIS_AVG_CPU` gate, `SIS_PROP`
budget (`avg_idle * sd->span_weight / (avg_scan_cost + 1)`, with a minimum of
four), allowed-mask and `available_idle_cpu` filters, and `avg_scan_cost`
update. The Image starts at `cpumask_next(target - 1, sd_span)` and scans only
toward increasing CPU IDs; active source previously used
`for_each_cpu_wrap()` and searched lower IDs after reaching the mask end. That
wrap was removed in `fair.c::select_idle_cpu()`. Factory config has no
`CONFIG_SCHED_SMT`, so the active core/SMT helpers reduce to `-1`, matching
this Image path's direct LLC scan. Evidence is the non-feature branch in
`select-idle-sibling-image-disassembly-20261206.s` (`0x827dbe4..0x827de44`)
and the exact config autoconf. The source change is uncompiled/uncompared.

## Factory callback array identified as a scheduler tracepoint

The callback dispatch used by both `check_for_migration` and
`select_task_rq_fair` is identified as the factory
`sched_select_task_rq` tracepoint, rather than a separate MTK callback API.
Exact factory KALLSYMS names `__tracepoint_sched_select_task_rq` at
`0xffffff8009f5c0c8`; the dispatch gate at `0xffffff8009f5c0d0` is the
tracepoint's `static_key` storage at base + 8, and the callback-array pointer
at `0xffffff8009f5c0e8` is at base + 0x20. The next tracepoint object is
`__tracepoint_sched_compute_energy` at `0xffffff8009f5c0f0`, consistent with
the intervening 0x28-byte object size. Exact symbol data is retained in
`sched-select-task-rq-tracepoint-kallsyms-20261206.txt`.

This resolves the earlier dispatch hypothesis: the stride-0x18 entries match
`struct tracepoint_func` (`func`, `data`, `prio`), and the dispatcher invokes
the registered probes with hidden `data` followed by the scheduler event
arguments. The 9-argument call shape and callback payload (task, tagged
selected CPU, source/context value, low-16 CPU, raw estimated utilization,
UCLAMP-clamped utilization, prefer-idle boolean, wake flag) are consequently
tracepoint-probe ABI evidence. The donor's
`include/trace/events/eas_plus.h` was used only as a comparison candidate; the
target declaration and call were reconstructed from exact generated Image
metadata and callback call-site arguments. Tracepoint registration and
dynamic array mutation are handled by the generic tracepoint implementation,
so absence of a local writer to this specific array does not disprove the
identification.

Factory-generated event metadata was decompiled from exact Image functions:
`trace_event_define_fields_sched_select_task_rq` at
`0xffffff8009c33730`, `trace_raw_output_sched_select_task_rq` at
`0xffffff800826ef28`, and `trace_event_raw_event_sched_select_task_rq` at
`0xffffff800825ec20`. The field offsets are: `pid` +0x08 (4 bytes),
`policy` +0x0c (4), `prev_cpu` +0x10 (4), `target_cpu` +0x14 (4),
`task_util` +0x18 (4), `boost` +0x1c (4), `task_mask` +0x20 (8),
`prefer` +0x28 (1), `cpu_prefer` +0x2c (4), `wake_flags` +0x30 (4); total
event payload size is 0x38 including the common 8-byte trace entry header.
The generated raw-event function reads task PID and affinity mask from the
task, and calls exact-symbol `cpu_prefer` (`0xffffff800829d4a4`) when filling
`cpu_prefer`. Exact pseudocode is in
`sched-select-task-rq-event-functions-20261206.c`; symbol checks are in
`sched-select-task-rq-event-symbol-check-20261206.txt`.

The active target now defines this trace event in
`include/trace/events/sched.h` and emits it from the common
`select_task_rq_fair()` return after the CPU-preference post-hook. Its caller
arguments follow the factory register mapping: tagged `cpu_result`, the
selector's fifth `sibling_count_hint` value, low-16-bit selected CPU, raw
`task_util_est`, clamped `uclamp_task`, prefer-idle boolean, and `wake_flags`.
The trace record's legacy field labels (`policy`, `prev_cpu`) are not proof
that the corresponding values carry those semantics in this vendor call.
This restores the identified event ABI/call path; it does not close the
selector's remaining ordinary fallback/energy-metadata source gaps or the
separate `check_for_migration` caller.

For `check_for_migration`, the same event receives a distinct third/fourth
value mapping. Its exact callback call at `0xffffff80082747e8..0x8274808`
passes task, tagged result, source CPU retained from the task at entry, the
selected CPU masked to 16 bits, raw estimated utilization, UCLAMP-clamped
utilization, `schedtune_prefer_idle(task) > 0`, and literal wake flag 0.
Thus the `prev_cpu` trace-record field is populated by the function's source
CPU here, while `select_task_rq_fair` populates that slot with its fifth
`sibling_count_hint` argument. These are factory call-site values; the shared
event field label must not be used to infer a single argument semantic across
both callers. The exact call is visible in
`check-for-migration-image-disassembly-20261206.s` and its saved pseudocode.

## `check_for_migration` scheduler-tick entry

Exact caller references show one direct call to factory
`check_for_migration` (`0xffffff8008274384`), from `scheduler_tick` at
`0xffffff80082691d8`. The saved scheduler-tick pseudocode and raw listing
(`scheduler-tick-image-pseudocode-20261206.c`,
`scheduler-tick-image-disassembly-20261206.s`) show that this call is gated by
`rq->curr->sched_class == &fair_sched_class`; exact KALLSYMS places
`fair_sched_class` at `0xffffff8009a0d0f8`. The call receives the current task
pointer. The raw instruction order is indirect `sched_class->task_tick()`,
runqueue unlock, `trigger_load_balance()`, then the fair-class migration check
at `0xffffff80082691d8`. Active `core.c` now calls
`check_for_migration(curr)` after `trigger_load_balance()`.

Active `fair.c` now contains an outer-flow candidate for the Image body
`0xffffff8008274384..0xffffff8008275a77`: heavy-task counting/reset queue,
misfit eligibility, candidate selection, preference post-processing,
upward-capacity migration, and rotation fallback. Its candidate walk reuses
the separately restored `factory_eas_select_cpu()`; this is a source candidate,
not proven parity with the Image's much larger inlined migration EAS path. The
Image callback-table dispatch remains unimplemented because its registry
writer/API is unresolved. Full CFG and helper-level comparison remain open.

## Factory big-task rotation feature inventory

The adjacent exact factory function `task_check_for_rotation` spans
`0xffffff8008273e20..0xffffff8008274383`; its saved Ghidra pseudocode is
`task-check-for-rotation-image-pseudocode-20261206.c`. KALLSYMS also identifies
the supporting exact Image functions and work data in
`big-task-migration-symbol-index-20261206.txt`:

| Factory item | Exact address | Image-observed behavior |
|---|---:|---|
| `is_reserved` | `0xffffff800829bf84` | tests per-rq `active_balance != 0` |
| `is_min_capacity_cpu` | `0xffffff800829bfac` | compares capacity with `root_domain->min_cap_orig_cpu`, returning false if unset |
| `is_max_capacity_cpu` | `0xffffff800829c00c` | compares original capacity to `0x400` |
| `task_rotate_work_init` | `0xffffff800829c034` | initializes one per-CPU work item and one reset work item |
| `migrate_running_task` | `0xffffff800829a74c` | exact named helper called by the migration path |
| `task_rotate_works` | `0xffffff8009d3cc50` | per-CPU rotation work array |
| `task_rotate_reset_uclamp_works` | `0xffffff800a0e77a0` | global uclamp-reset work item |
| `big_task_rotation_enable` | `0xffffff800a0e77f8` | runtime rotation gate |

The Image pseudocode and control flow agree with the Xiaomi comparison
`task_check_for_rotation()` at major decision points: runtime enable/max-class
gate; count of at least four misfit running tasks; longest-waiting misfit fair
task on a minimum-capacity CPU; destination fair task on a higher-capacity CPU
with fewer than two runnable tasks and at least 6 ms runtime; cross-affinity
checks under ordered double-rq locking; active-balance reason 3; task refs,
per-CPU work payload, queued work and rotation tracepoint. Image evidence
confirms the `6000000 ns` threshold and work-record offsets `src_task +0x30`,
`dst_task +0x38`, `src_cpu +0x40`, `dst_cpu +0x44`. This is a strong bounded
source candidate for `task_check_for_rotation`, not blanket validation of the
other EAS and migration code in the donor.

The captured factory autoconf has `CONFIG_MTK_SCHED_BIG_TASK_MIGRATE=y`; the
active target now defines this Kconfig option and selects it in the BL8000
defconfig. This restores config representation only. The active target still
has no `task_check_for_rotation`, `check_for_migration`, worker support,
or scheduler-tick hook. Their source restoration and
exact function-by-function comparisons remain open. Helper pseudocode is
retained in `big-task-rotation-helpers-image-pseudocode-20261206.c`.

## `migrate_running_task` helper recovered

The exact factory `migrate_running_task` at `0xffffff800829a74c` was exported
to `migrate-running-task-image-pseudocode-20261206.c`. It tests
`rq->active_balance == 0`, `task_rq(p) == src_rq`, and `p->state != TASK_DEAD`
under `src_rq->lock`; on success it takes a task reference, writes
`rq->push_cpu`, stores the task in per-CPU `migrate_task` at exact Image data
symbol `0xffffff8009d3cc40`, emits `sched_migrate(task, src_cpu, dst_cpu, 2)`,
sets active-balance reason 2, and queues `idle_pull_cpu_stop` on the source
CPU using `rq->active_balance_work`. Queue failure drops the reference and
clears both active-balance state and the per-CPU task pointer. The active
candidate now contains this helper, its per-CPU pointer, stop callback, and
`sched_migrate` trace event in `kernel/sched/fair.c` and
`include/trace/events/sched.h`.

Exact factory event metadata for `sched_migrate` is retained in
`sched-migrate-event-functions-20261206.c`: `comm` at +0x08 (16 bytes), `pid`
at +0x18, source +0x1c, destination +0x20, force +0x24; payload total 0x28.
The helper control flow and trace arguments are Image-backed and agree with
the corresponding donor helper. It has not been built or executed. The
`update_eas_uclamp_min()` path used by rotation workers and the caller
`check_for_migration()` are still absent from the active tree, so this helper
alone does not complete the migration feature.

## Rotation worker and event ABI

Exact factory disassembly identifies `task_rotate_work_func` at
`0xffffff800829c0f0`; its pseudocode is included in
`big-task-rotation-worker-and-event-functions-20261206.c`. It calls
`migrate_swap(src_task, dst_task, task_cpu(dst_task), task_cpu(src_task))`.
Only a zero result raises the big-task clamp through
`update_eas_uclamp_min(5, 3, 100)`, sets global `set_uclamp = true`, and emits
`sched_big_task_rotation(src_cpu, dst_cpu, src_pid, dst_pid, 1, 1)`. It then
drops both task references, locks both runqueues in address order, clears
both `active_balance` fields, and restores IRQ state. The adjacent exact
`task_rotate_reset_uclamp_work_func` at `0xffffff800829c324` first calls
`update_eas_uclamp_min(5, 3, 0)`, clears `set_uclamp`, then emits
`sched_big_task_rotation_reset(false)`. Its raw instructions are retained in
`task-rotate-reset-worker-image-disassembly-20261206.s`.

Generated event metadata confirms the layouts restored in active
`include/trace/events/sched.h`: big-task migration has `pid`/`src_cpu`/
`dst_cpu` at +8/+0xc/+0x10; rotation has `src_cpu`/+8, `dst_cpu`/+0xc,
`src_pid`/+0x10, `dst_pid`/+0x14, `fin`/+0x18 and `set_uclamp`/+0x1c;
reset contains only `set_uclamp` at +8. These declarations restore metadata
but no active caller or worker is wired yet. The factory
`update_eas_uclamp_min()` implementation is a separate source gap: its exact
body is exported in `update-eas-uclamp-min-image-pseudocode-20261206.c`, and
the active performance subtree lacks its controller implementation/Kbuild.

## Factory uclamp controller initialization

Read-only export from the saved Ghidra project resolves
`uclamp_ctrl_init` at `0xffffff8008a799c0`; the complete pseudocode is saved as
`uclamp-ctrl-init-image-pseudocode-20261206.c` (SHA-256
`2ad9136d47c3adaf65e2133c57434fb503b17afd6547d3b574f620d0038f3e01`). It
walks 32 `(name, fops)` records at 0x10-byte strides and creates mode-0644
proc entries under its parent. A failed `proc_create` exits that loop; the
state initialization block is skipped, but the common tail still initializes
the mutex at `0xffffff800a229398` using lock name `__boost_eas` and returns
zero. On full success it initializes the rotation/uclamp policy globals,
sets the five debug clamp overrides to -1, clears the six-per-cgroup kicker
values, and resets associated masks/current values. This is separate from
scheduler `init_uclamp`.

This matters to the rotation worker: `update_eas_uclamp_min(5, 3, 100)` must
reach `uclamp_min_for_perf_idx(3, 1024)`, and its reset must pass zero. The
factory updater serializes on the same mutex, stores the kicker value,
recomputes the maximum of six kickers and their bitmask, clamps to 0..100,
and applies the result unless the debug override is active. The exact updater
pseudocode remains in `update-eas-uclamp-min-image-pseudocode-20261206.c`;
its logging path calls `perfmgr_trace_printk`. Exact Image pseudocode at
`0xffffff8008a6dabc` is now saved in
`perfmgr-trace-helper-image-pseudocode-20261206.c` (SHA-256
`e6248a7e94510583ffead20abbb5ef57013dc34e1c450b6bee017de354c1b79d`). The
active candidate helper now resolves `tracing_mark_write` through
`kallsyms_lookup_name`, disables preemption, emits the factory format
`%d [%s] %s\n` with `current->tgid`, module and message, then reenables
preemption. It is built through the new performance/base Kbuild path. No
compile comparison has been run. Added the bounded active
`update_eas_uclamp_min()` body in
`performance/boost_ctrl/eas_ctrl/uclamp_ctrl.c` and wired that object into
Kbuild. It implements the factory range checks, six-kicker max/mask
aggregation, 0..100 clamp, debug-override gate and scheduler utilization
conversion. Active-file SHA-256 is
`e21cbdb3b82cc042b7bcaff3c042bb366300b9db1b722f9cd89ae3be12354bda`.
The source has not been compiled or compared as an object. The active
rotation worker and `uclamp_ctrl_init()` remain unwired, so the complete
factory controller path is still open.

Added the active API header at
`drivers/misc/mediatek/include/mt-plat/eas_ctrl.h`. The factory updater
checks cgroup indices `< 5` and kicker indices `< 6`; the exact rotation
worker passes kicker 5 and cgroup 3. The symbolic cgroup/kicker labels follow
the matching MediaTek header, so those names remain cross-device source
correlation; the numeric bounds and call arguments are direct Image evidence.
The header establishes the interface/constants used by the restored updater;
its symbolic labels remain donor correlation. The controller init path is not
restored.

## Rotation work structures and worker source slice

The saved Image pseudocode shows `task_rotate_work_init()` at
`0xffffff800829c034` is called from factory `sched_init()` at
`0xffffff8009c35aac` before scheduler `init_uclamp()`. It initializes one
rotation work item per possible CPU and a global uclamp-reset work item. The
rotation work record fields are at +0x30/+0x38/+0x40/+0x44 for source task,
destination task, source CPU and destination CPU. This is consistent with
factory `work_struct` size 0x30: base work fields occupy +0x00..+0x1f and
Android KABI reserve words occupy +0x20/+0x28.

Restored a candidate `task_rotate_work_init()`, rotation worker and reset
worker in active `kernel/sched/fair.c`, with `BUILD_BUG_ON` checks for the
Image-derived object size/offsets and a call from active `sched_init()` before
`init_uclamp()`. The worker now calls `migrate_swap`, applies/removes the
big-task clamp, emits the factory rotation/reset trace events, releases both
task references and clears both runqueues' `active_balance` under ordered
double-rq locking. `migrate_swap` itself is factory symbol
`0xffffff8008266f20`; its pseudocode is saved in
`migrate-swap-image-pseudocode-20261206.c` (SHA-256
`ec90b8ca8b71681cb1e79a2bcb145b6cd9dc6974586d15ce61711d2577a642a1`). Its
active core implementation was previously hidden under `CONFIG_NUMA_BALANCING`,
which the captured stock config does not select; widened its build guard and
added the MTK-feature declaration so big-task migration can use it.

This worker slice is not yet a complete factory path. The Image worker also
dispatches the shared scheduler callback table on successful rotation; that
callback dispatch/writer is unresolved and absent here. `task_check_for_rotation()`
does not yet populate/queue the records, and `check_for_migration()` does not
yet queue the reset work. The exact helper `migrate_swap` also needs a full
Image-level source comparison; its saved pseudocode contains the factory
prechecks and callback dispatch. No build or object-layout validation was run.

## `task_check_for_rotation()` source candidate (2026-12-06)

Added `task_check_for_rotation()` to active `kernel/sched/fair.c` from the exact
Image pseudocode at `0xffffff8008273e20..0xffffff8008274383`. The body follows
the Image's gates and selection order: runtime rotation gate; skip a max-
capacity source; count current tasks failing the capacity-margin test; require
at least four; among unreserved minimum-capacity CPUs with a fair misfit current
task choose the greatest `now - last_enqueued_ts`; require this to be the
source CPU; then choose the higher-original-capacity fair destination with
`nr_running <= 1` and the greatest wait of at least 6,000,000 ns. It locks the
two runqueues, rechecks destination class/affinity/active-balance state, sets
both `active_balance` values to 3, takes both task references, fills the
source-CPU work record and queues it on `system_highpri_wq`.

The first-pass Image expression is `capacity * 1024 <= clamped_task_util *
capacity_margin`, where the task utilization is the maximum of `util_avg` and
the two utilization-estimate components, raised to `uclamp_eff_value(MIN)` and
then capped by `uclamp_eff_value(MAX)`. The active helper uses `task_util_est()`
and the same direct uclamp accessors; it deliberately avoids the donor helper's
additional `schedtune_task_margin()` call. Factory `runqueues` anchors identify
`curr` at `+0x9b0`, `cpu_capacity`/`cpu_capacity_orig` at `+0xa30/+0xa38`,
`misfit_task_load` at `+0xa50`, `active_balance` at `+0xa58`, and
`nr_running` at `+0x4`. `is_min_capacity_cpu()` reads
`root_domain::min_cap_orig_cpu` at `+0x734`; the active root-domain declaration
now carries the three donor-correlated capacity representative fields after
the Image-anchored `pd` at `+0x728`. Exact C compiler offsets remain
unverified.

The Image's post-queue callback-table dispatch is still omitted: its gate,
record layout, writer and API owner have not been identified. This function is
now connected from the active `check_for_migration()` candidate, and active
`scheduler_tick()` calls that function after `trigger_load_balance()` for the
fair class. `check_for_migration()` still reuses an incompletely compared
candidate selector. The active source is uncompiled; no build, test, device
operation or flash was performed. This section supersedes earlier statements
that the rotation checker or scheduler hook was absent, and corrects the
former claim that the Image hook runs before `task_tick()`.

Direct-reference export shows the sole call to `uclamp_ctrl_init` is inside
`0xffffff8008a731a8`; its pseudocode is saved in
`uclamp-controller-caller-image-pseudocode-20261206.c` (SHA-256
`b66e98669d65424a3419e34ae86ab3fc304c2c920d6b49da7ac552fb97222a55`). This
factory caller creates `/proc/perfmgr/boost_ctrl/eas_ctrl`, calls
`uclamp_ctrl_init` first, then `eas_ctrl_init`. The parent is the factory
`init_perfmgr` device-initcall at level 6, descriptor `0x01cb9060`, with CFI
callback `0xffffff8009272010` (cataloged in
`initcall-descriptor-callbacks-20261201.md`). The evidence bounds where the
state setup occurs; it does not yet prove the active reconstruction has the
same perfmgr initcall or proc hierarchy.

The active target previously lacked the variable and writer. Added the
per-CPU definition/declaration and publish it from `update_top_cache_domain`,
which `cpu_attach_domain` calls after updating `rq->sd`. This closes the
per-CPU starting-domain source gap. The selector is now wired to reconstructed
helpers; full branch/return parity remains open. A separate REA `xrefs` request for the global
timed out at the host's 450-second tool deadline without an Evidence result;
the writer attribution above is grounded in the saved exact raw function
listing. Active uncompiled source hashes are in `RECONSTRUCTION_STATUS.md`.

## Remaining source work

- The bit-24-set route now has a source candidate in active fair.c. Its
  `find_best_target()` scans the scheduler groups and reconstructs the
  Image-visible fit, capacity-margin, prefer-idle/boosted, idle-state tie,
  active spare-capacity, backup and one/two-candidate rules. The correspondence
  to donor code is only structural; audit remaining expressions against the
  saved Image pseudocode/disassembly before treating this path as source
  parity.
- Compare the newly wired candidate-energy loop and final fallback against
  every raw branch, especially signed versus unsigned handling and the
  previous-CPU baseline.
- Recover the ordinary-selection fallback ordering and remaining wake/fork/exec
  flag conditions, including the sync-hint return metadata.
- Complete line-by-line validation of the bit-24-set group scan before
  claiming runtime feature parity. Verify `compute_energy()` domain-list publication/lifetime and its
  separate `check_for_migration()` caller; the `sched_init_domains` Ghidra
  requests timed out, so do not repeat them unchanged.
- Keep `check_for_migration()` as a separate caller audit; its call edges do
  not prove the scheduler wake-selection path is equivalent.

No source wiring change was made in this review. No build, test, or device
operation was run.

## Bit-24 group-scan source candidate (2026-12-06)

Added `find_best_target()` to active `kernel/sched/fair.c` and connected it to
`factory_eas_select_cpu()` when scheduler-feature bit 24 is set. Its logic is
based on the factory inlined region `0xffffff8008276708..0xffffff8008276d58`
and the saved Ghidra pseudocode, not imported as a whole from the donor. The
candidate reproduces the observed CPU online/isolation/RT-throttle gates,
capacity-current and original-capacity reads, predicted task fit, prefer-idle
and boosted selection, `sysctl_sched_cstate_aware` idle-index tie, active
spare-capacity ranking, backup candidate, and the final one/two-bit candidate
mask consumed by the common energy loop. The now-Image-confirmed
`capacity_curr_of()` uses `freq_scale`.

Remaining limitations: the candidate has not been checked instruction by
instruction against every branch; C layout and compiler output are unverified;
the common energy comparator/fallback and ordinary wake-placement fallback
still need exact CFG review. The donor tracepoint was intentionally omitted
because no factory trace call is attributed to this helper. No build, test, or
device operation was run.

## Common post-selection CPU-preference hook

The saved selector pseudocode shows that all selection routes converge on a
tagged result, call `select_task_prefer_cpu_fair(p, &result)`, and finally
return `result & 0xffff`. Exact factory KALLSYMS names the hook at
`0xffffff800829b2f8`; its raw body is saved in
`cpu-prefer-core-image-disassembly-20261206.s` (SHA-256
`f421af207b9c05df1a7244b8718eb3c867a79ad589ec044cd15741bd28e19c39`). The
ABI is `(task_struct *p, u32 *result)`. It loads the low-16-bit CPU, tests
`task_prefer_match(p, cpu)` at `0xffffff800829af94`, otherwise calls
`select_task_prefer_cpu(p, cpu)` at `0xffffff800829b074`; if that returns a
different nonnegative CPU, it stores `cpu | 0x100000`. This preference tag is
distinct from the EAS tag `0x10000` set by the selector. The pseudocode export
covering these bodies is
`cpu-prefer-functions-image-pseudocode-20261206.c` (SHA-256
`2b2336760897670c998b477124cf15be458c293960c7eb63e6c2160c3dab3a56`).

The called policy depends on the factory performance-order-domain subsystem:
`init_perf_order_domains` (`0xffffff800829abc8`),
`perf_order_cpu_mask_setup` (`0xffffff800829a9ec`),
`cpu_is_fastest` (`0xffffff800829ae34`), `cpu_is_slowest`
(`0xffffff800829ae94`), per-CPU `perf_order_cpu_domain` at
`0xffffff8009d3cc48`, and global `perf_order_domains` at
`0xffffff8009dc1ba8`. Saved Ghidra output
`cpu-prefer-topology-image-pseudocode-20261206.c` (SHA-256
`d746fc2e316ae2e52ed329411dbccf82e7a0e665f1e7da925e603babb44bb54c`)
shows `init_perf_order_domains(pd)` allocates one 0x20-byte record per EM
domain, records online and possible CPU masks, sorts the list, fills the
per-CPU pointer, sets the ready flag, and checks/repairs the last UPower OPP
frequency through `mt_cpufreq_set_cpu_freq`.

The group policy helper `task_cs_cpu_perfer` is at
`0xffffff8008309a9c`; its pseudocode reads `task_struct+0x910` through the
current cgroup CSS to the preference field at `+0x170`. `cpu_prefer`
(`0xffffff800829d4a4`) also reads the task policy at `+0x74`, consults
`uclamp_boosted`, and gates behavior on global `sched_boost_type` at
`0xffffff800a0e7818`. The existing local Xiaomi comparison has corresponding
code, but the active reconstruction still lacks the performance-order list,
the complete preference helpers, and this post-selection hook. Therefore the
current active EAS early return is known to bypass factory post-selection and
to return an untagged CPU. Restoring this hook and routing both EAS and
ordinary results through the tagged common exit is a required next source
step, not a cosmetic trace difference. Exact per-CPU/list initialization and
all preference branches remain to be checked before copying comparison code.

## Active-tree comparison of the preference dependencies (2026-12-06)

Rechecked the active tree against the saved Image pseudocode and the separate
MediaTek comparison tree. The active reconstruction has `task_struct::cpu_prefer`
and `uclamp_boosted()`, but has no scheduler `extension/` directory, no
`perf_order_domain` type/list, and no `cpu_prefer()` implementation. Its
`kernel/cgroup/cpuset.c` has neither the factory `prefer_cpu` member nor the
`task_cs_cpu_perfer()` helper. Stock config evidence enables
`MTK_SCHED_EXTENSION`, `MTK_SCHED_CPU_PREFER`, `MTK_TASK_TURBO`, and
`CPUSETS`, while the active defconfig omits the MTK scheduler options.

The donor's `task_cs_cpu_perfer()` is an exact-shape comparison for the Image
accessor: it takes the task CSS under RCU and reads `cpuset::prefer_cpu`. A
new read-only export of factory `cpuset_read_u64` and `cpuset_write_u64`
confirms that cpuset member at byte offset `+0x170`; the write path accepts
values 0, 1, and 2, and the read path returns the stored 64-bit value. The
factory `cpuset_css_alloc` allocates `0x178` bytes and explicitly initializes
the preceding `relax_domain_level` at `+0x168`, but does not write `+0x170`;
its zero-alloc path therefore leaves preference defaulted to zero. The factory
also contains the cgroup string `prefer_cpu` and type-14 read/write dispatch.

The same export of `cpuset_write_resmask` confirms the donor's otherwise
missing `cpus_requested` member is also factory state: the Image copies that
mask at `+0x120`, alongside `cpus_allowed` at `+0x118` and the node mask at
`+0x128`. These offsets explain why simply appending a preference field to the
active baseline would be wrong. Together, the factory accesses establish the
required C-layout sequence: `cpus_allowed` `+0x118`, `cpus_requested` `+0x120`,
`mems_allowed` `+0x128`, `effective_cpus` `+0x130`, `effective_mems` `+0x138`,
`old_mems_allowed` `+0x140`, `fmeter` `+0x148..+0x15f`, attachment/partition/
relax fields through `+0x16b`, then 64-bit preference at `+0x170`. The active
tree lacks both `cpus_requested` and the preference control path, so restoring
the member requires reconstructing the cpuset requested-mask lifecycle and its
writer, not only adding a padding field. C-compiler-produced offsets remain
unverified. Exact pseudocode and KALLSYMS index are saved as
`cpuset-prefer-control-image-pseudocode-20261206.c`,
`cpuset-write-resource-image-pseudocode-20261206.c`, and
`cpu-prefer-cpuset-kallsyms-20261206.txt`.

This check makes the common post-selection gap broader and explicit: simply
moving the early return in `fair.c` would still leave the factory hook's
policy, cpuset input, domain topology, turbo fallback, and tag behavior
unimplemented. The hook remains a confirmed required path; exact restoration
is pending. No source change, build, test, or device operation was made in
this comparison pass.

## Active cpuset source candidate (2026-12-06)

Based on the Image offsets above and the factory `cpuset_write_resmask`
pseudocode, the active 4.19 target now has a source candidate for the missing
cpuset state:

- `struct cpuset` has `cpus_requested` directly after `cpus_allowed`, then
  `prefer_cpu` at the factory-compatible tail under
  `CONFIG_MTK_SCHED_EXTENSION`.
- requested-mask state is allocated, initialized, cloned, copied into trial
  cpusets, freed on normal/error paths, and used by subset/exclusive checks,
  cpuset writes/reads, and CPU hotplug recomputation. `cpus_allowed` is derived
  from requested CPUs intersected with `cpu_active_mask`.
- the `prefer_cpu` cgroup control has factory type/index placement (the final
  extension cftype, type 14), read/write paths for values 0..2, and the
  `task_cs_cpu_perfer()` RCU accessor. The cpuset write/offline paths now use
  the CPU-hotplug read lock paired with `cpuset_mutex`, matching the Image
  lock sequence.

Changed files: active
`sources/linux-4.19.191-stock-reconstruction/kernel/cgroup/cpuset.c`
(SHA-256 `bcb4f95372302ecec42e9b52222ffbb47be77effc9a0abb704307b9367bf07f8`)
and `include/linux/cpuset.h` (SHA-256
`5dc908e5157a3834c643c01b2836f018f3ae53c1e8f0ae67a85e3367c1fd6320`). The
factory pseudocode remains in `cpuset-prefer-control-image-pseudocode-20261206.c`
and `cpuset-write-resource-image-pseudocode-20261206.c`.

This is not yet a complete cgroup/scheduler restoration: the active tree still
lacks the `MTK_SCHED_EXTENSION` Kconfig declaration and the perf-order/policy
provider, so this guarded preference interface is not enabled by the active
defconfig. The Image-backed member offsets have not been checked against
compiler-produced C layout; the full cpuset write and hotplug CFG has not yet
been checked instruction by instruction. No build, test, flash, or device
operation was run.

## Active-source dependency census (2026-12-06)

Rechecked the active `stock-reconstruction` tree before the next source pass.
It now has the exact-name per-CPU `sd_asym_cpucapacity` declaration, the
`root_domain::pd`/`overutilized` fields, restored scheduler-feature slots,
`mtk_cpu_util_next()`, `schedutil_cpu_util()`, `compute_energy()`, and the two
factory-initialized wake-hint globals. The factory-required config evidence
has `SMP`, `UCLAMP_TASK`, `CPU_FREQ_GOV_SCHEDUTIL`, `ENERGY_MODEL`,
`NONLINEAR_FREQ_CTL`, and `MTK_SCHED_EXTENSION` enabled.

The EAS path is now reachable for the factory-default bit-24-clear route. The
candidate helper dependencies were reconstructed as follows:

- The factory-default perf-domain candidate path structurally matches the
  donor `select_cpu_candidates()`. Restored an Image-matched
  `uclamp_rq_util_with()` helper in `sched.h`: it merges rq and task effective
  min/max values, min wins crossed clamps, then clamps the predicted util.
  The raw selector calls `uclamp_eff_value()` twice and applies the same
  cross-clamp rule before the capacity-margin check.
- The bit-24 alternative structurally matches donor `find_best_target()`.
  Exact Image KALLSYMS and raw disassembly now establish the factory
  `capacity_curr_of()` helper at `0xffffff8008273138`; its formula reads
  `rq::cpu_capacity_orig`, multiplies by per-CPU `freq_scale`, and shifts by
  `SCHED_CAPACITY_SHIFT`. Active fair.c now mirrors that formula. The factory
  idle-state index is also restored as an rq field and getter/setter from the
  exact `sched_idle_set_state` body documented below.
- The bit-24-clear `select_cpu_candidates()` source candidate now uses
  `mtk_cpu_util_next()`, the recovered rq capacity accessors,
  `uclamp_rq_util_with()`, idle exit-latency ranking, isolation/RT-throttle
  filters and per-domain spare-capacity candidates. A per-CPU `energy_cpus`
  bitmap feeds the new `factory_eas_select_cpu()` energy comparator. The
  Image bitmap is at `TPIDR_EL1 + 0x9d3c998`; source storage, exact fallback
  ordering and compiler layout remain unverified.

The donor remains structural corroboration only. The new source is bounded by
the Image but still needs branch-by-branch validation; the bit-24-set runtime
alternative and compiler-produced layout are open. No compile, test, or device
operation was run in this pass.

## Exact helper-call identities and group-scan field accesses

Decoded the call targets from the exact Image KALLSYMS table using
`analysis/scripts/extract_bl8000_kallsyms.py`; the saved result is
`eas-selector-helper-symbol-lookups-20261206.txt` (SHA-256
`15342f2c0f7a91e4ec051e954f41b5f884d883352a71ff9583d63004ea451020`).
`0xffffff8008264c8c` is the exported `idle_cpu()`, and
`0xffffff8009225af8` is `cpumask_next_and()`. This confirms that the bit-24
group scan traverses the intersection of task affinity and sched-group span,
and that several branch predicates are actual idle-state checks rather than
an unidentified helper.

In the bit-24-set raw listing, the rq pointer is used to load 64-bit words at
`+0xa30` and `+0xa38` (`0xffffff800827684c..0xffffff8008276854`); later
candidate checks reload `+0xa38` (`0xffffff8008276900` and
`0xffffff8008276944`). The pseudocode also shows a 32-bit rq-relative load at
`+0xc38` after an `idle_cpu()` success (`0xffffff80082769a4..0xffffff80082769bc`).
The exact factory `sched_idle_set_state` function is at
`0xffffff80082715a0`; its raw body stores argument 0 at per-CPU rq `+0xc30`
and argument 1 at `+0xc38`. Saved listing:
`sched-idle-set-state-image-disassembly-20261206.s`, SHA-256
`fabafa87c74c9e4d430d73dd3afc845b5f2f560c91c9014a10a6715385148809`. This
confirms the `idle_state_idx` field and the two-argument setter ABI. The active
candidate now has the field/accessors and updates generic cpuidle call sites
to pass the chosen index or `-1` on idle exit; MediaTek MCDI callers already
use the two-argument form. C-compiled member offset is still unverified.

The paired capacity loads are provisionally mapped by rq member order:
`+0xa30` corresponds to `cpu_capacity`, `+0xa38` to `cpu_capacity_orig` in the
candidate layout. Exact KALLSYMS resolves factory `capacity_curr_of()` at
`0xffffff8008273138`; its saved listing is
`capacity-curr-of-image-disassembly-20261206.s`. The helper loads the rq base,
reads `cpu_capacity_orig` at `+0xa38`, reads the per-CPU value from the
`0x9d47000` array, multiplies, and shifts right by 10. The global-address
census identifies that array as `freq_scale` (while `cpu_scale` is at
`0x9d47018`), so the active source must use `per_cpu(freq_scale, cpu)`. The
previous statement that this helper was donor-only/not factory-required is
superseded by this exact Image function evidence. The bit-24-clear route
remains the initial factory default.

## Factory rq capacity-field writer

The focused raw range for factory `update_group_capacity`, resolved by exact
KALLSYMS at `0xffffff8008273180` (next symbol at `0xffffff8008273474`), closes
that capacity-field identity. Listing:
`update-group-capacity-image-disassembly-20261206.s`, SHA-256
`f4503af2f76f82eee0209d5a0aa67bfa26a7bae756916c448fbc7cd144d3dd87`.
The function writes the per-CPU original capacity to rq `+0xa38`
(`0xffffff8008273294`) and the computed current capacity to rq `+0xa30`
(`0xffffff800827342c`). The computation multiplies scale factors and shifts
by 10, conditionally subtracts rq load fields at `+0xaf0` and `+0xb30`, floors
the result to at least 1, then publishes it. The exact KALLSYMS data address
`cpu_scale=0xffffff8009d47018` is independently retained in the prior UPower
mapping report; the scale-array arithmetic and control flow are directly
visible in this function listing.

This establishes the source accessor mapping for the EAS selector:
`capacity_of(cpu)` must read rq `cpu_capacity` at `+0xa30`, and
`capacity_orig_of(cpu)` must read `cpu_capacity_orig` at `+0xa38`. Active
fair.c's accessors already use those struct members, and its
`update_cpu_capacity()` source has the corresponding scale, load subtraction,
and minimum-one steps. Their compiler-produced offsets remain unverified.
Exact factory `capacity_curr_of()` is separately present at
`0xffffff8008273138`; its raw formula uses `freq_scale`, not `cpu_scale`. The
source implementation now reflects that finding. Its callers and the
compiler-produced rq/per-CPU layouts still need validation.

## Factory performance-order domains

The separate performance-order list used by CPU-preference policy is now
reconstructed as a source candidate in active `kernel/sched/topology.c`.
Evidence retained:

- `perf-order-init-image-pseudocode-20261206.c`, SHA-256
  `54b9b0940965eb3d1fb72ab80252225ee3f0acc202dd24156ea0be6c682ddfcd`.
- `perf-domain-compare-image-disassembly-20261206.s`, SHA-256
  `28bcb492c08cdf3d512a0eaa09774a7bd49aab8741d0fdc8a6b0f9939b77054b`.
- `perf-order-kallsyms-20261206.txt`, SHA-256
  `ff89deb92302f0c82b2cc345c2b02a04bc0ddea4a59a032a560d0af58d8c02a1`.
- `perf-order-public-symbols-20261206.txt`, SHA-256
  `28a50cde2c3ef7a23a100b4870fd77f5a350c65f54b4da8aa63e31cdd8a55da5`.

Image globals are `perf_order_domains` at `0xffffff8009dc1ba8`, per-CPU
`perf_order_cpu_domain` at `0xffffff8009d3cc48`, and the ready word at
`0xffffff800a0e7794`. Initialization walks the EM performance-domain chain,
allocates a record containing online CPUs intersected with each domain and
the full possible CPU span, inserts records into the list, sorts the list by
descending `arch_scale_cpu_capacity()` using `perf_domain_compare`, maps each
possible CPU to its record, and sets ready. The comparator scans each domain
for its first nonzero CPU scale and returns `-1` when domain B's scale is
lower than domain A's; otherwise it returns `1`, including on equal scales.
After mapping, initialization sets each CPU's topology scale from the last
capacity row in its UPower core table when the current scale differs.
`cpu_is_fastest()` and `cpu_is_slowest()` test whether a CPU's record is at the
head or tail of the sorted list; before ready they emit a deferred message
and return `-1` through an unsigned return type. Exact KALLSYMS also confirms
`init_perf_order_domains`, `cpu_is_fastest`, and `cpu_is_slowest` are exported
(`__ksymtab_*` records); the candidate exports those three and leaves
`perf_order_cpu_mask_setup` internal. `pod_is_ready` is a named function but
has no `__ksymtab` entry in this inventory.

The initializer's list-insertion call at `0xffffff8008663b9c` resolves by
factory KALLSYMS to `__list_add_valid` (next symbol:
`__list_del_entry_valid` at `0xffffff8008663c64`). The Image writes the four
list pointers only when this validator returns true. Active 4.19 `list_add()`
reaches the same validator through `__list_add()` and performs the pointer
writes only on success, so the current `list_add()` source candidate preserves
this failure behavior; no separate validator call is needed.

### Domain mask consumers and lifetime boundary (2026-12-06)

Read-only saved-project xrefs to the Image list head identify direct readers
in `task_prefer_fit` (`0xffffff800829b358`), `is_intra_domain`
(`0xffffff800829b428`), `aggressive_idle_pull`
(`0xffffff800829b540`), `perf_order_cpu_mask_setup`
(`0xffffff800829a9ec`), initializer `init_perf_order_domains`
(`0xffffff800829abc8`), the fastest/slowest predicates, and
`find_best_idle_cpu` (`0xffffff8008272f7c`). The complete xref output is
`perf-order-global-xrefs-20261206.txt` (SHA-256
`6a7738bca26216e939b57d2a3d4871cf62d19ab6c39d7639000fc3bf35f8df99`). The
focused saved-project decompilation is
`perf-order-consumers-image-pseudocode-20261206.c` (SHA-256
`fd540ac31e9166ae62425692e1586d729ed79baf409a1178f2fe6a38b5e49be1`). It
resolves these uses: `task_prefer_fit` calls `cpu_prefer` and uses the
per-CPU-domain fastest/slowest predicates; `is_intra_domain(task, prev,
target)` first tests the target CPU bit in the per-CPU domain's first mask
(`+0`), then preserves the task's CPU preference when the CPUs are in
different domains;
`aggressive_idle_pull(this_cpu)` gates on ready and whether this CPU is in the
slowest domain, then traverses domains and obtains candidate CPUs from their
first masks (`+0`). The already saved `find_best_idle_cpu` uses the second,
possible-CPU mask (`+8`) instead. Thus both masks have distinct Image-proven
roles, and omitting the first-mask consumers cannot be treated as harmless.
Raw instructions for the 558-instruction `aggressive_idle_pull` body are in
`aggressive-idle-pull-image-instructions-20261206.txt` (SHA-256
`1a2424b2090781c41d0a87c482fc5b3b97bcb1ce0f8a311a5d242d7ed35ec781`). The
entry accepts the current CPU in `w0`; the body requires
`pod_ready == 1`, acquires the `sched_lock` at `0xffffff800a0e7798`, checks
isolation and fastest/slowest-domain role, walks the selected domain lists,
filters source CPUs using the `+0` masks and isolation state, then uses the
unnamed CFS-entity selector at `0xffffff800829cc64`, followed by runqueue/task locks before invoking
`migrate_runnable_task` (`0xffffff800829bde8`) and, on one path,
`migrate_running_task` (`0xffffff800829a74c`). The saved body has multiple
ordered searches and failure/unlock paths; the donor's short high-level policy
is insufficient to claim branch parity. Its full helper and lock-order audit
is still open.

`find_best_idle_cpu`'s saved pseudocode
(`find-best-idle-cpu-image-pseudocode-20261206.c`, SHA-256
`8c6826738f0940f576ab7201869f9c0b51dde7c98f06a35a5c89d300b38604e8`) advances
through the list node at record `+0x10`, then obtains CPU indices from the
record's `+8` possible-CPU mask. It separately filters online, isolated,
task-allowed, RT-throttle and idle state. This confirms that the two masks
serve distinct consumers. In the active reconstruction, a full `rg` of
`kernel/sched` finds
`domain->cpus` is assigned by initialization. The Image-equivalent
`is_intra_domain(task,prev_cpu,target_cpu)` candidate is restored in
`topology.c` and declared in `sched.h`; it checks readiness, tests
`target_cpu` in the previous CPU's `cpus` mask, and otherwise delegates to
`task_prefer_match(task,prev_cpu)`. This matches the Image's call ABI and
`cpu_prefer`-class branches at `0xffffff800829b428`, including preference
fallbacks. It is now used by the reconstructed CFS-entity selector candidate;
the full idle-pull caller/locking chain remains open.
`aggressive_idle_pull` and its factory callsite remain absent from the active
target.
`task_prefer_fit` and its factory active-balance gate now have an Image-backed
source candidate, but remain uncompiled. The Xiaomi donor contains
same-named logic in `eas_plus.c`, but remains comparison material; exact body
and call-order parity must be judged from the saved Image pseudocode and
assembly.

The saved Image xref for `task_prefer_fit` is a direct call from
`load_balance` at `0xffffff8008282ac8`; the containing function begins at
`0xffffff80082811bc`. The call occurs under the busiest-rq lock after checking
that the current task is allowed on the destination. A true result releases
the lock, marks `LBF_ALL_PINNED`, and takes the existing pinned-task exit. The
relevant instructions are saved in
`load-balance-task-prefer-fit-image-20261206.txt`; direct function xrefs are in
`perf-order-consumer-xrefs-20261206.txt` (SHA-256
`78019010d8962c11d4f5c0bb41fd1652480a6ae26eb1a21126bcc4eaef55f83f`). Active
`fair.c` now contains this Image-backed gate at the corresponding active-
balance point, and `topology.c` contains the small `task_prefer_fit(task,cpu)`
candidate matching the decompiled decision. This change is uncompiled and
unverified at object/layout level.

Stock autoconf enables `CONFIG_MTK_IDLE_BALANCE_ENHANCEMENT`, but
the active reconstruction has no definition for that Kconfig symbol and no
Image-equivalent `aggressive_idle_pull` caller in the idle-pick/balance path.
The saved callsite is in the compiler-emitted `pick_next_task_fair` range;
its source counterpart must be placed in the matching `idle_balance` flow,
not inferred from the similarly named NOHZ `nohz_newidle_balance()` helper.
Restoring the function alone would not restore the factory path.

The saved Image direct xref places the `aggressive_idle_pull` call at
`0xffffff800827b760` inside `pick_next_task_fair`
(`0xffffff800827b45c`). Its local call window is retained in
`pick-next-task-fair-aggressive-idle-pull-image-20261206.txt` (SHA-256
`f6aa1a5593fd73817b589ee054277b2f8cda29ea779c5c5f9340758fcff7d7ba`). The
branch requires the prior `pulled_task` value to be zero, tests rq online at
`rq+0xa8c`, calls with `this_cpu`, saves the return as `pulled_task`, and then
reacquires the rq lock. This matches the control-flow shape in the Xiaomi
donor's `idle_balance()` / `hinted_idle_pull` block, but the active target has
no such hook. The donor comparison is not sufficient to close the remaining
Image body/helper parity.

Exported the three major helper bodies reached from `aggressive_idle_pull`
to `aggressive-idle-pull-helper-image-pseudocode-20261206.c` (SHA-256
`f56aba7d123a973702e3a7d483eb735fe28a95e9f08efbb751575abd25a47af9`). The
unnamed Image helper at `0xffffff800829cc64` has the observed decompiler signature
`(int source_cpu, unsigned target_cpu, int check_min_cap, long *backup_task,
int *backup_cpu)` and returns a `sched_entity *` or null, not a runqueue.
Image CFS task entities have `se->my_q == NULL`; the task is recovered as
`se - 0xc0`. The helper examines at most five entities from the source CFS
runqueue's leftmost entity, requires target-CPU affinity, and calls
`uclamp_task` at `0xffffff80082654ec` plus
`is_intra_domain(task,source_cpu,target_cpu)` at `0xffffff800829b428`. It
returns the entity if the target is outside the source domain and the task's
CPU preference does not preserve the source CPU, or if `check_min_cap` is set
and source original capacity is no greater than
the task's clamped utilization. Otherwise it checks
`schedtune_prefer_idle` (`0xffffff8008295408`): an idle-prefer task with more
than one runnable task is returned in the non-capacity pass, or saved as a
referenced backup in the capacity pass. Dependency pseudocode
`candidate-runqueue-helper-dependencies-image-pseudocode-20261206.c` (SHA-256
`29d72d4e06eb756619c6df5dc30a262f0a43b1fdfde4e44651baf067fd31abc4`)
identifies `0xffffff8008271b88` as the first-entity accessor,
`0xffffff8009232638` as an RB-tree successor, and confirms the exact
`schedtune_prefer_idle` symbol. The other exports cover `migrate_runnable_task`
(`0xffffff800829bde8`) and `migrate_running_task`
(`0xffffff800829a74c`). Their Image state/locking checks are retained beside
the main body. Xiaomi's analogous `get_idle_prefer_task` and domain pull
helpers provide candidate names and organization only; target structures,
search order and failure behavior still require exact Image comparison.

The initializer is called directly from Image `partition_sched_domains()`
only on the not-ready path before publication of the new root-domain
performance-domain pointer (see
`perf-order-init-callers-xrefs-20261206.txt`). The record contains copied CPU
masks and list links, not pointers into the replaceable `perf_domain` chain;
the active source likewise has no list teardown path. Treat process-lifetime
retention as the current evidence-backed model, while noting that
`init_perf_order_domains` is exported and the Image has indirect/module callers
that the direct-call xref cannot rule out. Do not infer the complete lifetime
contract from the single in-Image caller alone.

The exact factory config has `NR_CPUS=8` (`CONFIG_NR_CPUS=8` in the captured
config and generated autoconf). The Image writes the first mask as one
64-bit word at record `+0`, the possible span as one word at `+8`, and the
list node at `+0x10`, for a `0x20` allocation. This matches the declared
`cpumask_t`, `cpumask_t`, `list_head` field order and expected 8-byte mask
representation for the factory configuration. This independently grounds
the intended C layout; compiler-produced offsets have not been checked.

Active topology.c now has those globals/helpers and calls initialization on
the first successful EAS performance-domain build when
`CONFIG_MTK_SCHED_EXTENSION` is enabled. Its record layout is intended to
match the Image's `0x20` allocation for an eight-CPU configuration, now
supported by direct field accesses and the captured `NR_CPUS=8` config.
Compiler-produced offsets are still unverified. Domain rebuild behavior,
initialization failure edges, and exact UPower/table guards still need
instruction-level review. The feature remains
disconnected until the missing MTK scheduler Kconfig and dependent policy
functions are restored. No build or device test was run.

## CPU preference hook gap discovered before source recovery

The immediate scheduler gap remains the factory CPU-preference post-selection
hook: every successful EAS and ordinary route must pass through
`select_task_prefer_cpu_fair()` and the Image's result tagging/mask logic.
At the time this gap was first recorded, active fair.c had an early
successful-EAS return that skipped the common path. The later section
"CPU preference selection and common result hook" records the source candidate
and wiring that supersede that statement. Full instruction-by-instruction
comparison of the selector and whole boot audit remain incomplete.

## CPU preference policy core source candidate

Further exact Image mappings are retained in:

- `cpu-prefer-boost-api-image-disassembly-20261206.s`, SHA-256
  `9911db4bdb47e4a844d607d91d0c20a123ccda54dfb8f5e4ff06ffd86c78a009`.
- `cpu-prefer-match-helper-image-disassembly-20261206.s`, SHA-256
  `b4416db0a1d1f6fde426aecdc0e5d8aa2e2ecc157b78aa25f802819e77c2536e`.

Exact factory symbols: `set_sched_boost_type` `0xffffff800829d44c`,
`get_sched_boost_type` `0xffffff800829d490`,
`task_orig_cpu_prefer` `0xffffff800829d49c`, `cpu_prefer`
`0xffffff800829d4a4`, `task_prefer_little` `0xffffff800829af5c`,
`task_prefer_big` `0xffffff800829af78`, and `task_prefer_match`
`0xffffff800829af94`. The task preference word is read at `task_struct+0x74`;
`task_cs_cpu_perfer` supplies the cpuset override. `cpu_prefer()` suppresses
task value 2 when `uclamp_boosted()` is true, then applies cpuset values 1 or
2, then forces value 1 when the global boost type equals 1. The global boost
word is zero-initialized. The setter accepts only 0 and 1 and returns `-1`
after logging for other values; getter/setter and `cpu_prefer` have exact
`__ksymtab` exports.

Image semantics for the CPU predicates are now explicit: value 2 matches the
slowest performance domain; value 1 matches the fastest. With no preference,
`task_prefer_match()` returns true. If the domain list is not ready, the
matching function emits the deferred warning and returns true (fail open).
The active target now has a guarded source candidate for this policy core and
the exported boost APIs in `kernel/sched/topology.c`, with declarations in
`kernel/sched/sched.h`. It preserves the Image's three separate calls to
`cpu_prefer()` inside the matcher, rather than caching a value that could
change across those calls. This candidate has not been compiled. At this stage
of recovery the MTK Kconfig, `select_task_prefer_cpu()`, and common fair hook
were still open; the subsequent section records their source candidate and
the EAS return-path correction. Complete scheduler integration remains open.
No build/test/device/flash action.

## CPU preference selection and common result hook

The saved selector range `cpu-prefer-core-image-disassembly-20261206.s`
(SHA-256 `f421af207b9c05df1a7244b8718eb3c867a79ad589ec044cd15741bd28e19c39`)
and the focused `cpu-prefer-fastest-slowest-image-disassembly-20261206.s`
(SHA-256 `ba8131135da86f300ae8f59fe6975b0cfc5f917d6ea4d1e709c86a14fcfa2fce`)
were checked against the new source candidate. `select_task_prefer_cpu()` at
`0xffffff800829b074` builds a five-entry local array from the ordered domain
list; preference value 1 traverses that array in reverse, while other values
traverse forward. A turbo task stops after the first considered domain. The
current CPU is retained if it belongs to that domain and is not isolated;
otherwise candidate CPUs must be online, allowed for the task, and not
isolated. The first idle candidate is returned. For turbo tasks, if no idle
CPU is found, the function tracks maximum `capacity_spare_without()` and
returns it only when its CPU number is greater than zero; otherwise it keeps
the original CPU. The CPU-zero exclusion follows the raw Image branch and is
not normalized away.

`select_task_prefer_cpu_fair()` at `0xffffff800829b2f8` calls `cpu_prefer`,
extracts the selected CPU from low 16 result bits, tests
`task_prefer_match()`, and on replacement writes `new_cpu | 0x100000`. The
factory EAS caller supplies its own `0x10000` tag, then all selection routes
reach this hook and return only the low 16 bits. Active fair.c now contains
bounded source candidates for the domain search and hook, and routes the EAS
success through this common path instead of returning early. The search was
translated from Image pseudocode/raw branch evidence; candidate C has not
been compiled, and the five-domain stack bound, exact CFI/type layout and
complete selector CFG still require later verification. No build/test/device/
flash action.

## Factory config wiring follow-up

The MTK Kconfig symbols were already declared in active
`drivers/misc/mediatek/Kconfig`; the earlier status that the declarations
were missing was inaccurate. The active BL8000 defconfig had omitted the
factory-enabled scheduler symbols and their required base configuration.
Added the exact stock values for CPU frequency/schedutil (including the
schedutil default), cgroups and scheduler prerequisites, cpusets, UCLAMP
with 5 buckets and group support, SCHED_TUNE, `MTK_SCHED_EXTENSION`,
`MTK_SCHED_CPU_PREFER`, and `MTK_TASK_TURBO`. The stock config artifact
`diagnostics/android-stock-boot-20261130/kernel-config.txt` confirms these
values; the active defconfig already enabled Energy Model, MTK CPU frequency,
and nonlinear frequency control. Tightened the existing
`MTK_SCHED_CPU_PREFER` Kconfig dependency to require CPUSETS, matching the
restored source's cpuset accessor dependency. This config edit was reviewed
against Kconfig declarations and captured values only. Kconfig resolution,
compilation and source-layout validation remain intentionally unrun; no test,
device operation or flash was performed.

Updated source hashes: active defconfig
`3c7d13809a71d38c01c7fc6f47e9ca2efca283bbd36a3297d249c648f68593a4`, and
`drivers/misc/mediatek/Kconfig`
`ddd3da95bc9eead7c40f678dfff70005706f7b6905f87ee78a82d6505c25c20e`.


## Superseding correction: Image continues after the preference hook (2026-12-06)

The previous section's wording that the selector reaches the hook and then
returns the low 16 bits described the result value, but omitted a substantial
Image tail. Raw instructions at `0xffffff8008275d84..0xffffff8008275f3c` and
Ghidra pseudocode show that after the hook call at `0xffffff8008275d90`, the
Image continues to: (1) derive task utilization bounds from task fields
`+0x4e/+0x4f`, calling exact factory helper `uclamp_eff_value` (`0xffffff8008264e98`) for clamp
types 0 and 1; (2) call `schedtune_prefer_idle` at
`0xffffff8008295408`; (3) conditionally enter an instrumentation callback
path controlled by the positive global gate at `0xffffff8009f5c0d0` and a current-CPU online-mask check through `__cpu_online_mask` at `0xffffff8009d731a0`;
(4) increment `thread_info.preempt_count` at `SP_EL0+0x18`, walk callback
records rooted at `0xffffff8009f5c0e8` in 0x18-byte steps, and call each
callback with its context, task, tagged result, original selection value, low
16-bit CPU, utilization bounds, prefer-idle boolean, and fifth selector
argument; then (5) decrement preempt_count and enter the preempt-scheduling
path if it reaches zero with `TIF_NEED_RESCHED`, verify the stack canary and
return the low-16-bit CPU.

Thus active `select_task_rq_fair()` currently restores only the CPU-preference
selection/tagging and masked return value. It still omits the Image's
post-hook clamp/prefer-idle calculations and conditional callback/preempt-count
path. The callback registry's semantic name/provider and exact field names
remain unresolved; the raw addresses and argument mapping above are evidence,
not guessed symbol names. The full raw and pseudocode captures remain
`select-task-rq-fair-image-disassembly-20261206.s` (SHA-256
`f829563d0ad5dfd9fdba8cb055f21867354ba87372de8b155ad4244436707047`) and
`select-task-rq-fair-image-pseudocode-20261206.c` (SHA-256
`0178453e883d212df337e07727afe2a138660cf40651847b65793a9dc63e9574`).
The pseudocode has unsettled type propagation; preserve raw instruction
control flow as authoritative. Next audit: identify the callback registration
writers and callback consumers from local KALLSYMS/disassembly, map task offset
`thread_info.preempt_count`, callback registration writers and clamp helper semantics, then restore the Image tail in source. No
build/test/device/flash action.


## Shared callback-dispatch cross-check (2026-12-06)

The same callback dispatch is present in factory `check_for_migration`, not
only in `select_task_rq_fair`. Its pseudocode is saved in
`check-for-migration-image-pseudocode-20261206.c`; the sequence uses the same
gate `0xffffff8009f5c0d0`, `__cpu_online_mask` at `0xffffff8009d731a0`,
`thread_info.preempt_count` bracket at `SP_EL0+0x18`, registry head `0xffffff8009f5c0e8`, 0x18-byte record stride, CFI type ID
`0xe4779d1cd0424b5a`, and the conditional preempt-scheduling path. The callback arguments align across both callers: opaque
context, task, tagged scheduler decision, source/previous value, selected
CPU, two utilization limits, prefer-idle boolean, and final caller-specific
word. The final word is the fifth selector argument in `select_task_rq_fair`
and literal zero in `check_for_migration`. This strongly supports a common
scheduler observability/policy registration mechanism; it does not identify
the registry's API or purpose.

A source search in the active target found no matching scheduler callback
registration/list implementation, so the exact writer and owner still need
Image cross-references. Reusing the Xiaomi or local donor tree is not sufficient
evidence. The latest REA Ghidra session state reports an open target, but its
`list_documents` request has not returned; `current_document` is unavailable
for this raw-binary provider. No second Ghidra analysis request was launched
while that provider request remained in flight.


## Superseding field and default-state correction (2026-12-06)

The callback bracket at `SP_EL0+0x18` is not a task-private generic refcount.
Stock config has `CONFIG_ARM64_SW_TTBR0_PAN=y`; in the corresponding arm64
`thread_info` layout this places `preempt_count` at `+0x18`. The Image
increments it before callback dispatch, decrements it afterward, then checks
`thread_info.flags` bit 1 (`TIF_NEED_RESCHED`) and branches to the preempt
scheduling path when the count reaches zero. The relevant instructions are
`0xffffff8008275e4c..0xffffff8008275f04` and
`0xffffff8008276138`. This means callback bodies run inside a preemption-disabled
bracket; do not model this as an ordinary reference count or call an
`irqrestore` helper here. The exact helper at `0xffffff800923d4c8` was
previously left unnamed; its local Image instructions confirm the
preempt-scheduling behavior, but final symbol identity still needs exact
factory KALLSYMS attribution.

The Image is mapped with file offset zero at `0xffffff8008080000`. Reading the
exact vendor Image bytes at VA `0xffffff8009f5c0d0` (file offset `0x1edc0d0`)
and `0xffffff8009f5c0e8` (`0x1edc0e8`) returns zero for both the callback gate
word and registry head. Thus callback dispatch is disabled at Image load time;
its registration/writer path may activate it later. The earlier conclusion
about an unresolved callback provider remains, but this precise default state
means the callback path is not active in the baseline Image data before any
later registration/runtime writes. `uclamp_eff_value()` and
`schedtune_prefer_idle()` still run after the CPU preference hook regardless.

REA's Ghidra session status reports an open target, but both a `list_documents`
request and an explicit xref request remained pending without Evidence and were
cancelled at the caller. No unchanged Ghidra request was repeated. Continue
using retained exact Image listings and available local evidence until the
provider can return targeted data references.


## Address correction before handoff (2026-12-06)

The saved Ghidra pseudocode contains a separate counter at
`0xffffff800a0e4b44` in the earlier load-statistics path. It is not the
post-selection callback gate. Raw selector instructions show the callback
path loading the gate from `0xffffff8009f5c0d0` (`adrp` page
`0xffffff8009f5c000` plus `0xd0`) and the registry head from
`0xffffff8009f5c0e8` (`+0xe8`). Exact Image initializer bytes at both globals
are zero. The following per-CPU-ID check reads `__cpu_online_mask` at
`0xffffff8009d731a0`; its initial qwords are zero before CPU-mask setup. This
corrects the earlier callback-gate attribution to `0xa0e4b44`. Direct streaming
disassembly reference scan found only the two selector consumers for the gate
and registry (`select_task_rq_fair` at `0xffffff8008275e0c/5e68`,
`check_for_migration` at `0xffffff8008274758/47b4`); no direct static stores to
these globals were found. The registration/writer path therefore remains open;
it may use a separate API or external module. Exact Image SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Candidate API check: MTK Performance Observer is not this registry (2026-12-06)

Checked the available BL8000/donor kernel tree's
`drivers/misc/mediatek/include/mt-plat/mtk_perfobserver.h` and
`drivers/misc/mediatek/performance/observer/`. The public `pob_*_register_client`
APIs accept `struct notifier_block *`; for example,
`pob_fpsgo_register_client()` in `observer/fpsgo_notify.c` delegates to
`blocking_notifier_chain_register()`. Its consumer uses the standard notifier
callback shape (`notifier_call(nb, action, data)`). Other POB channels follow
the same notifier-list model. That is structurally distinct from the factory
scheduler dispatch: its 0x18-byte record is called indirectly with nine
arguments and is checked against CFI type ID `0xe4779d1cd0424b5a`. Therefore
`CONFIG_MTK_PERF_OBSERVER=y` and POB registration APIs do not identify the
factory selector/migration callback registry and must not be used to name or
implement it.

The source search in the donor tree also found POB registration clients under
Resym, EARA thermal, FPSGO and MDLA, but no scheduler callback-list writer.
This is evidence about the checked donor tree, not proof that the exact factory
Image lacks a separately compiled object or external module. The exact Image's
direct-reference scan still shows only the two scheduler consumers and no
direct static stores. Registration owner/API and any indirect writes remain
open; do not add a guessed registry. No source was changed, and no build,
test, boot, flash or device operation was performed.

## Superseding online-mask identity and saved-project xrefs (2026-12-06)

The earlier label “CPU-selection bitmap” for `0xffffff8009d731a0` was wrong.
Exact factory KALLSYMS identifies this address as `__cpu_online_mask`; the raw
selector code obtains the current CPU ID, indexes this mask and tests that bit
before callback dispatch. The sole observed write xref at
`0xffffff800822f8b4` is inside factory symbol `init_cpu_online`
(`0xffffff800822f8ac`), whose body copies the supplied mask word into
`__cpu_online_mask`. This matches active `kernel/cpu.c:init_cpu_online()` and
is ordinary online-mask initialization, not callback registration.
The saved symbol lookup is `sched-callback-mask-kallsyms-20261206.txt`.

Read-only xrefs exported from the existing Ghidra 12.2 project are in
`sched-callback-global-xrefs-20261206.txt`. They show exactly two references
each to the callback gate (`0xffffff8009f5c0d0`) and registry base
(`0xffffff8009f5c0e8`), both READs in `check_for_migration` and
`select_task_rq_fair`. The many references to `__cpu_online_mask` are normal
CPU-mask users and do not supply a callback-table writer. Thus the exact Image
still has no identified in-kernel writer for the callback gate or table; an
external/module writer remains possible but unproven. This resolves the mask
identity, not the registry owner/API. No source code was changed.

## CFI helper symbol resolution (2026-12-06)

The saved pseudocode renders the CFI guard call as
`FUN_ffffff8008372bc8(type_id, callback)`. The retained exact-Image KALLSYMS
lookup resolves `0xffffff8008372bc8` to `__cfi_slowpath` (next symbol:
`__ubsan_handle_cfi_check_fail_abort` at `0xffffff8008372cf0`). Thus this is the
compiler CFI slow path for an indirect callback target, not a registry API or
callback implementation. The observed type ID remains
`0xe4779d1cd0424b5a`; the call site's raw instruction sequence is authoritative
for when the slow path is taken. Evidence: `clk-update-duty-cycle-kallsyms-20261202.txt`.

## Superseding callback-argument and registry-layout correction (2026-12-06)

Raw selector and migration instructions refine two prior descriptions. The
callback's arguments in `x5` and `x6` are not two utilization limits. In both
callers, the code first computes `task_util_est(p)` from task offsets `+0x270`
(`util_avg`) and `+0x278` (`util_est`), using the max of the average and the
packed estimate components; it preserves this as the first utilization
argument. It then computes the second as
`min(max(task_util_est(p), uclamp_eff_value(p, UCLAMP_MIN)),
uclamp_eff_value(p, UCLAMP_MAX))`, matching the active `uclamp_task()` helper's
calculation. `schedtune_prefer_idle(p) > 0` is passed separately in `x7`.
`check_for_migration` has the same two values and ordering at
`0xffffff80082746e8..0xffffff8008274750`, independently corroborating the
mapping. Exact callback fields remain untyped, but these value semantics are
instruction-backed.

Also, the records are traversed by fixed stride, not by a linked `next` field:
the code loads the function pointer at record `+0`, context at `+8`, advances
the record base by `0x18`, and treats a null function pointer as the sentinel.
The contents/role of record `+0x10` are not established by these callers. Use
“contiguous callback-record table” in future source notes; do not model a
`list_head` based only on the earlier “callback-list” shorthand. The table
base/writer and the runtime enable gate remain unresolved. No source was
changed; no build/test/device/flash action was performed.

## Migration EAS helper comparison and exact tracepoint resolution

The saved `check_for_migration` pseudocode (`check-for-migration-image-pseudocode-20261206.c`, 953 lines) confirms that the active outer-flow candidate is not yet equivalent to the Image. Before its common return, the Image has a distinct branch selected by the word at `0xffffff800a0e4e78`: when `sched_energy_present` is clear, the Image uses its non-EAS capacity/affinity fallback; when set, it calls `schedtune_prefer_idle`, checks the factory feature mask and can run a separate inlined energy-aware candidate scan. Reusing the wake selector does not reproduce the fallback or all migration-specific candidate state. Exact KALLSYMS contains two names at this address, `sched_energy_present` and `wait_bit_init.__key`; the latter is an alias/local symbol label and is not the semantic gate. `partition_sched_domains` independently confirms the `sched_energy_present` identity and enables/disables this static key according to whether EAS domains exist (see `partition-sched-domains-eas-image-review-20261206.md`).

The lookup also resolves the adjacent control/data used in the migration flow: `0xffffff800a0e55c0` is `sched_asym_cpucapacity`; `0xffffff8009d3c9f8` is per-CPU `sd_llc_size`; `0xffffff8009d3b028` is per-CPU `cpu_number`; `0xffffff8009d3c998` is per-CPU `energy_cpus`; `0xffffff8009dbf4e4` is `capacity_margin`; and `0xffffff800a0e77fc` is `set_uclamp`. These are exact symbol/address correspondences, while each use's higher-level role must still be read from the Image instructions. Since the default `check_for_migration` branch depends on `sched_energy_present`, the active source must first mirror that key and implement the non-EAS fallback before it can call into the EAS candidate path.

The previously unresolved dispatch at gate `0xffffff8009f5c760` and record base `0xffffff8009f5c778` is now identified by exact KALLSYMS as the generic tracepoint `__tracepoint_sched_find_best_target` at base `0xffffff8009f5c758` (gate +8; callback array +0x20). Both the factory selector and migration pseudocode pass the seven event arguments `(task, prefer_idle, min_util, best_idle, best_active, target, backup)` through this dispatch. This is separate from the `sched_select_task_rq` tracepoint at `0xffffff8009f5c0c8`, whose post-selection dispatch remains its own path. The active reconstruction now declares `TRACE_EVENT(sched_find_best_target, ...)` and emits it at the end of `find_best_target()`; the argument shape/declaration is corroborated by the Xiaomi comparison tree, while Image KALLSYMS and callsite are the target authority.

The Image's bit-24 group-scan pseudocode calls exact-symbol `schedtune_prefer_idle`; the active `find_best_target()` had instead used `uclamp_latency_sensitive()`. That call was corrected to `schedtune_prefer_idle()` and the newly recovered tracepoint was added to the active trace header/source. This closes those two local source gaps, but does not close the larger migration mismatch: the static-key dispatch, non-EAS branch, migration-specific policy loop, common callback tail and exact candidate ordering still require recovery. Current artifacts include `check-for-migration-address-symbol-resolution-20261206.txt`.

## `check_for_migration` static-key-off fallback map

The raw Image instruction at `0xffffff8008274580` loads the word at `0xffffff800a0e4e78`, compares it with 1, and branches to the EAS block at `0xffffff8008274bb0` when the `sched_energy_present` static key is enabled. The static-key-off route begins at `0xffffff8008274588`; this is a real CPU-selection route, not a no-op/rotation exit.

The fallback route refreshes current-task wakee-flip state using `thread_info` offsets `+0x50` (flip count), `+0x58` (last-flip timestamp), and `+0x60` (last wakee), then reads the current CPU's `sd_llc_size` at per-CPU symbol `0xffffff8009d3c9f8`. Its next gate uses exact global `sched_asym_cpucapacity` at `0xffffff800a0e55c0`; the capacity-aware branch reads per-CPU capacity data, root-domain maximum capacity at `+0x718`, `capacity_margin` at `0xffffff8009dbf4e4`, and task effective UCLAMP min/max through `uclamp_eff_value()` at `0xffffff8008264e98`. The other branch tests the current CPU against `p->cpus_allowed`.

After those gates, the Image enters RCU-protected scheduler-domain/idle selection. Exact calls include `___select_idle_sibling` at `0xffffff800827d9e4`, `idle_cpu` at `0xffffff8008264c8c`, `cpus_share_cache` at `0xffffff8008267b1c`, and `available_idle_cpu` at `0xffffff800826abfc`. The returned CPU is tagged on the ordinary route (`0x80000` or `0x40000` in the observed paths), then joined at `0xffffff80082746cc` with the EAS route. Both routes run `select_task_prefer_cpu_fair`, prepare raw and UCLAMP-clamped utilization, dispatch `sched_select_task_rq` when enabled, and share the final capacity/overutilized migration decision or rotation fallback.

This shares policy primitives with the restored wake selector, but the Image has a distinct inlined migration CFG and result tags. Superseding the earlier source-gap note: active `fair.c::check_for_migration()` now branches on `sched_energy_present`; its key-off route calls `factory_migration_non_eas_select_cpu()`, which implements the observed wakee-width/capacity/affinity gate, domain walk, gated `wake_affine(..., 0)`, idle-sibling placement, `recent_used_cpu` update, and `0x40000`/`0x80000` tags. The dedicated capacity gate syncs entity load and applies `task_util_est` with UCLAMP MIN/MAX and `capacity_margin`. This is a source candidate grounded by the Image CFG and 4.19 helpers, still uncompiled and not yet object-compared. The key-on source route now applies the Image's `schedtune_prefer_idle`/feature-bit-25 gate. The EAS helper reports fallback when `root_domain::pd` is absent, the root domain is overutilized, or no asym domain spans the previous CPU; those cases, and negative/sentinel EAS results, return through the reconstructed non-EAS selector; the latter matches Image branch 0x82758f4..0x82758fc. The helper's candidate scan and exact result metadata still need instruction-level parity work. The common source tail now calls `trace_sched_select_task_rq()` after CPU preference with the Image-mapped values `(tagged result, previous CPU, selected CPU, task_util_est, uclamp_task, prefer_idle, 0)`. This matches the trace event signature and raw callback argument registers; exact emitted object ordering remains unverified. The donor's direct call to `select_task_rq_fair()` remains architectural comparison only.

### Saved-project xref verification for migration globals

Used the persistent Ghidra 12.2 project with `-readOnly -noanalysis` to export exact address references to the migration globals. `sched_energy_present` has READ references in factory `check_for_migration` (`0xffffff8008274570`), `select_task_rq_fair` (`0xffffff8008275b38`) and `sched_energy_aware_handler` (`0xffffff800828da7c`), plus READ/WRITE references in `partition_sched_domains` (`0xffffff800828f7b0..0xffffff800828f950`). This independently confirms the key's writer and both selector consumers; the two writes in the partition routine correspond to static-key enable/disable paths, not a guessed migration-specific flag. `sched_asym_cpucapacity` is read by the migration routine at `0xffffff80082745f8`; `sd_llc_size` is read at `0xffffff80082745a8`; `capacity_margin` has four reads in `check_for_migration` at `0xffffff800827448c`, `0xffffff8008274cf4`, `0xffffff8008275074`, and `0xffffff8008275534`. Full saved-project output, including relationship limitations and other xrefs, is `check-for-migration-global-xrefs-20261206.txt` (SHA-256 `4e0b782aa44b637f2b842a09319f408c8845474a97934858276aaa4147f34cee`). This was a targeted query against existing analyzed data; no auto-analysis or binary re-import was run.

`sched_asym_cpucapacity` source-provider status: exact KALLSYMS identifies the
global at `0xffffff800a0e55c0`, and the saved xref export shows reads
at `0x82745f8` (`check_for_migration`), `0x827c618` (`task_tick_fair`),
`0x8285c90` (`find_lowest_rq`), `0x827b4b0/0x827bb08`
(`pick_next_task_fair`), `0x8286050` (`rt_task_fits_capacity`), and
`0x8275bc4` (`select_task_rq_fair`, whose Ghidra function boundary is
unresolved at that site). The saved xref export shows no direct writes to the
global because the producer passes its address as an atomic-helper argument.
The migration instruction is a word load/compare; that alone does not
distinguish a plain boolean from a static key. However, raw Image disassembly
now proves the static-key lifetime calls:
`build_sched_domains` passes `&sched_asym_cpucapacity` to
`__ll_sc_atomic_add(1, ...)` after its local asym-domain flag is set, and
`partition_sched_domains` passes the same address to
`__ll_sc_atomic_sub(1, ...)` on its old-domain removal path. Both calls are
guarded by `static_key_initialized == 1`. The earlier saved-project xref scan
missed these pointer arguments because they are formed by ADRP+ADD; its “no
direct writes” finding is not evidence that no provider exists. The saved
Ghidra program still does not map the BSS address, so it cannot establish the
initial byte value (`sched-asym-static-key-state-20261206.txt`, SHA-256
`2bb340f4931b2de643d9978748cad3d4ad48af0b64335567487fbfcbdacbec07`). The
BL8000 donor and Xiaomi tree's `DEFINE_STATIC_KEY_FALSE` plus build/detach
pattern is now independently supported by these factory call sites, although
the exact factory local flag producer and detach pointer predicate still need
source-level closure. Active reconstruction has the per-CPU pointer but lacks
the key provider/refcounting. Do not transplant until those two conditions are
mapped. Full evidence: `sched-asym-static-key-provider-review-20261206.md`.

## Active EAS energy-comparator source pass — 2026-12-06

Rechecked the current `factory_eas_select_cpu()` candidate loop against the
exact Image selector pseudocode and raw instructions, focusing on the previous
CPU baseline and the energy/capacity tie rules. Image baseline and terminal
decision are bounded at `0xffffff8008276e94..0xffffff8008276f50` and
`0xffffff8008276df0..0xffffff8008276e70`; candidate replacement is at
`0xffffff8008276f50..0xffffff8008276fe8`. The active source's corresponding
logic is in `kernel/sched/fair.c::factory_eas_select_cpu()`.

- The previous-CPU energy is computed only if `prev_cpu` remains allowed.
  Otherwise the baseline stays at the all-ones sentinel, so the first valid
  candidate is accepted even if its original capacity is greater than the
  previous CPU's. The source's initial `best_energy_cpu = prev_cpu` is only a
  placeholder in that case; because `best_energy` is `ULONG_MAX`, the
  candidate's energy saving exceeds the threshold and the candidate replaces
  it.
- A candidate with higher energy is rejected. Equal or lower energy is kept
  immediately when its `cpu_capacity_orig` is no greater than the current
  best. A higher-capacity candidate replaces the current best only when its
  energy saving is strictly greater than `max(1, best_energy >> 4)`.
- The final choice accepts the candidate when the previous CPU had no usable
  baseline or had higher energy. An energy tie selects the candidate only if
  its original capacity is lower; otherwise the previous CPU is retained.
  The singleton shortcut and empty-candidate fallback also match the bounded
  Image branches already mapped above.

This closes the common energy-comparator source mapping for the current
candidate. It does not close every expression in `find_best_target()` or
`select_cpu_candidates()`, the wake/fork/exec fallback and result metadata,
remaining dynamic tracepoint runtime enablement, or compiler-produced layout
and object parity. Active `fair.c` SHA-256 at this review is
`98131079b751879a3401e9a4d6164442926e6c6088300141bbe4bf1139c6dc7e`.
Static review only; no build, test, device, reboot, or flash was performed.

## Tracepoint-writer wording correction — 2026-12-06

Earlier paragraphs in this file that describe the
`sched_select_task_rq`/`sched_find_best_target` dispatch as an unidentified
callback registry or say its writer is missing are superseded by
“Factory callback array identified as a scheduler tracepoint” and the later
KALLSYMS/event-metadata sections above. Exact Image KALLSYMS identifies the
tracepoint objects, the record stride and payload match `struct tracepoint`
and `struct tracepoint_func`, and the active tree declares/emits the matching
`TRACE_EVENT`s. The generic tracepoint core owns dynamic probe-array
registration. Image initializer bytes show these gates/arrays start disabled
or null; later runtime probe registration/enablement is not observed and is
not a missing event-specific source implementation. Keep only the runtime
state/registration provenance as unknown.

## Bit-24 group-scan source pass — 2026-12-06

Checked the active `find_best_target()` candidate against the factory's
Image-inlined scan in `select-task-rq-fair-image-pseudocode-20261206.c`
(`0xffffff8008276708..0xffffff8008276d58`). This pass follows the state
initialization, candidate gates, utilization screen, ranking and output mask.

- The helper derives `min_util`, `prefer_idle`, and `boosted` in the same order
  as the Image, then walks each scheduler group and the intersection with
  `p->cpus_allowed`. The per-CPU path applies online, isolation, and
  RT-throttle filtering before utilization work.
- The Image's per-candidate utilization reads are consistent with the active
  `cpu_util_without(cpu, p)` plus `task_util_est(p)`, bounded below by
  `uclamp_task(p)` and capped/tested against current CPU capacity. The raw
  Image explicitly handles `task_cpu`, initialized entity state, `on_rq`,
  `current == p`, util-average and util-estimate subtraction; the active 4.19
  `cpu_util_without()` covers those predicates. Exact compiled member offsets
  and object-level arithmetic remain unverified.
- For non-prefer-idle tasks, the source applies the Image's capacity-margin
  inequality, prefers lower original-capacity classes, then greater spare
  capacity; idle candidates use the Image's cstate-aware tie rule.
- For prefer-idle tasks, the source selects idle CPUs by the boost-directed
  original-capacity ordering and cstate index. If none are idle, it preserves
  the spare-capacity target and least-wake-util fallback roles separately.
  It emits a target plus an active/idle backup only on the two-candidate
  routes; an idle target does not get an unnecessary active backup.
- The candidate bits feed the common bitmap/energy path already audited
  above, and the recovered `sched_find_best_target` trace carries separate
  `best_idle`, `best_active`, `target`, and `backup` values.

No additional source edit was needed in this pass. This closes the bounded
control/policy mapping for the bit-24-set scan, while leaving its compiler
layout and exact object parity open. The ordinary bit-24-clear perf-domain
candidate scan, exact fallback/result metadata for all wake flags, and other
scheduler consumers remain under review. Current `fair.c` SHA-256 is
`98131079b751879a3401e9a4d6164442926e6c6088300141bbe4bf1139c6dc7e`.
No build, test, device, reboot, or flash was performed.

## Ordinary wake `wake_cap()` source correction (2026-12-06)

The exact ordinary selector range `0xffffff8008276140..0xffffff80082761f8`
confirms that its asym-capacity gate has the same utilization policy as the
reconstructed migration gate: it reads `task_struct+0x270` (`util_avg`) and
the packed estimate at `+0x278`, computes their maximum, applies
`uclamp_eff_value(p, UCLAMP_MIN)` as a lower bound and
`uclamp_eff_value(p, UCLAMP_MAX)` as an upper bound, then compares
`util * capacity_margin` with `min(capacity_orig(prev_cpu),
capacity_orig(this_cpu)) * 1024`. Before those operations, it syncs blocked
entity utilization through exact `__update_load_avg_blocked_se`
(`0xffffff80082904d0`) and bypasses the capacity rejection when the maximum
capacity difference is less than one eighth. The exact branch reaches the
ordinary `want_affine` gate at `0x8275bd8` or clears it at `0x8275ccc`.

Active `select_task_rq_fair()` called generic `wake_cap()`, which previously
used only `task_util(p)`. Updated that helper to use `task_util_est(p)` bounded
by UCLAMP MIN/MAX and `SCHED_CAPACITY_SCALE`; this follows the Image arithmetic
and reuses already present target-tree helpers. The bit-24 feature/default
candidate code is not implicated by this ordinary wake gate. Current
`kernel/sched/fair.c` SHA-256:
`2b2bfc3ff577431e905c6bd0cfa4a7e7bee28421efbce83f96d92c6d7b50c81d`.
Static source correction only; no build/test/device/boot/reboot/flash.

## Correction: selection callback dispatch is the standard tracepoint (2026-12-06)

The earlier sections that call `0x9f5c0e8` an unresolved custom callback
registry/provider are superseded. The exact KALLSYMS symbol is
`__tracepoint_sched_select_task_rq` at `0xffffff8009f5c0c8`; the gate at
`+0x8` and probe-array pointer at `+0x20` therefore belong to that standard
tracepoint object. Active `include/linux/tracepoint-defs.h` defines
`struct tracepoint_func { func, data, prio }` (24-byte stride) and
`struct tracepoint { name, static_key, regfunc, unregfunc, funcs }`; these
layout offsets explain the Image's `0x18` record stride and `func/data/prio`
accesses. Active `include/linux/tracepoint.h::__DO_TRACE` performs the
static-key check, preemption bracket, RCU probe-array walk, and callback call
with `data` followed by the event arguments. Active `kernel/tracepoint.c`
`tracepoint_add_func()` publishes the replacement probe array with
`rcu_assign_pointer()` and enables the key. `TRACE_EVENT(sched_select_task_rq)`
is present in active `include/trace/events/sched.h` with the Image-confirmed
event argument order. Thus active `trace_sched_select_task_rq()` is the
appropriate source-level dispatch; no separate scheduler registry or custom
writer needs reconstruction. Registration of runtime probes and the exact
Image's compiled layout remain runtime/object questions, not missing event
source. This correction supersedes the earlier “provider/semantic identity
unresolved” and “active fair.c omits callback tail” statements. Current
`fair.c` SHA-256: `ceed9cdd563c65246d44fb3d3f5a0e81825cae4d23a57603e8747e6783b99e24`.
No build, test, device, reboot, or flash was performed.

## Ordinary wake-selector trace arguments and fallback tags (2026-12-06)

Compared the exact Image tail and fallback join with active `fair.c`.
At `0xffffff8008275d80..0xffffff8008275d94`, the Image combines the selected
CPU with its route word, calls `select_task_prefer_cpu_fair(p, &result)`, then
forms the low-16-bit target CPU. At trace dispatch (`0xffffff8008275e94..
0xffffff8008275ec0`), the ABI registers show event fields in this order:
tagged result, original `prev_cpu` (entry argument 2), selected target CPU,
raw task utilization, UCLAMP-clamped utilization, prefer-idle boolean, and
original wake flags. The active event prototype is
`(task, policy, prev_cpu, target_cpu, task_util, boost, prefer, wake_flags)`.
Active wake selection incorrectly passed `sibling_count_hint` as `prev_cpu`;
this source mismatch is now corrected to `prev_cpu` in `kernel/sched/fair.c`.

The ordinary Image control flow also records route words at the exact joins:
`0x40000` on the retained-domain route (`0x8276104..0x827611c`), `0x80000`
on the wake-balance idle-sibling route (`0x8275d58..0x8275d78`), and `0x20000`
on the `0x82760f4..0x8276100` joined route when the selected candidate is the
previous CPU and wake-balance is not taken; a wake-balance branch there enters
the `0x80000` path. Other candidate-selection routes also converge on the
`0x20000` tagged join, so this value is not a unique “no target” code. These
are direct observed values;
their higher-level symbolic enum names are intentionally left unresolved.
Current generic fallback in active `select_task_rq_fair()` returns an untagged
CPU on non-EAS routes and uses `find_idlest_cpu()` in its slow path, while the
Image's in-function CFG has custom inline capacity/affinity decisions and the
tagged joins above. Thus normal fallback parity remains an actual source gap;
the common hook and tracepoint presence alone do not close it. Preserve this
as a source-restoration task and compare the Image branch conditions before
changing candidate-selection logic.

Current `fair.c` SHA-256 after the trace-argument correction:
`2b2bfc3ff577431e905c6bd0cfa4a7e7bee28421efbce83f96d92c6d7b50c81d`.
No build, test, device, reboot, or flash was performed.

## Ordinary domain walk source mapping and remaining branch gap (2026-12-06)

The ordinary wake/fork/exec domain traversal is present in active
`select_task_rq_fair()` and matches the Image's outer walk at bounded source
level. Image `0xffffff8008275ccc..0xffffff8008275d48` loads the current rq's
domain head at `rq+0xa28`, tests `sched_domain::flags` at `+0x50`, follows the
parent pointer at `+0`, stops when `SD_LOAD_BALANCE` is clear, attempts
`SD_WAKE_AFFINE` only when `want_affine` is true and the previous CPU lies in
the domain span, and retains a domain whose flags overlap `sd_flag`. Active
`for_each_domain(cpu,tmp)` uses the same rq `sd` chain and parent direction;
its `SD_LOAD_BALANCE`, `SD_WAKE_AFFINE`, span-membership, `sd_flag` retention,
and `!want_affine` break conditions are visible in
`kernel/sched/fair.c::select_task_rq_fair()`.

This corrects earlier statements in this report that the domain traversal and
branch guards themselves were still missing. The remaining selector mismatch
is after that walk: active source delegates the selected-domain slow route to
`find_idlest_cpu()`, while Image has its own inlined candidate/fallback
decisions and tags results at `0x8275d58`, `0x82760f4`, and `0x8276104`.
The exact conditions for each candidate-vs-fallback route must be recovered
before replacing that source path. Current `fair.c` SHA-256:
`2b2bfc3ff577431e905c6bd0cfa4a7e7bee28421efbce83f96d92c6d7b50c81d`.
Static review only; no build/test/device/boot/reboot/flash.

## Ordinary selector post-domain correction — 2026-12-06

Rechecked the source against the exact saved pseudocode around
`0xffffff8008275d4c..0xffffff8008275d84` and
`0xffffff80082760dc..0xffffff800827611c`. The immediately preceding paragraph
is stale for this bounded tail: active `select_task_rq_fair()` now implements
the observed joins.

- If a matching domain was retained, Image calls
  `___select_idle_sibling(p, prev_cpu, prev_cpu)` and ORs the result with
  `0x40000`. Active source calls `select_idle_sibling(p, prev_cpu, prev_cpu)`
  and sets the same tag.
- If no domain was retained, Image enters the shared join with its saved
  candidate (`prev_cpu` until an earlier candidate route changes it). When
  `sd_flag` includes `SD_BALANCE_WAKE`, it calls
  `___select_idle_sibling(p, prev_cpu, candidate)`, updates
  `current->recent_used_cpu` only when the recovered `want_affine` predicate
  is true, and uses tag `0x80000`. Active source has the matching fast route.
- If `sd_flag` does not include `SD_BALANCE_WAKE`, the no-domain join does not
  call the helper or set `recent_used_cpu`; active source preserves the
  candidate without a route tag.
- The `0x20000` values arise from the inlined candidate-selection joins before
  this shared post-domain tail, including target/backup accounting branches.
  They are not another tag to add unconditionally to the generic domain-walk
  arm. They also are not a unique no-target result.

This verifies the source-level post-domain branch shapes and helper arguments,
not the inlined candidate-selection arithmetic, struct offsets, generated
object, or full Image parity. The Image helper symbol is
`___select_idle_sibling` at `0xffffff800827d9e4`; active source resolves the
same policy through `select_idle_sibling()`. Current active `fair.c` SHA-256:
`b3685a917d7abf1e348d73a3a51c9ec57efed4fb955a728c47fbc40a890cbc9a`.
No build/test/device/boot/reboot/flash was performed.

## Correction: ordinary selector fallback source gap — 2026-12-06

Rechecked the current active `select_task_rq_fair()` body at
`kernel/sched/fair.c` against the saved complete Image pseudocode. The older
claim above that this function delegates its generic slow path to
`find_idlest_cpu()` is stale: a whole-file reference search finds only the
helper's definition at line 6028, with no call site. The current selector
uses the Image-mapped `factory_eas_select_cpu()` route when its static-key and
feature gates allow it, then the ordinary wake-affine/domain walk; a retained
domain invokes `select_idle_sibling(p, prev_cpu, prev_cpu)` and tag `0x40000`,
the no-domain wake path invokes it with the carried candidate and tag
`0x80000`, and the no-wake/no-domain path retains `prev_cpu` without that
helper. Those branch conditions, arguments, and tags are visible in the
current C body and correspond to the saved joins around Image
`0x8275ccc..0x8275d84` and `0x82760dc..0x827611c`. The `wake_affine()` source
formula, EAS candidate scans, common preference/trace tail, and bit-18 idle
helper have separate bounded comparisons in this report. Thus the specific
generic-`find_idlest_cpu` source gap is withdrawn; no source edit was needed.
This closes the ordinary fallback branch-shape at source-semantic level, not
compiler-produced offsets/instructions or whole-kernel boot parity. Current
active `fair.c` SHA-256 remains
`53d74acb18449c7b44ec98e83589476905238cc2b28775afdbf1d01ffe706bd0`.
No build/test/device/boot/reboot/flash was performed.

## Correction: WA_IDLE readiness gate — 2026-12-06

A follow-up reading of the saved `select-idle-sibling-image-pseudocode`
corrects a mistaken interpretation from the in-progress review: when
`pod_ready` is clear, the Image does **not** continue to the `wake_cpu` and
LLC fallback. The `wake_cpu` read and both fallback branches are inside the
`if (pod_ready == 1)` arm; the clear-flag path reaches `LAB_...dde8`, assigns
the original `target` argument (`param_3`), and returns it. When ready, the
Image calls `find_best_idle_cpu`; a found candidate is returned immediately.
Only the no-candidate case reaches the `wake_cpu` check and then LLC scan.
Active `select_idle_sibling()` has the same nesting and return behavior:
ordered-domain scan and fallback are inside `if (pod_is_ready())`, followed
by `return target` when the flag is clear. Therefore the claimed source gap
and proposed restructuring were incorrect; no source edit was made. Active
`fair.c` remains SHA-256
`53d74acb18449c7b44ec98e83589476905238cc2b28775afdbf1d01ffe706bd0`.
The ordered-domain/helper member-layout and compiler-object comparisons
remain open. No build/test/device/boot/reboot/flash was performed.

## REA session and timeout state — 2026-12-06

Current read-only `mcp__rea__binary_session({})` reports `open: false`; no
target is active in the REA session. Continue from the retained Image
pseudocode/disassembly and source notes rather than issuing another full
Ghidra import solely to recover already-saved functions. Local
`/home/Twin/.codex/config.toml` sets `[mcp_servers.rea].tool_timeout_sec = 450`,
the Codex-side MCP call deadline. The reverse-engineering skill documents a
separate default Ghidra startup timeout of 330 seconds. The 420-second value
mentioned in conversation is not the configured timeout; without a matching
REA error record its exact origin is unverified. These deadlines do not mean
that decompilation is complete. Saved artifacts remain available locally.

## Ordinary wake-affine CFG and asym-capacity gate correction — 2026-12-06

Compared the remaining ordinary wake-affine branch in the exact Image listing
with the active `wake_affine()` helpers and entry predicate. Image's sync
boolean at `0xffffff8008275ac8..0xffffff8008275ae0` is
`WF_SYNC && !(current->flags & PF_EXITING)`, matching the active source
expression. The affine CPU shortcut at `0xffffff8008275f40..0xffffff8008275fbc`
matches `wake_affine_idle()`: with feature bit 18, current CPU must be
available-idle and share cache with `prev_cpu`; an idle previous CPU wins,
otherwise current CPU is selected. If that path returns sentinel 8, feature
bit 19 gates the weighted path. Raw instructions
`0xffffff8008275fc0..0xffffff80082760dc` match `wake_affine_weight()`:

```text
this = target_load(this_cpu, sd->wake_idx)
if sync && task_h_load(current) > this: choose this_cpu
if sync: this -= task_h_load(current)
this += task_h_load(p)
prev = source_load(prev_cpu, sd->wake_idx) - task_h_load(p)
if WA_BIAS: this *= 100; prev *= 100 + (sd->imbalance_pct - 100) / 2
choose this_cpu iff this * capacity(prev_cpu) <
                    prev * capacity(this_cpu) + sync
```

The source helpers implement the Image's `LB_BIAS` max/min load selection,
capacity weighting, strict signed comparison and sync `+1` term. Active
`wake_affine()` also increments the same schedstats counters as the Image's
out-of-line blocks previously mapped in the migration review. The domain-flag
gate and equal-CPU bypass are outside the helper and already match the
ordinary Image CFG.

Found and fixed one ordinary-entry mismatch in active `fair.c`: Image checks
`sched_asym_cpucapacity` at `0xffffff8008275bd0..0xffffff8008275bd8` and calls
the blocked-util/UCLAMP `wake_cap()` only when that static key is enabled;
otherwise it directly checks the current CPU against the allowed mask. Active
source had called `wake_cap()` unconditionally. `select_task_rq_fair()` now
uses `(!static_branch_unlikely(&sched_asym_cpucapacity) ||
!wake_cap(...))`, preserving Image gate order and avoiding the extra load-sync
side effect when asym-capacity scheduling is disabled.

This closes the ordinary wake-affine formula and the key-gated capacity-check
branch at source-semantic level. It does not prove generated instructions or
struct offsets; compiler/object parity, the wider reconstruction and boot
audit remain open. Active `fair.c` SHA-256:
`53d74acb18449c7b44ec98e83589476905238cc2b28775afdbf1d01ffe706bd0`.
No build/test/device/boot/reboot/flash was performed.

## Bit-24-clear per-CPU candidate arithmetic pass — 2026-12-06

Compared active `select_cpu_candidates()` against raw Image instructions
`0xffffff800827638c..0xffffff80082766dc`, concentrating on the per-CPU
calculation and admission screen rather than treating the donor helper as
proof:

- The Image's `cpumask_next_and()` call walks the perf-domain CPU mask against
  the selected scheduler-domain span (`0x8276394..0x82763a4`); it separately
  tests the task affinity bitmap and factory isolated-CPU bitmap
  (`0x82763fc..0x8276424`). Active source uses the same two masks for iteration
  and then checks `p->cpus_allowed` and `cpu_isolated_mask`.
- The Image skips a CPU when `rq->rt.rt_nr_running` is nonzero and the
  `is_rt_throttle(cpu)` result is false (`0x8276444..0x827647c`). The active
  guard `rt_nr_running && likely(!is_rt_throttle(cpu))` has the same truth
  table.
- The task-arrival estimate uses CFS `util_avg` plus task `util_avg` when the
  candidate CPU differs from `task_cpu(p)` (`0x8276480..0x82764a0`). With
  feature bit 21 set, the Image takes the maximum of packed `util_est` and
  `util_avg`, then adds task util-est for the destination CPU
  (`0x82764a4..0x82764d0`). Active `mtk_cpu_util_next(cpu, p, cpu, ...)`
  implements those arrival and `UTIL_EST` cases; its `util_energy` result is
  not used for this candidate decision.
- The Image caps predicted util by `cpu_capacity_orig`, calculates spare
  against current `cpu_capacity`, floors negative spare to zero, and updates
  its spare-capacity accumulator (`0x82764d4..0x827650c`). Active source uses
  `capacity_of(cpu)` for current capacity and the Image-backed util helper,
  which caps predicted util by original capacity.
- Its UCLAMP/capacity-margin admission branch follows the spare calculation
  (`0x8276570..0x82765d4`). The active source routes predicted util through
  `uclamp_rq_util_with()` and applies the same `capacity_margin` scale against
  current CPU capacity before admitting the per-domain candidate.

This closes the bounded filter, utilization-input, capacity/spare, and
margin-screen correspondence at source-semantic level. It does not close
per-domain/idle candidate ranking, all empty-set fallback combinations,
feature-table-to-Image bit identity, member offsets, or generated object
parity. Active `fair.c` SHA-256 remains
`b3685a917d7abf1e348d73a3a51c9ec57efed4fb955a728c47fbc40a890cbc9a`.
No build/test/device/boot/reboot/flash was performed.

## Bit-24-clear candidate ranking and fallback follow-up — 2026-12-06

Continued through the Image's scan tail and loop-carried state
(`0xffffff8008276510..0xffffff80082766dc`, with pseudocode at
`LAB_ffffff8008276390` and the domain-tail block). This closes the remaining
bounded candidate-policy mapping for the bit-24-clear path:

- For non-prefer-idle tasks, the Image retains the greatest spare-capacity
  eligible CPU within each perf domain and inserts that candidate into the
  shared bitmap at the end of that domain. Active source resets
  `max_spare_cap_cpu`/`max_spare_cap` per domain and inserts that CPU under
  `!prefer_idle`.
- For prefer-idle tasks, the Image initializes its target-capacity sentinel to
  zero for boosted tasks and all-ones otherwise. It accepts a candidate with
  a different original-capacity class; only when capacity matches does it
  reject a deeper idle state whose exit latency is worse than the retained
  latency (`0x8276638..0x8276658`). Active source uses
  `target_cap = boosted ? 0 : ULONG_MAX` and the same same-capacity/latency
  comparison before updating `best_idle_cpu`.
- The separate prefer-idle backup tracks the idle CPU with greatest
  pre-screen spare capacity, without applying the primary candidate's
  exit-latency tie rule. The Image loop-carried backup state and active
  `idle_max_spare_cap_cpu` implement that separate role.
- After the scan, when prefer-idle produced no primary candidate, the Image
  inserts that idle backup if present; otherwise it inserts the globally
  highest-spare fallback. The empty-bitmap check and idle-backup insertion are
  at `0x8276b90..0x8276bc8`; the highest-spare insertion is
  `0x8276d3c..0x8276d54`. `0x8276d58` begins the following common bitmap
  processing, not the fallback itself. Active source performs the same
  fallback only when the candidate bitmap is empty, selecting
  `idle_max_spare_cap_cpu` and then `highest_spare_cap_cpu`.

Together with the immediately preceding per-CPU arithmetic pass, this closes
the Image-visible bit-24-clear candidate filters, ranking, bitmap insertion,
and prefer-idle empty-set fallback at bounded source-semantic level. It does
not prove source feature numbering/defaults from a resolved compiler config,
structure offsets, inlining/layout or object bytes. Those are still open,
along with the EAS perf-domain list's init/publication/lifetime and the wider
ordinary wake/fork/exec fallback. Active `fair.c` SHA-256:
`b3685a917d7abf1e348d73a3a51c9ec57efed4fb955a728c47fbc40a890cbc9a`.
No build/test/device/boot/reboot/flash was performed.

## Scheduler feature-bit mapping check — 2026-12-06

Closed the source-side index/default calculation without compiling: counted
the active `features.h` entries in declaration order, with conditional
`RT_PUSH_IPI` present because the retained resolved BL8000 config has both
`CONFIG_SMP=y` and `CONFIG_IRQ_WORK=y` (which define `HAVE_RT_PUSH_IPI` in
`kernel/sched/sched.h`). The table has 27 entries, and the active defaults
evaluate to `0x067e573b`, exactly the Image initial `sched_features` word
already recorded above. The source ordinals are: `UTIL_EST` 21,
`UTIL_EST_FASTUP` 22, `UCLAMP_LAZY_UPDATE` 23, `FIND_BEST_TARGET` 24,
`EAS_PREFER_IDLE` 25, and `SCHED_MTK_EAS` 26. This proves the active source
selectors test bits 24/26 and that their declared initial booleans reproduce
the observed Image mask under this config.

It does not prove that the names `FIND_BEST_TARGET`, `EAS_PREFER_IDLE`, or
`SCHED_MTK_EAS` were the factory's strings; the Image is inlined and bit names
remain structural donor labels. The configuration artifact is the retained
resolved source config, not an embedded Image build record. Offsets and
compiler/object parity remain open. No build/test/device/boot/reboot/flash was
performed.

## Latest ordinary wake-selector checkpoint — 2026-12-06

The saved Image's ordinary `wake_affine` formula and helper-result/sentinel
handoff match active `wake_affine_idle()`, `wake_affine_weight()`, and the
wrapper at bounded source-semantic level. Corrected active `select_task_rq_fair`
to guard `wake_cap()` with the Image's `sched_asym_cpucapacity` static key at
`0xffffff8008275bd0..0xffffff8008275bd8`; this also prevents Image-absent
load-average synchronization when that key is off. Domain traversal, fallback
helper arguments/tags, prior-CPU trace argument, and EAS candidate source
semantics have their own bounded reviews above. Full generated-object/layout
parity and overall boot audit remain open. Current active `fair.c` SHA-256:
`53d74acb18449c7b44ec98e83589476905238cc2b28775afdbf1d01ffe706bd0`.
No build/test/device/boot/reboot/flash was performed.

## Latest ordinary fallback correction — 2026-12-06

Supersedes earlier statements in this report that ordinary wake/fork/exec
fallback source behavior remains mismatched or uses `find_idlest_cpu()`. A
fresh read of the active `select_task_rq_fair()` body and full-file reference
search confirms `find_idlest_cpu()` has no call site; only its generic helper
definition remains. The Image and active source share the bounded EAS route,
wake-affine/domain walk, retained-domain idle-sibling route (`0x40000`),
no-domain WAKE helper route (`0x80000`), and no-WAKE candidate-retention route.
Per-function evidence and limits are in “Correction: ordinary selector
fallback source gap” above. This closes that source-semantic branch comparison;
compiler/layout parity and the wider boot audit remain open. No source change,
build, test, device, reboot, or flash occurred.

## Correction: idle-pull selector ABI and source candidate — 2026-12-06

Directly exported the Image function at `0xffffff800829d4a4` to
`cpu-prefer-classifier-image-20261206.txt` (SHA-256
`da0c8aa9a5139789330967d5bce140d5a4df3054f1a0f3b2d8caaffa6cbad61f`). This
is Image `cpu_prefer(task)`. `is_intra_domain` at `0xffffff800829b428` has ABI
`(task, source_cpu, target_cpu)`: it first returns true when target is in the
source CPU's per-CPU domain mask; otherwise it preserves a task whose
preference matches its source domain and returns false for a cross-domain
migration candidate. This corrects the earlier two-argument reconstruction
that only tested the domain mask.

Active `topology.c` and `sched.h` now use the three-argument ABI; the
preference fallback delegates to the existing Image-derived
`task_prefer_match(task,source_cpu)`. Added `get_idle_prefer_task_image()` to
active `fair.c` under `CONFIG_MTK_IDLE_BALANCE_ENHANCEMENT`. Its source
candidate follows the Image's five-entity scan, affinity gate, uclamp/capacity
branch, preference-aware domain check, idle-prefer/runnable-count rule and
referenced backup task. It is not yet called from a reconstructed outer
`aggressive_idle_pull`; source remains uncompiled and generated object,
structure and locking parity remain unverified. No build/test/device/boot/
reboot/flash was performed.

Current source SHA-256: `fair.c`
`91c1e0f867d64753bfaef30b6cf21b61a528626e8ab4ade36f6529328cf592f2`,
`topology.c` `6c7e54a19577206dcb136ee44ca614be46f539fc75a45bf011d756badb3c9368`,
and `sched.h` `5b1013da060882fa16b598882a6934c7f51b055fedd57218b44d6df258228f7c`.

Factory Kconfig wiring is now present: root `Kconfig` sources
`kernel/sched/extension/Kconfig`, which declares the three relevant symbols
and gates idle balance on `MTK_SCHED_EXTENSION`, SMP, Energy Model, schedutil,
and CPU preference. The BL8000 initramfs defconfig already requested the base
extension and CPU preference and now also sets
`CONFIG_MTK_IDLE_BALANCE_ENHANCEMENT=y`. This has not been run through Kconfig;
resolved config and compiler/object parity remain unverified. Kconfig SHA-256:
root `Kconfig` `e487eab88c646602e13a6428ec8e5798f02eb5660772fba07c50e01dbcced00c`,
extension Kconfig `6f06d75c54916cb167e242df7ab9fc338bb162dff32ab4f00e7821efed69c9a1`,
BL8000 initramfs defconfig
`08bc9aadb45d4ac8e9df06955473c4e140a1eaa2655a16413e145215929edb34`.

The saved `is_intra_domain` function listing and decompilation are now also
retained at `is-intra-domain-image-function-20261206.txt` (SHA-256
`37ea8a7af2d7654580169e50274e68ff1dfc03af650f96dc5f8003f42d538639`). Its
fallback is structurally equivalent to active `task_prefer_match(task,
source_cpu)`: NONE preserves the source; LITTLE preserves the slowest domain;
BIG preserves the fastest domain; unavailable performance-order state warns
and allows fallback. The three direct `cpu_prefer(task)` calls and the
slowest/fastest list-end comparisons are visible in the raw instructions.

## Aggressive idle-pull source path — 2026-12-06

Saved the complete Image caller function dossier for
`0xffffff800827b45c..0xffffff800827bc3b` at
`pick-next-task-fair-idle-pull-caller-image-20261206.txt` (SHA-256
`5471bf717094af0665c1fa58ebb68ac2e50caa7ebc04bcf705f1dbc2385a8a44`). Its
idle branch performs the scheduler-domain pull first, then calls
`aggressive_idle_pull` at `0xffffff800827b760` only when that pull result is
zero and `rq->online` (`rq+0xa8c`) is true. The caller subsequently reacquires
the rq lock and continues the common idle accounting path.

The active candidate now has an `aggressive_idle_pull_image()` dispatcher in
`fair.c`: factory-ready and global try-lock gates; slowest-domain versus
fastest-domain searches; capacity-first, idle-prefer backup and current-CFS
misfit scans; task reference ownership; trace reason `MIGR_IDLE_BALANCE`; and
runnable-then-running migration fallback on the non-slowest path. It is called
from both the ordinary load-balance path and the branch where ordinary balance
is skipped, with the rq unlocked and the Image online/result gates applied.
The shared running-task migration helper is now compiled for either
`MTK_SCHED_BIG_TASK_MIGRATE` or `MTK_IDLE_BALANCE_ENHANCEMENT`; the factory
`__migrate_task` helper is externally visible under `MTK_SCHED_EXTENSION`, as
in the donor's core-side integration. Kconfig now defines the factory big-task
option as well as idle-balance.

This is an Image-backed source candidate, not proven compiler output. The
current-CFS hierarchical entity walk, all exact lock/error paths, and helper
argument/structure offsets still need instruction-by-instruction comparison;
Kconfig has not been resolved, and no build/device/boot was run. Current SHA-256:
`fair.c` `1392caff3fab634a60b1c66dc97492080bc93b7449522fa64eaffd3bd773fe3a`,
`core.c` `feb80359061ce660a846205930f669e84f649e6b869b53aea04b571c79575eea`,
`sched.h` `275265d17e8e15802bba3e77699809aa6a701394ca6950b4d9196b9a48b5a19e`,
extension Kconfig `e791653de00fdcfd1ef8f71a9f8ad2101a88579ddafa824a72f3a39a81af5bab`.
