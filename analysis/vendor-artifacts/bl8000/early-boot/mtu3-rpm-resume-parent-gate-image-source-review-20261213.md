# MTU3 runtime-PM parent-resume gate — factory Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `rpm_resume`, KALLSYMS VA `0xffffff80088949ac`; direct
call from `__pm_runtime_resume` at `0xffffff8008894984`.  
Active source: `drivers/base/power/runtime.c` and
`include/linux/pm_runtime.h`.

## Checked branch

The MTU3 path supplies `rpmflags=4`, so the asynchronous request branch is not
selected. For a synchronous resume with `dev->parent` present and the child
not marked irq-safe, the Image releases the child's PM lock, increments the
parent's usage count, locks the parent, and checks its disable-depth and
ignore-children state. If parent runtime PM is enabled and children are not
ignored, it recursively calls `rpm_resume(parent, 0)` while holding the
parent lock. A parent that is not `RPM_ACTIVE` makes the child resume return
`-EBUSY`; otherwise the Image reacquires the child lock and retries its state
loop. If the child is irq-safe, the Image skips parent resume and continues
through the local path.

The same function also has the `no_callbacks` parent shortcut: when the
parent is already disabled, ignores children, or is active, it increments the
parent child-count and takes the assume-success route. The factory pseudocode
and raw branches at `0xffffff8008894bec..0xffffff8008894c28` and
`0xffffff8008894c28..0xffffff8008894cac` correspond to active
`runtime.c:752–805`. Active `pm_runtime_get_noresume()` increments the
parent's usage count at `pm_runtime.h:69–72`; the relevant active child-count,
parent lock, recursive call, `-EBUSY`, and retry branches are at
`runtime.c:752–805`. No source discrepancy or patch is indicated.

## Limits

This compares the parent-gating semantics used by the MTU3 caller's
synchronous `rpm_resume()` request. The actual platform-device parent,
parent PM flags/status, child's `irq_safe`/`no_callbacks`, and the ignored
`pm_runtime_get_sync()` result are not known for a particular boot. This does
not close callback selection or the remainder of `rpm_resume()`. Ghidra
evidence is in `rpm-resume-image-evidence-20261213.json`, SHA-256
`1e047fb8904109fdd5b368e33b83abd516a5bb8272b723400abdfdc717fa8f9c`.
Static only; no build, test, config generation, device operation, boot, or
flash was performed.
