# Factory PSI poll-work scheduling path

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory function: `psi_task_change`, VA `0xffffff8008298d40`  
Saved raw/pseudocode export SHA-256: `89648c67edbbfb5beeefac4cc483df37ea8f30b4f32ba43c54790390a107f537`

## Checked factory branch

At `0xffffff8008299050..0xffffff800829907c`, the factory Image intersects the
new per-CPU state mask with `psi_group.poll_states` at group offset `+0x264`.
Only a nonzero intersection enters the scheduling gate. It performs an
atomic compare/exchange of `group+0x1b0` from 0 to 1 using exact target
`__ll_sc___cmpxchg_case_mb_4` at `0xffffff800864eb84`. A prior nonzero value
skips the worker lookup.

On successful transition, the Image enters RCU read-side protection, loads
the poll-worker pointer at `group+0x1b8`, and takes one of two paths:

- non-NULL worker: queue `kthread_delayed_work` at `group+0x1c0` on that worker
  with delay 1 jiffy using factory `kthread_queue_delayed_work` at
  `0xffffff8008258bac`;
- NULL worker: clear the scheduled flag at `group+0x1b0` back to zero.

Both paths leave RCU read-side protection. This proves branch logic and
arguments from the factory Image; it does not prove the poll mask, worker
pointer, cmpxchg result, or enqueue result at runtime.

## Source recovery

The sequence corresponds to `psi_schedule_poll_work()` in the available
4.19 comparison `sources/bl8000-linux-4.19/kernel/sched/psi.c`; the comparison
is used for API naming only. Added the bounded helper to active
`kernel/sched/psi.c`, preserving the Image-supported cmpxchg, RCU lookup,
one-jiffy queue, and NULL-worker reset. The caller-side state-mask gate is
not yet restored because `psi_task_change()` itself remains incomplete.
Active PSI file remains deliberately unwired into Kbuild until the full core
and its interfaces are recovered. Active `kernel/sched/psi.c` SHA-256 after
this helper addition: `7105977b7aeb83cc39dac0f8aa959267d4f21be1aed771f4b1b3c83de98bdb9e`.

No additional Ghidra export was needed: the saved `psi_task_change` export
already contained the instruction and pseudocode range. No source behavior is
inferred from attempt #103. Static audit only; no build, test, config
generation, device access, boot, or flash.
