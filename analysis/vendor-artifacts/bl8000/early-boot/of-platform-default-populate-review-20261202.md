# BL8000 OF default population initcall review

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact Image callback `of_platform_default_populate_init$66fc521318b301ce76dc237d88e755ca`: VA `0xffffff8009c81bb4`, next emitted function `of_platform_sync_state_init$66fc521318b301ce76dc237d88e755ca` at `0xffffff8009c81c7c`.
- Bounded raw listing: `of-platform-default-populate-init-stock-disassembly-20261201.s`.
- Initcall inventory: `initcall-descriptor-callbacks-20261201.md`, descriptor `0x01cb8388`, level `3s` (`arch_initcall_sync`), callback CFI jump-table target `0xffffff8009271b90`.

## Image control flow

At entry, the Image calls `device_links_supplier_sync_state_pause` (`0xffffff800887e544`). `of_have_populated_dt()` is inlined as a null check of the global populated-tree pointer; if null, the function returns `-ENODEV`. On the normal path, it scans `reserved_mem_matches` with `of_find_matching_node_and_match` (`0xffffff8008e7075c`), creates a platform device for each match via `of_platform_device_create_pdata` (`0xffffff8008e72bb8`), then looks up `/firmware` using `of_find_node_opts_by_path` (`0xffffff8008e70320`). If found, it calls `of_platform_populate` (`0xffffff8008e73320`) with null matches/lookup/parent and drops the node reference.

It next calls `fw_devlink_pause` (`0xffffff800887eff4`), then `of_platform_default_populate` (Image entry `0xffffff8008e73428`, call target raw offset `0xdf3320`) with all-null arguments, followed by `fw_devlink_resume` (`0xffffff800887f034`). It ignores the population return values and returns zero. Thus per-node creation/population errors do not become this initcall's return value; the no-tree case is the explicit `-ENODEV` path.

The stock source candidate and Image agree on the ordered population stages. The prior active reconstruction was missing four source-level hooks: supplier sync-state pause before the tree check, fw_devlink pause/resume around default population, and `of_platform_sync_state_init`/`late_initcall_sync` to release the OF population hold. Those call sites and the late initcall have now been restored from the BL8000 donor into active `drivers/of/platform.c`. After correction, the bounded initcall source slice through its `#endif` is byte-identical to the donor (927 bytes, SHA-256 `e169da8aa1be3ecad51943fcd9deb5e417c175c154e57f87a7b9ef6cada2567d`).

## Limits

Follow-up restoration has since added the donor-backed `device`/`device_link` state fields, fwnode `add_links` callback, supplier wait/sync state paths, fw_devlink pause/resume and the OF supplier parser to the active source tree. Active `drivers/base/core.c` and the reviewed supplier-parser body in `drivers/of/property.c` now match the BL8000 donor byte-for-byte; the interface fields/declarations are restored in active headers. `clk_sync_state` and `regulator_sync_state` source candidates are also restored. Their full dependency/layout parity against the Image remains open, as does matching every called initcall and supplier parser against instructions. The initcall map and body establish when OF population is attempted, not which nodes existed in the final LK-edited #103 tree or which platform devices successfully bound. The exact #103 FDT and downstream probe outcomes remain open. No build, test, device operation, or flash was performed.
