# Factory PSI trigger destruction recovery

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory KALLSYMS symbol: `psi_trigger_destroy$5f3b665b42b6b1c9ff56950e58dcdcd8`  
Entry VA/range: `0xffffff800829a180..0xffffff800829a2d7`  
Saved Ghidra JSON SHA-256: `9a02fb85bd2526401b89badbd641fa17a22a0bd0b9b2a5bb85785d9a27d68e44`

## Checked factory behavior

The saved read-only Ghidra export contains the function pseudocode, all 86
instruction rows, and six incoming entry references. The Image first checks
the PSI-disabled state and returns if disabled. Otherwise it wakes the trigger
wait queue, locks `group->trigger_lock`, and removes the trigger only if its
list node is linked. Removal decrements the per-state trigger count and clears
that state from `poll_states` when the count reaches zero.

The function recomputes `poll_min_period` as the minimum remaining trigger
window divided by ten. If no poll state remains, it clears `polling_until`,
detaches `poll_kworker` while holding the mutex, then releases the mutex and
waits for an RCU grace period. When a worker was detached, it synchronously
cancels `poll_work`, clears `poll_scheduled`, and destroys the worker. Finally
it frees the trigger. These are static branches from the shipped Image; no
claim is made about whether any trigger or worker existed at runtime.

The callback argument is the trigger's `kref`; the field accesses recover the
containing trigger and its group. The implementation uses normal list
deletion, not an asserted `list_del_rcu`; the RCU grace period protects
concurrent pointer readers before object/worker teardown. BL8000 4.19 donor
source supplies C API names and organization only; the matching order and
field effects are checked against the Image export.

## Source recovery

Restored `psi_trigger_destroy(struct kref *ref)` in active
`sources/linux-4.19.191-stock-reconstruction/kernel/sched/psi.c`. The source
implements the factory disabled guard, wake-before-lock order, linked-node
branch, state/count update, minimum-period scan, final-worker detach, unlock / RCU
grace period / delayed-work cancel / worker destruction sequence, and trigger
free. Active psi.c SHA-256 after this addition:
`e06a6ecbe284718d9c8484fdcb47649b3561c4246aa8dd6ecd6561bf9c35b9f1`.

This function alone does not close trigger creation, replacement, reporting,
file-operation, caller, or Kbuild closure. PSI row 942 and the broader boot
audit remain Partial. No build, test, config generation, device run, boot or
flash was performed.
