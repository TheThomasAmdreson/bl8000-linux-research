# Factory PSI scheduler transition call sites

Date: 2026-12-12  
Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`

## Evidence

The saved `psi_task_change()` xref table contains direct calls from these
factory functions:

| Factory caller / call VA | Image offset | Arguments at call | Saved evidence |
|---|---:|---|---|
| `try_to_wake_up` `0xffffff8008264370`, call `0xffffff80082649f0` | `0x1e49f0` | task in `x0`; dynamically assembled state mask in `w1`; `w2=0` | `try-to-wake-up-image-disassembly-20261206.s`, SHA-256 `35a6e89b567ecc9dd601af06bda0d03fae99ed40b4fd817cbc4ea475182730d9` |
| `activate_task` `0xffffff800826560c`, call `0xffffff80082658dc` | `0x1e58dc` | task in `x0`; `w1=0`; `w2=4` or `6` | `activate-task-image-disassembly-20261206.s`, SHA-256 `97dbc43ad6ced8f165bd9d70e35428ac4cafb6132573c4cb7beb4cbacbed5a29` |
| `deactivate_task` `0xffffff8008265908`, call `0xffffff8008265be8` | `0x1e5be8` | task in `x0`; `w1=4` or `6`; `w2=0` or `1` | `deactivate-task-image-disassembly-20261206.s`, SHA-256 `1b4c7a5d721298b66bcd756c76932ea173e4a45f3ec03f2dcfd99a7db989eef5` |

The call references are also present in
`psi-task-change-stock-xrefs-20261212.tsv` (SHA-256
`0f9279ea7d0cdb69243b7c344096b3ab179ca45758d3496d913c84284af36756`). In
the call-site code, the activation/deactivation masks are formed from the
task's sleep-persistent PSI state and the running state. The wakeup call
clears the state mask on the migration/requeue path. This establishes three
factory scheduler transition edges; it does not by itself identify all
inlined source helpers or prove runtime execution.

The saved Ghidra project was queried read-only with Ghidra 12.2, without
analysis, for the functions that contain these transitions. The focused
exports are:

- `try-to-wake-up-psi-caller-stock-export-20261212.txt`, SHA-256
  `3f8db751dd0afb78e854b1ae95c226231ecb79f4c8a938a44441bbc5272ea7f4`.
- `try-to-wake-up-psi-caller-xrefs-20261212.tsv`, SHA-256
  `0f9279ea7d0cdb69243b7c344096b3ab179ca45758d3496d913c84284af36756`.
- `psi-scheduler-transition-stock-exports-20261212.txt`, SHA-256
  `8955ababca8733adcb1238d4f9884f364feb32c21bb60ab8e7d0f0b3f144e5b4`;
  this is the single batch export for `activate_task`, `deactivate_task`,
  `move_queued_task`, and `rt_mutex_setprio`.
- Incoming xrefs were exported in one read-only invocation for the five
  function entries. Sidecars: `try-to-wake-up-entry-xrefs-20261212.tsv`
  (`e20c31898ffc1ab631e315bdb4e34a1144bb7f6962a042304ba6abd48baf6465`),
  `activate-task-entry-xrefs-20261212.tsv`
  (`c1af67f660dd716e721a8dce01a8b2af71099987d63ffdefbbaf8a0ac31c9fa4`),
  `deactivate-task-entry-xrefs-20261212.tsv`
  (`5d3ae4917e7e0db8f629cb2e6ef682dc411841032cb6df26334dc3cab86145ce`),
  `move-queued-task-entry-xrefs-20261212.tsv`
  (`6c3a5dd394d90805ec5710a2e4648a6458043978ff7c975c45de5c0c31319c90`),
  and `rt-mutex-setprio-entry-xrefs-20261212.tsv`
  (`9aa7a382fe311b1d10610d92576f81cba23b22763172b78f55cab5b290a37002`).

## Factory field and branch reconstruction

The `try_to_wake_up()` factory pseudocode at `0xffffff8008264370` enters the
PSI migration branch only when the selected CPU changes and either the task's
I/O-wait bit or `PF_MEMSTALL` is set. It calls
`psi_task_change(task, clear_mask, 0)`, where the mask is IOWAIT bit `0x1`
and/or MEMSTALL bit `0x2`, then sets bit `0x10` in the byte at
`task_struct + 0x56c`. The same function reads `in_iowait` at
`task_struct + 0x570`, bit 1. This brackets the wake-requeue flag in the
scheduler bitfield group and establishes its exact Image storage as byte
`+0x56c`, bit 4.

`activate_task()` at `0xffffff800826560c` tests that bit before its PSI update.
On the requeue branch it clears bit `0x10` at `+0x56c` and calls
`psi_task_change()` with running bit `0x4`, plus memstall bit `0x2` when
`PF_MEMSTALL` is set. On an ordinary wakeup it instead clears IOWAIT bit
`0x1` when `in_iowait` is set and sets running bit `0x4`. `deactivate_task()`
at `0xffffff8008265908` clears running bit `0x4` (plus memstall bit `0x2` on
non-sleep dequeue), or sets IOWAIT bit `0x1` on a sleeping dequeue when
`in_iowait` is set. These branches match the 4.19 `psi_enqueue()`,
`psi_dequeue()`, and `psi_ttwu_dequeue()` logic at the reviewed semantic
level. Image `move_queued_task()` has two `psi_task_change()` calls at
`0xffffff8008266320` and `0xffffff8008266354`, consistent with the generic
enqueue/dequeue helpers being inlined on migration.

## Source comparison and confirmed gap

The BL8000 4.19 comparison tree maps these transitions through
`kernel/sched/stats.h` helpers `psi_enqueue()`, `psi_dequeue()`, and
`psi_ttwu_dequeue()`, called from generic `enqueue_task()`, `dequeue_task()`,
and the cross-CPU wakeup path in `kernel/sched/core.c`. The active
reconstruction omitted these hooks. Because the factory Image independently
confirms the transition conditions, masks, and wake-requeue storage, the
minimal source restoration was applied to active `include/linux/psi.h`,
`include/linux/sched.h`, `kernel/sched/sched.h`, `kernel/sched/stats.h`, and
`kernel/sched/core.c`. In particular, the `sched_psi_wake_requeue` bitfield
was restored after `sched_remote_wakeup`; the factory uses the corresponding
bit at `task_struct + 0x56c`, bit 4, immediately before `in_iowait` at
`+0x570`, bit 1. The source branch behavior is Image-led; the comparison tree
guided names and API placement.

The factory xref from `rt_mutex_setprio()` is separately dispositioned in
`psi-rt-mutex-setprio-call-edge-disposition-20261212.md`: its direct call
instruction lies in a block marked unreachable in the recovered CFG, and the
reachable save/restore path is suppressed by the matched scheduler flags. The
two `cgroup_move_task()` call sites still require active-source mapping. The
transition hooks do not close those callers or the broader PSI implementation.

## Limits

This closes the reviewed enqueue/dequeue/wakeup-migration scheduler transition
slice at bounded source-semantic scope. The field's factory byte/bit is
confirmed, but this does not prove that the active reconstructed
`task_struct` as a whole now places it at factory offset `+0x56c`; that
structure still has broader vendor-layout gaps. It also does not close the
remaining PSI callers, PSI core/cgroup integration, or the overall loading
audit. The source changes are unbuilt. No build, test, config generation,
device access, boot, or flash was performed.
