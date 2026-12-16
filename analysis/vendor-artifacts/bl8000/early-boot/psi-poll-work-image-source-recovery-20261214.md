# Factory PSI poll worker source recovery

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory KALLSYMS symbol: `psi_poll_work$5f3b665b42b6b1c9ff56950e58dcdcd8`  
Entry VA: `0xffffff8008299e90`; body ends at `ret 0xffffff800829a120`  
Saved raw-range/xrefs SHA-256: `0dd896cc7376e28c68090ece02b4f0c3de56c02dcef05a9c3fcc31de292f3829`

## Evidence present

The saved read-only Ghidra export
`psi-poll-work-range-and-xrefs-20261213.txt` includes 188 instruction rows for
the requested range and incoming references to the entry. There is no Ghidra
Function object at the KALLSYMS entry, so this target has no saved decompiler
pseudocode. A combined function export failed on that missing object; it did
not modify the project. The entry is independently named in
`psi-factory-symbol-inventory-20261212.txt`. Incoming references recorded by
Ghidra are the CFI jump at `0xffffff8009260d54` and a data reference at
`0xffffff800928d368`; neither identifies an additional semantic caller.

## Image-checked control flow

- The prologue derives the containing `psi_group` from the kthread delayed-work
  pointer, clears `poll_scheduled`, takes `trigger_lock`, reads `sched_clock()`,
  and invokes `collect_percpu_times(group, PSI_POLL, &changed_states)`.
- The branch at `0xffffff8008299ef8` gates trigger-window work on
  `changed_states & group->poll_states`. If changed states exist and `now` is
  later than `polling_until`, the inline list walk resets each trigger window
  to the current state total, clears prior growth, copies PSI poll totals into
  `polling_total`, and sets `polling_next_update = now + poll_min_period`.
  Whether or not that window reset is needed, changed tracked states extend
  `polling_until` to `now + poll_min_period * 10`; immediate `mov #0xa` at
  `0xffffff8008299f68` confirms the multiplier.
- If `now > polling_until`, the Image stores all-ones in
  `polling_next_update` and exits without rescheduling. Otherwise, when
  `now >= polling_next_update`, the inline trigger walk compares current totals
  with `polling_total`; for changed states it updates the sliding-window
  growth, applies the threshold and one-event-per-window deadline, atomically
  sets the event flag, and wakes the trigger wait queue only on the successful
  0→1 transition. If any tracked total changed, it refreshes `polling_total`.
  It advances the next deadline by `poll_min_period`.
- The remaining path attempts `poll_scheduled` 0→1, enters RCU, and reads
  `poll_kworker`. A NULL worker resets the scheduled flag. A non-NULL worker
  receives `poll_work` through `kthread_queue_delayed_work`; the delay is the
  converted `polling_next_update - now` plus one jiffy. The HZ=250 factory
  config and the inlined reciprocal arithmetic support mapping this to
  `nsecs_to_jiffies(delta) + 1`. RCU and `trigger_lock` are then released.

These observations support the state transitions and branch conditions in the
factory Image. The runtime values of the masks, totals, deadlines, worker
pointer, atomic outcomes, and queue result are not known.

## Source recovery

Added `window_reset()`, `window_update()`, `init_triggers()`,
`update_triggers()`, and `psi_poll_work()` to active
`sources/linux-4.19.191-stock-reconstruction/kernel/sched/psi.c` at lines
385–491. The source organization and helper names are guided by the available
BL8000 4.19 comparison tree; the factory proof comes from the Image
instructions, not from donor identity. The trigger-window arithmetic, list
walks, deadline branches, event cmpxchg/wakeup, polling flag, RCU provider
lookup, and delayed-work arguments were matched to the raw range. Internal
helper boundaries are source-level reconstruction: their bodies are inlined
inside the factory `psi_poll_work` machine code and are not claimed as separate
factory symbols.

Active `psi.c` SHA-256 after this recovery:
`4b30f08cbdba431bf6aac4e5aedcf797d473ffb80656f62ddc38341af72b46ea`.
The source remains partial and is not Kbuild-wired. This recovery does not
explain MTU3's first defer or establish behavior from attempt #103. No build,
test, config generation, device run, boot, or flash was performed.
