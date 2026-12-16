# Factory PSI per-group task transition reconstruction

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Containing factory function: `psi_task_change`, VA `0xffffff8008298d40`  
Saved export SHA-256: `89648c67edbbfb5beeefac4cc483df37ea8f30b4f32ba43c54790390a107f537`

## Image-backed operations

The saved pseudocode and raw instructions inline the per-group transition at
`0xffffff8008298e68..0xffffff8008299050`; there is no separate factory
KALLSYMS function implied for this logic. For each task cgroup ancestor and
the global `psi_system`, the body:

1. Selects that group's per-CPU PSI storage for the task CPU.
2. Opens the sequence-counter write section and accounts elapsed time from
   the old state mask, using factory `sched_clock()` and `state_start`.
3. Decrements every task-state counter selected by `clear`. If a selected
   counter is already zero and the global `psi_bug` latch is clear, emits the
   one-time deferred `psi: task underflow!` diagnostic, latches the flag, then
   still performs the decrement (matching the Image's unsigned counter path).
4. Increments each counter selected by `set`.
5. Recomputes the six aggregate state bits from the three counters:
   IO-some when I/O-waiting tasks exist; IO-full when they exist with no
   running task; memory-some/full analogously for memstall; CPU-some when
   running task count is greater than one; non-idle when any count is nonzero.
6. Stores the new state mask and closes the sequence-counter write section.

Factory offsets corroborate the active `psi_group_cpu` layout review:
sequence counter `+0`, counters `+4..+0xc`, state mask `+0x10`, elapsed-time
buckets `+0x14..+0x28`, `state_start +0x30`.

## Active source recovery

Restored `test_state()` and `psi_group_change()` in active
`kernel/sched/psi.c`; `psi_group_change()` invokes the already recovered
Image-clock `record_times(groupc, false)`. The state formulas, underflow
latch/diagnostic, clear-before-set order and seqcount bracket follow the
factory pseudocode. Available BL8000 4.19 source was used only to corroborate
the conventional helper decomposition and names.

Active file SHA-256 after this addition:
`0d4d32f8475bdd5e793c5c6a6bcaf3aa0e81695e9e1adf1591793ed1daa6d6a8`.
These helpers are not yet reached by a restored `psi_task_change()` caller;
Kbuild remains unwired. PSI remains incomplete.

## Limits

This compares a single factory function body and restores its inlined
per-group transition source logic. It does not establish runtime counter
values, task/cgroup iteration outcome, poll state, complete `psi_group` ABI,
or compilation. No new Ghidra export was needed. No build, test, generated
config, device operation, boot, or flash was performed.
