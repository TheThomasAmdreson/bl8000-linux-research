# Factory utilization-clamp source gap — 2026-12-06

## Factory evidence

Authority is `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Exact factory autoconf enables `CONFIG_UCLAMP_TASK`,
`CONFIG_UCLAMP_BUCKETS_COUNT=5`, and `CONFIG_UCLAMP_TASK_GROUP`.

Factory KALLSYMS includes the following uclamp procedures:

| Address | Symbol | Notes |
|---|---|---|
| `0xffffff8008264e54` | `uclamp_se_set` | Inline-like short helper; no saved function boundary, raw instructions retained. |
| `0xffffff8008264e98` | `uclamp_eff_value` | Reads task clamp pair at task offset `+0x430`. |
| `0xffffff8008264ee8` | `uclamp_update_active_tasks` | Walks active tasks and updates rq clamp buckets under rq locks. |
| `0xffffff8008265288` | `sysctl_sched_uclamp_handler` | Updates configured default clamp and calls root clamp updater. |
| `0xffffff80082654ec` | `uclamp_task` | Task clamp policy helper. |
| `0xffffff800826558c` | `uclamp_boosted` | Predicate helper. |
| `0xffffff80082655f0` | `uclamp_latency_sensitive` | Predicate helper. |
| `0xffffff8009c35f74` | `init_uclamp` | Called directly from `sched_init` at `0xffffff8009c35e64`; not an initcall. |

The selected KALLSYMS export is
`uclamp-stock-kallsyms-20261206.txt`, SHA-256
`8af50d25f5f9e499ba69770eece0a1daf16966483455d9e2b81005e454c86245`.
Function pseudocode is in `uclamp-core-image-pseudocode-20261206.c`, SHA-256
`a7c5240541689bb7f5f6d1a5dd001f9465bbddc2c77f3f079e900ef00eb445b4`.
`uclamp_se_set` raw listing is
`uclamp-se-set-image-instructions-20261206.s`, SHA-256
`a6e81526915b4dc679c67174c9cba49c10fa6f51f85d09d30fd993c6b5e3fb16`.

The raw `uclamp_se_set` instruction sequence stores the request's low 11-bit
value, computes a five-bucket index, sets the user-defined bit from its boolean
argument, preserves the existing active bit, and stores the packed 16-bit
record. `uclamp_eff_value(task, clamp_id)` reads the packed task record at
`task + 0x430 + clamp_id * 4`; when its active bit is clear it combines the
system default with the root/task-group restriction helper, then returns the
low 11-bit effective value. Factory symbols also show this is live platform
functionality: perfmgr and FPSGO expose/update uclamp values.

## Runqueue offset cross-check

Factory KALLSYMS resolves per-CPU `runqueues` at
`0xffffff8009d48380`. In `is_rt_throttle` (`0xffffff800828567c`), Ghidra's
Image pseudocode base `0xffffff8009d48600` is `runqueues + 0x280`; the raw
instruction then loads a 32-bit word at base `+0x68c`. Thus the actual access
is `runqueues + 0x90c`. Exact address evidence is retained in
`runqueues-capacity-address-symbols-20261206.txt` and
`is-rt-throttle-image-instructions-20261206.s`.

As a structural comparison only, existing DWARF from the MTK reference build
reports `rq.rt` at `+0x280` and `rt_rq.rt_throttled` at `+0x68c`; this agrees
with the factory address arithmetic. The active reconstruction's `rt_rq`
definition is byte-identical in the relevant fields, but its `rq` has no
`CONFIG_UCLAMP_TASK` fields. The factory config enables uclamp, so the active
tree currently cannot establish matching `rq` offsets or behavior. The donor
DWARF is supporting structure evidence only; it is not factory proof.

## Active-source gap and next recovery

The active `stock-reconstruction` tree has no `UCLAMP_TASK` /
`UCLAMP_TASK_GROUP` Kconfig declarations, no uclamp task fields, no per-rq
bucket structures, and no uclamp scheduler/sysctl helpers. Its BL8000 defconfig
therefore omits both exact factory options. The `rq.rt` coincidence observed
in the donor build must not be used to claim ABI parity for the current source.

Next restore the uclamp declarations and source paths from Image evidence:
task request/effective state, rq buckets, enqueue/dequeue/migration/task-group
updates, fair utilization and schedutil inputs, sysctl/default initialization,
and the MTK-facing uclamp users that are on the factory call graph. Compare the
donor only as a map to likely source locations. Resolve the factory `+0x90c`
access after reconstructing the complete active `rq` layout. No build/test/
device/boot/reboot/flash action was performed.

## Restriction helpers and initialization cross-check (2026-12-06)

Read-only re-export from the saved Ghidra project added
`uclamp-helper-image-pseudocode-20261206.c`, SHA-256
`73d348982af93878a141798d4b952eefc0987cb9e166034b50ef5e04cfcfc7ba`. Factory
KALLSYMS names the recovered helpers `init_root_st_uclamp` (`0xffffff8008295454`),
`uclamp_st_restrict` (`0xffffff8008295470`), and `uclamp_update_root_st`
(`0xffffff8008295524`). The shared-object offset in
`active-defconfig-vs-stock-config-20261203.tsv` also confirms the exact factory
configuration has `CONFIG_SCHED_TUNE=y` alongside the three UCLAMP options.

`uclamp_st_restrict(p, id)` reads the request clamp pair at `p+0x428+id*4`,
then follows the task's schedtune/cgroup pointer at `p+0x910` under RCU. For a
non-root schedtune group it reads that group's clamp pair at css `+0x12c`; it
returns the group clamp when the request is not user-defined or when the group
imposes a non-default restriction. Root tasks, unrestricted requests, and a
zero group minimum retain the request clamp. This matches the control flow in
the MTK reference `kernel/sched/tune.c::uclamp_st_restrict`; it is direct
behavioral corroboration for that particular function, not proof that the
whole donor file matches the factory.

The factory `init_uclamp` zeroes 100 bytes at each per-CPU runqueue clamp area,
initializes the two `init_task` request records to min=0/max=1024, initializes
both system defaults to 1024, and invokes `init_root_st_uclamp` for each ID.
That agrees with the donor's layout/action sequence (`2 * sizeof(struct
uclamp_rq)` plus `uclamp_flags`, and root schedtune request/effective values).
The exact `is_rt_throttle` access remains an independent offset constraint:
factory runqueues `+0x90c` must land on `rq.rt.rt_throttled` after all enabled
rq members are restored. The active reconstruction currently lacks both
`SCHED_TUNE` and UCLAMP, so these confirmed factory behaviors are not yet
implemented there; the next source task must restore their interacting
structures and call paths together rather than add layout padding.

## Scheduler call-site closure

Ghidra direct-reference export is retained in
`uclamp-callers-image-20261206.txt`, SHA-256
`7dca1f6d482667e56fc8b7b890b310ebd68f42250289fd3ecd9cdc40b3b4a142`.
Combining each reported call address with the exact factory KALLSYMS table
maps `uclamp_eff_value` direct callsites into `task_tick_fair`,
`schedutil_cpu_util`, `check_for_migration`, `task_check_for_rotation`,
`pick_next_task_fair`, `rt_task_fits_capacity`, `cpu_prefer`,
`get_idle_prefer_task`, `aggressive_idle_pull`, and `select_task_rq_fair`.
`uclamp_task` and `uclamp_boosted` are also called from migration and MTK
preference paths. This establishes that reconstructing the helper bodies alone
will not restore factory behavior: the fair selection, rotation/migration, RT
fitness, schedutil and MTK CPU-preference call paths must be recovered too.

Ghidra caller ownership is absent for some callsites inside functions whose
boundaries were not defined in the saved analysis; those were mapped by exact
KALLSYMS address ordering and are marked derived, not treated as complete
indirect-call coverage. CFI function-pointer/data references and dynamic
call-target closure remain open. The active reconstruction already lacks
`check_for_migration`, `task_check_for_rotation`, `rt_task_fits_capacity` and
the MTK CPU-preference paths; the existing fair/schedutil counterparts also
need a call-by-call comparison. These are source gaps in addition to the
missing UCLAMP/SCHED_TUNE data model.

## Parameter recovery for latency and boost helpers

The saved pseudocode for `uclamp_latency_sensitive` omitted its argument, but
the raw Listing export `uclamp-latency-sensitive-image-instructions-20261206.s`
(SHA-256 `8e3ff9e9e612b240f5a037aded4d3bc554bb8b0c24d96f657ca5133d76a8bd41`)
shows the wrapper leaves `x0` unchanged when calling `0xffffff8008295408`.
That helper reads a pointer at `[x0+0x910]`, follows `+0x18`, and returns the
word at `+0x118`; together with the caller xrefs and ARM64 calling convention,
the effective prototype is `bool uclamp_latency_sensitive(struct task_struct
*p)`, forwarding `p` to the schedtune prefer-idle getter. The helper is gated
by a global initialized flag. The same export shows
`uclamp_boosted(p)` forwards `p` to `0xffffff80082953bc`, which reads the
schedtune boost word at css `+0x114`; this corroborates the donor's
`schedtune_prefer_idle(p)` / boost getter mapping. Do not retain Ghidra's
zero-argument decompiler prototype as source truth: it is contradicted by the
register-level call sequence.

## Factory SCHED_TUNE inventory

The exact KALLSYMS subset is retained in
`schedtune-stock-kallsyms-20261206.txt`, SHA-256
`6b6eb34aab0d3dc20cffa5506513eb51121add5b97852085a8a9285ef6c4beb4`; it
identifies `schedtune_enqueue_task`, `schedtune_dequeue_task`,
`schedtune_task_boost`, `schedtune_prefer_idle`, `schedtune_css_alloc`,
`schedtune_css_free`, and `schedtune_init`, plus `schedtune_task_margin`,
`schedtune_cpu_boost`, and `schedtune_can_attach`.
Read-only pseudocode for these named entries is retained in
`schedtune-image-pseudocode-20261206.c`, SHA-256
`a8af4842b5bb555d53a170043924bf7cc24cc895741d7b85bf8369eee88ee4af`.
`schedtune_cancel_attach` is an explicit factory panic stub with the
`SchedTune cancel attach not implemented` string and breakpoint; preserve this
observed behavior if restoring that callback. The active reconstruction has
default-off UCLAMP/SCHED_TUNE Kconfig entries and now has a comparison-derived
`tune.c`/`tune.h` candidate. The coupled MTK schedtune cgroup, boost,
enqueue/dequeue, init and scheduler-consumer code is not yet closed against
Image behavior. The Xiaomi donor remains a candidate map; each imported
function needs Image-level comparison, including the branches and policy
fields in `schedtune-image-pseudocode-20261206.c`.

## SchedTune cgroup field anchors

The factory `schedtune_css_alloc` body at `0xffffff80082956d0` allocates
`0x138` bytes and writes the boost-group index at object offset `+0x110`.
Factory `schedtune_task_boost` and `schedtune_prefer_idle` access their
respective values at CSS offsets `+0x114` and `+0x118`. The exact
`init_root_st_uclamp` body writes each request record at root CSS `+0x124 +
id*4` and each effective record at `+0x12c + id*4`; `uclamp_st_restrict`
reads the effective clamp pair at the same `+0x12c` base. The allocator also
initializes effective records at `+0x12c/+0x130` and allocates `0x138` total
bytes. These are factory Image anchors for the minimum object size and
SCHED_TUNE/UCLAMP member region. The active and Xiaomi comparison
`cgroup-defs.h` `struct cgroup_subsys_state` definitions are text-identical;
the existing comparison `vmlinux` DWARF reports that structure as 272 bytes
(`0x110`), matching the factory boost-group index offset. With that prefix
anchored, the factory offsets support the candidate member map: `idx +0x110`,
`boost +0x114`, `prefer_idle +0x118`, `uclamp_pct[] +0x11c`,
`uclamp_req[] +0x124`, and effective `uclamp[] +0x12c`; the final member ends
at `+0x134`, with the allocation rounded to `0x138`. This is a strong
layout reconstruction from independent factory field accesses plus matching
CSS source/DWARF, not proof that all SchedTune behavior matches the candidate.
The candidate controller is now present; compare all callback, allocation,
and policy behavior against Image before treating it as reconstructed.
Pseudocode SHA-256:
`schedtune-image-pseudocode-20261206.c` =
`a8af4842b5bb555d53a170043924bf7cc24cc895741d7b85bf8369eee88ee4af`;
`uclamp-helper-image-pseudocode-20261206.c` =
`73d348982af93878a141798d4b952eefc0987cb9e166034b50ef5e04cfcfc7ba`.

## Active-tree/config correction — 2026-12-06

The preceding candidate-restoration note's statement that the active initramfs
defconfig still disables UCLAMP/SCHED_TUNE is stale and superseded. Current
`arch/arm64/configs/bl8000_initramfs_defconfig` sets
`UCLAMP_TASK=y`, `UCLAMP_BUCKETS_COUNT=5`, `UCLAMP_TASK_GROUP=y`, and
`SCHED_TUNE=y` (file SHA-256
`9ff7fa8aa02a0d67b930837aa138eea44dc2f8986e6031c5881b11e68b26284d`). The
same four values are present in the retained factory runtime `kernel-config`
capture. Current source also contains the UCLAMP task/runqueue fields and core
helpers, `tune.c` is wired through `kernel/sched/Makefile`, and the Kconfig
symbols and dependencies are declared in `init/Kconfig` (SHA-256
`8e15d2ad32ba750325cf2bd6e3d71178aad7b5d7ae9983446ef5019373bef74d`) and
the scheduler Kbuild file (SHA-256
`308aa0f6d495119c81f0212f4f3713b24feb2cdcf0cd325a23c49552ccae6365`).

This closes the earlier *source/config omission* for these four selectors.
It does not prove that Kconfig resolution retains them in a generated config,
that all interacting MTK controller and consumer paths match the Image, or
that compiled task/runqueue member offsets match the factory. Those remain
open; no build or object comparison was run.

## SCHED_TUNE active-source candidate restoration

Added the Xiaomi `ruby-s-oss` comparison `kernel/sched/tune.c` and `tune.h`
to the active tree, wired `tune.o` under `CONFIG_SCHED_TUNE`, included
`tune.h` from scheduler internals, and added the `schedtune` cgroup subsystem
ID under the same config guard, after the stock-enabled `cpuset`, `cpu`, and
`cpuacct` entries. The resulting SchedTune css-set slot is index 3 (`+0x18`),
matching factory `uclamp_st_restrict`'s load through task `cgroups +0x910` and
css-set `+0x18`. The captured stock config confirms all four selectors are
enabled; see `active-defconfig-vs-stock-config-20261203.tsv`. This is a
candidate source import, not a
factory-source claim. The active `tune.c` currently differs from the comparator
only at `schedtune_cancel_attach`: the candidate's `WARN()` was replaced by the
factory-observed error message and terminal `BUG()`/ARM64 breakpoint behavior.

Image checks performed for this slice:

- `init_root_st_uclamp` and `uclamp_st_restrict` logic matches the exact
  factory pseudocode and direct member offsets described above.
- The candidate `struct schedtune` fields, when preceded by the matching
  0x110-byte `cgroup_subsys_state`, produce the factory anchors `idx +0x110`,
  boost `+0x114`, prefer-idle `+0x118`, percent `+0x11c`, request clamps
  `+0x124`, effective clamps `+0x12c`, and rounded allocation size `0x138`.
- Factory `schedtune_init` is initcall level 2, matching candidate
  `postcore_initcall(schedtune_init)`. Factory cancellation callback is a
  deliberate panic stub, now represented by `pr_err()` followed by `BUG()`.
- Restored the Image-named `schedtune_task_margin` in active `fair.c`, using
  task utilization estimate, boost sign, capacity complement and the
  reciprocal divisor initialized by SchedTune. This follows the exact factory
  pseudocode at `0xffffff8008272c34`; Image task offsets `+0x270/+0x278` now
  map to `util_avg`/`util_est` in the bounded runtime comparison below.

`schedtune_css_alloc/free`, enqueue/dequeue, CPU boost and task getters now
have bounded comparisons documented below. Attach callback body, cgroup file
operations, and complete controller/function-boundary comparison remain
open. The active initramfs defconfig still leaves SCHED_TUNE and UCLAMP
disabled. No build/test/device/boot/flash validation was run. Candidate
provenance is explicit: the imported file is byte-derived from
`sources/xiaomi-kernel-ruby`, not a BL8000 source drop; only the listed
Image-bounded portions are currently corroborated. Active candidate SHA-256:
`kernel/sched/tune.c` =
`a3f77553ceb986b8f32fb931c583cc1f47e3d3314c37cc85b259a7f35a645842`,
`kernel/sched/tune.h` =
`0d2c6715d80ff2d722a981154258853f648dd5748adff43f5f7ddccdb94bd52e`.
Comparator source SHA-256:
`sources/xiaomi-kernel-ruby/kernel/sched/tune.c` =
`aaaccfe2e798a5fc34d0a5538d24fbd7b06672220d6594eb716beea1ea228ec8`;
its `tune.h` is byte-identical to the active candidate header.

## Direct field anchors against the MTK reference layout

For field-name mapping only, `pahole` was run on existing
`build/vendor-4.19-dev-out/vmlinux` (SHA-256
`813f7c76524f3f70184ee342fd920fd0a4373c3f3c0c4be22484ceae0419e121`). The
resulting candidate `task_struct` layout places `cpu_prefer` at `+0x74`, the
MTK boost timestamps/value after `task_struct::rt` (`last_sleep_ts +0x310`,
`boost +0x318`, `boost_period +0x320`, `boost_expires +0x328`,
`last_enqueued_ts +0x330`), `sched_task_group +0x338`, `dl +0x340` ending at
`+0x428`, `uclamp_req +0x428`, effective `uclamp +0x430`, and `cgroups +0x910`.
The Image independently reads request/effective state at `+0x428/+0x430` and
follows `p+0x910` in the schedtune helpers. This exact multi-anchor agreement
supports these donor field names/order for those offsets; the vmlinux remains
comparative evidence, not the authority.

The same reference DWARF gives `rq.uclamp +0x80` (96 bytes),
`rq.uclamp_flags +0xe0`, and `rq.rt +0x280`. Factory `init_uclamp` clears 100
bytes from the per-CPU runqueue area at `+0x80`, while Image
`is_rt_throttle` reads `rq+0x280+0x68c = +0x90c`; this independently confirms
the corresponding UCLAMP and RT member placements. Therefore, a UCLAMP-only
insertion into active `task_struct` would be wrong: its preceding
`MTK_SCHED_CPU_PREFER` field and vendor task-boost members are absent too.
Factory config enables `MTK_SCHED_CPU_PREFER` and `MTK_TASK_TURBO` as well as
SCHED_TUNE/UCLAMP; restore the whole interacting layout and behavior together.

## Source reconstruction update

**Initialization placement correction (2026-12-06):** the earlier table label
“Initcall” was wrong. Read-only inspection of the saved Ghidra program
`vendor-4.19.Image` establishes `sched_init` at `0xffffff8009c35aac` with body
`0xffffff8009c35aac..0xffffff8009c35ea3`; the `init_uclamp` function starts at
`0xffffff8009c35f74` with body `0xffffff8009c35f74..0xffffff8009c360a7`.
Ghidra's reference manager records an `UNCONDITIONAL_CALL` from
`0xffffff8009c35e64` inside `sched_init` to `init_uclamp`. A separate DATA
reference to `init_uclamp` is at `0xffffff80093802a8`; it does not make the
function an initcall. The Image instruction sequence and function body are
retained in `init-uclamp-stock-listing-20261206.s`; the caller edge is recorded
in `init-uclamp-stock-callers-20261206.txt`. The factory tail shows
`init_schedstats` called at `0xffffff8009c35e5c`, followed by `init_uclamp` at
`0xffffff8009c35e64`, then the scheduler-running flag is set. Thus the active
source's corresponding insertion point is after `init_schedstats()` and before
`scheduler_running = 1`, not a new initcall. The active `core.c` now has a
guarded `init_uclamp()` implementation and calls it at this factory-confirmed
site. It initializes the mutex, clears both per-rq clamp records and flags,
sets `init_task` requests to their unclamped defaults, initializes both
system-default records to 1024, and initializes root group clamp values for
the non-SchedTune task-group branch. The factory-selected SchedTune branch
calls `init_root_st_uclamp()` in the comparison-derived `tune.c` candidate.
That helper's field writes match the factory pseudocode; its surrounding
controller lifecycle remains a candidate pending full Image comparison. The
scheduler tail listing is
`sched-init-tail-stock-listing-20261206.s` (SHA-256
`eda03ffee8715dfb363c23b7c039fdb6668b7d7b5f3a06a01f80cccd5b93e8a3`); the
caller record is `init-uclamp-stock-callers-20261206.txt` (SHA-256
`bd4e5a0f21fad67ebb5603f0cc55633c7f7c2f474fd315d9e69ca98e033970fa`), and
the callee listing is `init-uclamp-stock-listing-20261206.s` (SHA-256
`a696ac8c818b614fd26580870ba17df9021a04f60fd53c0b9dbd70ac6f2887ff`). The
source slice is still incomplete: UCLAMP runtime bucket accounting and
consumers are not restored. The option remains
disabled in the active defconfig. No build, test, device action, or flash was
performed.

The active `stock-reconstruction` tree now contains a first guarded source
slice: Kconfig declarations for UCLAMP, SCHED_TUNE and the factory MediaTek
scheduler options; `uclamp_se`, task/task-group/rq fields; runqueue buckets;
and the bucket math plus `uclamp_se_set` helper. The task layout also gained
the guarded `cpu_prefer` and SCHED_TUNE boost-state fields that precede the
factory-anchored UCLAMP offsets. The `uclamp_se_set` source follows the
Image listing's value/bucket/user-defined writes while preserving the active
bit; its raw instruction artifact is cited above.

Follow-up source edit in `kernel/sched/core.c` adds `uclamp_eff_value()` and
the effective-value chain. It checks the task's active bit, calls the
factory-matched `uclamp_st_restrict()` path when SCHED_TUNE is enabled,
otherwise applies task-group restrictions, then caps the result by the
system-default record. This follows the Image pseudocode at
`0xffffff8008264e98` and the helper at `0xffffff8008295470`. The active tree
now has candidate `uclamp_st_restrict()` and root/default initialization in
`tune.c`/`core.c`, bounded against the corresponding Image helpers; runqueue
active-bucket accounting remains absent, and the factory option remains
disabled in the active defconfig. No build/test was run.

These Kconfig options are not enabled in the active initramfs defconfig yet.
Runtime clamp accounting and sysctl handlers, complete Image review of the
candidate schedtune controller/task-cgroup lifecycle, fair/RT/schedutil consumers, MTK CPU-preference users,
and task-turbo path remain absent. In particular, the `CONFIG_MTK_TASK_TURBO`
tail members and their APIs still need their own Image/source reconstruction.
This slice establishes declarations and candidate layout only; it is not a
bootable/equivalent scheduler implementation. No build/test was run.

## SchedTune tracepoint dependency (2026-12-06)

The active candidate `kernel/sched/tune.c` calls
`trace_sched_tune_boostgroup_update(cpu, variation, max_boost)` and
`trace_sched_tune_tasks_update(tsk, cpu, tasks, idx, boost, max_boost,
group_ts)`. Before this pass the active `include/trace/events/sched.h` had
neither event, so enabling the candidate SCHED_TUNE path would lack these
declarations. The factory Image contains both event names and the format
strings `cpu=%d variation=%d max_boost=%d` and
`pid=%d comm=%s cpu=%d tasks=%d idx=%d boost=%d max_boost=%d timeout=%llu`.
Restored the corresponding trace records, argument lists, fields and print
formats in the active header. Their full layouts currently match the Xiaomi
comparison header and the active candidate call sites; Image strings alone
confirm names/formats but do not by themselves prove every field assignment.
This is a dependency closure step, not evidence that the SchedTune controller
matches factory behavior. No build/test was run.

## SchedTune runtime-function comparison pass (2026-12-06)

Factory KALLSYMS maps the retained Image pseudocode to these exact procedures:

| Factory address | Symbol | Parameters / result | Bounded Image behavior |
|---|---|---|---|
| `0xffffff8008272c34` | `schedtune_task_margin` | `task *` in `x0`; signed margin result | Gets task boost, computes task utilization from `task+0x270` and `task+0x278`, applies signed boost percentage using reciprocal for 100. |
| `0xffffff8008294cf8` | `schedtune_enqueue_task` | `task *`, `cpu` | If initialized, accounts task in that CPU's cgroup boost slot under per-CPU lock; timestamps on hold-all/RT policy; recomputes when group transitions to one runnable task; emits task-update trace. |
| `0xffffff8008295120` | `schedtune_dequeue_task` | `task *`, `cpu` | Decrements the task count without underflow and emits task-update trace. |
| `0xffffff80082952dc` | `schedtune_cpu_boost` | `cpu`; signed boost result | Recomputes after the 50,000,000 ns hold threshold by scanning nine non-root slots (stride `0x18`, span `0xd8`), considering valid groups with runnable tasks or an unexpired hold; returns the cached max. |
| `0xffffff80082953bc` | `schedtune_task_boost` | `task *`; signed boost result | Under RCU reads task schedtune CSS `+0x110`, then boost `+0x114`; returns zero while not initialized. |
| `0xffffff8008295408` | `schedtune_prefer_idle` | `task *`; integer result | Under RCU reads task schedtune CSS `+0x110`, then prefer-idle `+0x118`; returns zero while not initialized. |
| `0xffffff8008295ae0` | `schedtune_init` | no arguments; zero result | Initializes reciprocal for 100, clears `0x108` bytes per possible CPU, marks root group valid, zeros cached boost, calls `printk(KERN_INFO, "schedtune: configured to support %d boost groups\\n", 10)`, then sets initialized. |

The active candidate's corresponding `task_util_est()` computes
`max(util_avg, max(util_est.enqueued, util_est.ewma))`, matching the three
factory loads. Factory Image directly proves the task-relative offsets. As a
layout cross-check only, the existing MTK reference DWARF (`vmlinux` SHA-256
`813f7c76524f3f70184ee342fd920fd0a4373c3f3c0c4be22484ceae0419e121`) places
`task_struct.se` at `+0xc0`, `sched_entity.avg` at `+0x180`, `sched_avg.util_avg`
at `+0x30`, and `util_est` at `+0x38`, yielding the same `+0x270/+0x278`.
That corroborates member mapping but is not independent factory structure
proof. The active `schedtune_margin()` uses the same positive/negative formula
and reciprocal division; the candidate's 50 ms timeout and 10 total groups
also agree with the bounded Image constants/loop geometry.

Scope: these checks close the utilization-field mapping and bounded behavior
for the listed fast-path helpers. They do not prove all memory ordering,
locking/error paths, group lifecycle/cgroup file operations, or scheduler
call-site parity for the imported controller. `schedtune_can_attach` is now
covered by raw instruction comparison below. Full cgroup-file semantics and
UCLAMP accounting/consumers remain open. CSS alloc/free have also received the
bounded pass below. No build/test was run.

`schedtune_init`'s formerly unresolved helper is resolved by full Image
KALLSYMS: `0xffffff80082a7870` is `printk`. The format pointer
`0xffffff8009964040` maps to Image file offset `0x18e4040`, whose bytes begin
`0x01 0x36` (`KERN_SOH` followed by level `6`, `KERN_INFO`) and whose text
starts two bytes later:
`schedtune: configured to support %d boost groups`. The call's third argument
is `10`. This exactly supports the candidate `pr_info(..., BOOSTGROUPS_COUNT)`
logging call; it does not independently establish the subsequent spinlock
initialization beyond the observed Image zeroing and candidate field layout.

## SchedTune cgroup allocation/free pass (2026-12-06)

The saved Image pseudocode also permits a bounded review of
`schedtune_css_alloc` (`0xffffff80082956d0`) and
`schedtune_css_free` (`0xffffff80082958cc`):

- Root allocation (`parent_css == NULL`) returns the static root CSS. A
  non-root parent is rejected with `-ENOMEM`; only the root parent is
  accepted for child groups.
- The allocator scans indices 1 through 9 and rejects exhaustion with
  `-ENOSPC`. The Image requests `0x138` bytes for each object. This matches the
  candidate's 10-entry table and resulting `struct schedtune` allocation size.
- For a child, Image initializes request clamp min/max to packed defaults at
  CSS offsets `+0x124/+0x128`, inherits effective clamps into `+0x12c/+0x130`,
  initializes per-CPU slot fields (`valid=1`, `boost=0`, `timestamp=0`), stores
  the object in the indexed table and writes `idx` at CSS `+0x110`. These writes
  agree with the candidate's `alloc_uclamp_sched_group()` plus
  `schedtune_boostgroup_init()` for the root's initialized default values.
- Free marks that per-CPU slot invalid, clears its boost, clears the indexed
  allocation pointer, then frees the object. Candidate
  `schedtune_boostgroup_release()` / `schedtune_css_free()` perform the same
  bounded updates. Neither Image pseudocode nor candidate resets slot task
  count/timestamp on free; do not silently add such writes.

This closes the allocator/free function slice against the observed Image
branches and offsets. It does not establish allocator flags/type provenance
for the decompiler's `FUN_ffffff80083ecddc` call, RCU lifetime correctness
across all callers, or cgroup file semantics. Exact `printk` error strings
for nested groups and index exhaustion are present in the Image and correspond
to the candidate `pr_err()` paths. No build/test was run.

## SchedTune attach callback instruction comparison (2026-12-06)

The saved Ghidra database has a KALLSYMS name for
`schedtune_can_attach` but no defined function body. Rather than infer from its
neighbor, decoded the exact Image range `0x214f84..0x2150ff` (kernel VAs
`0xffffff8008294f84..0xffffff80082950ff`); KALLSYMS places
`schedtune_cancel_attach` at the immediately following `0xffffff8008295100`.
The listing is `schedtune-can-attach-image-disassembly-20261206.s`, SHA-256
`f89f636aa9a2efcb938950bdd05a02f17b75062d726299ab65820531918366eb`.
Its source wrapper's `.data` SHA-256 was independently checked against the
factory Image and matched exactly (`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`).
KALLSYMS symbol/target resolution is retained in
`schedtune-symbol-target-resolution-20261206.txt`, SHA-256
`7f7485e67a7c5b13c2549e8afd0bc432484484ba0bfd7c6064c0881867e9b31f`.

Observed ARM64 ABI: `x0` is `struct cgroup_taskset *`; the function returns
integer zero in `w0`. It gates on `schedtune_initialized`, calls
`cgroup_taskset_first()` (`0xffffff80082fb668`) and iterates with
`cgroup_taskset_next()` (`0xffffff80082fb6d4`). For each task it calls
`task_rq_lock()` (`0xffffff8008263fd8`), reads `task->on_rq` at `+0x70`, and
skips accounting for a non-runnable task after unlocking. Runnable tasks read
the CPU index used for per-CPU lookup from the rq object at `+0xa88`, then take
the per-CPU boost-group lock at `bg+0x100` with `_raw_spin_lock`
(`0xffffff8009242b58`). The callback reads the destination CSS index from the
taskset CSS at `+0x110`, and the current index through
`task->cgroups +0x910`, css-set slot `+0x18`, CSS `+0x110`. Equal indices skip
the move. Otherwise it saturates the source count decrement at zero, increments
the destination count, obtains `sched_clock_cpu(cpu)`
(`0xffffff8008270dd4`), stores the destination group's timestamp, and sets the
CPU boost timestamp to `now - 50,000,000 ns`. It then unlocks the boost lock
and uses the rq/task unlock path. With factory `CONFIG_SCHED_DEBUG=y`, the
observed `rq+0x9d8` comparison and `RQCF_UPDATED=4` stack store are consistent
with the inline `rq_unpin_lock` debug branch; the exact factory member name at
that offset still needs an independent rq-layout anchor.

This matches the active candidate `schedtune_can_attach()` at
`kernel/sched/tune.c:363–436`: same initialized gate, cgroup-taskset loop,
rq/on-rq guard, boost lock, CSS index comparison, saturating source decrement,
destination increment, timestamp updates, and balanced unlocks. The callback
body is therefore no longer an open item. This is bounded instruction/source
agreement, not a whole-controller proof: cgroup file operations, UCLAMP
accounting/consumers, and other scheduler callsites remain open. No build/test
was run.

## SchedTune cgroup callback comparison (2026-12-06)

Compared the factory Image function range `0xffffff8008295bbc..0xffffff80082962d3`
against active `kernel/sched/tune.c`. Raw boundary-to-boundary disassembly is
`early-boot/schedtune-cgroup-callbacks-image-disassembly-20261206.s` (SHA-256
`4553c006e3c4dec569808ec2ee1489c086814d67d1c8eff230b5553942c72efb`); selected
Image KALLSYMS map:
`early-boot/schedtune-cgroup-callback-kallsyms-20261206.txt` (SHA-256
`88c00ad91f40f8b3371630dd7476aebb1da7b5e60ca63f64118c192fb6429437`). Audited
`boost_read`/`boost_write` (`+0x5bbc/+0x5bc4`), `prefer_idle_read/write`
(`+0x5fe0/+0x5fe8`), min/max show/write (`+0x5ffc/+0x608c`,
`+0x60a4/+0x6134`), and common `cpu_uclamp_write` (`+0x614c`). The bounded
range stops before `cpuacct_charge` at `+0x62d4`.

Image reads boost as signed CSS `+0x114`; write accepts only 0..100, stores
the field and updates per-CPU boost groups. The update path writes the selected
group's boost for every possible CPU, checks validity, updates cached maximum
and timestamp when required, invokes the CPU update when the current maximum
decreases, and emits the boost-group trace event. These examined paths agree
with the active candidate's `boost_write()` and
`schedtune_boostgroup_update()`. Prefer-idle reads CSS `+0x118`; write
normalizes any nonzero input to 1 and returns 0, matching the active callbacks.

The min/max show wrappers select request clamp IDs 0/1. Image prints `max\n`
when the stored request value is 1024; otherwise it prints the preserved
percentage with two fractional digits. The common write parser recognizes
literal `max`, otherwise parses two decimal places, rejects values above
100.00 with `-ERANGE`, converts percentage to capacity with rounded integer
arithmetic, then takes the uclamp mutex and RCU read lock, updates the request
only if its packed value changed, preserves the exact requested percentage,
recomputes effective clamps, and returns `nbytes`. The active candidate has
corresponding `capacity_from_percent()`, show helpers and write/update
sequence. These field accesses also agree with the CSS layout anchors above.

This closes only the bounded SchedTune cgroup-file callbacks. It does not
establish whole-file provenance or close UCLAMP rq bucket accounting,
`uclamp_update_active_tasks`, all fair/RT/schedutil/MTK consumers, complete
function-boundary comparison, or the end-to-end scheduler boot dependency
chain. Qualcomm n9os remains a process/method reference only and provides no
BL8000 implementation evidence. No build/test/device/boot/flash operation was
performed.

## Immediate UCLAMP source-closure gate

The saved Image pseudocode identifies `uclamp_update_active_tasks` at
`0xffffff8008264ee8`. It iterates tasks in the changed CSS subtree, and for
each selected clamp ID serializes against the task's rq; active tasks are
removed from their old rq bucket and inserted with their recalculated
effective clamp. The active reconstruction currently has no definition for
this function or the supporting `uclamp_update_active` / rq bucket inc/dec
helpers in `kernel/sched/core.c` or `sched.h`, while candidate `tune.c`
already calls it from `cpu_util_update_eff()` at line 656 under
`CONFIG_UCLAMP_TASK_GROUP`. This is a concrete source-closure blocker before
the factory-enabled feature can be considered buildable or runtime-complete.
The Xiaomi `kernel/sched/core.c` implementation around lines 898–1065 is a
useful comparison for names and likely factoring, but its source is not proof
of BL8000 implementation; recover and compare the Image routines and their
lock/bucket/error behavior before enabling the config.

Raw ARM64 listing for the full Image function boundary is now retained as
`early-boot/uclamp-update-active-tasks-image-disassembly-20261206.s`, SHA-256
`2aed7d4c796ef04a54f0a8fc29d10ab60518661df8bc3e630808f6b1dcadfe64`. The
function byte range is Image file offset `0x1e4ee8..0x1e5287`, using the
factory virtual base `0xffffff8008080000` (runtime
`0xffffff8008264ee8..0xffffff8008265287`); saved Ghidra pseudocode remains in
`uclamp-core-image-pseudocode-20261206.c`. Active `task_rq_lock()` exists, so
the immediate missing code is the UCLAMP-specific active refresh and rq
bucket mutation layer, not the generic rq lock primitive. A first listing
attempt used the wrong Image base and was overwritten; only the corrected
listing/hash above is valid evidence.

## Active CSS task clamp refresh restoration (2026-12-06)

Added the active-task clamp refresh path to reconstruction `kernel/sched/core.c`
and declared `uclamp_update_active_tasks()` in `kernel/sched/sched.h`. The code
implements Image-observed behavior: CSS task iteration; per-selected-clamp
task/rq locking; skip bucket changes when the task clamp is inactive; for an
active clamp, decrement the old per-rq bucket reference, recompute effective
clamp state, and reinsert it into the corresponding bucket. The bucket helpers
retain the highest referenced value, protect against zero-count underflow,
update cached rq values only when the old bucket supplied the current maximum,
and preserve max-clamp idle retention. Function address/boundary is
`uclamp_update_active_tasks` at `0xffffff8008264ee8`, ending before
`0xffffff8008265288`; the raw listing is the corrected file/hash above.

This reconstruction uses the exact factory pseudocode and direct member/lock
access pattern, with the Xiaomi 4.19 tree consulted only to compare likely C
factoring. The generic scheduler enqueue/dequeue callsites have not yet been
added or verified, and no sched-class-specific admission behavior is inferred
from the donor. Factory bucket accounting across all task classes, migration,
fork/exit and policy change therefore remains open. Active source hashes after
this slice: `kernel/sched/core.c` `c1a81f66b176c5b3e61b6215fb326ae597b94a1e7c18db2820cd26ca0b4f33a2`;
`kernel/sched/sched.h` `2c9b2197179159070ec9fdaee5f2e1f62c176af05f711b7c2d57a47c5323f2e6`.
No build/test/device/boot/flash validation was run.

## Factory task-class rq bucket integration (2026-12-06)

Read-only Image disassembly now covers `activate_task`
(`0xffffff800826560c`, file offset `0x1e560c`, ending before
`deactivate_task`) and `deactivate_task` (`0xffffff8008265908`, file offset
`0x1e5908`, ending before `task_curr` at `0xffffff8008265c0c`). The saved raw
listings are `early-boot/activate-task-image-disassembly-20261206.s`, SHA-256
`97dbc43ad6ced8f165bd9d70e35428ac4cafb6132573c4cb7beb4cbacbed5a29`, and
`early-boot/deactivate-task-image-disassembly-20261206.s`, SHA-256
`1b4c7a5d721298b66bcd756c76932ea173e4a45f3ec03f2dcfd99a7db989eef5`. Factory
KALLSYMS selection (Image SHA retained in the file) is
`early-boot/sched-uclamp-class-symbols-20261206.txt`, SHA-256
`e57bbd5bbdff770f9576520c430d5ef247a444167cf586601aed756904507e55`.
Direct class descriptor flag values are retained in
`early-boot/sched-uclamp-class-descriptor-values-20261206.txt`, SHA-256
`c36e18323c071490a6337f0237260d46db1e2079d137ccea33a9448126681d88`.

Both functions inspect `sched_class+0x8` before touching uclamp state. Enqueue
updates both task clamp records and rq buckets before the class enqueue
callback; dequeue removes both references before the class dequeue callback.
Image accesses task clamp records at `task+0x430/+0x434`, rq clamp states at
`rq+0x80/+0xb0`, and idle flag at `rq+0xe0`. The class descriptors are direct
data evidence: `uclamp_enabled` is 1 for `fair_sched_class` (`0xffffff8009a0d0f8`)
and `rt_sched_class` (`0xffffff8009a0d1e8`), and 0 for idle (`0xffffff8009a0d030`),
deadline (`0xffffff8009a0d2b0`) and stop (`0xffffff8009a0d378`). This confirms
the factory `sched_class` member is after `next`; active `sched.h` now places
it at offset +8 under `CONFIG_UCLAMP_TASK`, and fair/RT initializers enable it.

Added the generic `uclamp_rq_inc/dec` wrappers and calls around class enqueue/
dequeue in active `kernel/sched/core.c`, using Image-confirmed class gating and
ordering. This supersedes the earlier statement in the preceding subsection
that generic enqueue/dequeue hooks were still absent; it does not close
UCLAMP-aware migration, fork/exit, policy changes, task-group updates, or
fair/RT/schedutil/MediaTek consumers. Current active source hashes:
`core.c` `07ee58b48a33667d1455b3b5cf1b89600d02e14242ea4b82c24e277579d67c76`;
`sched.h` `e68d23dfa6e76497674d682298a1da3346c5b87c20994895515001f51f033b4c`;
`fair.c` `fc1d115c83c1c736e496d3d04a1dcde7ae1c82d48d2f0c34672bcfff61e28ef7`;
`rt.c` `218dafb8a9f962f4651b7f9c0d825f3668f123e9fea04d3b2e8e48d814c513ed`.
The focused REA request for `activate_task` timed out after 450 seconds, so no
REA pseudocode is claimed; the conclusions above come from local exact-Image
bytes, raw disassembly and KALLSYMS. No build/test/device/boot/flash operation
was run.
## Factory `sched_fork` UCLAMP handling (2026-12-06)

Factory Image `sched_fork` is at `0xffffff8008267da8` (file offset
`0x1e7da8`); exact raw listing is
`sched-fork-image-disassembly-20261206.s`, SHA-256
`3c4b76433dc0538053e5cbfcc2ba4d5895277c3e4ddfd93284e36654b5e862de`.
It accesses child requested clamp records at task `+0x428/+0x42c`, effective
records at `+0x430/+0x434`, and the reset-on-fork byte/bit at `+0x56c`.
For both effective records the Image clears packed bit `0x4000` (active).
Under reset-on-fork it resets requested values to min=0 and max=1024 while
preserving each record's user-defined bit; max's packed encoding includes
`0x2400`. The sequence occurs twice: once before policy reset handling and
again after entity runnable-average initialization. The first reset clears
the reset flag, so the second pass only reasserts inactive effective records.

Added guarded `uclamp_fork()` to active `kernel/sched/core.c`, matching these
two call positions and the factory's packed-record semantics through
`uclamp_se_set()`. Xiaomi `ruby-s-oss` contains a structurally matching helper
and duplicate call pattern, used only to identify likely intent; its reset
helper clears the user-defined marker, while BL8000 Image explicitly preserves
bit `0x4000`. The active reconstruction therefore preserves the existing
`user_defined` bit when resetting requested records. Values, offsets and call
sequence above come from BL8000 Image. This closes only
fork-time UCLAMP initialization. Fork-time SchedTune inheritance, exit cleanup,
migration, policy changes, task-group consumers and fair/RT/schedutil/MTK
consumer parity remain open. No build/test/device/boot/flash validation.

## `sched_fork` task-turbo dependency (2026-12-06)

The call at Image offset `0xb760c4` (`0xffffff8008bf60c4`) in
`sched_fork` is a boolean `is_turbo_task(struct task_struct *p)` predicate.
Its raw instructions return true if `p` is non-null and either bit 0 of the
16-bit field at `p+0xaa0` is set or the 32-bit field at `p+0xaa4` is nonzero.
This agrees with comparison source field names `turbo` and `inherit_types`;
`nice_backup` lies at `p+0xaa2`. Raw bytes/disassembly are retained in
`is-turbo-task-image-disassembly-20261206.s`. Factory config enables
`CONFIG_MTK_TASK_TURBO`; the broader factory branch in `sched_fork` copies
the parent's backup nice for eligible child policies and updates the child's
backup after policy selection. The active reconstruction currently lacks
those tail fields, predicate/API and fork priority branch. These have now been
added in active source as documented in the next section; compiler-verified
layout and broader Task Turbo closure remain open. No
build/test/device/boot/flash validation.

## CPU-cgroup task move UCLAMP accounting (2026-12-06)

Factory `sched_move_task` is `0xffffff800826e4ec..0xffffff800826ead8`;
its complete Image listing is
`sched-move-task-image-disassembly-20261206.s`, SHA-256
`345bfda8a593b47668658d6e039c91df2c6cb15bf2d1a1a4e3627b22a98a4382`.
For a queued task the Image removes both active clamp records and rq bucket
references before calling the scheduler-class dequeue callback. It then
updates `sched_task_group` from the task's new css-set group, calculates the
group-restricted effective values, inserts new rq bucket references, and
calls the class enqueue callback. The ordering is required because the
effective clamp depends on the new group.

The active `sched_move_task()` calls generic `dequeue_task()`, then
`sched_change_group()`, then generic `enqueue_task()` while holding the same
task/rq lock. Active wrappers update UCLAMP references immediately before
their class callbacks, and `uclamp_group_restrict()` reads the now-updated
`sched_task_group`. This matches the Image's explicit inline accounting and
closes the queued CPU-cgroup-move transition; no separate UCLAMP code was
needed. This is a static ordering comparison only, not a build or runtime
proof. Task-group clamp-value refresh (`uclamp_update_active_tasks`), task
exit, fair/RT/schedutil/MTK consumers, and the unnamed feature index 27 remain
open. No build/test/device/boot/flash validation.

## Task-turbo initialization and fork branch restoration (2026-12-06)

The adjacent Image helper at `0xffffff8008bf60a0` is `init_turbo_attr(p,
parent)`. Raw instructions initialize the child's packed 16-bit field at
`+0xaa0` and 32-bit inherited-type counter at `+0xaa4` to zero; if parent is
turbo according to the Image predicate at `0xffffff8008bf60c4`, the helper
clears child `cpu_prefer` at `+0x74` to zero (`SCHED_PREFER_NONE`). Exact helper
instructions are included in `is-turbo-task-image-disassembly-20261206.s`.

The exact `copy_process` caller is at `0xffffff800822a074` (Image file offset
`0x1aa074`): x0 is the child and x1 is current/parent; the call to
`init_turbo_attr` is followed immediately by the call to `sched_fork` at
`0xffffff800822a080`. Caller bytes are retained in
`task-turbo-init-copy-process-caller-image-disassembly-20261206.s`, SHA-256
`c18fc0c03f297e6820994d9ad026f7b5c4871a86eabf114a52e0227e2bb54352`.

Restored in active `include/linux/sched.h` the Android KABI tail sequence
(`frozen`, `futex_state`, exit mutex reservation, reserves 7/8) and factory
Task Turbo fields (`turbo`, `render`, `inherit_cnt`, `nice_backup`,
`inherit_types`). These names/order match the MTK comparison DWARF offsets
`+0xaa0..+0xaa7`; factory Image independently anchors those offsets. Moved
the active futex mutex/state members into those ABI tail slots. Added the
Image-matched `is_turbo_task()` predicate and `init_turbo_attr()` source in
`core.c`, and invoked the initializer in active `copy_process` immediately
before `sched_fork`. Restored the Image-confirmed turbo-parent nice inheritance
and fair-policy `nice_backup` update in `sched_fork`.

This is a behavior/layout reconstruction, not compiler-verified layout parity:
no build was run. The comparison DWARF is supporting evidence; the target Image
offset accesses remain authority. The broader Task Turbo driver APIs, futex
inheritance effects, scheduler/CPU-preference consumers and task-turbo
configuration/linkage still need Image-based closure. Active source hashes:
`include/linux/sched.h` `b1935f78a9997a6ab0048e801d4677da2e749cc15139f6088d0bba4af147d61c`,
`kernel/sched/core.c` `8323b02b25a05dd38ed8a514108824a678f0555c409176827b607d81456741a5`,
`kernel/fork.c` `b03c199699d0dfa5f789e0d9d5803475de035af3bc6581f170817809fc9f89d2`.
No build/test/device/boot/flash validation.

## UCLAMP queued-task migration path (2026-12-06)

Factory KALLSYMS and exact Image listings close the queued migration segment:

| Factory procedure | Runtime range | Parameters / confirmed role |
|---|---|---|
| `__migrate_task` | `0xffffff8008265d60..0xffffff8008265e14` | Runs migration-stop path and enters queue mover for eligible tasks. |
| `move_queued_task` | `0xffffff8008265e14..0xffffff80082663b8` | `(rq, rq_flags *, task, new_cpu)`; rq pointer is x0 and task is x2. |
| `set_task_cpu` | `0xffffff8008266c5c..0xffffff8008266f20` | `(task, new_cpu)`; invokes scheduler-class migration callback before CPU field update. |
| `migrate_task_rq_fair` | `0xffffff800827bc70..0xffffff800827bd38` | `(task, new_cpu)`; CFS vruntime/load migration, no UCLAMP record access. |

In `move_queued_task`, the factory directly adjusts the two task clamp records
at `task+0x430/+0x434` and per-rq bucket records at `rq+0x80/+0xb0` before
the scheduler-class dequeue callback. It clears each effective record's
active bit, removes its source bucket reference and recomputes the rq maximum.
After changing CPU and reacquiring the destination rq lock, it recomputes each
effective clamp through `uclamp_st_restrict` plus the system default, installs
the destination bucket reference and rq maximum, then calls the class enqueue
callback. The class capability is gated by `sched_class+8`, matching the
fair/RT-only class flag already reconstructed.

Active `move_queued_task()` calls generic `dequeue_task()` before CPU change
and generic `enqueue_task()` after taking the destination rq lock. Their
UCLAMP dec/inc hooks run before class callbacks, so the active source has the
same ordering and single-reference transition as the Image's explicit inline
logic. Active fair `migrate_task_rq_fair()` and generic `set_task_cpu()` also
match the Image evidence that UCLAMP bucket updates belong in the queue mover,
not the class CPU-change callback. No further source edit was needed for this
path. Raw listings:
`move-queued-task-image-disassembly-20261206.s` SHA-256
`38f1372a3b68566f7ce2a2d6b6e02acad7054e9deee4c523568a8fe8c9199526`,
`set-task-cpu-image-disassembly-20261206.s` SHA-256
`c780dcd787199692abfd75e3f4b60975baf1f6b891bedddfbc3b2f471a5f2a3f`, and
`migrate-task-rq-fair-image-disassembly-20261206.s` SHA-256
`bff310509947d1fba803c6e083f96e6f1e04456ea07067b9d43b81ef860c4a8f`.
KALLSYMS subset/ranges are in `sched-migration-uclamp-kallsyms-20261206.txt`,
SHA-256 `152686b220c473db29376877e6520efe56aeaa036bf68afe21d1d11f4c0a516b`.
This closes queued runnable-task migration UCLAMP reference movement. The
waking/new-task activation path is closed in the following subsection; task
group refresh, exit/policy changes and scheduler consumers remain open. No
build/test/device/boot/flash validation.

## UCLAMP wake and first-enqueue path (2026-12-06)

Image `try_to_wake_up` is `0xffffff8008264370..0xffffff8008264a0c` and
directly calls factory `activate_task` at file offset `0x1e481c` after choosing
the destination rq. `wake_up_new_task` is
`0xffffff80082681f8..0xffffff8008268654` and calls the same `activate_task`
at file offset `0x1e8478`. These are direct disassembly call edges, not inferred
from source names. The factory activation path already performs the
class-gated UCLAMP effective clamp resolution and bucket insertion before the
class enqueue callback, as recovered in the earlier activation/deactivation
slice. A remote wake of a task still queued follows only the wakeup-state path;
its rq bucket reference remains active and is not inserted twice.

Active `ttwu_activate()` and `wake_up_new_task()` both call `activate_task()`;
the generic `enqueue_task()` UCLAMP inc hook therefore restores the same
first-enqueue behavior. This closes the missing wake-path UCLAMP reference
transition for ordinary and new-task activation. Raw Image evidence:
`try-to-wake-up-image-disassembly-20261206.s` SHA-256
`35a6e89b567ecc9dd601af06bda0d03fae99ed40b4fd817cbc4ea475182730d9`,
`wake-up-new-task-image-disassembly-20261206.s` SHA-256
`be493f6edf2c7cf0c34adc9b43a2ffc529a94f5540c04cff5cf6fdc652a27199`;
KALLSYMS selection SHA-256
`b272da93028db0e5de4b9233779feba435838b38ab0d97201d53a3010d816808`.
Task-group refresh, exit and policy-change paths, and fair/RT/schedutil/MTK
clamp consumers remain open. No build/test/device/boot/flash validation.

## `sched_setscheduler` UCLAMP validation and policy path (2026-12-06)

The saved factory listing `early-boot/sched-setscheduler-image-disassembly-20261206.s`
covers Image `__sched_setscheduler` at `0xffffff800826ad10..0xffffff800826bbe4`.
It confirms the UAPI flag mask `0x60` (MIN `0x20`, MAX `0x40`), request
fields at `sched_attr+0x30/+0x34`, and task request fields at
`task+0x428/+0x42c`. Before taking the rq lock, the Image selects supplied
values for flagged fields and existing task values for the rest, rejects
MIN > MAX, and rejects MAX > `0x400` (1024). An unchanged-policy fast path
must still proceed if either clamp flag is set. After `__setscheduler`, the
Image updates request clamps; queued tasks are already dequeued and are
re-enqueued afterwards, so generic UCLAMP dec/inc hooks refresh active rq
buckets under the new request.

Restored those UAPI flag values, `sched_attr.sched_util_min/max`, the
validation and request-update helpers, validation before rq locking, the
clamp-aware unchanged-policy branch, and the post-`__setscheduler` update in
active `stock-reconstruction`. The struct field offsets and core ordering are
directly supported by factory disassembly. Xiaomi source was used only to
identify likely source structure; its RT default policy was not copied as
factory proof.

One factory behavior remains explicitly unresolved in the active helper: the
Image's class/default reset path contains a feature-gated RT minimum boost
branch (Image reads `sysctl_sched_features` at
`0xffffff8009d73208 + 3` and tests bit 3, feature index 27, then sets the
default min to 1024 for RT tasks when enabled). KALLSYMS resolves the feature
mask to `sysctl_sched_features` at `0xffffff8009d73208`; factory Image bytes
initialize it to `0x067e573b`, with bit 27 clear. Factory config enables
`CONFIG_SCHED_DEBUG=y` and disables `CONFIG_JUMP_LABEL`, so the mask is
runtime writable. The feature name remains unresolved: Xiaomi calls its
similar RT-max-frequency feature `SUGOV_RT_MAX_FREQ`, but places it at bit 28
under the matching MTK EAS option; BL8000 uses bit 27. This mismatch makes
blindly importing the name/order unsafe. Evidence is recorded in
`sched-feature-rt-uclamp-bit-20261206.txt`. Task-group refresh, exit and
policy changes outside
this path, and fair/RT/schedutil/MTK consumers also remain open. The user-space
UAPI extension and core edits have not been built or compiler-verified. No
build/test/device/boot/flash validation.

## Task exit and final rq clamp release (2026-12-06)

Factory `do_task_dead` (`0xffffff8008269244..0xffffff800826928c`) marks the
current task with the DEAD state and calls factory `__schedule`
(`0xffffff800923c8c0`). In `__schedule`, when the previous task's nonzero state
is not cleared by a pending signal, the Image calls `deactivate_task(rq, prev,
DEQUEUE_SLEEP | DEQUEUE_NOCLOCK)` at file offset `0x11bc9f4`, then clears
`prev->on_rq`. `deactivate_task` is the scheduler wrapper which invokes
`dequeue_task`; the active wrapper decrements both UCLAMP rq references before
the class dequeue callback. Active `do_task_dead` and `__schedule` follow this
same state-to-deactivation path, and the source wrapper has the Image-matched
UCLAMP decrement. This closes the exit/sleep rq-bucket release path; task
record memory is subsequently freed with the task and needs no separate
UCLAMP release hook.

Raw Image listings: `do-task-dead-image-disassembly-20261206.s`, SHA-256
`fb069db8075a14da8f8487f78c1bc0fb88037e48c98da157bd37ad1d47f211ca`, and
`schedule-image-disassembly-20261206.s`, SHA-256
`bcf2c0d062bdfc0b14e07e84d5468df6f4e640c95d4977f99e00e527da3dfdc2`. This
is a static path comparison only. No build/test/device/boot/flash validation.

## Task clamp consumers and predicates (2026-12-06)

Factory `uclamp_task` is `0xffffff80082654ec..0xffffff800826558c`,
`uclamp_boosted` is `0xffffff800826558c..0xffffff80082655f0`, and
`uclamp_latency_sensitive` is `0xffffff80082655f0..0xffffff800826560c`.
Their raw instructions are in
`uclamp-task-predicates-image-disassembly-20261206.s`, SHA-256
`3e19a956b8c639c51ab4c82161b94b97df0aea7ff6200f7d86b0b26069a7f502`.

`uclamp_task(p)` calls `schedtune_task_margin(p)` at
`0xffffff8008272c34` (the return is discarded by the compiled Image), obtains
`task_util_est(p)` at `0xffffff80082728ec`, then clamps that estimate between
the task's effective UCLAMP MIN and MAX. Inactive task requests fall through
the already recovered `uclamp_eff_value` path, including SchedTune cgroup
restriction and system defaults. `uclamp_boosted(p)` returns true when either
the SchedTune task boost is positive or effective UCLAMP MIN is nonzero.
`uclamp_latency_sensitive(p)` returns the task's SchedTune prefer-idle value
as a boolean.

Restored these three guarded helpers in active `kernel/sched/core.c`, added
their prototypes and the `task_util_est()` prototype in `sched.h`, and made
the existing `task_util_est()` implementation in `fair.c` externally visible
so the core helper can call it. This closes the helper-body gap only. The
factory also exports `schedutil_cpu_util` at
`0xffffff8008296ca4..0xffffff8008296d8c`; its exact listing is
`schedutil-cpu-util-image-disassembly-20261206.s`, SHA-256
`306dfaa205a533f9bb162f8df39e5525b0ab13e225e49fa39dffd6fa50a27cfd`.
The active tree has no `schedutil_cpu_util`, no `uclamp_rq_util_with`, and no
Image-equivalent EAS callsites. This short factory routine must be reconstructed
from its own disassembly; the much larger Xiaomi helper is not a valid
substitute. Fair selection/migration and RT-fit consumers remain open. No
build/test/device/boot/flash validation.

### Factory `schedutil_cpu_util` pseudocode capture

Saved the read-only Ghidra export as
`schedutil-cpu-util-image-pseudocode-20261206.c`, SHA-256
`09b3b4925cd80db43555d67161997aa14ee034e9c4ae779d461f542b3ed2a03d`.
It confirms a compact shared-utility calculation with a type-0 branch that
combines runqueue/task clamp bounds, applies the crossed-bound rule (minimum
wins), caps against another runqueue utilization term, then adds a packed
runqueue value shifted by 10. Other types first combine the supplied and
runqueue utilization terms; type 1 retains that sum while other types return
the base term. In every case the result is bounded by the caller's `max`.

The likely ABI is `(cpu, util, max, type, task)`, based on ARM64 argument use
and the UCLAMP helper calls. Exact Image offsets are `rq+0xaf0`, `rq+0xb30`,
`rq+0x80`, `rq+0xb0`, and `rq+0x970`. A separate vendor development `vmlinux`
DWARF layout agrees with these as `avg_rt.util_avg`, `avg_dl.util_avg`, the two
UCLAMP rq records, and `dl.running_bw`, respectively. This is a strong layout
cross-check, but that ELF is not the factory Image and is not by itself proof
of BL8000 source member names. The factory instructions establish each offset's
use; the comparison ELF supplies candidate names. Enum labels and all factory
callers still need exact Image cross-check before source wiring. The active
reconstruction status and source still need a call-site-level comparison. No
source implementation, build, test, or device operation was made in this pass.

### `compute_energy` caller recovery and helper implementation

The saved project's direct-reference query for
`schedutil_cpu_util` found two call instructions in `compute_energy` at
`0xffffff800827e0b4` and `0xffffff800827e0d4`; the third reported reference is
a data reference at `0xffffff800928d230`, with no containing function. The
caller pseudocode and raw listing are retained as
`compute-energy-image-pseudocode-20261206.c` (SHA-256
`9abe5b84f8334ea0854ad27e3831bc8cfb8344a1c45a0b7d47f870035ce5b855`) and
`compute-energy-image-disassembly-20261206.s` (SHA-256
`da4aeb0f06c5165e552a34214336afdfa65867b56b1037788c10ec63c485ca12`). The
calls pass type 1 with a null task and accumulate the result as energy
utilization; type 0 receives the task only on its candidate CPU and contributes
to the maximum frequency utilization. This supports the source enum labels
`ENERGY_UTIL=1` and `FREQUENCY_UTIL=0` as semantic reconstructions.

Restored a guarded `schedutil_cpu_util()` in active `kernel/sched/fair.c`.
It combines supplied CFS utilization with factory `avg_rt.util_avg`, uses
factory `avg_dl.util_avg` in the saturation check and energy mode, applies the
factory two-stage task/runqueue UCLAMP max aggregation with min-wins crossed
bounds in frequency mode, and adds `dl.running_bw` bits 10..53. The active
source now includes the `rq` members needed to reproduce those positions; the
development ELF DWARF remains a cross-check only, and the source layout has
not been compiler-verified. Function-level reconstruction is now
present but not wired into the missing `compute_energy`/EAS implementation.
That larger caller and its dependent energy-model/capacity paths remain open;
UCLAMP still has other fair, RT and MTK consumers to restore. The helper is
not compiler-verified. No build, test, or device operation was performed.

The local candidate files `sources/bl8000-linux-4.19/kernel/sched/cpufreq_schedutil.c`
and `sources/xiaomi-kernel-ruby/kernel/sched/cpufreq_schedutil.c` are byte
identical (SHA-256 `a6d3353646b79f633120c44b4adea9406acc80a83fc066831fdd35fb7d3d9ed2`).
Their larger helper contains an IRQ-utilization early cap and IRQ rescaling,
an RT-runnable maximum-frequency feature, and calls the aggregate
`uclamp_rq_util_with()` helper. The factory 0xe8-byte Image routine instead
directly reads runqueue clamp values, the RT/DL average fields and deadline
bandwidth; its full instruction range has no IRQ-field access or RT-runnable
feature branch. Those donor-only branches were therefore excluded from the
restored helper. The candidate sources helped identify names/structure only;
the Image controls the implementation.

The two `compute_energy` callsites are themselves called from both
`check_for_migration` and `select_task_rq_fair`. Ghidra's original saved
project had no function owner for the latter references at
`0xffffff8008276ebc` and `0xffffff8008276f5c`. A temporary copy of that project
was used to define and decompile the KALLSYMS entry; its body is
`0xffffff8008275a78..0xffffff8008277003`, confirming both calls belong to
`select_task_rq_fair`. The pseudocode has a type-propagation warning, while the
bounded instruction listing confirms argument setup. Details are in
`compute-energy-callers-image-20261206.txt` and
`compute-energy-callsite-anonymous-image-disassembly-20261206.s`. Active
`check_for_migration`/EAS logic is still not restored.

The factory caller body `compute_energy` spans
`0xffffff800827de7c..0xffffff800827e447`. Its likely source signature is
`long compute_energy(struct task_struct *p, int dst_cpu,
struct perf_domain *pd)`: parameter 1 is read at task CPU offset `+0x4c`,
`util_avg` offset `+0x270` and `util_est` offset `+0x278`; parameter 2 is used
as the candidate CPU; parameter 3 is a linked domain record. The task offsets
are Image-backed. Domain type/member names are inferred from the pointer
traversal and comparison headers, not debug types in the Image.

**Correction from the 2026-12-06 follow-up:** the factory body does not call
the standard `em_pd_energy()` helper used by the local candidate. It reads
the energy-domain table, then calls `upower_get_core_tbl()` at
`0xffffff80088f4274` and `mt_cpufreq_get_cpu_freq()` at
`0xffffff80088f9224`. KALLSYMS identifies the scale inputs as
`capacity_margin` (`0xffffff8009dbf4e4`), `cpu_scale`
(`0xffffff8009d47018`), and the CPU iteration bound `nr_cpu_ids`
(`0xffffff8009d732f8`). For each online CPU in each domain, it predicts
CFS/util-est usage, separately accumulates ENERGY_UTIL and maximum
FREQUENCY_UTIL, then maps the domain utilization to an OPP and frequency.
It finds the matching energy-domain frequency state and scales that state's
power by the utilization-to-capacity ratio before adding it to total energy.
The raw listing shows the UPower row stride is `0x30`, row count at table
offset `+0x304`, and the scale threshold uses `capacity_margin * max_util >>
10`. The target UPower header in the local MT6877 source declares 16 rows;
its row members have 8-byte alignment, giving 48-byte rows and placing
`row_num` at `+0x304`, consistent with the Image. That header remains
corroborating source, while the Image listing is authoritative. The exact
fallback energy-field names and all malformed-table boundary behavior still
need instruction-level mapping before implementation.

The active reconstruction has no `compute_energy` or energy-domain selection
path. Factory `check_for_migration` calls it twice and the KALLSYMS-attributed
`select_task_rq_fair` path calls it while evaluating candidate CPUs. Do not
transplant the local candidate's `em_pd_energy()` body: it is structurally
useful but not the factory implementation. The active `schedutil_cpu_util`
helper remains present but unwired. Active helper source SHA-256 after the
earlier pass: `a90c69c4b6bb43d88304b4f3790ee91402094c2273cb075edf52a5fab8d3c3ef`.

Latest active `fair.c` SHA-256 after the wake sibling-hint ABI recovery is
`488e88f8c2c343670335f34708f4c324427cb64e4ce9af082ad99c48d970bf61`.

### Runqueue layout correction required by Image offsets

The helper's direct Image offsets exposed a layout mismatch in the active
reconstruction's `struct rq`: `clock_task` was not cacheline aligned, and
`clock_pelt`, `lost_idle_time`, and `misfit_task_load` were absent. Added
those fields at their factory comparison-source positions in
`kernel/sched/sched.h`. The saved development ELF DWARF places
`avg_rt.util_avg` at `rq+0xaf0`, `avg_dl.util_avg` at `rq+0xb30`,
`dl.running_bw` at `rq+0x970`, and `misfit_task_load` at `rq+0xa50`; the factory
Image independently reads the first three offsets in `schedutil_cpu_util` and
the misfit field in its migration path. This restores the source member order
needed by the helper and the confirmed migration field. The `clock_pelt` and
`lost_idle_time` names/order are comparison-source backed and still require
independent Image caller closure. Source hash after layout correction:
`f5d9939b9a078ab39e5dcfa0c6aaee41aec93e5690045eedb4f3ba8905f41ab6`.
No build/test was run; structure offsets remain unverified by compiler output.
