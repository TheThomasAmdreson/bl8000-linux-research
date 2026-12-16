# Cgroup freezer callbacks and extra factory hooks — 2026-12-12

## Scope and evidence

This is a bounded static comparison of the factory cgroup-freezer CSS
allocation/online/offline/free callbacks and the adjacent task migration/exit
hooks. It does not claim full freezer-controller parity or compiled-object
parity.

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

The saved read-only Ghidra export is
`psi-cgroup-freezer-stock-exports-20261212.txt` (SHA-256
`bc7a5d0b4791bdf21d067ba823ac5740a7d1a55be854b65531be0e4f80ef5f77`).
Exact factory KALLSYMS names and offsets are in
`cgroup-freezer-kallsyms-inventory-20261212.txt` (SHA-256
`efc8d2833ec250065a55eba31bd9ca378316f739c17c5d5feffa2f935e17ea3b`).
The follow-up read-only export is
`cgroup-freezer-migrate-continuation-exports-20261212.txt` (SHA-256
`268e2101a7b4ecd508724147ee1e15cd206c78a9be13f9ed554e63779919603b`).
Incoming references are retained in the `freezer-css-*-xrefs-20261212.tsv`,
`freezer-attach-xrefs-20261212.tsv`, and
`cgroup-freezer-frozen-exit-xrefs-20261212.tsv` files beside this report.

## CSS callback comparison

| Factory symbol and VA | Checked behavior | Active source |
|---|---|---|
| `freezer_css_alloc` `0xffffff8008307c1c` (`Image+0x287c1c`) | Requests `0x118` bytes with flags `0x6080c0`; null becomes `ERR_PTR(-ENOMEM)`. | `kernel/cgroup/freezer.c:85-95` |
| `freezer_css_online` `0xffffff8008307c50` (`Image+0x287c50`) | Locks `freezer_mutex`, sets ONLINE, tests parent FREEZING bits `0x6`; if set, sets child bits `0xd` and increments `system_freezing_cnt`; unlocks and returns zero. | `kernel/cgroup/freezer.c:105-120` |
| `freezer_css_offline` `0xffffff8008307cc4` (`Image+0x287cc4`) | Locks; decrements the global count iff either FREEZING bit is set; clears state; unlocks. | `kernel/cgroup/freezer.c:130-142` |
| `freezer_css_free` `0xffffff8008307d1c` (`Image+0x287d1c`) | Calls `kfree` on the freezer object recovered from CSS. | `kernel/cgroup/freezer.c:144-147` |

For allocation, the active `include/linux/gfp.h` assigns `GFP_KERNEL` to
`0x6000c0` (`__GFP_RECLAIM | __GFP_IO | __GFP_FS`) and `__GFP_ZERO` to
`0x8000`; their union is the Image argument `0x6080c0`. Thus the Image's
zeroed `0x118`-byte allocation agrees with the active `kzalloc(sizeof(struct
freezer), GFP_KERNEL)` intent if the compiled active `struct freezer` is
`0x118` bytes. That final compiler-derived size is not measured because no
build is in scope. The body also reads the parent CSS pointer at object offset
`+0x108` and state at `+0x110`, consistent with the source structure's CSS
followed by `state` at source lines 43-46, subject to that same layout limit.

The four callback bodies match the active source at this bounded branch and
data-flow scope. No edit to `freezer.c` is indicated by these callbacks alone.

## Additional factory hooks absent from active source

Factory KALLSYMS names two more cgroup-freezer functions:

* `cgroup_freezer_migrate_task` at `0xffffff80083078c8` (`Image+0x2878c8`).
  Ghidra xrefs identify a direct call at `0xffffff80082fc724` from the
  migration routine at `0xffffff80082fc5b8`. The call follows
  `css_set_move_task()` and passes the task plus two pointers loaded at
  `+0x48` from the old/new migration objects. Its body updates a signed
  counter at each supplied object offset `+0x898`, checks task fields, and
  changes task freeze state through additional helpers.
* `cgroup_freezer_frozen_exit` at `0xffffff80083079b8` (`Image+0x2879b8`).
  Its direct caller is `cgroup_exit` at `0xffffff80082ff990`, callsite
  `0xffffff80082ffb30`. It obtains an object through task offset `+0x910`
  and then pointer offset `+0x48`, decrements its counter at `+0x898`, and
  calls a shared helper.

Neither function name nor matching hook is present in the active source tree.
Active `kernel/cgroup/cgroup.c:2328-2384` commits CSS migration and invokes
controller `->attach` callbacks but has no corresponding per-task freezer
hook. Active `cgroup_exit()` at lines 5748-5773 invokes subsystem exit
callbacks but has no factory freezer-exit hook. The factory export identifies
the first caller as the cgroup migration implementation; its full listing is
included in the follow-up export. The exact relationship between these hooks,
the existing `freezer_attach()` callback, and the factory `+0x898` counter is
not yet sufficiently mapped to add source safely. No code change is made on
this evidence alone.

### Limits and next step

The Image proves the callback behavior and the extra hook call edges, but this
review does not yet identify the semantic name/type of the `+0x898` field,
fully resolve the hook helper targets, or establish source-level expressions
for the old/new hook arguments. It therefore does not claim overall cgroup
layout closure. Next, inspect the shared counter-update helper and the exact
factory `cgroup_exit`/migration callsite context, then map the field against
the factory cgroup layout before restoring the minimal source hooks. Keep this
as a source-parity gap; it is not evidence about attempt #103 runtime behavior.

No build, test, config generation, device operation, boot, or flash was
performed.

## Follow-up correction

The shared helper named only as `FUN_...` above is resolved by factory
KALLSYMS as `cgroup_update_frozen` at `0xffffff80083076b0`. Additional
read-only exports map `cgroup.freeze` show/write, `cgroup_freeze`, enter/leave
frozen, and the task-count helpers. Their bounded control flow and inferred
tail-field roles are recorded in
`cgroup-v2-freezer-image-source-gap-review-20261212.md`. This supersedes the
earlier next-step wording that the helper identity was still unresolved; its
exact field containing layout and remaining source integration are still
open.
