# `of_device_add` stock Image review

Factory Image: SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Exact Image KALLSYMS: `of_device_add` at `0xffffff8008e720cc`; next function
`of_dma_configure` at `0xffffff8008e7210c`. Raw instructions are in
`of-device-add-stock-disassembly-20261202.s`.

ABI: `x0 = struct platform_device *ofdev`. The Image checks
`ofdev->dev.of_node` (offset `+0x308`) and traps with `BUG_ON` if null. It sets
`ofdev->name` from `dev_name(&ofdev->dev)`, stores `PLATFORM_DEVID_NONE` (`-1`)
in `ofdev->id`, computes `of_node_to_nid(ofdev->dev.of_node)`, passes that
result to `set_dev_node(&ofdev->dev, nid)`, and returns `device_add(&ofdev->dev)`.
There is no extra registration logic in this wrapper; device-link creation and
probe dispatch happen in the generic driver core path.

These operations and order agree with active
`sources/linux-4.19.191-kernel6/drivers/of/device.c`; no source change was
needed. The exact node NUMA result and downstream `device_add`/driver binding
outcome depend on the final #103 tree and runtime state, which this static
slice cannot establish. No build/test/device/flash.

## Active reconstruction tree recheck (2026-12-12)

The earlier source-path line above names the comparison tree that was used
when this note was first written. I rechecked the same bounded function in
the currently active tree,
`sources/linux-4.19.191-stock-reconstruction/drivers/of/device.c`
(`of_device_add()`, lines 56–74; SHA-256
`3ccc1cc0540776540bec672be0e6d8f3c91f2d807204871333ea33ba3264e5b7`).
Against factory Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`,
symbol VA `0xffffff8008e720cc` / Image offset `0xdf20cc`, the checked branch
also matches this active source: non-NULL `dev.of_node` guard; name selection
and write; `PLATFORM_DEVID_NONE`; NUMA node assignment; then
`device_add(&ofdev->dev)` with its return propagated. The Image inlines the
small name/NUMA helpers in this build; the wrapper's decisive downstream call
is at offset `0xdf20fc`. The immediately called generic `device_add()` path
has separate bounded reviews. This closes only this wrapper's source-semantic
comparison; it does not claim compiled-object identity or runtime device
registration. No active-source discrepancy was found and no edit was needed.
