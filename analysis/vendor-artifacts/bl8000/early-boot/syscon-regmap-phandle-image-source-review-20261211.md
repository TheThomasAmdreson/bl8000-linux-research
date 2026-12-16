# `syscon_regmap_lookup_by_phandle()` exact Image/source review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence identity

- Exact KALLSYMS entry: `syscon_regmap_lookup_by_phandle` at VA `0xffffff8008c04e18` (Image offset `0xb84e18`).
- Saved Ghidra export from existing corrected project in `-readOnly -noanalysis`: `syscon-regmap-phandle-image-export-20261211.txt`, SHA-256 `c6996be748fc0275672f673e897791448f9c71bb8e0c233835530d00f7c306ec`.
- Active implementation: `sources/linux-4.19.191-stock-reconstruction/drivers/mfd/syscon.c::syscon_regmap_lookup_by_phandle()`.

## Wrapper behavior

The exact Image body `0xffffff8008c04e18..0xffffff8008c04e47` has ABI `(device_node *np, const char *property)`:

- If `property != NULL`, call `of_parse_phandle(np, property, 0)`; otherwise use `np` directly.
- If the resulting node is NULL, return `-ENODEV` (`ERR_PTR(-19)`).
- Otherwise call `syscon_node_to_regmap(node)` and return its result.

This matches the active source wrapper, including first-phandle index zero and direct-node behavior for a NULL property. Node reference release is config-dependent (`of_node_put()` may inline to a no-op without `CONFIG_OF_DYNAMIC`); this note does not assert a factory option from this wrapper alone.

## Closure limit

This closes only the lookup wrapper. `of_parse_phandle()`, node-reference semantics, `syscon_node_to_regmap()`, its cache/list synchronization and `of_syscon_register()` path, and the actual `pwr-regmap` node's runtime availability still need coverage. For the MT6877 PLL registration path, the caller normalizes an error pointer to NULL, so lookup failure alone need not fail per-clock registration; it may change later power-status behavior. This evidence does not establish a successful regmap provider or runtime clock operation.

No kernel source/config changes, build, test, config generation, phone operation, or flash was performed.
