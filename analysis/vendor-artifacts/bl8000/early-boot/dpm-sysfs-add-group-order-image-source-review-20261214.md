# Factory `dpm_sysfs_add()` PM group order and rollback — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `dpm_sysfs_add`, VA `0xffffff8008890930`, body ends `0xffffff8008890a37`.  
Active source: `drivers/base/power/sysfs.c`, SHA-256 `5b9c979ed33939a6905ace55aee3a9c7a64603232764552e9ac514f308977974`.

## Saved evidence and facet check

The saved Ghidra 12.2 export has raw instructions and pseudocode in
`dpm-sysfs-add-image-export-20261213.txt` (SHA-256
`61769fb720bbe1ef8791f79cf8ddd11eb9251643e77deb5f8b9d0d722014592e`);
entry references are in `dpm-sysfs-add-image-xrefs-20261213.tsv` (SHA-256
`566dc1cce04befff121e01002c5fc7716eb71d24c6fb73a9c3c39b64b7a5be41`). The
function was not re-exported. Its pseudocode passes pointers to four
`attribute_group` objects; this review compares call order and unwind shape,
not the identity or contents of those tables. No data-table export is needed
for that bounded claim.

The adjacent no-PM early return, `device_pm_add()` list insertion, and
`device_pm_remove()` behavior are covered in
`dpm-sysfs-no-pm-image-source-review-20261213.md`. Generic group iteration and
rollback are separately checked in
`device-add-groups-image-source-review-20261213.md` and the selected
platform-bus group path in
`platform-bus-sysfs-attributes-image-source-review-20261213.md`.

## Checked factory call sequence

After the `no_pm` bit-7 gate, the Image follows these branches:

1. Calls `sysfs_create_group()` for the base PM group. A failure returns its
   errno directly.
2. Tests the runtime-callback condition at `dev+0x211`. When the condition
   selects the runtime group, it calls `sysfs_merge_group()`; failure goes to
   cleanup of the base PM group.
3. Tests `can_wakeup` bit 0 at `dev+0x12c`. When set, it merges the wakeup
   group. Failure unmerges the runtime group and removes the base group.
4. Tests `dev->power.set_latency_tolerance` at `dev+0x250`. When non-NULL, it
   merges the latency-tolerance group. Failure unwinds the wakeup group,
   runtime group and base group in that order.
5. Calls `pm_wakeup_source_sysfs_add()` regardless of the preceding optional
   group conditions. Failure unmerges latency-tolerance, wakeup and runtime
   groups, then removes the base group. Success returns zero.

The branches map to active `dpm_sysfs_add()` at `sysfs.c:647–690`, including
the source's unconditional cleanup calls on the corresponding labels. The
factory raw/pseudocode call order and error propagation match the active
source. No discrepancy or kernel-source patch was found.

The first base-group create path now has a focused review of the factory
`internal_create_group()` worker and the `pm_attr_group` BSS table branch; see
`dpm-sysfs-base-group-create-image-source-review-20261214.md`. The factory
`sysfs_merge_group()` wrapper and the rollback helper
`sysfs_unmerge_group()` were subsequently exported and compared separately;
see `sysfs-merge-group-image-source-review-20261214.md` and
`sysfs-unmerge-group-image-source-review-20261214.md`. The latter helper, its
`kernfs_find_and_get_ns()` callee, and the direct kernfs lookup/removal/ref-put
callees also have focused reports linked from the unmerge review. The table identities and
compiled attribute lists omitted from this call-order review were later
exported and compared separately; see
`dpm-sysfs-attribute-groups-image-source-review-20261214.md`.

## Limits

This closes the `dpm_sysfs_add()` call-order and rollback branches at bounded
source-semantic scope. The companion table review closes the four group
definitions/attribute lists. Runtime predicates, callback presence, wakeup
capability, latency-tolerance pointer and actual sysfs operation results
remain state-dependent; neither review claims which groups were created for a
particular MTU3 device or that a sysfs error occurred. The MTU3 device-add
path, `device_pm_add()` and wakeup helper are documented separately. No #103
runtime evidence was used. No build, test, config generation, device access,
boot, or flash was performed.
