# Android configfs gadget path: factory Image reconstruction

Factory `vendor-4.19.Image` SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; AArch64 VA base: `0xffffff8008080000`.

## Exact Image observations

Read-only Ghidra pseudocode is exported in `configfs-android-factory-stock-20261201.c`. The reviewed functions and call/data relationships are:

| Function / address | Observed behavior and ABI facts |
|---|---|
| `gadgets_make`, `0xffffff8008cd53d0` | `(config_group *parent, const char *name)`; allocates a `0x548` byte `gadget_info`, initializes groups/lists/locks and USB descriptors, assigns the composite maximum speed value `6` (`USB_SPEED_SUPER_PLUS`), then calls `meta_dt_get_mboot_params()` with no arguments. A nonzero result returns the initialized configfs gadget group. Zero creates `android0` under global `android_class`, stores it at global `android_device`, installs the gadget pointer with `dev_set_drvdata`, and walks the NULL-terminated attribute vector at `0xffffff8009b159c0`. Successful attribute creation returns the group. Failure destroys the Android device and reaches common allocation cleanup, returning `ERR_PTR(-ENOMEM)`. |
| `gadgets_drop`, `0xffffff8008cd56b4` | Calls `config_item_put(item)`, removes Android USB device files, then calls `device_destroy` for the global Android device. |
| `create_function_device`, `0xffffff8008cd4b34` | `(char *name)`; if `android_device` is non-NULL and not an error pointer, increments global device index at `0xffffff800a60cc40` and calls `device_create(android_class, android_device, index, NULL, name)`; otherwise returns `-EINVAL`. |
| `android_setup`, `0xffffff8008cd76e4` | USB gadget setup callback. Iterates the available function setup callbacks through `fi->f->setup(fi->f, ctrl)`; the indirect target is guarded by the Image's CFI slowpath/type check (`0xaaa624fa0627420c`). Then it tries Accessory control handling when configured and falls back to `composite_setup`; schedules Android state work on first control request and after SET_CONFIGURATION when a configuration is active. |
| `android_disconnect`, `0xffffff8008cd78b0` | USB reset/disconnect callback. Clears the connected flag, schedules state work unless unbinding, then invokes `composite_disconnect`. The NULL gadget-data path warns and ends in a BRK #0x800 trap. |
| `android_work`, `0xffffff8008cd7b7c` | Worker compares `connected`/`sw_connected`, checks `cdev->config`, and emits `USB_STATE=CONNECTED`, `CONFIGURED`, or `DISCONNECTED` uevents on `android_device`; its configured branch logs `USB configured` once through bootprof. |
| `gadget_dev_desc_UDC_store`, `0xffffff8008cd5d7c` | Accepts an empty UDC string or literal `none` to unregister; its success continuation calls the shared one-shot bootprof logger with `USB ready`. The probe entry's stock `WARN(1, "usb_gadget_probe_driver")` pseudocode is now restored before the probe body; the BRK is WARN metadata and resumes under the 4.19 arm64 handler. See `usb-gadget-probe-driver-entry-anomaly-20261202.md`. The same one-shot state is used by `android_work` for `USB configured`. |
| `gadget_cfs_init`, `0xffffff8009c7a9e4`; `gadget_cfs_exit`, `0xffffff8009ca3114` | Init registers configfs, calls `meta_dt_get_mboot_params`, and creates class `android_usb` only for a zero result. Exit unregisters the subsystem and conditionally destroys that class. Detailed init arguments and return ordering are in `gadget-cfs-init-vendor-delta-20261201.md`. |

`CONFIG_USB_CONFIGFS_UEVENT=y`, `CONFIG_USB_CONFIGFS_MTK_FASTMETA=y`, `CONFIG_USB_F_MTK_FASTMETA=y`, and `CONFIG_USB_CONFIGFS_ACM=y` are enabled in the saved factory config. These compiled functions establish the factory code paths, not that a particular attempt (including #103) traversed them.

The callback instruction export `android-usb-callbacks-stock-disassembly-20261201.s` confirms the source-level lock/callback order:

- Setup rejects a missing gadget data pointer or the gadget-info `unbind` flag; otherwise it marks connected and schedules work only on the transition, walks the `available_func` list, and invokes each non-NULL `usb_function.setup(function, ctrl)` callback. The indirect call is checked against CFI type ID `0xaaa624fa0627420c`; a negative result falls through to the Accessory handler and then the composite setup handler. A standard request with `bRequest == USB_REQ_SET_CONFIGURATION` schedules work only when `cdev->config` is non-NULL.
- Disconnect first invokes the Accessory disconnect path, clears connected, schedules work only while the `unbinding` flag is clear, then calls composite disconnect. A NULL gadget data pointer reaches the observed `WARN` and `BRK #0x800`. The active candidate was adjusted to preserve that trap.
- The worker changes `sw_connected` only when connected changes, emits the corresponding connect/disconnect event, emits configured when a configuration exists, and logs `USB configured` only once. Current saved pseudocode and instructions agree on those branches.

### Android state-attribute table cross-check (2026-12-02)

Directly reading the factory Image at KALLSYMS object `android_usb_attributes`
(`0xffffff8009b159c0`, Image offset `0x01a959c0`) gives two 64-bit entries:
`0xffffff8009d9f3b0` (`dev_attr_state`) and NULL. The active reconstruction's
`android_usb_attributes[]` likewise contains only `&dev_attr_state` followed
by NULL. The stock `gadgets_drop` body at `0xffffff8008cd56b4` calls
`device_remove_file(android_device, &dev_attr_state)` and then
`device_destroy`; the current cleanup loop emits the same single removal for
this table. This confirms the attribute inventory and removal target, but does
not close lock/attribute creation failure parity for the whole object.

This supports the donor-derived callback logic and its embedded `gadget_info` state fields, but does not prove all C-level lock primitives or compiler details from pseudocode alone; function-body/source parity remains a separate open check.

## Reconstruction changes

`sources/linux-4.19.191-stock-reconstruction/drivers/usb/gadget/configfs.c` now has candidate source for the Android class/function-device globals, `gadget_info` state fields, Android setup/disconnect/work callbacks, `android0` state attribute, creation/drop lifecycle, and FASTMETA init/exit gate. Both composite speed assignments now use `USB_SPEED_SUPER_PLUS`, matching the exact Image's value `6`. The BL8000 donor provided the C-level scaffolding; the table above records where exact Image pseudocode independently confirms behavior.

This is not yet full source parity. Some callback/error/unwind details still need instruction-level comparison. Corrected by nearest exact KALLSYMS lookup: the `gadgets_drop` helper target is `device_remove_file` (`0xffffff800887f8c4`), not a bulk-removal helper, so the candidate's per-attribute removal loop agrees with the observed helper ABI. The entire `configfs.c` has not been compared instruction-by-instruction, and FASTMETA/configfs/ACM source closure is still open. The candidate has not been built or run.

### Composite unbind source comparison (2026-12-02)

`configfs_composite_unbind()` at `0xffffff8008cd7638..0xffffff8008cd76e3` is
now bounded against the active source. `gadget_info` offset (`cdev-0x458`),
spinlock and unbind flag offsets, lock/flag ordering, OTG descriptor release,
configuration purge, composite cleanup, endpoint-autoconfiguration reset, and
final gadget-data clearing match. Raw listing and field/call map:
`configfs-composite-unbind-stock-disassembly-20261202.s` and
`configfs-composite-unbind-source-review-20261202.md`. The bind callback and
full configfs lifecycle parity remain open.

### Composite bind source comparison (2026-12-02)

`configfs_composite_bind()` at `0xffffff8008cd72bc..0xffffff8008cd7637` is now
bounded against the active source. Its gadget/composite/cdev/`gadget_info`
base relationships, prepare early return, empty configuration/function
gates, device and config string attachment, OS-descriptor setup, OTG
descriptor handling, function-list move/restore, endpoint-autoconfiguration
resets, and layered error unwind match. Field/call analysis and raw listing:
`configfs-composite-bind-source-review-20261202.md` and
`configfs-composite-bind-stock-disassembly-20261202.s`. Transitive composite
helpers and full configfs parity remain open.

### Gadget creation source comparison (2026-12-02)

`gadgets_make()` at `0xffffff8008cd53d0..0xffffff8008cd56b3` is now bounded
against the active source. The `0x548` allocation, configfs group offsets,
composite/cdev placement, max-speed value, list/mutex/spinlock and descriptor
initialization, duplicated gadget name, FASTMETA mode gate, `android0`
creation, attribute walk, and helper/caller error-unwind split match. The
exact object map and call sequence are in
`gadgets-make-source-review-20261202.md`; raw listing is
`gadgets-make-stock-disassembly-20261202.s`. This remains static evidence and
does not identify the #103 factory route.

The adjacent `gadgets_drop()` body at `0xffffff8008cd56b4..0xffffff8008cd56f7`
is now also checked: `config_item_put(item)`, one `dev_attr_state` removal,
then `device_destroy(android_device->class, devt)` match the active source and
the exact one-entry Image attribute vector. See
`gadgets-drop-source-review-20261202.md` and
`gadgets-drop-stock-disassembly-20261202.s`.

The composite suspend/resume wrappers at `0xffffff8008cd791c..0xffffff8008cd79db`
are also compared. Both recheck gadget data under `gi->spinlock`, suppress the
callback during unbind, and invoke the matching composite operation while
locked. Evidence: `configfs-composite-suspend-resume-source-review-20261202.md`
and `configfs-composite-suspend-resume-stock-disassembly-20261202.s`.

Evidence:

- `configfs-android-factory-stock-20261201.c` — exact Image pseudocode for `gadgets_make`, `create_function_device`, and both class teardown functions.
- `android-usb-class-consumers-20261201.c` — class consumers and `android_work`.
- `android-usb-callbacks-20261201.c` — Android setup, disconnect, and FASTMETA callbacks.
- `android-usb-callbacks-stock-disassembly-20261201.s` — raw factory instruction export for setup, disconnect, worker, and `gadgets_make`.
- `configfs-udc-store-stock-20261201.c` — exact Image pseudocode for the UDC store and `android_work`, including success/error ordering for the bootprof hook.
- `gadget-cfs-init-vendor-delta-20261201.md` — initcall gate and class globals.

No build, test, flash, or device operation was performed.
