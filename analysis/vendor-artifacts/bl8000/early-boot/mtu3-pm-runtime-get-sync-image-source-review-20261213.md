# MTU3 probe runtime-PM get — factory Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Caller: `mtu3_probe`, KALLSYMS VA `0xffffff8008ca2b8c`; selected call at
`0xffffff8008ca2ec8`.  
Callee: `__pm_runtime_resume`, exact KALLSYMS VA `0xffffff8008894944`.

## Evidence and export facets

The caller listing `mtu3-probe.s` was already indexed. The selected caller
sequence is at Image offsets `0xc22eb8..0xc22ef0` (VA
`0xffffff8008ca2eb8..0xffffff8008ca2ef0`). For the callee, the index had no
address-keyed evidence, so one Ghidra 12.2 `-readOnly -noanalysis` export from
the retained project saved its raw instructions, pseudocode and recorded entry
references without reimporting or reanalyzing the Image:
`pm-runtime-resume-image-evidence-20261213.json`, SHA-256
`fcd2d5d02ae589500aa1f1f80ce5468b4c6c80254e6ca961d9c7da677ffb811d`.
It records 26 instructions across
`0xffffff8008894944..0xffffff80088949ab` and 272 incoming references. These
are ReferenceManager records; computed/unrecorded refs may be absent. The
Ghidra function label is generic, while the exact entry name comes from the
factory KALLSYMS lookup saved in
`mtu3-pm-runtime-resume-kallsyms-lookup-20261213.txt`.

## Caller argument, ignored result, and order

After successful `get_ssusb_rscs()`, the Image calls the runtime-PM enable
entry, then calls `__pm_runtime_resume(dev, 4)` at
`0xffffff8008ca2ec8`. `x0` is the embedded device and `w1=4`, matching
`RPM_GET_PUT`. The caller does not branch on the returned `w0`: the next
instructions set the device async-suspend flag and continue into
`ssusb_rscs_init()`/`regulator_enable()`. Thus a negative runtime-resume return
does not become this probe's immediate return at this call site. The active
`mtu3_probe()` has the same order and deliberately ignores the return from
`pm_runtime_get_sync(dev)` before `device_enable_async_suspend(dev)` and
`ssusb_rscs_init()` (`drivers/usb/mtu3/mtu3_plat.c:505–512`).

## Callee branch comparison

Factory `__pm_runtime_resume()` increments the device's runtime-PM usage count
when flag bit 2 is set, acquires the device power lock with IRQ state saved,
calls `rpm_resume(dev, rpmflags)`, restores the lock/IRQ state, and returns
that result. This matches active `drivers/base/power/runtime.c:1034–1041`;
the inline active wrapper at `include/linux/pm_runtime.h:223–226` maps
`pm_runtime_get_sync(dev)` to `__pm_runtime_resume(dev, RPM_GET_PUT)`, with
`RPM_GET_PUT=0x04` at line 22. No source discrepancy or patch is indicated.

## Limits

This closes the `pm_runtime_get_sync()` argument/return-use edge and the
bounded `__pm_runtime_resume()` usage-count/lock/delegation sequence. The
inner `rpm_resume()` state machine, exact power-domain/runtime callbacks,
runtime result, and compiler/config-elided diagnostics (including the
`might_sleep_if()` source hook) are not established by this export. No
particular boot's PM state is inferred. No build, test, config generation,
device operation, boot, or flash was performed.
