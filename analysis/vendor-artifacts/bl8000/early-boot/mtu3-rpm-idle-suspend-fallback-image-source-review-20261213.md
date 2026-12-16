# MTU3 runtime-PM async-idle suspend fallback — factory Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory functions: `rpm_idle` `0xffffff800889439c`; `rpm_suspend`
`0xffffff8008893a90`.  
Active source: `drivers/base/power/runtime.c`, `include/linux/pm_runtime.h`.

## Checked branch

The saved `rpm_idle()` export ends with an `rpm_suspend(dev, rpmflags | 8)`
call at `0xffffff800889461c` when the earlier idle path returns zero.
`RPM_AUTO` is `0x08`, so the MTU3 `rpm_resume()` caller's flags value `1`
produces `rpmflags=9` (`RPM_ASYNC | RPM_AUTO`). The exact callee is factory
KALLSYMS `rpm_suspend` at `0xffffff8008893a90`. Its read-only/no-analysis
Ghidra export is `rpm-suspend-image-evidence-20261213.json`, SHA-256
`13a73cf2c9f4e5e51f4a2a4830acff7340d13b8272b9ce35129418b514418a8f` (546
instructions, pseudocode, seven recorded entry references). KALLSYMS lookup:
`rpm-suspend-kallsyms-lookup-20261213.txt`, SHA-256
`5fa8e51ff4e18abd3b6f82472aab81efe2e23184bcefa80971961f9e7cbf2191`.

In active source, `rpm_idle()` makes this direct fallback only after its
eligibility checks and `no_callbacks` route; with callbacks enabled, the
asynchronous branch instead records `RPM_REQ_IDLE` and returns after
conditionally queuing work (`runtime.c:375–432`). The `rpm_suspend()` path
then applies suspend-eligibility and runtime-status gates, checks the
autosuspend expiration and may retain/reschedule the timer, cancels conflicting
pending work, and handles an already-suspending device. If it reaches the
`no_callbacks` case it can update the state directly; the general asynchronous
callback path sets `RPM_REQ_AUTOSUSPEND` and conditionally queues work
(`runtime.c:491–617`). The corresponding Image branch structure, flag tests,
request/timer/state transitions and callback/no-callback split match the
active source at this bounded scope. No source discrepancy or patch is
indicated.

## Limits

This compares the conditional `rpm_idle()` fallback for flags `1`, and the
resulting `rpm_suspend()` behavior for flags `9`; it does not establish that
the idle gates pass, that the device has `no_callbacks`, that the autosuspend
timer expires, or that work is queued or suspension occurs. The preceding
MTU3 get-sync increments usage count, which can stop the path before this
fallback. Callback/provider identity and runtime PM state remain unknown.
The report does not alter the earlier MTU3 PHY defer analysis. Checklist row
66 remains Partial. Static only; no build, test, config generation, device
operation, boot, or flash was performed.
