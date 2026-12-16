# FASTMETA VCOM mode selection and function-list store review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
`enable_meta_vcom`: VA `0xffffff8008cd7f7c` (Image offset `0x00c57f7c`)  
`functions_store`: VA `0xffffff8008cd8420` (Image offset `0x00c58420`)  
Saved Image pseudocode: `fastmeta-vcom-stock-20261201.c`

## Mode selection

`enable_meta_vcom(mode)` first calls `enable_store(android0, "0", 1)` to
disconnect/disable the gadget. It then clears the serial string and selects:

| Mode | VID:PID | Device class | `quick_vcom_num` | Function text |
|---|---|---:|---:|---|
| 1 | `0e8d:2007` | `0x02` | `1` (slot 0) | `acm` (3 bytes) |
| 2 | `0e8d:202d` | unchanged by this branch | `9` (slots 0 and 3) | `mass_storage,acm` (16 bytes) |

It then calls `enable_store(android0, "1", 1)`. Unsupported modes skip the
mode-specific function-list update and proceed to the final enable call; the
normal `meta_usb_init()` caller only supplies mode 1 or 2 from
`meta_dt_get_mboot_params()`.

The active `enable_meta_vcom()` has the same order, values, lengths and mode
branches. Mode 2 does not assign `bDeviceClass`; this is the observed stock
behavior and must not be normalized based on mode 1.

## `functions_store()` result semantics

The source callback ABI is `(device *pdev, device_attribute *attr,
const char *buf, size_t size)`; `attr` is unused. The Image takes `pdev` in
`x0`, input in `x2`, and byte count in `x3`. It obtains the `android_dev`,
locks `dev->mutex`, and returns `-EBUSY` if `dev->enabled` is set. Otherwise
it reinitializes the enabled list, copies/trims the input, splits on commas,
and resolves names against the supported-function table. Known functions are
added to `enabled_functions`; configured FFS aliases map to `ffs` at most once.

Unknown names emit a diagnostic containing `-EINVAL` but are skipped; this is
not the function's return value. On the ordinary path the mutex is unlocked
and the function returns the original `size`, including when an unknown name
was present. The active source has the same behavior. A prior sentence in
`acm-function-reconstruction-20261201.md` incorrectly said unknown names were
returned as errors; this report and that sentence correct the record.

The two names passed by the stock FASTMETA modes (`acm` and
`mass_storage,acm`) exist in the active supported-function table. This source
comparison confirms mode programming and parser control flow; it does not
attribute either mode or a host-visible endpoint to attempt #103.

No build, test, boot, flash, or device operation was performed.
