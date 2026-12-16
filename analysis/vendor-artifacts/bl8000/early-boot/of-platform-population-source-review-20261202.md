# OF platform population source review

> **Active-tree provenance correction (2026-12-14):** The “Source restoration” section below records the earlier donor/kernel6 source work; it is not evidence that the separate `sources/linux-4.19.191-stock-reconstruction` tree had those corrections at that time. Current active-tree control-flow parity for the factory USB route, including the later reserved-memory call, is documented with current source hashes in `of-platform-population-bl8000-usb-static-closure-review-20261214.md`. Use that report for the active reconstruction audit.

## Authority and scope

The authority for this review is the factory BL8000 kernel Image, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved disassemblies below are Image-relative raw offsets. The Xiaomi/BL8000
donor is useful for source structure, but does not override the Image.

Reviewed functions:

| Function | Image VA | Raw listing |
| --- | --- | --- |
| `of_platform_device_create_pdata` | `0xffffff8008e72bb8` | `of-platform-device-create-pdata-stock-disassembly-20261202.s` |
| `of_platform_bus_create` | `0xffffff8008e72dcc` | `of-platform-bus-create-stock-disassembly-20261202.s` |
| `of_platform_populate` | `0xffffff8008e73320` | `of-platform-populate-stock-disassembly-20261202.s` |

## Reconstructed behavior

`of_platform_device_create_pdata(np, bus_id, platform_data, parent)` checks node
availability and the `OF_POPULATED` flag, allocates a platform device, sets the
32-bit coherent DMA mask when needed, sets the platform bus and platform data,
then calls `of_msi_configure()`, `of_reserved_mem_device_init_by_idx(dev,
dev->of_node, 0)`, and `of_device_add()` in that order. The reserved-memory
initializer's return value is not tested in this function. On device-add
failure it puts the device and clears `OF_POPULATED`; the returned pointer is
NULL on failure.

`of_platform_bus_create()` is recursively used to create matched bus subtrees.
It enforces `compatible` only when `strict` is set, skips `operating-points-v2`
and already populated buses, uses auxdata when available, handles
`arm,primecell` through the AMBA helper, and recursively walks children when
the created node matches the bus match table. The recursive helper's return
status is used to stop that helper's own child walk and is returned up its
recursive chain.

`of_platform_populate(root, matches, lookup, parent)` resolves a NULL root to
`/`, returning `-EINVAL` only if no root is found. For a valid root it calls
`device_links_supplier_sync_state_pause()`, walks the root's immediate
children, calls `of_platform_bus_create(child, matches, lookup, parent, true)`
for each, and discards each call's return value. It then resumes supplier
sync-state dispatch, sets `OF_POPULATED_BUS` on the root, drops the root
reference, and returns zero. This is distinct from `of_platform_bus_probe()`
and from the recursive error handling inside `of_platform_bus_create()`.

## Source restoration

The active source at `sources/linux-4.19.191-kernel6/drivers/of/platform.c` was
updated to:

1. include `<linux/of_reserved_mem.h>` and call
   `of_reserved_mem_device_init_by_idx(&dev->dev, dev->dev.of_node, 0)` after
   MSI configuration and before device registration;
2. bracket the valid-root population walk with supplier sync-state pause/resume;
3. match the Image's top-level behavior by discarding recursive helper return
   values and returning zero after marking the root populated.

## Remaining checks and limits

This is a static function-body reconstruction, not proof that the whole OF
subsystem or all platform devices match the factory kernel. The return-value
behavior is inferred from the AArch64 register flow and branch targets in the
saved Image listing. Header availability and configuration-dependent inline
stubs are established from the active tree; no build or runtime test was
performed, consistent with the user's instruction to keep this as a static
audit and not flash during it.
