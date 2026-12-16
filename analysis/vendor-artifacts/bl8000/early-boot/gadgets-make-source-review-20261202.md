# ConfigFS `gadgets_make()` source comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Function: `gadgets_make`, VA `0xffffff8008cd53d0`, Image offset `0x00c553d0`  
Body end: `0xffffff8008cd56b3`  
CFI entry: `0xffffff8009262838`  
Raw listing: `gadgets-make-stock-disassembly-20261202.s`

## ABI and object map

ABI is `struct config_group *gadgets_make(struct config_group *parent,
const char *name)` (`parent=x0`, `name=x1`). The Image allocates zeroed
`0x548` bytes for `struct gadget_info`; allocation failure returns
`ERR_PTR(-ENOMEM)`. The observed initialized members match the active source
layout:

| `gadget_info` offset | Member/effect observed in Image |
|---:|---|
| `+0x000` | root `group`, initialized with caller name and `gadget_root_type` |
| `+0x088` | `functions_group`, added as default group |
| `+0x110` | `configs_group`, added as default group |
| `+0x198` | `strings_group`, added as default group |
| `+0x220` | `os_desc_group`, added as default group |
| `+0x2a8` | `mutex_init(&gi->lock)` |
| `+0x2e0`, `+0x2f0` | self-linked `string_list` and `available_func` heads |
| `+0x300` | `usb_composite_driver` |
| `+0x318` | composite gadget-driver `max_speed=6` (`USB_SPEED_SUPER_PLUS`) |
| `+0x320`, `+0x328` | composite bind/unbind no-op callbacks |
| `+0x338`, `+0x340` | composite suspend/resume NULL |
| `+0x348` | embedded `usb_gadget_driver` template copied into `composite.gadget_driver` |
| `+0x458` | embedded `usb_composite_dev`; initialized and descriptor fields set |
| `+0x504` | spinlock state initialized |
| `+0x508` | `unbind` initialized false |
| `+0x510..+0x528` | Android `work_struct` data/list/function fields initialized on class path |

The Image calls `config_group_init_type_name` for each group and
`configfs_add_default_group` for the four child groups. It initializes
`gi->spinlock`, `gi->lock`, the two lists, and `gi->cdev` at `+0x458`, sets
device descriptor length/type/default bcdDevice, copies the
`configfs_driver_template` into `gi->composite.gadget_driver` at `+0x348`, duplicates `name` for its `function` and
`composite.name` pointers, and returns `ERR_PTR(-ENOMEM)` if duplication
fails. These effects and their ordering match the active `gadgets_make()`.

## FASTMETA gate and Android device unwind

After the object setup, the Image calls `meta_dt_get_mboot_params()` with no
meaningful argument. Any nonzero mode returns the configfs group directly;
zero creates the Android class device `android0`, stores it in the
`android_device` global, attaches `gi` as driver data, then walks the NULL-
terminated `android_usb_attributes` vector at `0xffffff8009b159c0`. The
current Image inventory is `dev_attr_state` followed by NULL, already
cross-checked against source.

`android_device_create()` initializes the work item before `device_create`.
Device-creation error returns its error pointer. Attribute creation failure
destroys the just-created device and returns the attribute error. In either
failure case, `gadgets_make()` frees `gi` and returns `ERR_PTR(-ENOMEM)`,
matching the active source's `< 0` gate and common `err:` label. On successful
attributes it returns the initialized group. This also matches the source's
error ownership: the helper destroys a partially created device; the caller
frees the gadget-info object.

Direct Image call targets in this tail are `device_create=0xffffff8008881740`,
`device_create_file=0xffffff800887f830`, and
`device_destroy=0xffffff8008881828`; arguments and ordering agree with the
active source. The Image uses `0xffffff8008cd866c` for the FASTMETA mode helper.

No size, member initialization, gate, attribute-vector, error cleanup, or
return mismatch was found in this bounded callback. This does not establish
that the gate returned zero in attempt #103 or complete all of `configfs.c`
and transitive configfs/composite helper parity.

No build, test, boot, flash, or device operation was performed.
