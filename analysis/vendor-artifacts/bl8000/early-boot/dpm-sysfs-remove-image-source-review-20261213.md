# Factory `dpm_sysfs_remove()` — Image/source review

## Binary and Ghidra evidence

Factory Image `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved Ghidra 12.2 project archive
`bl8000-vendor-4.19-corrected_2026_12_12.gar` (SHA-256
`034185c5f592c2c725ea13e6ab8e2929ed0e91c38d6211cbdf6c169ada3e495a`) was
queried read-only with analysis disabled. The program was not reimported or
reanalyzed.

Factory exact KALLSYMS identifies `dpm_sysfs_remove` at
`0xffffff8008890b58`, `sysfs_unmerge_group` at `0xffffff80084b3b20`,
`dev_pm_qos_constraints_destroy` at `0xffffff80088924e0`, and
`sysfs_remove_group` at `0xffffff80084b38a4`. The targeted lookup is retained
in `dpm-sysfs-remove-kallsyms-targets-20261213.txt`.

The function pseudocode and complete raw instruction body are in
`dpm-sysfs-remove-image-export-20261213.txt` (SHA-256
`df929c02c46a64eda852831319167778243cc99ce8863f37a29882b27a913984`); exact
entry references are in `dpm-sysfs-remove-image-xrefs-20261213.tsv` (SHA-256
`58ece717db9e549ae983f8ef7b5fd8bc9356ce694c6930b1dfd7003c22af578a`). The
body is `0xffffff8008890b58..0xffffff8008890bc7` (28 instructions). It has
two call references, from `device_add()` at `0xffffff8008880134` and
`device_del()` at `0xffffff80088807a4`, plus one data reference.

## Branch and source comparison

The body tests bit 7 of the byte at `dev+0x12c`; set means immediate return.
This is the same factory `no_pm` gate already established for
`dpm_sysfs_add()`, `device_pm_add()` and `device_pm_remove()`.

When PM is required, the factory call order is:

1. `sysfs_unmerge_group(dev->kobj, &group@0xffffff8009a9b038)` from
   `0xffffff8008890b80`;
2. `dev_pm_qos_constraints_destroy(dev)` from `0xffffff8008890b88`;
3. `sysfs_unmerge_group(dev->kobj, &group@0xffffff8009a9afe8)` from
   `0xffffff8008890b98`;
4. `sysfs_unmerge_group(dev->kobj, &group@0xffffff8009a9b010)` from
   `0xffffff8008890ba8`;
5. `sysfs_remove_group(dev->kobj, &group@0xffffff8009a9afc0)` from
   `0xffffff8008890bb8`.

The group pointers are the same factory data pointers used by the matched
`dpm_sysfs_add()` route: respectively the PM QoS latency-tolerance group, PM
runtime group, PM wakeup group, and base PM group. This follows the exact
pointer reuse between the saved add/remove exports and matches active
`drivers/base/power/sysfs.c:647–688,732–744`. In active source,
`rpm_sysfs_remove()` is a wrapper around unmerging the runtime group; the
factory compiler emits that operation directly in `dpm_sysfs_remove()`.
`dev_pm_qos_constraints_destroy()` also removes the QoS resume-latency/flags
sysfs exposures before destroying the constraints, matching the called
factory helper identity and active `drivers/base/power/qos.c`.

This confirms the inner operation order of the PM sysfs cleanup target reached
from `device_add()`'s `DevAttrError` branch. Together with the saved caller
instructions, active `core.c:2593–2602,2643–2650` matches the factory
`device_pm_remove()` → `dpm_sysfs_remove()` → `bus_remove_device()` rollback
order. No source discrepancy or patch was found.

## Limits

This is static control-flow and call-argument evidence. It does not show that
the failed sysfs creation occurs at runtime, does not prove that any sysfs
group was successfully created, and does not close other `device_add()` error
labels or compiled-object parity. No build, test, generated config, device
action, boot, or flash was performed.
