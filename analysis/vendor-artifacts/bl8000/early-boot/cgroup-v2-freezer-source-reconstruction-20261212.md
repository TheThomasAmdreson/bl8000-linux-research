# BL8000 cgroup v2 freezer source reconstruction — 2026-12-12

## Scope and evidence

This update restores the source paths missing from the active Linux 4.19.191
reconstruction tree. It is a static source reconstruction, not a build or
runtime validation.

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

The saved read-only exports used here are `cgroup-v2-freezer-interface-exports-20261212.txt`,
`cgroup-v2-freezer-core-exports-20261212.txt`,
`cgroup-freezer-counter-exit-exports-20261212.txt`,
`cgroup-freezer-migrate-continuation-exports-20261212.txt`, and
`cgroup-freezer-task-integration-callers-20261212.txt`. Their Ghidra/KALLSYMS
addresses are cross-referenced in `image-export-index.json` and the focused
reviews named below. No new export was necessary.

## Restored BL8000 paths

The active tree now contains:

* `kernel/cgroup/freezer-v2.c`: frozen-state propagation and accounting,
  enter/leave helpers, task freeze/thaw, cgroup iteration, migration/exit
  accounting, and subtree state transition.
* `include/linux/cgroup-defs.h`: `CGRP_FREEZE` / `CGRP_FROZEN`, the four-field
  freezer state, its placement after `congestion_count`, and the Android KABI
  reserve tail before `ancestor_ids[]`.
* `kernel/cgroup/cgroup.c`: `cgroup.freeze` show/write and base-file entry,
  the migration hook at the factory ordering point, and the freezer exit/update
  path while `css_set_lock` is held.
* `kernel/signal.c` and `kernel/fork.c`: frozen-task accounting around ptrace,
  job-control/freezer traps, signal return/exit, and the vfork wait path.
* `include/linux/cgroup.h` and `kernel/cgroup/Makefile`: interfaces/stubs and
  unconditional v2 core object selection alongside the separately configured
  legacy freezer controller.

The factory symbols and addresses that anchor the implementation are:

| Factory symbol | Image VA | Reconstructed source |
|---|---:|---|
| `cgroup_freeze_show` | `0xffffff80083038d0` | `kernel/cgroup/cgroup.c:3429` |
| `cgroup_freeze_write` | `0xffffff8008303920` | `kernel/cgroup/cgroup.c:3437` |
| `cgroup_update_frozen` | `0xffffff80083076b0` | `kernel/cgroup/freezer-v2.c:48` |
| `cgroup_enter_frozen` | `0xffffff80083077bc` | `kernel/cgroup/freezer-v2.c:102` |
| `cgroup_leave_frozen` | `0xffffff800830781c` | `kernel/cgroup/freezer-v2.c:126` |
| `cgroup_freezer_migrate_task` | `0xffffff80083078c8` | `kernel/cgroup/freezer-v2.c:218`; caller `cgroup.c:2365` |
| `cgroup_freezer_frozen_exit` | `0xffffff80083079b8` | `kernel/cgroup/freezer-v2.c:247`; caller `cgroup.c:5804` |
| `cgroup_freeze` | `0xffffff80083079ec` | `kernel/cgroup/freezer-v2.c:257` |

Caller exports also show `cgroup_freezer_migrate_task()` after CSS-set movement
and source-task count decrement at `0xffffff80082fc724`,
`cgroup_freezer_frozen_exit()` in `cgroup_exit()` at `0xffffff80082ffb30`, and
enter/leave calls in factory `ptrace_stop`, `_do_fork`, `get_signal`, and
`do_signal_stop`. The active source call order was restored to these observed
points. The relevant caller export and symbol-name mapping are
`cgroup-freezer-task-integration-callers-20261212.txt` and
`cgroup-freezer-task-integration-symbols-20261212.txt`.

Factory caller symbols mapped by that export are `ptrace_stop` at
`0xffffff800824731c` → `kernel/signal.c:2028`, `_do_fork` at
`0xffffff800822b694` → `kernel/fork.c:1188` (`wait_for_vfork_done()`),
`get_signal` at `0xffffff800824175c` → `kernel/signal.c:2413`, and
`do_signal_stop` at `0xffffff8008242318` → `kernel/signal.c:2212`.

The checked branches include the 0/1 write gate, parse/error propagation,
dead-cgroup `-ENOENT`, subtree effective-freeze count transitions, task
`JOBCTL_TRAP_FREEZE` set/clear and wake paths, fully-frozen counter comparisons
and event notifications, task migration accounting, and frozen-task exit
accounting. These behaviors are recorded at bounded control-flow scope in
`cgroup-v2-freezer-image-source-gap-review-20261212.md` and
`cgroup-freezer-callbacks-and-vendor-hooks-image-review-20261212.md`.

## Source choices and limits

The Xiaomi Ruby tree supplied a source-organization/API template only. The
BL8000 Image supports the state transitions, helper arguments, field access
offsets, caller placement, and task-control branches listed above. One donor
behavior was deliberately not copied: its invalid `cgroup.freeze` value path
returns `-ERANGE`; BL8000 returns `-EINVAL`, which the active source now uses.

The four cgroup field offsets (`+0x88c`, `+0x890`, `+0x894`, `+0x898`) are
inferred from repeated factory accesses. Placement and Android KABI reserves
follow the donor layout and the BL8000 offsets, but final compiler-derived
`struct cgroup` offsets are unverified because building is outside this audit
stage. The new source has not been compiled, and this work does not close the
broader boot-loading audit or prove runtime freezer behavior.

No config generation, build, test, device operation, boot, or flash was
performed.
