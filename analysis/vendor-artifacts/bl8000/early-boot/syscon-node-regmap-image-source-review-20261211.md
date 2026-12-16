# `syscon_node_to_regmap()` and inlined syscon registration review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence identity

- Exact KALLSYMS entry: `syscon_node_to_regmap` at VA `0xffffff8008c04a10` (Image offset `0xb84a10`). The next function boundary is `0xffffff8008c04e18` (`syscon_regmap_lookup_by_phandle`).
- The saved Ghidra export is from the corrected persistent project, queried `-readOnly -noanalysis`: `syscon-node-regmap-image-export-20261211.txt`, SHA-256 `dde4cef3cd0362fa8992e1626f5293df05886cc5caf426a65d85cf4b22ad4792`.
- Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/mfd/syscon.c` (`syscon_node_to_regmap()` and static `of_syscon_register()`).
- Factory config evidence: `stock-config-olddefconfig-20261205.config` has `# CONFIG_HWSPINLOCK is not set`.

## Cache and registration control flow

The exact Image range is `0xffffff8008c04a10..0xffffff8008c04d73`. The Image scans the global syscon list while holding its spinlock and compares each cached node pointer with `np`. A match unlocks and returns the cached entry's regmap. If there is no match it unlocks and runs the equivalent of `of_syscon_register(np)` inline:

1. Require compatible `syscon`; a mismatch returns `-EINVAL`.
2. Allocate a 0x20-byte syscon record; allocation failure returns `-ENOMEM`.
3. Translate memory resource 0 and map it with the ARM64 device-map protection selected by the same `PTE_NG` capability path reviewed for `of_iomap()`. Translation/map failure becomes `-ENOMEM` and frees the record.
4. Read `big-endian`, `little-endian`, or `native-endian` boolean properties in priority order, then parse `reg-io-width` with fallback 4. The resulting regmap config uses `reg_stride=width`, `val_bits=width*8`, and `max_register=resource_size-width`.
5. Call `regmap_init_mmio(NULL, base, &config)`. An error is logged, the mapping is released, the record is freed, and the original error is returned.
6. On success, store regmap and node in the record, insert it into the global cache under the spinlock, and return the record. The wrapper converts that record to `entry->regmap` and propagates an error pointer unchanged.

These branches match the active source's `syscon_node_to_regmap()` plus `of_syscon_register()` at bounded control-flow level. The source also contains an `of_hwspin_lock_get_id()` path before `regmap_init_mmio()`. The factory Image has no corresponding call in this range. Its omission agrees with the captured factory config: when `CONFIG_HWSPINLOCK` is off, the active header provides an inline `of_hwspin_lock_get_id()` returning 0, and the source condition `ret > 0 || (IS_ENABLED(CONFIG_HWSPINLOCK) && ret == 0)` is false. Thus no hwspinlock fields are set and there is no source/Image mismatch for the factory config.

## Implication for optional clock power regmaps

The clock caller can lazily create a syscon regmap from a referenced `pwr-regmap` node when none is cached. An invalid compatible, resource, mapping or regmap initialization can produce an error pointer; the previously reviewed PLL helper converts this lookup error to NULL. Therefore this optional power metadata path may lose power-status checking without failing PLL registration. No claim is made that every `pwr-regmap` provider initializes successfully, that the relevant nodes were final-FDT-identical in #103, or that runtime gate/PLL operations succeeded.

## Remaining callees

This closes the cache/registration control flow, not the inner callees: OF compatible/property/resource parsing, ioremap/page-table implementation, `regmap_init_mmio()` and regmap operations, spinlock implementation, and runtime resource/provider success remain outside this bounded comparison.

No kernel source/config changes, build, test, config generation, phone operation, or flash was performed.

## Subsequent callee closure

The earlier remaining-callees paragraph is superseded for the syscon MMIO
regmap path by `regmap-mmio-image-source-review-20261211.md`,
`regmap-core-init-image-source-review-20261211.md`, and
`regmap-operation-path-image-source-review-20261211.md`. Those reports close
the MMIO context/core initialization, selected 32-bit accessors and
syscon-specific read/write callback chain at bounded semantic scope. OF/iomap
dependencies, exact #103 FDT/resource identity and runtime provider success
remain subject to the limits recorded in the boot-critical checklist.
