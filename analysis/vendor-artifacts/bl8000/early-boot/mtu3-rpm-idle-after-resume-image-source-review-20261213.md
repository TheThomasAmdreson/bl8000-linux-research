# MTU3 runtime-PM async idle after resume — factory Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory functions: `rpm_resume` `0xffffff80088949ac`; `rpm_idle`
`0xffffff800889439c`.  
Active source: `drivers/base/power/runtime.c`, `include/linux/pm_runtime.h`.

## Checked caller and branch

The retained `rpm_resume()` Image body calls `rpm_idle(dev, 1)` at
`0xffffff8008894fdc` only after a nonnegative resume result; `1` is
`RPM_ASYNC` (`include/linux/pm_runtime.h:19`). The exact callee is factory
KALLSYMS `rpm_idle` at `0xffffff800889439c`, confirmed by the saved lookup.
Its read-only/no-analysis Ghidra export is
`rpm-idle-image-evidence-20261213.json`, SHA-256
`541933d1c1599b6afaf4af22b6ab12000287ef9a102fcd25ff6cae72c01bced4` (328
instructions, pseudocode, 13 recorded incoming references).

The Image's inlined initial gate checks runtime error, disable depth, usage
count, child count, deferred/pending resume and QoS before allowing the idle
path; it then checks active status, request priority and an existing idle
notification. These correspond to active `rpm_check_suspend_allowed()` and
the following checks at `runtime.c:236–261,375–401`. The Image's QoS helper at
`0xffffff8008892474` resolves to `__dev_pm_qos_read_value`; its lookup is
retained in `rpm-idle-qos-helper-kallsyms-lookup-20261213.txt` (SHA-256
`94b040ed8bc5661a2337c0988ef30bbd5758da0ccb99e3e5ea4b09db7065c7b0`).

For `RPM_ASYNC`, after the gates pass, Image sets the idle request and checks
whether work is already pending; it queues runtime-PM work only when none is
pending, then returns. This matches active `runtime.c:403–417`. The
`no_callbacks` route instead reaches `rpm_suspend(dev, rpmflags | RPM_AUTO)`;
the callback route selects `runtime_idle` only for the synchronous path and
then follows the same suspend fallback rules (`runtime.c:406–432`). No
source discrepancy or patch is indicated.

## Limits

The preceding MTU3 `pm_runtime_get_sync()` passes `RPM_GET_PUT`, which
increments the device usage count before `rpm_resume()`. A positive count makes
the idle gate return early, but the count at this point, callback side effects,
pending-work state, QoS value and actual gate result are not established by
static caller evidence. Thus this review does not claim that idle work was
queued or a suspend occurred. It closes the Image/source control-flow slice
and does not resolve the earlier PHY defer or actual resume callback/provider
state. Checklist row 66 remains Partial. Static only; no build, test, config
generation, device operation, boot, or flash was performed.
