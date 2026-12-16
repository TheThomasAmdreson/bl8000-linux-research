# Aggressive idle-pull queued selector review — 2026-12-08

## Evidence boundary

Factory authority is `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`,
SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
This review uses the retained exact instruction export
`aggressive-idle-pull-image-instructions-20261206.txt` and pseudocode
`aggressive-idle-pull-helper-image-pseudocode-20261206.c`; no new Ghidra
decompilation is claimed. A fresh REA/Ghidra import on 2026-12-08 exceeded its
330-second startup deadline while analyzing the full raw Image. The saved
factory artifacts and active-source review remain readable and were used
instead. The target was the kernel-only raw Image (32,860,160 bytes), not a
boot container, ramdisk or DTBO. The candidate is in active
`kernel/sched/fair.c`.

## Bounded selector comparison

Factory helper `0xffffff800829cc64` receives source CPU, target CPU, a
minimum-capacity mode, and backup-task/backup-CPU output pointers. It returns
immediately for a negative target. Starting from the source CFS runqueue, it
walks no more than five queued entities. It considers only leaf task entities
whose affinity includes the target CPU. It evaluates `is_intra_domain()` and,
in minimum-capacity mode, returns a candidate when source original capacity is
at most the task's clamped minimum utilization. Otherwise, an idle-preferred
task is returned directly in non-capacity mode when source `nr_running` is
greater than one; in capacity mode the first eligible idle-preferred task is
retained as a referenced backup. The active `get_idle_prefer_task_image()`
uses `__pick_first_entity()`/`__pick_next_entity()`, a five-entity bound,
`entity_is_task()`, target-affinity check, `uclamp_task()`, the same
domain/capacity decision, idle-preference/`nr_running` condition, and first
backup reference. The selector's bounded source-level decisions agree.

Caller instructions at `0xffffff800829b6d0`, `0xffffff800829b7c8`, and
`0xffffff800829badc` pass the distinct capacity/non-capacity modes. The
fastest-domain path first scans domains following the target CPU's domain
through the global list tail, then scans from the global head up to the
target domain. The corresponding active-source loops use that same split and
stop at the global tail/target-domain boundaries. Candidate acceptance is
rechecked for leaf status and affinity while the source rq lock is held; a
task reference is taken before unlocking. A queued backup is retained across
these scans and selected only when no direct candidate wins. The current-task
hierarchical fallback was separately compared to Image instructions
`0xffffff800829b8d8..0xffffff800829b944` in the 2026-12-08 status entry.

The saved caller listing also distinguishes the slowest-domain branch from
the fastest-domain branch. Its inline `domain->list.next == global-list-head`
test selects the slowest-domain route; that route walks the global ordered
domain list, invokes the queued selector in non-capacity mode, retains the
first eligible backup, and attempts runnable migration only. The active
`slowest_domain_idle_prefer_pull_image()` and outer `aggressive_idle_pull_image()`
use the same global scan/mode and do not request running-task fallback on this
route. The fastest-domain route alone attempts `migrate_running_task()` after
runnable migration fails. The differing fallback policy is preserved in the
active source candidate. During this pass, moved the active source's
CFS-runqueue and source-capacity reads below its negative-target early return,
matching Image guard ordering. Callers supplied valid CPUs before that small
source-order correction, so it was not evidence of boot failure.

## Result and limits

This closes the queued selector's bounded decision sequence, fastest- and
slowest-domain scan order, and branch-specific migration fallback policy at
source-semantic level against the saved factory instructions/pseudocode. It
does not establish exact compiler output,
`sched_entity`/`rq` field-layout parity, lock implementation parity, or runtime
selection behavior. Full helper error/unwind paths, scheduler generated-object
parity, and the overall boot audit remain open. Updated active `fair.c`
SHA-256: `51667d6edd2ea1fc9fa8050988aaf29e9bda04f3a1730ea67f299bf89fcd0204`.
No build, test, boot, reboot, flash, or device operation was performed.
