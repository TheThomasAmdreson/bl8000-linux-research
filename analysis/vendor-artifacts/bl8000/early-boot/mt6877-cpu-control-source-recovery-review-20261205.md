# Factory MT6877 CPU-control dependency of USB boost — 2026-12-05

## Image evidence

- Authority: exact factory Image
  `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- The saved Ghidra project was queried read-only. Missing KALLSYMS-listed
  entries were defined in the disposable session by exact address and exported
  to `mt6877-cpu-control-pseudocode-20261205.c`.
- Selected factory KALLSYMS entries are in
  `mt6877-cpu-control-kallsyms-20261205.txt`.
- Export SHA-256: pseudocode
  `5cb33f04074c96fc8495a8b350e275ea3a43ef73a50da7fb1743300cf3417d99`;
  selected KALLSYMS
  `2681a389580247844162775cc5f306193d2770b090b397b54c68255ed4a10839`.

The Image identifies `update_userlimit_cpu_freq` at
`0xffffff8008a74334`, `cpu_ctrl_init` at `0xffffff8008a74994`,
`cpu_ctrl_exit` at `0xffffff8008a75024`, and `cpu_ctrl_cfp` at
`0xffffff8008a75df4`. USB boost's MT6877 initcall registers frequency hold
and release actions that reach this CPU-control provider.

## Bounded `update_userlimit_cpu_freq` behavior

Image ABI is `(int kicker, int num_cluster, struct cpu_ctrl_data *limits)`.
It locks the global frequency mutex, allocates a `perfmgr_clusters`-sized
temporary limit array, rejects cluster-count mismatch and kicker values above
11, and normalizes negative min/max values to `-1`. It records the per-kicker
limits and updates the corresponding per-cluster kicker bitmask. It folds all
12 kicker slots into final min/max limits, records the current aggregate,
formats/logs the bounded diagnostic, then dispatches either to the CFP helper
or `mt_ppm_userlimit_cpu_freq`. It frees the temporary allocation, unlocks,
and returns the observed error/success value. Exact Image code and the local
donor `cpu_ctrl.c` agree on these reviewed operations and their ordering; this
is a bounded body comparison, not full CPU-control subsystem parity.

## Why the provider remains unwired

The active target already has MT6877 PPM implementation and public PPM
headers, but does not have the CPU-control provider or its headers. The local
comparison tree's generic provider includes several additional performance
components (`boost_ctrl.h`, `mtk_perfmgr_internal.h`, `topo_ctrl.h`,
`eas_ctrl_plat.h`) and has broader procfs, core-isolation, trace and optional
CFP branches. The `usb_boost` platform file also requires the CPU-control
public ABI and `update_userlimit_cpu_freq`. Importing only the donor provider
would leave unresolved source/Kbuild dependencies; creating stubs would not
reconstruct the factory behavior. Keep the MTP/PTP source scaffold and record
the outstanding dependency until those Image-relevant providers/config gates
are recovered as a connected source graph.

This provider is optional to the captured factory ADB-only configuration
route, and no evidence attributes MTP/PTP to the #103 ACM route. It is still a
stock-selected source dependency for the enabled ConfigFS MTP/PTP functions.
No kernel source provider was added in this pass. No build, test, boot, flash,
or device operation was performed.

## Stock configuration route and donor source defect (2026-12-06)

The retained factory config `diagnostics/android-stock-boot-20261130/kernel-config.txt`
selects `MACH_MT6877=y`, `MTK_PLATFORM="mt6853"`,
`MTK_CPU_CTRL_CFP=y`, while `MTK_PPM` and `MTK_GKI_COMPAT` are unset. The
factory Image independently contains the non-dummy `update_userlimit_cpu_freq`,
`cpu_ctrl_init`, `cpu_ctrl_exit`, and `cpu_ctrl_cfp` functions. This combination
is consistent with the local donor Kbuild's legacy-platform route: `mt6853`
selects `cpu_ctrl.o`, GKI compat does not replace it with the dummy, and CFP
adds `cpu_ctrl_cfp.o` despite PPM being disabled. This is config/source
selection evidence, not proof the donor C bodies match the factory.

Compared the retained `cpu_ctrl_init`/`cpu_ctrl_exit` Image pseudocode at
`0xffffff8008a74994` and `0xffffff8008a75024` to the local donor function
inventory. The Image init creates the `cpu_ctrl` proc directory and seven
proc entries, initializes boost/isolation state, allocates per-cluster
frequency and policy arrays plus per-kicker limit arrays, initializes
per-CPU isolation arrays and core limits, and conditionally invokes the CFP
initializer. The exit body frees the corresponding allocations and invokes
CFP exit only when CFP init succeeded. The donor has corresponding paths, but
field and failure/unwind parity is not yet closed.

Do not import donor `cpu_ctrl.c` unchanged: both local comparison copies are
byte-identical (SHA-256
`d846e29b93d319bba11b5ff9c3abeebefa297f15bec946f8be01fd3e03f39a3a`) and
contain two unconditional file-scope definitions of
`static struct mutex isolate_lock;` (lines 38 and 54). That is a duplicate C
definition in one translation unit. No compile was run. The active target
still lacks the performance provider subtree, and this donor defect must be
resolved against Image evidence before importing/wiring the CPU-control
candidate.

## CFP call path and callback parity (2026-12-06)

Because stock config sets `MTK_CPU_CTRL_CFP=y`, the frequency API's aggregate
limit path can dispatch into CFP when CFP initialization succeeded; otherwise
the Image falls back to `mt_ppm_userlimit_cpu_freq`. Exported the KALLSYMS
entry `cpu_ctrl_cfp` at `0xffffff8008a75df4` and its reachable helpers from
the saved Ghidra project in disposable `-noanalysis -readOnly` sessions.
Exports:

- `cpu-ctrl-cfp-entry-pseudocode-20261206.c`, SHA-256
  `e889fcb429bf2813bff934f5c01644aea1073d95e05260f98e35f87424b5131e`
- `cpu-ctrl-cfp-helpers-pseudocode-20261206.c`, SHA-256
  `1ee4efd1c23f0f096b9852f5db1534480c3ff628141c576460fb49678d6ec32e`
- `cpu-ctrl-cfp-core-pseudocode-20261206.c`, SHA-256
  `af33389af9ced7b0c1d156918ffade818eafca431fc1c0616b3f5fe8399c397e`

Factory `cpu_ctrl_cfp_init` (`0xffffff8008a76220`) creates the nine CFP proc
entries, allocates current/derived limit arrays and a per-cluster table of 16
frequency OPPs, fills those entries through the cluster/OPP query helper, and
sets the same defaults as the donor: enable 1, poll 64 ms, up/down OPP 15,
up/down durations 1/16, loading thresholds 90/80. Factory `cpu_ctrl_cfp`
(`0xffffff8008a75df4`) copies the desired limits, checks whether any maximum
is at or below OPP 0, starts/stops load tracking on the ceiled-state edge
when enabled, and applies the derived limits through PPM. Its CFI callback
entry `0xffffff8009255f28` branches to body `0xffffff8008a768e4`; that body
matches donor `cfp_lt_callback`'s high/middle/low loading branches, time
counters, headroom OPP adjustment (clamped 0..15), and PPM update. The OPP
search helper `0xffffff8008a76760` matches the donor's descending 16-entry
frequency lookup. Start/stop bodies also match the donor's lock release around
register/unregister of load tracking, then lock reacquisition.

This closes a substantial bounded CFP logic comparison, including the active
stock configuration's frequency-limit branch; it does not close all CFP proc
read/write handlers, load-tracking provider parity, failed-init cleanup,
CPU-control global initialization/unwind parity, or CPU-control/Kbuild
dependency closure. No CFP source has been staged in the active tree; no
build/test/device operation was performed.

## Load-tracking provider dependency (2026-12-06)

The saved Image KALLSYMS inventory identifies `reg_loading_tracking_sp`
(`0xffffff8008a98b60`), `unreg_loading_tracking_sp`
(`0xffffff8008a98ebc`), `lt_work_fn`
(`0xffffff8008a98ff8`), and the CFI entries for `load_track_init` and
`load_track_exit`. Their init/exit CFI branches resolve to bodies
`0xffffff8009c7083c` and `0xffffff8009ca18c8`. The existing function export
at `initcall-descriptor-callbacks-20261201.md` records initcall level 6,
order 73 / descriptor `0x01cb9080` for `load_track_init`. Stock config has
`CONFIG_MTK_LOAD_TRACKER=y`.

Read-only exports (KALLSYMS SHA-256
`a293db9fcedb9622394acf01621c489ec0f5c2b3c5a6f77f229209f190f6c60b`, CFI
Listing SHA-256
`365bf160ee95b8d774e324535b13eb5bb3034d818e8410d34eb2d23ab5aaa58f`,
core pseudocode SHA-256
`d81a996b7cbd6563d57d65a68052e15145ffaaf642afed609d19b1c5254aa079`)
are retained as `load-track-*20261206.*` adjacent artifacts.

Factory functions match the local `performance/load_track/load_track.c`
bounded control/data flow: paired callback registration with duplicate
rejection; per-CPU previous idle/wall arrays; one delayed-work object per
registered callback; callbacks receive mask loading and total loading; idle
and wall deltas exclude isolated CPUs; the work schedules against an absolute
expiry advanced by whole polling periods; unregister detaches the user and
allows queued work to free its own object safely; init creates `lt_wq`, and
exit detaches users, flushes and destroys the queue. The 0x40 user allocation
matches its pointer/list fields; work allocation is 0x98 under the observed
kernel config. Factory and candidate both appear to return success if delayed
work allocation fails after user registration (cleanup happens but the local
return variable remains zero); retained as observed parity, not corrected
speculatively.

Staged the generic provider and API header into the active reconstruction
tree at `drivers/misc/mediatek/performance/load_track/load_track.c` and
`performance/include/load_track.h`. They are byte-identical to the local
donor (SHA-256 `572bd65f657c3927c952d5ee58ac468cd9427846dac83fe5e7f0db1855dc23f3`
and `ba2e16393c815ad0f7fa5ac6214d69ecaab5be4beed50d807f80f878a5434a91`).
This closes the principal load-tracking source dependency for CFP at bounded
function scope; generic idle-time API behavior, lock/race details beyond the
reviewed paths, Kconfig/Kbuild integration and full CPU-control closure remain
open. No build/test/device operation was performed.

## CPU-control source candidate and mutex/header corrections (2026-12-06)

The factory `cpu_ctrl_init` body at `0xffffff8008a74994` calls KALLSYMS
`__mutex_init` at `0xffffff800829f004` for exactly two lock objects:
`boost_freq` at `0xffffff800a2291b0` and `isolate_lock` at
`0xffffff800a229270`. This confirms there is one `isolate_lock`, not two.
The local donor `cpu_ctrl.c` repeated the file-scope declaration; staged the
file at `performance/boost_ctrl/cpu_ctrl/cpu_ctrl.c` and removed only the
second declaration. Diff from donor is exactly that one-line deletion; staged
SHA-256 `633a9b7e76983d6bc0c11a76b87f8d8761ba192941cd6b72217ccf0cbd7d1a2f`.
The public `mt-plat/cpu_ctrl.h` is staged byte-identical to donor (SHA-256
`12f3523706c8406104f5d7ce986e55db50394387b15412b32abc029751741d2c`).

The audited init body agrees with donor on seven proc entries, CFP init before
the CPU-limit arrays, `current_freq`/policy arrays, 12 kicker arrays, per-CPU
isolation arrays, `-1` frequency/core sentinels, cluster core defaults
`4/4`, `2/3`, `0/1`, and the `isBooting`/all-deisolated initial state. The
exit body frees the arrays and conditionally calls CFP exit exactly as the
donor does. This does not yet verify all proc read/write and CPU-isolation
handlers in the 800-line provider.

Also staged the reviewed CFP provider at
`performance/boost_ctrl/cpu_ctrl/cpu_ctrl_cfp.c`; it differs from donor only
by removing `#include "cpu_ctrl.h"`, which has no file anywhere in the local
donor source set and supplies no uniquely referenced declarations in the
CFP translation unit (the needed platform/PPM/perfmgr/load-track headers are
included directly). Staged SHA-256
`d102540c3d6341b5d166e770565ebcf1d3e4f2fd4d37b3b584f7f15ae417ebec`.
Its declaration header and the reviewed performance headers are staged in
`performance/include/`. The public `mt-plat/mtk_ppm_api.h` required by both
providers was absent from the active tree, so the donor header is staged there
byte-identically (SHA-256
`ef6a7a35ce77e3fc35bd5dedc0181a038195a64fa0c088eb4f18069dd7d1b957`). The
active PPM v3 API already provides matching `ppm_limit_data` and user-limit
entry points, but the platform include path was missing.

KALLSYMS inventory retained as `cpu-control-kallsyms-20261206.txt` (SHA-256
`cb602242d39e2857082cfc87fa6b71fce2319f40f2273713353637f74f7ed4e5`) confirms
the exported factory CPU-control surface for this config is `update_userlimit_cpu_freq`,
`cpu_ctrl_init`, `cpu_ctrl_exit`, CFP call/init/exit. The saved config does not
select `CONFIG_MTK_CORE_CTL`, so the donor's `CONFIG_MTK_CORE_CTL`-guarded
`update_cpu_core_limit` branch is not part of this stock configuration. The
active source remains unwired: topology provider, main performance init/Kbuild,
and parity of other isolation/proc handlers are open.
No build/test/device operation was performed.

## Factory CPU-control procfs and isolation handlers (2026-12-06)

Exported the KALLSYMS-referenced proc handlers from the saved Ghidra project
in a disposable read-only session. The pseudocode export is
`cpu-control-proc-pseudocode-20261206.c`, SHA-256
`c01e98e7dc1cdb57dec31ad90bc723acf8e5fc8593bb3b3ef5f37cbfb55bf75c`.
Factory config has `# CONFIG_MTK_CORE_CTL is not set`, so comparisons below
use the non-core-ctl branches of the donor.

| Factory function | Image address | Reviewed behavior |
| --- | --- | --- |
| `perfmgr_perfserv_freq_proc_write` | `0xffffff8008a750f4` | Parses `2 * perfmgr_clusters` decimal bounds; stores current PID in `powerhal_tid`; calls `update_userlimit_cpu_freq(0, ...)` |
| `perfmgr_perfserv_freq_proc_show` | `0xffffff8008a7536c` | Prints kicker 0 min/max per cluster |
| `perfmgr_boot_freq_proc_write` | `0xffffff8008a753f0` | Allocates cluster bounds initialized to `-1`, maps values `<16` through the OPP helper, and updates kicker 3 |
| `perfmgr_boot_freq_proc_show` | `0xffffff8008a7568c` | Prints kicker 3 bounds |
| `perfmgr_current_freq_proc_show` | `0xffffff8008a75744` | Prints aggregate current bounds and non-empty bounds for the 12 kicker slots |
| `perfmgr_perfmgr_log_proc_write/show` | `0xffffff8008a75860` / `0xffffff8008a7590c` | Parses boolean-like integer and reads the log-enable state |
| `perfmgr_perfserv_iso_cpu_proc_write/show` | `0xffffff8008a75938` / `0xffffff8008a75a38` | Parses/stores isolation mask; updates each CPU's isolation vote; prints mask |
| `perfmgr_perfserv_core_proc_write/show` | `0xffffff8008a75a64` / `0xffffff8008a75ca0` | Parses/stores per-cluster core min/max; prints values |
| `perfmgr_perfserv_all_cpu_deisolated_proc_write/show` | `0xffffff8008a75d1c` / `0xffffff8008a75dc8` | Parses/stores boolean-like state; prints it |
| `update_isolation_cpu` | `0xffffff8008a747f8` | Validates kicker/CPU, updates vote, folds all kicker votes, then isolates or unisolates CPU |

The reviewed successful paths agree with donor `cpu_ctrl.c` for the selected
configuration: frequency proc handlers, OPP-index bound conversion, log
toggle, core-bound storage, isolation-mask loop and four-vote reduction all
match. The core-control and trace-only call sites are absent in the factory
configuration. The factory boot-frequency handler has no observable
`isBooting`/`core_ctl_set_boost` behavior; donor's `isBooting` assignments are
dead after optimization when `CONFIG_MTK_CORE_CTL` is disabled. Proc allocation
failure, malformed input cleanup, all formatting details and init/exit unwind
are not closed by this pass. `sched_isolate_cpu` and `sched_unisolate_cpu` are
called by the isolation reducer; their scheduler-side effects remain a
separate dependency to audit. This bounded handler match does not establish
full CPU-control source parity or boot readiness. No source was wired into
Kbuild and no build, test, flash or device operation was performed.

## Factory scheduler CPU-isolation provider (2026-12-06)

The proc isolation reducer's scheduler dependency was exported from the same
saved read-only Ghidra project. Artifact
`early-boot/sched-isolation-pseudocode-20261206.c`, SHA-256
`6945239ffab1506d9c8658c0d1ebe28f407b9be4f648c9b4bdec053766473e70`.
Factory wrappers and bodies:

| Symbol | Address | Observed behavior |
| --- | --- | --- |
| `sched_isolate_cpu(unsigned int cpu)` | `0xffffff800828ce2c` | Rejects `cpu >= nr_cpu_ids` with `-EINVAL`; otherwise calls internal isolate body |
| `sched_unisolate_cpu(unsigned int cpu)` | `0xffffff800828ce8c` | Rejects out-of-range CPU; holds global CPU-map mutex around internal unisolate body |
| internal isolate body | `0xffffff800829c6ac` | Increments per-CPU isolation vote; on 0→1 updates isolated mask and performs scheduler/quiesce/callback work |
| internal unisolate body | `0xffffff800829c9fc` | Rejects zero vote; decrements vote; on 1→0 clears isolated mask and updates scheduling/callback state |

Static Image observations: isolate refuses to leave exactly one online,
non-isolated CPU, rejects an offline target, serializes mask changes, updates
a per-CPU vote count, runs the tracepoint callback around the transition,
invokes the stop/migration and scheduler-domain helpers on the first vote, and
emits a deferred `sched_isolate_cpu` diagnostic. The de-isolate wrappers use
`cpu_add_remove_lock` unless the explicitly unlocked API is selected; they
decrement the vote and clear the isolated bit only on the last vote, then
conditionally kick nohz balancing for an online CPU. KALLSYMS resolves the
state objects:
`__cpu_online_mask` at `0xffffff8009d731a0`, `__cpu_isolated_mask` at
`0xffffff8009d731c0`, `cpu_isolation_vote` at `0xffffff800a0e77d0`,
`sched_isolation_mutex` at `0xffffff8009dc1bb8`, and `sched_domains_mutex` at
`0xffffff8009dbf558`. `sched_isolation_mutex` is distinct from the
`cpu_add_remove_lock` observed in the wrapper bodies. The indirect function
list checked around this path is
the `__tracepoint_sched_isolate` tracepoint at `0xffffff8009f5c230`, not an
unidentified scheduler callback registry. Its event arguments follow the
factory source order `(cpu, isolated_mask, start_time, isolated_state)`.
The focused follow-up below resolves the wrapper lock, vote, stop-mask,
trace-dispatch and side-effect ordering. Complete provider/caller parity and
CPU-hotplug interactions remain open.

The Xiaomi Ruby tree contains MediaTek scheduler-extension code with related
isolation-vote, mask, callback, and load-balancing logic. This is a useful
structural cross-check only. Its `eas_plus.c` implementation is not established
as the BL8000 implementation; the active 4.19 target currently has no
`sched/extension` provider source. Do not copy it as a presumed exact source.
The similarly named local donor tree `sources/bl8000-linux-4.19` is not an
independent BL8000 reference for this subsystem: its
`kernel/sched/extension/eas_plus.c` SHA-256
`fbb31093d40bbac865abaeadc432fbc6822a28cf2dac384a8e3f4e54fa0918e7` and
`kernel/sched/core.c` SHA-256
`d2221e51366a1b98a1c502cb8b8f09baf9037d9c4200922d54022866361dd709` exactly
match the corresponding `sources/xiaomi-kernel-ruby` files. One concrete
counterexample to blindly using that source is already verified above:
factory `iso_attach_tasks` takes a fatal software-breakpoint path on a
runqueue mismatch, while the donor's `WARN_ON` continues into activation.
Factory pseudocode and KALLSYMS now confirm the critical isolation work
sequence and named state. Stock config selects `CONFIG_MTK_SCHED_EXTENSION=y`,
but the active reconstruction has neither its scheduler-extension directory
nor an `MTK_SCHED_EXTENSION` Kconfig declaration/Makefile entry. Reconstructing
and integrating this provider remains a concrete source/Kbuild closure gap for
the stock configuration. No build, test, flash or device operation was
performed.

### Isolation entry, locking, votes and side-effect order (2026-12-06)

The focused exports
`early-boot/sched-isolation-entry-pseudocode-20261206.c` (SHA-256
`9bac54ae18fecfc0ee756ca80e80580fb19c374672fb50f1fc3d1150bc0681ff`)
and the exact factory caller query
`early-boot/sched-isolation-callers-20261206.txt` (SHA-256
`372694e22aca1cfdefd86add2fbddbad00e057cb3ed11d1234acfde8d8f42c04`)
resolve the entry/synchronization chain. KALLSYMS resolutions are retained in
`early-boot/sched-isolation-symbol-resolution-20261206.txt` (SHA-256
`6c4bb8ff449fc07ab9312ac3fb62e673ae2e64b0a154823f8b31d18030311e3e`):

| Factory symbol | Entry and parameter behavior |
|---|---|
| `sched_isolate_cpu(cpu)` `0xffffff800828ce2c` | Range-checks `cpu < nr_cpu_ids`, then calls `_sched_isolate_cpu(cpu)`. It does not take the lock in the wrapper. |
| `_sched_isolate_cpu(cpu)` `0xffffff800829c6ac` | Takes `cpu_add_remove_lock` (`0xffffff8009db49a0`), performs the first/last-vote isolation transition, releases that lock before trace/log completion. |
| `sched_unisolate_cpu_unlocked(cpu)` `0xffffff800828ce5c` | Range-checks and calls `__sched_deisolate_cpu_unlocked(cpu)` without acquiring a lock; caller owns synchronization. |
| `sched_unisolate_cpu(cpu)` `0xffffff800828ce8c` | Range-checks, takes `cpu_add_remove_lock`, calls the same internal de-isolator, then unlocks. |
| `_sched_deisolate_cpu(cpu)` `0xffffff800829cc0c` | Alternate wrapper around the internal de-isolator that also takes `cpu_add_remove_lock`. |

`cpu_add_remove_lock` is the lock also used by the local 4.19 CPU-map update
helpers. It is distinct from the KALLSYMS object `sched_isolation_mutex` at
`0xffffff8009dc1bb8`; that symbol is not the lock observed in these entry
bodies. This corrects any reading that conflates the two mutex objects.

The internal isolate body first computes the count of online, not-yet-isolated
CPUs using `__sw_hweight64(online_mask & ~isolated_mask)`. It rejects the
request with `-EINVAL` when exactly one such CPU remains, then rejects an
offline target CPU. It increments `cpu_isolation_vote[cpu]`; a vote above one
skips the one-time transition. On the first vote it sets the isolated bit,
serializes the stop operation with `stop_cpus_mutex` at
`0xffffff8009dcad70`, then calls factory `__stop_cpus` at
`0xffffff800830c7c8` with a computed CPU mask, the `do_isolation_work_cpu_stop`
callback (`0xffffff800829c588` via its CFI target), and null callback data.
That worker drains pending wakeups, marks the runqueue offline, migrates tasks
with the isolation policy, marks the runqueue online again, and clears nohz
balance state. After the stop operation, Image calls `iso_calc_load_migrate`
(`0xffffff800826e100`), recalculates the nohz maximum interval, and refreshes
scheduler-domain group capacities. The stop mask is now confirmed from the
factory instructions, saved Image bytes and factory KALLSYMS: `__stop_cpus`
receives `cpumask_of(cpu)`, a pointer into `cpu_bit_bitmap` (symbol at
`0xffffff8009a08070`). The call
sequence at `0xffffff800829c7cc..c800` computes table base
`0xffffff8009a08070`; its indexed address expression selects the 64-bit entry
for `cpu` (including the `cpu >> 6` word adjustment). For supported MT6877
CPU IDs 0..7, the saved bytes at `0xffffff8009a08078..0xa0b0` are respectively
`1,2,4,8,0x10,0x20,0x40,0x80`, with adjacent words zero. An earlier ADRP at
`c7a4` is overwritten before this call; an initial export from that wrong
address yielded zeros and is not evidence. Correct raw byte export:
`early-boot/cpumask-of-cpu-stop-cpus-20261206.hex` (SHA-256
`caea5df77740e46c7aa6850c41c4c91ccc8fb779641129e2f83d1c4e1e6152b0`). The
bounded instruction listing is
`early-boot/sched-isolate-body-image-disassembly-20261206.s` (SHA-256
`affddcd3334cf90110f48f9297bbef5d86c5ed3b66b348b2ee92d66c5402d2ed`).

The de-isolator rejects a zero vote with `-EINVAL`; otherwise it decrements
the vote and only on the last vote clears the isolated bit, recalculates the
nohz interval and scheduler-domain capacities, then tests whether the CPU is
online. For an online CPU it atomically adds `NOHZ_BALANCE_KICK` to that CPU's
nohz flags and calls `smp_send_reschedule(cpu)` only if the kick bit was not
already set. Trace behavior is now instruction-checked in both bodies: each
samples `sched_clock()` only when the `sched_isolate` tracepoint is enabled;
otherwise `start_time` remains zero. After the operation/error/repeated-vote
path joins, the registered callbacks are dispatched with `(data, cpu,
isolated_mask, start_time, isolated_state)` where isolate passes state 1 and
de-isolate passes state 0. `__tracepoint_sched_isolate` is at
`0xffffff8009f5c230`. `printk_deferred` runs after callback dispatch on all
these paths. De-isolation listing:
`early-boot/sched-deisolation-body-image-disassembly-20261206.s` (SHA-256
`c72c2ec0c7db054d042e72d1a5d90df273adcc74d31c66c0ddde62b79a2bb8e8`);
isolation listing is the `sched-isolate-body-image-disassembly-20261206.s`
artifact above. The exported `sched_unisolate_cpu_unlocked` API is a
separate caller-synchronized route and must not be silently replaced by the
locking wrapper.

Factory caller xrefs show `update_isolation_cpu` calling the public isolate
and locking unisolate wrappers; the perfmgr set-isolation and set-deisolation
proc handlers are additional direct callers. CFI thunk entries are not
misreported as ordinary direct callers. Follow-up pseudocode at
`early-boot/sched-hotplug-isolation-callers-pseudocode-20261206.c` (SHA-256
`eca43f490b940eec72342eb8abba3be2f9dfe921ef10044bbd3eadb8b460bbd5`) confirms
the call-site semantics: `update_isolation_cpu` (`0xffffff8008a747f8`) folds
four kicker votes per CPU and calls the public isolate/unisolate API when the
aggregate state changes; `perfmgr_set_sched_isolation_proc_write`
(`0xffffff8008a781f4`) and `perfmgr_set_sched_deisolation_proc_write`
(`0xffffff8008a78380`) parse one CPU number and call the corresponding API.
The saved direct-reference list contains no CPU-hotplug routine among these
ordinary callers. This is bounded evidence, not proof against an indirect or
data-driven path; CPU online/offline coordination should therefore be treated
as a client-side responsibility until the wider hotplug path is checked. The
call-xref artifact is `early-boot/sched-isolation-callers-20261206.txt` (SHA-256
`372694e22aca1cfdefd86add2fbddbad00e057cb3ed11d1234acfde8d8f42c04`).
This pass closes the lock, vote,
stop-mask, trace dispatch and side-effect ordering at function level;
CPU-hotplug interactions and full scheduler-extension
source integration remain open. No source edit/build/test/device/flash action.

Follow-up helper export extends the scheduler pseudocode artifact (SHA-256
`6945239ffab1506d9c8658c0d1ebe28f407b9be4f648c9b4bdec053766473e70`). The
earlier description of this helper as a per-CPU task list was incorrect and is
superseded here: KALLSYMS identifies `0xffffff800829c960` as
`sched_update_group_capacities`. It walks the CPU's scheduler-domain chain,
calls `group_balance_cpu(sd->groups)`, then recomputes group capacity for the
target CPU and, when different, the balancing CPU. This matches the control
flow of the local Xiaomi `sched_update_group_capacities` reference and the
generic target `group_balance_cpu`/`init_sched_groups_capacity` implementation.
KALLSYMS also resolves `0xffffff800829c588` as
`do_isolation_work_cpu_stop`: its factory pseudocode calls
`sched_ttwu_pending`, `set_rq_offline`, `migrate_tasks`, `set_rq_online`, and
`nohz_balance_clear_nohz_mask`, matching the corresponding Xiaomi reference
callback's operation sequence. This is strong structural and call-target
corroboration, not proof the entire Xiaomi file is byte-identical to BL8000.
The earlier `0xffffff8008214fc0` entry is `smp_send_reschedule`, called after
the final unisolation vote when the CPU is online. Symbol extraction and
call-target mappings are retained in `early-boot/cpu-isolation-symbols-
20261206.txt`. Remaining uncertainty is concentrated in implementation/error
edge parity of the enclosing scheduler extension and its integration with the
stock config. The `__tracepoint_sched_isolate` callback list itself is
identified; it is not an unknown scheduler callback registry.

## Factory post-isolation load and capacity refresh (2026-12-06)

Read-only decompilation at
`early-boot/sched-isolation-capacity-pseudocode-20261206.c` (SHA-256
`58a9b67524e796446eb170acd675827e3310fd0108c91687b73035eed0671016`) and
`early-boot/sched-update-group-capacity-image-pseudocode-20261206.c` (SHA-256
`56e5407172ec88772ea34acdb065c325b08236d71afd79f542ef980d40b182a0`) clarifies
the post-isolation helpers:

- `iso_calc_load_migrate` at `0xffffff800826e100` calls the factory
  `calc_load_fold_active(rq, 1)` and, for a nonzero delta, adds it to
  `calc_load_tasks`. This matches the local 4.19 generic `calc_load_migrate`
  body exactly in operation; the extension wrapper itself is absent from the
  active tree.
- `update_max_interval` at `0xffffff800827382c` computes the population count
  of `cpu_online_mask & ~__cpu_isolated_mask` (factory mask is 8 CPUs), then
  stores `250 * count / 10`. `CONFIG_HZ=250` is independently present in the
  captured factory config. The donor's `CONFIG_MTK_SCHED_EXTENSION` branch
  uses `HZ * cpumask_weight(online & ~isolated) / 10`; active 4.19 currently
  uses `num_online_cpus()` and therefore does not exclude isolated CPUs.
- `sched_update_group_capacities` at `0xffffff800829c960` serializes with
  `sched_domains_mutex`, walks that CPU's domain chain, obtains
  `group_balance_cpu(sd->groups)`, then recomputes capacity for the target and
  distinct balancing CPU. Factory `iso_init_sched_groups_capacity` updates
  group weight from each span with isolated CPUs filtered; factory
  `update_group_capacity` also omits isolated CPUs from capacity aggregation.
  The Xiaomi-identical donor contains corresponding `CONFIG_MTK_SCHED_EXTENSION`
  branches in `topology.c` and `fair.c`; the active tree has neither. The
  pseudocode retains the factory's actual branches and pointer offsets for
  source reconstruction.

This closes the semantics of the load/nohz/capacity refresh chain at the
function level. It does not close the many other scheduler-placement xrefs or
the source/Kconfig/Kbuild integration.

## Factory nohz and active-balance isolation gates (2026-12-06)

The saved pseudocode
`early-boot/sched-nohz-isolation-callers-pseudocode-20261206.c` (SHA-256
`0999936b6463a5552fb6dfdebb9265d43d55b876e7eb288f433e5923ea384617`) confirms
the following factory branches:

- `active_load_balance_cpu_stop` (`0xffffff8008273474`) rejects inactive,
  offline or isolated source/target CPUs before attempting to detach and push
  a task.
- `nohz_balance_enter_idle` (`0xffffff80082739dc`) does not add an isolated
  CPU to the nohz idle-balancing path.
- `trigger_load_balance` (`0xffffff8008273b60`) returns immediately for an
  isolated runqueue CPU.
- `_nohz_idle_balance` (`0xffffff8008282c7c`) skips isolated entries while
  walking `nohz.idle_cpus_mask`.

These gates match the corresponding `CONFIG_MTK_SCHED_EXTENSION` branches in
the local `fair.c` candidate. The `sources/bl8000-linux-4.19` and Xiaomi Ruby
`fair.c` files are byte-identical (SHA-256
`e6a101881c04f84dbc89283fc0fba3e8708dd239cfdd7b782b244485c4f925d9`), so this
is architecture evidence, not independent factory provenance. The active
reconstruction's generic `fair.c` has no such isolation branches. This closes
these four callsites only; the remaining mask xrefs still require individual
factory review.

## Factory wakeup, exec and affinity-query callers (2026-12-06)

Read-only exports in
`early-boot/sched-wakeup-isolation-callers-pseudocode-20261206.c` (SHA-256
`0039f2f53d3872a69f2ba1aceb04cc73791a31b8b8a4275c838bd6c9e3f0af07`) close
four more direct mask users:

- `scheduler_ipi` (`0xffffff800826794c`) raises the local idle-balance softirq
  for nohz kicks only when the current CPU is not isolated.
- `wake_up_new_task` (`0xffffff80082681f8`) validates the selected CPU against
  task affinity and active/online eligibility; an isolated target follows the
  factory `select_fallback_rq` policy, with kernel-thread policy passed through.
- `sched_exec` (`0xffffff8008268c9c`) queues execution migration only when its
  selected destination is active and unisolated.
- `sched_getaffinity` (`0xffffff800826c900`) returns the intersection of
  `p->cpus_allowed`, `cpu_active_mask` and the complement of
  `__cpu_isolated_mask`.

The fourth item is a material mismatch with both active generic 4.19 and the
Xiaomi-identical donor: their `sched_getaffinity` returns only
`p->cpus_allowed & cpu_active_mask`. Preserve the additional isolated-mask
filter from Image when rebuilding this path. The other three behaviors align
with the donor's conditional extension logic at the reviewed policy level.
This closes these four functions, not all scheduler wakeup/affinity callers.
Applied the recovered `sched_getaffinity` delta to the active reconstruction:
`include/linux/cpumask.h` now declares the isolation mask under
`CONFIG_MTK_SCHED_EXTENSION`, and `kernel/sched/core.c` applies
`cpumask_andnot(mask, mask, cpu_isolated_mask)` under the same guard. This
matches the factory result mask without changing the generic non-extension
path. It is an isolated source edit; no build or test was run, and the mask
provider/Kconfig/Kbuild dependency is still open.

Also applied the independently closed `update_max_interval` delta in active
`kernel/sched/fair.c`: under `CONFIG_MTK_SCHED_EXTENSION`, it counts
`cpu_online_mask & ~cpu_isolated_mask` and computes `HZ * weight / 10`, matching
factory `0xffffff800827382c`. The generic no-extension branch is unchanged.
The provider/Kconfig/Kbuild dependency remains open; no build/test was run.

## Fair/RT class and EAS candidate pass (2026-12-06)

Factory pseudocode for seven remaining high-impact direct mask users is saved
in `early-boot/sched-class-isolation-callers-pseudocode-20261206.c` (SHA-256
`69cdeca6dfe8e9487f8a1176071bde8b73d22e32dca03324f7e28cebc118ee36`):

| Factory procedure | Address | Source-side comparison | Audit state |
|---|---:|---|---|
| `pick_next_task_fair` | `0xffffff800827b45c` | `kernel/sched/fair.c` task-pick path | Direct isolated-mask branch recovered; its full side-effect and retry meaning still needs control-flow closure. |
| `___select_idle_sibling` | `0xffffff800827d9e4` | `fair.c` idle core/CPU/SMT candidate helpers | Factory checks isolated candidate CPUs; donor has corresponding filters in idle-group/candidate helpers. Exact target ordering remains open. |
| `pick_next_task_rt` | `0xffffff8008284788` | `kernel/sched/rt.c` `need_pull_rt_task` | Factory suppresses RT pull on an isolated rq; donor has the same gate in `need_pull_rt_task`. |
| `select_task_rq_rt` | `0xffffff8008284af8` | `rt.c` RT wake selection | Factory checks isolation before lowest-rq selection and filters an isolated selected target; donor has analogous branches for wake/fork and isolated source CPUs. Full flag/priority parity remains open. |
| `find_lowest_rq` | `0xffffff8008285c20` | `rt.c` lowest-priority/performance-domain search | Factory filters isolated candidates across its ordered searches; donor also filters candidate CPUs, with order depending on `CONFIG_MTK_SCHED_INTEROP`. Exact factory ordering is not closed. |
| `select_task_prefer_cpu` | `0xffffff800829b074` | `kernel/sched/extension/eas_plus.c` | Factory filters isolated preferred/fallback CPUs; donor contains related filters. Full capacity and fallback parity remains open. |
| `aggressive_idle_pull` | `0xffffff800829b540` | `eas_plus.c` idle-pull search | Factory filters isolated source/target candidates in several branches; donor has matching broad policy. Detailed thresholds and branch ordering remain open. |

Captured stock config enables `CONFIG_MTK_SCHED_INTEROP` and
`CONFIG_MTK_SCHED_CPU_PREFER`; those donor paths are relevant to comparison,
but their presence does not establish exact BL8000 provenance. The local donor
`rt.c`, `fair.c` and `eas_plus.c` match Xiaomi Ruby byte-for-byte, so only
Image-derived branches are accepted as target behavior. This pass closes the
RT-pull suppression gate and maps the remaining candidate families; several
of these high-complexity paths still require instruction-level control-flow
closure before source reconstruction is considered complete.

## Factory isolated-mask integration surface (2026-12-06)

Ghidra's saved analysis has 31 unique code-function entries with direct
references to factory `__cpu_isolated_mask` at `0xffffff8009d731c0`. The
caller index (KALLSYMS-resolved function names) is
`early-boot/cpu-isolation-xref-function-index-20261206.txt`, SHA-256
`04dec8f928de6be2e67fd02f020584e51341ef11e8598140657aa028a5ad92d2`; raw
Ghidra references are in `early-boot/cpu-isolation-xrefs-20261206.txt`, SHA-256
`b4816c75a023b91fb7e41969a8deb0f8775599705457957fbc1d38d368e93a18`.
The xref set spans `try_to_wake_up`, `__set_cpus_allowed_ptr`, wake/exec and
affinity paths, `migrate_tasks`/fallback selection, fair and RT placement,
idle-pull and load balancing, scheduler-domain capacity, nohz interval and
idle balancing, the isolation provider itself, PPM and FPSGO consumers, and a
perfmgr isolation proc show. This proves factory isolation is integrated
through scheduler placement/balancing and vendor consumers, not just exposed by
a public API.

The local Xiaomi reference spreads related policy across `kernel/sched/core.c`,
`fair.c`, `topology.c`, `kernel/cpu.c`, and `kernel/sched/extension/eas_plus.c`.
The active 4.19 tree currently defines none of the isolated-mask integration
(the only `__cpu_isolated_mask` mention is the perfmgr extern declaration); its
stock scheduler/CPU sources therefore lack source corresponding to confirmed
factory callsites. KALLSYMS direct-xref coverage is incomplete for
`cpu_isolation_vote` and tracepoint base addresses (zero direct xrefs in this
Ghidra query), so that result is not interpreted as absence. Next reconstruction
work must recover each caller's isolated-mask branch from the factory Image,
then compare against the matching 4.19 donor logic; do not copy all Xiaomi
5.4-era scheduler patches without that caller-by-caller comparison. No build,
test, flash or device operation was performed.

## Factory task-placement caller recovery (2026-12-06)

Exported focused factory pseudocode for the major isolated-mask callers to
`early-boot/cpu-isolated-mask-callers-pseudocode-20261206.c`, SHA-256
`0fdf1496ee2841e74463a145b0bc51ab5ebeb3aa10d3138c11e47374cf0cee0b`.
Factory KALLSYMS/callers identify `try_to_wake_up` at
`0xffffff8008264370`, `__set_cpus_allowed_ptr` at `0xffffff8008266904`,
`sched_setaffinity` at `0xffffff800826c578`, `migrate_tasks` at
`0xffffff800826d3cc`, and `select_fallback_rq` at `0xffffff800826d83c`.

- `select_fallback_rq(cpu, task, allow_isolated)` searches valid/allowed
  non-isolated CPUs first. It retains an isolated candidate only when the
  third argument permits one, and has later cpuset/possible-mask fallback
  states. This matches the control flow in the Xiaomi reference; the active
  4.19 generic implementation has only a two-argument function and no
  isolation handling.
- `migrate_tasks(rq, rq_flags, migrate_pinned_tasks)` consults online and
  isolated masks. For isolation (`migrate_pinned_tasks == false`), pinned
  kernel threads with no eligible online, non-isolated CPU are temporarily
  detached and reattached to the source runqueue; other tasks migrate through
  `select_fallback_rq(..., false)`. Factory calls the isolation callback with
  `false`. Xiaomi's corresponding 5.4 code has the same operation sequence;
  active 4.19 still has a two-argument static `migrate_tasks` without this
  behavior.
- Factory `sched_setaffinity` constructs an eligible unisolated mask and
  rejects an empty active-CPU intersection before calling the affinity setter.
  The active 4.19 source does not do this.
- Factory `try_to_wake_up` contains inlined selection logic that avoids an
  isolated destination when a valid non-isolated allowed CPU exists, with a
  special path for kernel-thread policy.

Instruction-level review closes the apparent `__set_cpus_allowed_ptr`
control-flow discrepancy. At Image `0xffffff80082669e4`, `tst w8,#0x200000`
tests `PF_KTHREAD` and `csel` selects the valid-CPU mask accordingly. At
`0x82669ec`, `tbz w8,#0x1a` skips the rejection
when `PF_NO_SETAFFINITY` is clear; when it is set, `tbnz w23,#0` rejects only
if the third argument (`check`) is true, branching to `0x8266b98`, which sets
the return value to `-EINVAL`. Thus the factory implements the same
`if (check && (p->flags & PF_NO_SETAFFINITY)) return -EINVAL` race guard found
in both the local 4.19 baseline and Xiaomi comparison source. The earlier
decompiler-based uncertainty is superseded; no mismatch is established here.
The saved bounded disassembly is
`early-boot/cpu-set-affinity-image-disassembly-20261206.s`, SHA-256
`3aa71f9fdf1dd7424a45f50f37c4836ef1b47761dfe7ffeaae8f02ef4fcedaa0`; callers
show only `sched_setaffinity` passes `check=1`.

This closes only the flag/check return-path question. Factory isolated-mask
selection and migration behavior remain absent from the active 4.19 scheduler,
and the full caller inventory still requires coordinated reconstruction;
do not copy the Xiaomi 5.4 function as exact 4.19 source. No build, test, flash
or device operation was performed.

### Factory `sched_setaffinity` isolated-mask path (2026-12-06)

The saved Image pseudocode at `0xffffff800826c578` shows the user affinity
route in more detail. It obtains the task and cpuset-allowed mask, intersects
the requested mask with that cpuset, then computes eligible destinations from
`cpu_active_mask & requested & ~__cpu_isolated_mask`. If no active unisolated
CPU remains it returns `-EINVAL` without applying the affinity. Otherwise it
calls `__set_cpus_allowed_ptr(..., check=1)`. After success it rereads the
cpuset mask; if a concurrent cpuset change invalidated part of the accepted
mask, it replaces the candidate with the refreshed cpuset mask, reapplies the
isolated/active filter, and retries. The instruction-level follow-up above
confirms the setter's `check=1` race guard independently.

This establishes a concrete factory behavior gap: the active reconstructed
4.19 `sched_setaffinity()` has no `CONFIG_MTK_SCHED_EXTENSION` filtering or
retry label; Xiaomi Ruby's 5.4 source contains a structurally matching
extension path but remains comparison evidence only. Exact line-by-line source
recovery still needs the relevant Image helpers and race/error edges; this
function-level result is not yet a complete scheduler restoration. The
pseudocode and bounded disassembly are retained as
`early-boot/cpu-isolated-mask-callers-pseudocode-20261206.c` (SHA-256
`0fdf1496ee2841e74463a145b0bc51ab5ebeb3aa10d3138c11e47374cf0cee0b`) and
`early-boot/cpu-set-affinity-image-disassembly-20261206.s` (SHA-256
`3aa71f9fdf1dd7424a45f50f37c4836ef1b47761dfe7ffeaae8f02ef4fcedaa0`).
No source was edited, and no build, test, flash or device operation was
performed.

### Factory `__set_cpus_allowed_ptr` isolation policy (2026-12-06)

The same pseudocode supports a bounded reconstruction of destination choice.
It first chooses the valid mask from task policy (`cpu_online_mask` for
`PF_KTHREAD`, otherwise `cpu_active_mask`), and validates that the requested
mask intersects that valid mask. The preferred destination is then selected
from `requested & valid & ~isolated`. If that set is empty, the observed
fallback differs by task class: kernel threads retry with `requested & valid`
(permitting an isolated CPU); other tasks retry with `valid & ~isolated`
(permitting a destination outside the requested mask so isolation can evict
the task). If the selected set remains empty, the function returns `-EINVAL`.
The current CPU is accepted as-is only when it is requested and not isolated;
otherwise normal migration handling is reached.

These branches correspond closely to the conditional `CONFIG_MTK_SCHED_EXTENSION`
block in Xiaomi Ruby's `__set_cpus_allowed_ptr`, including its kthread versus
non-kthread fallback. This is architectural corroboration, not proof of
identical code generation or a replacement for recovering the missing 4.19
source. The active 4.19 reconstruction has only the generic validity check and
current-CPU fast path, so this extension remains a confirmed source gap. Task
migration/error-unwind parity and type/helper mapping remain open.

Follow-up call-site export resolves who supplies argument 3 to the factory
`__set_cpus_allowed_ptr` entry. `set_cpus_allowed_ptr`, `housekeeping_affine`,
`kicker_cpu_bind`, `wk_cpu_callback_online`, and `sched_init_smp` pass 0;
`sched_setaffinity` passes 1. `migrate_tasks` is called by
`sched_cpu_dying` and `do_isolation_work_cpu_stop`; its isolation callback
passes the pinned-thread policy value 0. `select_fallback_rq` is reached from
`try_to_wake_up`, `wake_up_new_task`, and `migrate_tasks`, with the latter
passing allow-isolated 0. Caller pseudocode is
`early-boot/cpu-isolated-mask-callers-followup-pseudocode-20261206.c`, SHA-256
`c0ec071c9d0e154019754a9cb19bac7666665586dfca4c92023b5b3b89b0173d`; exact
Ghidra call references are
`early-boot/cpu-isolated-mask-callers-xrefs-20261206.txt`, SHA-256
`2fa969948d77d874327992698ef94ee556d2966dc0427705f39e0ed11849eabc`.
Callsite export establishes that only `sched_setaffinity` passes `check=1`;
all listed helper callers pass 0. The instruction-level closure above confirms
the factory and 4.19 donor return/error behavior match.

### Factory `try_to_wake_up` isolated-destination gate (2026-12-06)

Factory pseudocode for `try_to_wake_up` at `0xffffff8008264370` has a vendor
placement gate after the scheduler-class CPU selector. For tasks with multiple
allowed CPUs it calls the scheduler-class selector; single-CPU tasks use the
first allowed CPU. It then verifies that the result is in the task's allowed
mask and the applicable valid mask. Kernel threads with one allowed CPU use
the online mask; other tasks use the active mask. A selected isolated CPU
causes `select_fallback_rq(previous_cpu, task, allow_isolated)` to run when the
task has a usable unisolated alternative. The argument is the task's
`PF_KTHREAD` bit, so a kernel thread may fall back to an isolated CPU when no
preferred alternative is available, while ordinary tasks request a
non-isolated fallback. If selection changes the CPU, the wake flags record
migration before the task is placed on its destination runqueue.

The active reconstruction's `try_to_wake_up()` performs the generic
`select_task_rq()` then migrates directly; it has no explicit isolated-mask
validation or isolated-aware fallback. Xiaomi's 5.4 flow also has a scheduler
class selector and a sibling-count hint, so its function signature and hints
are not transplantable; compare only the placement policy. Factory local
mask/global references in the decompilation still need exact type/name
resolution, and the rest of the 31 direct isolated-mask callers is open. This
confirms another required scheduler source gap, not a standalone boot blocker
finding. Evidence remains in
`early-boot/cpu-isolated-mask-callers-pseudocode-20261206.c` (SHA-256
`0fdf1496ee2841e74463a145b0bc51ab5ebeb3aa10d3138c11e47374cf0cee0b`). No
source edit/build/test/device/flash action.

### Factory `select_fallback_rq` destination policy (2026-12-06)

Image symbol `select_fallback_rq` is at `0xffffff800826d83c`; its third
argument is `allow_isolated`. The saved pseudocode and three discontiguous
instruction ranges show two passes before the legacy cpuset/possible fallback:

1. Scan the factory online mask and return the first task-allowed CPU that is
   also active and not isolated. This pass is global; it does not use
   `cpu_to_node()` / `cpumask_of_node()`.
2. Scan the task's allowed mask. Validity is active-mask membership, except a
   single-CPU kernel thread can use online-mask membership. Return the first
   valid unisolated CPU. Remember an isolated valid CPU only when
   `allow_isolated` is true; use that candidate only if no unisolated choice
   exists.
3. If neither pass finds a destination, continue into a switch/jump-table
   path. Its cases are now resolved from the table bytes and branch-target
   instructions below.

This establishes a finer comparison than the prior high-level resemblance.
Xiaomi Ruby implements the isolated-candidate rule and the same two broad
fallback classes, but its first pass prefers an active unisolated CPU on the
source CPU's NUMA node. Factory Image instead scans its online mask globally
for active, unisolated, task-allowed CPUs. That ordering difference is
factory-authoritative and must not be overwritten with Xiaomi's locality
preference. The active 4.19 generic implementation also searches the source
node first, then allowed active CPUs, but never filters isolated CPUs or
retains an `allow_isolated` candidate; it has only the two-argument API.

Evidence: pseudocode in
`early-boot/cpu-isolated-mask-callers-pseudocode-20261206.c` (SHA-256
`0fdf1496ee2841e74463a145b0c51ab5ebeb3aa10d3138c11e47374cf0cee0b`); exact
bounded listings `early-boot/select-fallback-rq-image-disassembly-20261206.s`
(`f3dad88e1287756d36a7c94fbdf250c5057d54d4ee91302af6b1cb1ac9ee761c`),
`early-boot/select-fallback-rq-image-disassembly-block2-20261206.s`
(`89af896776327c72fc6cf0b6360f15375199ad03e584850f3ed75211dfab08c9`), and
`early-boot/select-fallback-rq-image-disassembly-block3-20261206.s`
(`fd26b851758e9ac048b331d6e47d10ca75303c553f87b6e0442d1febead7e76e`). No
source edit/build/test/device/flash action.

### `select_fallback_rq` switch and jump-table closure (2026-12-06)

Read-only exports from the saved Ghidra program resolve the previously open
fallback switch. At `0xffffff800826d9f8`, `adr x9` supplies the relative target
base `0xffffff800826d934`; `ldrb w10,[x19,x8]` indexes four byte offsets at
`0xffffff8009a0cd0c`. The exact bytes are `35 39 00 59`, so the dispatches are:

| State | Offset | Target | Recovered operation |
|---|---:|---:|---|
| 0 (`cpuset`) | `0x35` | `0xffffff800826da08` | Call `cpuset_cpus_allowed_fallback(p)` at `0xffffff8008309410`; set state 1 and rescan. |
| 1 (`possible`) | `0x39` | `0xffffff800826da1c` | Call `do_set_cpus_allowed(p, cpu_possible_mask)` at `0xffffff80082663e8`; mask is `__cpu_possible_mask` at `0xffffff8009d731b0`; set state 2 and rescan. |
| 2 (`fail`) | `0x00` | `0xffffff800826d934` | Set state 3 and `allow_isolated=1`; repeat CPU selection, now permitting an isolated candidate if no unisolated destination exists. |
| 3 (`bug`) | `0x59` | `0xffffff800826da98` | `brk #0x800`, the terminal BUG path. |

This closes the Image switch: cpuset fallback → possible-mask widening →
isolated-CPU retry → BUG if no CPU can be selected. The stage ordering agrees
with the Xiaomi extension's state machine, but Image also confirms the global
online/active/unisolated first pass described above; retain that Image-specific
ordering. After a successful destination is found beyond the cpuset stage,
the Image checks `p->mm`, calls `___ratelimit` at `0xffffff80092315ac` with
`printk_ratelimit_state` at `0xffffff8009dc2830`, then emits the deferred
affinity warning through `printk_deferred` at
`0xffffff80082aa5ac`. These symbol identities are from the factory KALLSYMS,
not inferred from names alone.

The saved-byte artifacts are
`early-boot/select-fallback-rq-jumptable-bytes-20261206.txt` (SHA-256
`848f28a0e85b64cc439d51a19f196bd2dcf421bad1348bb2495acb89dee77048`),
`early-boot/select-fallback-rq-routes-memory-20261206.txt` (SHA-256
`81a49727e465ccb6fdc0517770fa9ebf7febb07ec5ed144bf1666551823726ac`), and
`early-boot/select-fallback-rq-terminal-memory-20261206.txt` (SHA-256
`fa5cebfb4542c8b2a60ef770ddb672ee034ab2ad17d3fdfb7cbe547acedfb688`).
Factory KALLSYMS confirms `cpuset_cpus_allowed_fallback`, `do_set_cpus_allowed`,
`__cpu_possible_mask`, `___ratelimit`, `printk_ratelimit_state`, and
`printk_deferred`. The scheduler integration is still missing from the
reconstruction; this closes only the fallback function's control flow. No
source edit/build/test/device/flash action.

### Isolation migration helper recovery (2026-12-06)

KALLSYMS resolves the two factory helpers used by `migrate_tasks`:

- `iso_detach_one_task` at `0xffffff800829c454`, called as
  `(task, source_rq, &temporary_list)`. It writes value 2 to task offset
  `+0x70` (the task runqueue-state field, corresponding to
  `TASK_ON_RQ_MIGRATING`), calls `deactivate_task(source_rq, task, 0)` at
  `0xffffff8008265908`, then adds the list node at task offset `+0xf0` to the
  temporary list after the list-add validity check.
- `iso_attach_tasks` at `0xffffff800829c4bc`, called as
  `(&temporary_list, source_rq)`. It removes and reinitializes each task's list
  node, verifies that the task still belongs to the source runqueue, then calls
  `activate_task(source_rq, task, 0)` at `0xffffff800826560c` and writes value
  1 to task offset `+0x70` (`TASK_ON_RQ_QUEUED`). A runqueue mismatch exits the
  loop into the factory software-breakpoint/BUG path at `0xffffff800829c56c`.

The named lifecycle matches Xiaomi Ruby's extension helpers, which identify
the node as `p->se.group_node`; factory Image proves the node offset `+0xf0`,
but its exact C field name still requires 4.19 layout recovery. There is also
an observable error-policy difference: Xiaomi uses `WARN_ON(task_rq(p) != rq)`
and then continues attaching; the factory pseudocode branches to a fatal
breakpoint on the same mismatch. That is not equivalent and must be preserved
from Image, not copied from Xiaomi.

During `migrate_tasks`, the detach condition is gated by
`migrate_pinned_tasks == false`, `PF_KTHREAD`, and no intersection between the
task affinity and `cpu_online_mask & ~__cpu_isolated_mask`. All other queued
tasks use `select_fallback_rq(source_cpu, task, false)`. At loop end the
temporary list is reattached if at least one pinned kthread was deferred. The
normal CPU-hotplug caller uses the true policy; the isolation worker passes
false. The active 4.19 candidate has only the generic two-argument migration
routine and lacks this detached-task lifecycle.

Helper pseudocode: `early-boot/cpu-isolation-migration-helper-pseudocode-20261206.c`,
SHA-256 `c8129e371c685c52f6fc35e1a83b7e1008861183bfb0f505ec69dd4236468a88`.
Main migration pseudocode remains
`early-boot/cpu-isolated-mask-callers-pseudocode-20261206.c`, SHA-256
`0fdf1496ee2841e74463a145b0bc51ab5ebeb3aa10d3138c11e47374cf0cee0b`. This
closes the named helper operations and exposes the Xiaomi `WARN_ON` mismatch;
the full scheduler/runqueue migration parity and 4.19 field-layout recovery
remain open. No source edit/build/test/device/flash action.

## Scheduler-group capacity layout and update recovery (2026-12-06)

Factory `update_group_capacity` at `0xffffff8008273180` directly establishes
the `sched_group_capacity` field offsets: `capacity` `+0x08`, `min_capacity`
`+0x10`, `max_capacity` `+0x18`, and `next_update` `+0x20` (the reference
count occupies `+0x00`). The decompilation is retained in
`early-boot/sched-update-group-capacity-image-pseudocode-20261206.c`,
SHA-256 `56e5407172ec88772ea34acdb065c325b08236d71afd79f542ef980d40b182a0`.
The active reconstruction omitted `max_capacity`, placing `next_update` at
`+0x18`; it now includes the missing field, matching the binary-proven layout.

The active `fair.c` updater now initializes the singleton group's max to its
computed capacity and aggregates `max_capacity` through child groups. It also
applies the Image-confirmed isolated-CPU capacity exclusion in overlap and
non-overlap domains under `CONFIG_MTK_SCHED_EXTENSION`. The overlap path
continues to derive min/max from accumulated capacity, as shown by the Image
pseudocode; the non-overlap path aggregates child `min_capacity` and
`max_capacity`, while only adding child capacity when its representative CPU
is not isolated. Xiaomi-identical donor code was used to locate candidate
source structure, not as evidence where Image pseudocode decides behavior.
The tree has not been built; initialization/caller closure and broader struct
layout effects remain open. No build/test/device/flash action.

### Singleton-domain CPU capacity branch (2026-12-06)

Re-exported the saved project read-only using
`analyzeHeadless ... -readOnly -noanalysis -postScript ExportDecompilation.java`
for `0xffffff8008273180`; its SHA-256 exactly matches the retained pseudocode
above. This avoids the new REA MCP import that exceeded the client deadline.
The no-child branch computes
`arch_scale_cpu_capacity * arch_scale_max_freq_capacity >> 10`, then updates a
locked three-field max-capacity record: lock at record `+0`, value `+8`, CPU
`+0x10`. It replaces the value when the new capacity is greater, or when the
CPU being updated owned the previous maximum. It then derives runqueue
capacity from the max-frequency-scaled value, subtracting RT/DL/IRQ usage and
clamping zero to one before storing group `capacity/min/max`.

The helper called at `0xffffff800828567c` has parameter `(int cpu)`, body
`[0xffffff800828567c, 0xffffff80082856b7]`, and returns whether an integer at
the CPU-indexed object `DAT_ffffff8009d48600 + cpu_offset + 0x68c` is nonzero.
Its complete pseudocode is retained in
`early-boot/sched-capacity-active-helper-image-pseudocode-20261206.c`, SHA-256
`e4137df158303bd0e880bab26249bb89f586de071e35d21a10fb070032e6d5a6`. In the
caller this boolean, plus a separate CPU-indexed integer at
`DAT_ffffff8009d48c50`, controls whether one usage term is zeroed. The exact
field names/global owners are not yet established. Xiaomi donor suggests an
RT-throttle interpretation, but this remains a hypothesis until these
addresses are tied to Image symbols/other callsites.

Active reconstruction still uses generic `scale_rt_capacity(sd, cpu)`, a
scalar `root_domain.max_cpu_capacity`, and a topology-time max loop. Therefore
the `max_capacity` group-field fix does not close singleton capacity parity.
The `max_cpu_capacity` layout, max-frequency-scale provider, RT/DL/IRQ usage
policy, and topology initialization must be recovered as one connected
source change before declaring this branch complete. No build/test/device/
flash action.

### Frequency-capacity scale provider and cpufreq policy hook (2026-12-06)

Factory KALLSYMS resolves the helper previously tentatively called an RT
predicate: `0xffffff800828567c` is `is_rt_throttle(int cpu)`. The KALLSYMS
pass also resolves `init_max_cpu_capacity` at `0xffffff800827316c`,
`arch_set_freq_scale` at `0xffffff80088b18ec`,
`arch_set_max_freq_scale` at `0xffffff80088b1a88`,
`topology_set_cpu_scale` at `0xffffff80088b1c00`,
`topology_normalize_cpu_scale` at `0xffffff80088b1ce0`,
`upower_get_core_tbl` at `0xffffff80088f4274`, and
`mt_cpufreq_get_cpu_freq` at `0xffffff80088f9224`. The scale data symbols are
`freq_scale` `0xffffff8009d47000`, `max_freq_scale` `...d47008`,
`max_cpu_freq` `...d47010`, and `cpu_scale` `...d47018`. Full symbol extract:
`early-boot/sched-capacity-support-symbols-20261206.txt`, SHA-256
`3d35615ea61e28f3e69ceff0b25189eb88b531ac1b08f4526a2c396386a612e6`.

Read-only Ghidra export confirms `init_max_cpu_capacity` initializes lock at
`+0`, value at `+8` to zero, and owner CPU at `+0x10` to -1. The nonlinear
frequency path maps current/max policy frequencies through the MTK OPP
capacity rows, stores `freq_scale` and raw `max_cpu_freq`, then maps the
policy maximum against the hardware maximum into `max_freq_scale`. The
linear fallback stores the raw frequency ratio. `cpufreq_set_policy`
(`0xffffff8008e25de4`) directly calls `arch_set_max_freq_scale` at
`0xffffff8008e25fa0`, after storing policy limits and emitting the frequency
limits trace. `CONFIG_NONLINEAR_FREQ_CTL` is enabled in the exact factory
autoconf.

Applied this bounded chain to active reconstruction: added `max_freq_scale`
getter and ARM64 scheduler mapping; added the OPP-table nonlinear branch and
linear fallback in `drivers/base/arch_topology.c`; restored the weak cpufreq
hook plus policy-change call; and added the Kconfig/defconfig option. The
Image-derived function pseudocode is
`early-boot/sched-capacity-support-image-pseudocode-20261206.c`, SHA-256
`74cbd8cfa96a45f5bef9d012104a1bf452a9979c8f7e75250bcc9fca09548e19`. Policy
caller pseudocode is
`early-boot/cpufreq-set-policy-scale-image-pseudocode-20261206.c`, SHA-256
`04e39061118b2ab175a73a445c129114fb391b35d1c194c67e5de7e156c626a1`.

The active singleton `update_cpu_capacity` and `root_domain` still needed the
factory `max_cpu_capacity` lock/value/CPU update and max-frequency scaling;
this was the next required scheduler-source gap at the time of this note.

### Root-domain max-capacity initialization and source delta (2026-12-06)

Read-only Ghidra xrefs to `init_max_cpu_capacity` at
`0xffffff800827316c` resolve two callers: `0xffffff800828dce0` initializes
the default root domain, and `0xffffff800828dfe8` initializes an allocated
root domain. The latter allocates `0x740` bytes for the root-domain object
from its slab cache and calls `init_max_cpu_capacity(piVar9 + 0x1c4)`;
because `piVar9` is an `int *`, that is byte offset `+0x710`. This directly
anchors the field to the root-domain object (not merely a donor layout).
The initializer zeros the lock, value at `+8`, and CPU at `+0x10`, with CPU
set to `-1`. Caller pseudocode is
`early-boot/max-cpu-capacity-init-callers-image-pseudocode-20261206.c`,
SHA-256 `cd6e1f336fd45aba36aabafbe388cf792f933ab3a22ec87cb64ded954e228f1c`.
The xref dump and function-index entry are retained alongside the other
scheduler evidence.

The active source now has a `{raw_spinlock_t lock; unsigned long val; int cpu;}`
record, initializes it in `init_rootdomain`, stores frequency-scaled maximum
capacity under the lock in `update_cpu_capacity`, passes that value into RT/DL/
IRQ scaling, and reads `.val` in `wake_cap`; it removes the upstream raw-capacity
topology-time maximum loop. The Image directly confirms the record layout,
frequency scale multiplication, lock/update behavior and scheduler-capacity
flow.

**Root-domain member offset is now reconciled.** Factory constructor calls
`cpudl_init` on root-domain `+0x58` and `cpupri_init` on `+0xa8`. The latter's
Image pseudocode iterates `0x660` bytes in `0x10`-byte records and stores its
`cpu_to_pri` pointer at `+0x660`, making `struct cpupri` size `0x668`. Thus it
ends at `+0x710`, exactly where the factory calls `init_max_cpu_capacity`.
These offsets match the active root-domain field sequence when
`HAVE_RT_PUSH_IPI` is enabled (factory config has both `CONFIG_IRQ_WORK` and
`CONFIG_SMP`) and the local 4.19 `cpupri` definitions (`102` vectors, each 16
bytes, followed by one pointer). Constructor allocates `0x740` bytes from the
cache, consistent with the final structure plus allocator alignment. Root
domain member position is therefore supported by independent constructor and
type-layout evidence, not merely the donor tree.

The RT-throttle branch is now mapped to the per-CPU runqueue address chain.
Factory KALLSYMS resolves `runqueues` at `0xffffff8009d48380`; the helper's
Image base `0xffffff8009d48600` is `runqueues + 0x280`, then raw instructions
load a word at `+0x68c`, for absolute `runqueues + 0x90c`. The helper returns
1 iff that loaded word is nonzero. Its raw listing SHA-256 is
`7236a4bff5382ff55becf57588544cd39c55968d42d0d03b4706778911eaf6fb`.
Factory config has SMP/IRQ_WORK, no `CONFIG_RT_GROUP_SCHED`, and enables
`CONFIG_UCLAMP_TASK`. A comparative DWARF build puts `rq.rt` at `+0x280` and
`rt_rq.rt_throttled` at `+0x68c`, matching the Image address arithmetic, but
the active reconstruction omits uclamp and therefore has not yet recovered
the complete factory `rq` layout. Treat the donor DWARF as structural support,
not factory proof. Uclamp source/layout gap and exact Image evidence are
tracked in `early-boot/uclamp-source-recovery-review-20261206.md`. The active
`CONFIG_MTK_SCHED_INTEROP` Kconfig/defconfig switch and helper implementation
are present; full callsite/source parity and the broader boot audit remain
open. No build/test/device/flash action.

### `is_rt_throttle` direct caller closure (2026-12-06)

Read-only Ghidra xrefs resolve nine call instructions across six Image
procedures:

| Caller | Call instruction(s) | Active reconstruction status |
|---|---|---|
| `update_group_capacity` (`0xffffff8008273180`) | `0xffffff8008273300` | Capacity branch reconstructed above. |
| `load_balance` (`0xffffff80082811bc`) | `0xffffff8008281668`, `0xffffff80082821b0` | Function exists; factory policy branches not fully source-reconciled. |
| `check_for_migration` (`0xffffff8008274384`) | `0xffffff8008274f2c`, `0xffffff8008275390` | No function with this name in active generic tree. |
| `___select_idle_sibling` (`0xffffff800827d9e4`) | `0xffffff800827dc84` | Function exists; placement policy still incomplete. |
| `find_best_idle_cpu` (`0xffffff8008272f7c`) | `0xffffff80082730dc` | Factory-specific helper absent in active tree. |
| `select_task_rq_fair` (`0xffffff8008275a78`) | `0xffffff8008276454`, `0xffffff80082767e4` | Function exists; these target branches are absent from active source. |

Raw xrefs are `early-boot/is-rt-throttle-xrefs-20261206.txt`, SHA-256
`df372b6f37244ed220ef40acd424997ec2bc4cdb1ac244d93d4eb00011bac8d6`. Caller
KALLSYMS resolution is retained in `is-rt-throttle-caller-symbols-20261206.txt`;
the two callsites lacking Ghidra function boundaries were independently
resolved to `select_task_rq_fair` by nearest exact KALLSYMS entry. Per-address
inspectors are `is-rt-throttle-caller-8276454-20261206.txt` and
`is-rt-throttle-caller-82767e4-20261206.txt`. This shows the helper is not
limited to capacity scaling: restoring its definition alone does not restore
its factory scheduling behavior. The broad placement-callsite reconstruction
is still open.

The cpufreq-scale caller export, including its metadata header, has the
SHA-256 recorded above.
