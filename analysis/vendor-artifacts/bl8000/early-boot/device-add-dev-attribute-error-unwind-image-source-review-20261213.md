# Factory `device_add()` device-attribute failure unwind — Image/source review

## Scope and evidence

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`,
SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved read-only Ghidra export is
`device-add-image-evidence-20261213.json`; its function entry is
`0xffffff800887fad0` (`device_add()` by source/KALLSYMS context). The retained
JSON has raw instructions, pseudocode and entry xrefs; no new decompilation or
analysis pass was needed. The relevant active source is
`drivers/base/core.c:2593–2602,2643–2650`,
`drivers/base/power/main.c:146–161`, and
`drivers/base/power/sysfs.c:737–744`.

## Factory branch

After the `device_pm_add()` call at `0xffffff80088800c4`, the factory body
checks the device number and enters the major-number sysfs block only when
`MAJOR(dev->devt)` is nonzero. Its `device_create_file(dev, &dev_attr_dev)`
call is compiled to `sysfs_create_file_ns()` at
`0xffffff80084b1e8c`, called from `0xffffff800888011c`. The arguments are the
device kobject (`x0=x21`), factory `dev_attr_dev` (`x1`), and NULL namespace
(`x2=0`). A zero return branches at `0xffffff8008880124` to the success path.

For a nonzero return, the Image preserves the error in `w22`, calls
`device_pm_remove()` at `0xffffff8008896dd0` from
`0xffffff800888012c`, calls the source-matched PM sysfs removal routine at
`0xffffff8008890b58` from `0xffffff8008880134`, and branches at
`0xffffff8008880138` to the common `bus_remove_device()` unwind at
`0xffffff8008883dd4`. The saved PM-removal xrefs include this callsite; its
factory body returns early for `no_pm`, otherwise removes the DPM-list entry,
clears `in_dpm_list`, disables wakeup, removes runtime PM, and rechecks PM
callbacks. The factory address `0xffffff8008890b58` is exact KALLSYMS
`dpm_sysfs_remove`; its standalone raw/pseudocode body and incoming references
are retained in `dpm-sysfs-remove-image-export-20261213.txt` and
`dpm-sysfs-remove-image-xrefs-20261213.tsv`. The body and active-source
comparison are detailed in `dpm-sysfs-remove-image-source-review-20261213.md`.
`device_pm_remove()` is also exact KALLSYMS with a standalone raw/pseudocode
export.

Active `core.c` labels this edge `DevAttrError`: it first removes the device
from the PM list, calls `dpm_sysfs_remove()`, then falls through to
`DPMError`/`bus_remove_device()`. The active helper at `sysfs.c:737–744`
removes the latency-tolerance group and constraints, runtime-PM group, wakeup
group, and main PM group. The factory callee body was independently exported
and its cleanup calls match the active helper order; see the linked report.
This closes the failed `dev_attr_dev` creation cleanup edge at bounded static
scope. The
MTU3 OF platform-device path has `devt == 0`, so it skips the major-number
branch; this review does not claim that this failure occurs on MTU3 or that any
sysfs operation succeeds at runtime. No source discrepancy found.

## Evidence limits

No runtime result, compiled-object parity, or behavior for every possible
`devt`/configuration is inferred. The later `SysEntryError` edge and the
remaining `device_add()` cleanup labels remain separate work. Static audit
only; no build, test, generated config, device action, boot, or flash.
