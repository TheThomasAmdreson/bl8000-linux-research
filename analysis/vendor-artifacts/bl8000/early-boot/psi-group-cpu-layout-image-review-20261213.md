# Factory PSI per-CPU group layout review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory function: `psi_task_change`, VA `0xffffff8008298d40`  
Saved raw/pseudocode export SHA-256: `89648c67edbbfb5beeefac4cc483df37ea8f30b4f32ba43c54790390a107f537`

## Image field accesses

In the per-CPU group update path (`0xffffff8008298e68..0xffffff8008299050`),
the saved factory listing accesses the object through `piVar1` as follows:

| Factory offset | Observed use |
|---|---|
| `+0x00` | sequence counter incremented before/after update |
| `+0x04..+0x0c` | three 32-bit task counters |
| `+0x10` | aggregate state mask |
| `+0x14..+0x28` | six 32-bit accumulated time buckets |
| `+0x30` | 64-bit state-start clock, loaded/stored by `sched_clock()` path |

The code records elapsed time from the old state mask, applies clear/set
counter deltas, recomputes the state mask, and closes the sequence-counter
write section. This is static code/dataflow evidence; it does not establish a
runtime counter value or that the function ran on a particular attempt.

## Active source comparison

Active `include/linux/psi_types.h` declares `struct psi_group_cpu` with
`seqcount_t seq`, `tasks[NR_PSI_TASK_COUNTS]`, `state_mask`,
`times[NR_PSI_STATES]`, and `u64 state_start` in that order. Active
`include/linux/seqlock.h` defines the non-debug `seqcount_t` payload as one
`unsigned` word. With the declared enum counts (`3` task counters and `6`
states), the member offsets derive as `seq=0`, `tasks=4`, `state_mask=0x10`,
`times=0x14`, and the 8-byte-aligned `state_start=0x30`. These match the
factory accesses above. The existing source declarations therefore need no
patch for this bounded per-CPU layout slice.

This is a source-layout derivation, not compiler/DWARF proof. In particular,
it does not validate `psi_group` member offsets, per-CPU allocation/stride,
debug-lockdep configuration, PSI initialization, or all accounting callers.
See also `psi-task-flags-image-source-correction-20261213.md`; active
`task_struct` field `psi_flags` has been restored but its compiled offset is
not yet proven. PSI remains Partial in checklist row 942. Static only; no
build, test, config generation, device access, boot, or flash.
