# Factory OF platform-device creation failure unwind — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS: `of_platform_device_create_pdata` VA `0xffffff8008e72bb8`.  
Active source `drivers/of/platform.c` SHA-256:
`78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`.

## Evidence facets

Reused the full saved raw function body in
`of-platform-device-create-pdata-stock-disassembly-20261202.s` (Image offsets
`0xdf2bb8..0xdf2ca0`) and the exact call targets from the existing
`of-platform-device-create-pdata-image-source-review-20261212.md`. The raw
listing contains the complete return and cleanup branches; no standalone
pseudocode or full xref export is needed for this bounded control-flow
comparison. No new Ghidra export was made.

## Factory branches

The function first checks `of_device_is_available(np)`. A false result returns
NULL before setting `OF_POPULATED`. It next atomically tests/sets that flag;
an already-set flag also returns NULL without clearing a flag owned by the
existing population. After a successful set, it calls `of_device_alloc()`.
If allocation returns NULL, Image calls `of_node_clear_flag(np,
OF_POPULATED)` and returns NULL.

After allocation it sets the coherent DMA mask/bus/platform-data fields,
calls `of_msi_configure()`, calls
`of_reserved_mem_device_init_by_idx(&dev->dev, dev->dev.of_node, 0)` and
ignores that helper's result, then calls `of_device_add(dev)`. If device-add
returns nonzero, Image calls `platform_device_put(dev)`, clears the newly set
`OF_POPULATED` flag, and returns NULL. On success it returns `dev` and leaves
the populated flag set. This ordering is visible in the raw branches at
`0xdf2be0..0xdf2c18`, `0xdf2c54..0xdf2c6c`, and
`0xdf2c70..0xdf2c88`; exact targets include `of_device_alloc` at
`0xffffff8008e728b0`, `of_device_add` at `0xffffff8008e720cc`,
`platform_device_put` at `0xffffff8008889164`, and the flag helper calls at
Image offsets `0x5ce858`/`0x5ce794`.

## Active-source comparison and consequence

Active `drivers/of/platform.c::of_platform_device_create_pdata()` at lines
173–210 has the same availability and flag gates, clears the flag after
allocation or registration failure, releases a device-add failure with
`platform_device_put()`, and preserves `OF_POPULATED` on success. No source
discrepancy or patch was found.

For the factory xHCI child, this creates a precise possible static outcome:
an `of_device_add()` error results in a NULL child pointer after cleanup.
The already reviewed `of_platform_populate()` ignores the per-child result
and returns success for the non-NULL MTU3 root, so this path alone does not
turn the xHCI child registration error into an `ssusb_host_init()` failure.
Whether this branch ran, the specific errno, and any later population retry
are runtime facts and are not inferred. Static only; no build, test, config
generation, device access, boot, flash, or #103 attribution.

## Distinction from deferred driver probe

The saved `device_add()` comparison places `bus_probe_device(dev)` after the
fw_devlink supplier-link handling and after the registration error-return
branches. Therefore, if `of_device_add()` returns an error to this helper,
the helper puts the platform device and clears `OF_POPULATED` before returning
NULL; this child does not reach the later driver probe/deferred-probe path in
that attempt. A later explicit OF population could retry because the flag was
cleared, but this error alone does not create a registered device for the
driver-core deferred-probe retry queue. In contrast, if `device_add()` returns
success and `bus_probe_device()` defers at the supplier gate, the device stays
registered and fw_devlink resume can redispatch it, as documented in
`device-add-fw-devlink-before-probe-image-source-review-20261212.md` and
`fw-devlink-resume-image-source-review-20261213.md`. This is a source-level
branch distinction; no actual failure or retry is attributed to a boot.
