# `platform_drv_probe` Image/source review — MTU3 callback dispatch

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS function: `platform_drv_probe$19754a7a35d53b12a9d180bfe567e9fd`, VA `0xffffff80088897b0`, Image offset `0x8097b0`; next symbol `platform_drv_probe_fail$19754a7a35d53b12a9d180bfe567e9fd` at VA `0xffffff8008889aa4`.  
Active source: `drivers/base/platform.c`, SHA-256 `a93d022205066fb569b9cb2fad095179238a0722f7f3ba1aa902edcac165cc9a`, lines 578–604.

## Evidence and export decision

The saved Ghidra archive was queried read-only with `analyzeHeadless -readOnly -noanalysis`; no Image import or reanalysis was performed. Before the query, raw instructions and a complete function-entry xref list were missing for this address; pseudocode was not required for branch mapping. The resulting bounded function body is `0xffffff80088897b0..0xffffff8008889897` (0xe8 bytes), with entry references from CFI table VA `0xffffff80092726d0` and data address `0xffffff80092b35d0`. The complete instructions, entry refs and call refs are retained in `platform-drv-probe-ghidra-readonly-export-20261212.txt`, SHA-256 `52993008f0fa3f24750ad17c7dc4b3725801945ae8e8ed4cbce96b1317cd4f2d`.

Factory KALLSYMS resolves the direct targets: `of_clk_set_defaults` at `0xffffff80086bdda8`, `dev_pm_domain_attach` at `0xffffff8008892240`, `_dev_warn` at `0xffffff80088827e8`, `dev_pm_domain_detach` at `0xffffff80088922bc`, and `__cfi_slowpath` at `0xffffff8008372bc8`. The lookup output is `platform-drv-probe-stock-kallsyms-lookup-20261212.txt`.

## Branch comparison

The Image uses `x0 = struct device *`; its `driver` pointer is loaded from `dev+0xa8` and the OF node from `dev+0x2f8`.

| Image offsets | Verified Image behavior | Active C correspondence |
|---|---|---|
| `0x8097c4..0x8097d4` | Call `of_clk_set_defaults(dev->of_node, false)`; return immediately for a negative result. | `platform_drv_probe()`, lines 584–586. |
| `0x8097d8..0x8097f0` | Call `dev_pm_domain_attach(dev, true)`; preserve the result; branch to shared exit for any nonzero value. | Lines 588–590 and `out:`. |
| `0x8097ec..0x809810` | If attach returned `-EPROBE_DEFER` and `prevent_deferred_probe` at `driver+0xb0` is set, warn and convert the result to `-ENXIO`. | Lines 599–602. Other attach errors pass through. |
| `0x80982c..0x809850` | If platform driver's `probe` callback is null, return success. Otherwise load it from the enclosing `platform_driver` start (`device_driver * - 0x28`) and call it with the `platform_device *` (`device * - 0x10`). | Lines 579–580 and 592–593. The negative offset and device adjustment match the embedded structures. |
| `0x809850..0x809870` | On callback error, call `dev_pm_domain_detach(dev, true)`; if the error is `-EPROBE_DEFER`, branch through the same `prevent_deferred_probe` check and possibly convert it to `-ENXIO`. | Lines 594–596 and 599–602. |
| `0x809874..0x809894` | Before indirect callback, compiler-generated CFI checks the function target; invalid group path calls `__cfi_slowpath`, valid path executes `blr`. | Consistent with factory `CONFIG_CFI_CLANG=y`; source-level callback dispatch is `drv->probe(dev)`. This is compiler instrumentation, not a C branch to reproduce manually. |

The verified `mtu3_driver` object stores its `mtu3_probe` CFI thunk in the outer platform-driver `.probe` slot (see `mtu3-system-pm-callback-registration-image-data-crosscheck-20261211.md`). Its generic `device_driver.probe` slot is installed as `platform_drv_probe` during `__platform_driver_register()`. Combined with the preceding `platform_match()` and exact MTU3 OF-table/FDT match, this closes the static factory route into `mtu3_probe()`.

For this exact driver, the defer-conversion guard is false. The factory `mtu3_driver` object has an all-zero `id_table` pointer at `+0xd0` and `prevent_deferred_probe = 0` at `+0xd8`; the raw field bytes are retained in `mtu3-platform-driver-defer-flag-image-bytes-20261212.hex`. The active `__platform_driver_register()` at lines 635–650 installs the generic callbacks but does not set this flag. MTU3 uses `module_platform_driver(mtu3_driver)`, not `__platform_driver_probe()`, the latter being the source path that explicitly sets `prevent_deferred_probe = true`. Therefore the platform wrapper preserves `mtu3_probe()`'s `-EPROBE_DEFER` return instead of converting it to `-ENXIO`; the already-reviewed `__device_attach_driver()` path can then queue it for deferred retry. This is factory static state and source flow, not attribution of an individual run.

## Result and limits

The branch order, wrapper arguments, optional callback, callback-error detach, and defer-to-`-ENXIO` policy match active source at bounded semantic scope. No source discrepancy or patch is indicated. Static evidence establishes the factory Image's callback route; it does not claim that a runtime registration or bind occurred in a particular attempt. No build, test, config generation, device operation, boot, or flash was performed.
