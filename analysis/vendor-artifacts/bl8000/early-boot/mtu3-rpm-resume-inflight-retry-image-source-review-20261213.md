# MTU3 runtime-PM synchronous in-flight retry — factory Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Path: `mtu3_probe()` → `__pm_runtime_resume(dev, RPM_GET_PUT)` →
`rpm_resume(dev, 4)`.  
Factory `rpm_resume` KALLSYMS VA: `0xffffff80088949ac`.

## Evidence

The saved Ghidra export for `__pm_runtime_resume` contains the direct call to
`rpm_resume` at `0xffffff8008894984`. The exact KALLSYMS name/address join is
in `mtu3-pm-runtime-resume-kallsyms-lookup-20261213.txt`. A single
`-readOnly -noanalysis` export of the previously unindexed callee contains 510
instructions, pseudocode, and 13 recorded incoming references:
`rpm-resume-image-evidence-20261213.json`, SHA-256
`1e047fb8904109fdd5b368e33b83abd516a5bb8272b723400abdfdc717fa8f9c`.
Computed/unrecorded references may be absent. The selected caller supplies
`rpmflags=4` (`RPM_GET_PUT`), so both `RPM_ASYNC` (`1`) and `RPM_NOWAIT` (`2`)
are clear.

## Checked branch: an operation already in progress

For `RPM_RESUMING` or `RPM_SUSPENDING`, the Image masks the flags with `3` at
`0xffffff8008894af4`. At `0xffffff8008894b7c`, the nonzero test diverts to the
async/nowait handling branch; for this MTU3 caller's value `4`, the test is
zero and the synchronous wait path is selected. If the device's `irq_safe`
bit is set, the Image unlocks, yields with `cpu_relax`, relocks, and retries
the state check. Otherwise it prepares a wait entry, rechecks whether the
status is still `RESUMING`/`SUSPENDING`, drops the lock and schedules, then
reacquires the lock, finishes the wait, and retries. The local raw range is
`0xffffff8008894b34..0xffffff8008894bd8`.

Active `drivers/base/power/runtime.c:708–745` makes the same decisions using
`rpmflags & (RPM_ASYNC | RPM_NOWAIT)`, chooses the irq-safe spin/retry branch
or the wait-queue/schedule loop, and repeats after completion. Active headers
define those flag values and status values consistently at
`include/linux/pm_runtime.h:19–23` and `include/linux/pm.h:508–513`. No source
discrepancy or patch is indicated for this branch.

## Limits

This verifies the caller-specific synchronous flag branch for concurrent
resume/suspend and the two alternative waiting mechanisms at bounded
source-semantic scope. It does not show that the MTU3 device entered this
branch on any boot, resolve its `irq_safe` or runtime-status values, or close
the rest of `rpm_resume()` (parent resume, callback selection, status updates,
and idle follow-up remain separate). No build, test, config generation,
device operation, boot, or flash was performed.
