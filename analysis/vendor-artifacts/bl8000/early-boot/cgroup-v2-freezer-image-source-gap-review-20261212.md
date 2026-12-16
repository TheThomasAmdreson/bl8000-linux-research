# Factory cgroup v2 freezer source gap — 2026-12-12

## Evidence basis

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Read-only Ghidra exports:

* `psi-cgroup-freezer-stock-exports-20261212.txt` — CSS callbacks and
  migration/exit hook bodies.
* `cgroup-freezer-counter-exit-exports-20261212.txt` —
  `cgroup_update_frozen` and factory `cgroup_exit`.
* `cgroup-v2-freezer-core-exports-20261212.txt` — enter/leave frozen and
  task-count helpers.
* `cgroup-v2-freezer-interface-exports-20261212.txt` — show/write and the
  `cgroup_freeze` state transition.
* `cgroup-v2-freezer-symbol-inventory-20261212.txt` — names and Image offsets.

These are Image-derived control-flow observations. Xiaomi or other kernel
trees were not used to establish BL8000 behavior.

## Reconstructed factory path

Factory KALLSYMS identifies a core cgroup v2 freezer interface and helpers:
`cgroup_freeze_show` (`0xffffff80083038d0`), `cgroup_freeze_write`
(`0xffffff8008303920`), `cgroup_update_frozen`
(`0xffffff80083076b0`), `cgroup_enter_frozen`
(`0xffffff80083077bc`), `cgroup_leave_frozen`
(`0xffffff800830781c`), `cgroup_freezer_migrate_task`
(`0xffffff80083078c8`), `cgroup_freezer_frozen_exit`
(`0xffffff80083079b8`), and `cgroup_freeze`
(`0xffffff80083079ec`). These names are absent from the active 4.19.191
source tree.

The saved listings support the following bounded behavior:

1. `cgroup_freeze_show()` reads a byte at cgroup offset `+0x88c` and emits it
   as the `cgroup.freeze` value.
2. `cgroup_freeze_write()` trims and parses an integer with base 0, accepts
   only 0 or 1, locks a live cgroup from the kernfs node, invokes
   `cgroup_freeze(cgrp, value != 0)`, unlocks, and returns the parse or cgroup
   error unchanged. Values greater than 1 return `-EINVAL`; an unavailable
   cgroup returns `-ENOENT`.
3. `cgroup_freeze()` changes the requested state only when the byte at
   `cgroup+0x88c` changes. It walks the cgroup subtree, adjusts a per-cgroup
   counter at `+0x890`, toggles flag bit 2 on zero/nonzero transitions, walks
   each selected cgroup's tasks and freezes or thaws eligible tasks. Where
   frozen-descendant and descendant counts agree, it calls
   `cgroup_update_frozen()`.
4. `cgroup_update_frozen()` compares `cgroup+0x898` against
   `__cgroup_task_count(cgrp)` (the latter sums task counts over the cgroup's
   cset links). It changes flag bit 3 on the fully-frozen transition and
   propagates the transition through parent pointers at `+0x108`. The
   propagation counter at `+0x894` is compared with `nr_descendants` at
   `+0x124`; a state transition notifies the cgroup events file at `+0x190`.
5. `cgroup_enter_frozen()` and `cgroup_leave_frozen()` update the current
   task's frozen bit at task offset `+0xa60` and the owning cgroup's counter
   at `+0x898`, then call `cgroup_update_frozen()`. The leave path has a force
   argument and wakes a still-frozen task after dropping the cgroup mutex.
6. `cgroup_freezer_migrate_task(task, src, dst)` is called after the generic
   CSS-set move. For a task not marked `PF_NOFREEZE`, its branches maintain
   the old/new cgroup frozen-task accounting and reconcile task freeze state
   with the destination. `cgroup_freezer_frozen_exit(task)` is called from
   `cgroup_exit`; it removes a frozen task from the cgroup count and updates
   the state. The migration and exit call edges are in the xref exports cited
   by `cgroup-freezer-callbacks-and-vendor-hooks-image-review-20261212.md`.

The field roles above are inferred from repeated use sites and comparisons,
not recovered source names: `+0x88c` is the local freeze request, `+0x890`
the propagated freeze-request count, `+0x894` the frozen-descendant count,
and `+0x898` the frozen-task count. The exact C types, containing substructure,
locking contract outside the shown call paths, and final compiler offsets are
not yet established. `+0x124` matches the active `struct cgroup` source field
`nr_descendants` by position in the declaration, but the entire active layout
is not compiler-verified.

## Donor-source cross-check (navigation only)

The nearby Xiaomi Ruby 4.19 tree has a `struct cgroup_freezer_state` with the
same four-member shape (boolean request, propagated effective-freeze count,
frozen-descendant count, frozen-task count) and places it after
`congestion_count`, before Android KABI reserves and `ancestor_ids[]`. Its
function names and helper organization are useful when mapping the BL8000
Image, but do not establish BL8000 placement or behavior. The BL8000 Image
itself confirms the four offsets and the observed transition logic above.

The donor's `cgroup_freeze_write()` returns `-ERANGE` for values outside 0/1;
the BL8000 Image's checked branch returns `-EINVAL`. Any reconstruction must
follow the Image on this point. No donor code was copied in this review.

## Active-source comparison and disposition

The active tree has no `cgroup.freeze` cftype, no `cgroup_freeze*` core
functions, no task migration/exit hooks, and no corresponding freezer fields
or prototypes. The factory paths are therefore a confirmed source-closure
gap. The existing legacy `freezer_cgrp_subsys` and its `freezer_attach()` are
separate callbacks and do not replace these factory core-cgroup paths.

No source patch is made yet. The factory operations identify several fields
inside the cgroup tail and a loop over cgroup/task iterators. Before inserting
fields or code, map the exact containing layout against the other factory
access sites and trace every relevant call edge. This avoids shifting the
already restored PSI member or assigning fields to the wrong nested object.

No build, test, config generation, device operation, boot, or flash was
performed. The broader loading audit remains open.
