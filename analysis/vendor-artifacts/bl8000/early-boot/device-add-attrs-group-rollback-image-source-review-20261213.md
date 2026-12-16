# Factory `device_add_attrs()` group creation and rollback

## Evidence identity

Factory Image `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
`device_add()` at `0xffffff800887fad0` is inlined with
`device_add_attrs()`; its retained `device-add-image-evidence-20261213.json`
contains raw instructions, Ghidra pseudocode and entry xrefs. No new Ghidra
export was needed. Exact helper names are factory KALLSYMS:
`sysfs_create_groups()` at `0xffffff80084b381c`,
`sysfs_remove_groups()` at `0xffffff80084b39b4`, and
`sysfs_remove_group()` at `0xffffff80084b38a4`. The latter helper-body and
group-list rollback comparison is in
`device-add-groups-image-source-review-20261213.md`; exact targets are in
`device-add-groups-kallsyms-targets-20261213.txt` and
`device-add-attrs-rollback-kallsyms-targets-20261213.txt`.

Active source: `drivers/base/core.c:1886–1925` and
`fs/sysfs/group.c:190–207`.

## Factory caller flow

The compiled block layout is non-linear, so the sequence below follows the
factory branch destinations and saved pseudocode rather than ascending VA:

1. If `dev->class` is non-NULL, call `sysfs_create_groups()` at
   `0xffffff80084b381c` from `0xffffff8008880098`, with `x0=&dev->kobj` and
   `x1=class->dev_groups` (loaded from class offset `+0x18`). A zero return
   sets the saved class-groups-created state (`w26=1` at
   `0xffffff80088800b8`). A nonzero return is retained as the error and
   proceeds to the `AttrsError` caller cleanup. The callee itself reverses any
   earlier groups from this class list before returning the error.
2. If `dev->type` is non-NULL, call the same helper at
   `0xffffff800887fe54` with `x1=type->groups` (type offset `+0x8`). On error,
   the Image saves the errno and removes class groups only if the earlier
   class-create state says that list completed. The failing type list's own
   earlier groups are rolled back inside `sysfs_create_groups()`.
3. Call it for `dev->groups` at `0xffffff800887fe68`, passing the pointer from
   `dev+0x350`. On failure, the Image removes the completed type list when
   `dev->type` is non-NULL, then the completed class list when its state flag
   is set. Any partially created entries within `dev->groups` are first
   removed by the helper itself.
4. If the device supports offline control and is not `offline_disabled`, the
   factory attempts `dev_attr_online` at `0xffffff800887fef8`. On failure it
   removes `dev->groups` at `0xffffff800887ff0c`, then conditionally removes
   type groups at `0xffffff800887ff74` and class groups at
   `0xffffff800887ff84`; the original file-creation error is returned.

This matches active `device_add_attrs()`: class groups, type groups, device
groups, then the optional `online` file; labels remove only lists that
completed before a later step failed. The factory `sysfs_create_groups()` body
at `0xffffff80084b381c` checks a NULL group array and returns zero; otherwise,
on a group failure it removes only prior entries in reverse order and returns
the original error. This matches active `fs/sysfs/group.c:190–207`.

## MTU3 OF selection

The factory MTU3 `platform_device_alloc()` zero-allocates its object; the
reviewed `device_initialize()` and OF construction setters do not assign
`class`, `type` or `groups`. The field tests in factory `device_add()` therefore
select: no class-group call, no type-group call, then a `dev->groups == NULL`
call that returns zero through the helper's NULL guard. Factory
`platform_bus_type` has NULL `online` and `offline` callbacks, so the
`device_supports_offline()` gate skips `dev_attr_online`. The downstream
platform-bus `dev_groups` created by `bus_add_device()` are a separate route
and remain covered by `bus-add-device-image-source-review-20261213.md`.
These are static construction and Image-branch conclusions, not claims that
runtime sysfs creation succeeds.

## Result and limits

The group arguments, completion-state gates, partial-list rollback order and
error return match active source at bounded control-flow scope. No discrepancy
or source patch was found. Other `device_add()` unwind labels, lower sysfs
internals, runtime outcomes and compiled-object parity remain open. Static
only; no build, test, generated config, device action, boot or flash.
