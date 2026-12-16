# `device_link_add()` supplier-ready/cycle gate — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Image symbol: `device_link_add`, function entry/Image offset `0x7fdc3c`; selected instructions `0x7fdcec..0x7fdd68`.  
Saved raw listing: `device-link-add-stock-image-disassembly-20261201.s`, SHA-256 `ff8c86b7900d7f55dfc15c1589a79b1849f7a5f2cd9d30cbd113176ad7d7c771`.  
Active source: `drivers/base/core.c`, SHA-256 `eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`, lines 332–347 and 472–473. Factory config evidence includes `CONFIG_PM_SLEEP=y` in `diagnostics/android-stock-boot-20261130/kernel-config.txt`.

## Compared control flow

After the public-flag normalization, Image acquires the device-links lock
(global offset `0x1da8670`) and the device-PM lock (global offset
`0x1da9968`). It tests bit 2 of the supplier state byte at `supplier+0x12c`;
the false branch rejects link creation and enters common unlock/cleanup. This
is the Image branch corresponding to the source condition
`!device_pm_initialized(supplier)` at `core.c:342`, selected under stock
`CONFIG_PM_SLEEP=y`, where `device_pm_initialized()` reads
`dev->power.in_dpm_list` (`drivers/base/power/power.h:114–117`).

When that readiness bit is set, Image next tests the normalized flags. For a
`SYNC_STATE_ONLY` link (bit 7), it skips the cycle walk and proceeds. For an
ordinary link, it calls the dependency walk at Image offset `0x7fe0b4` with
`x0=consumer` and `x1=supplier`; a nonzero result rejects the link, while zero
continues. This matches the source guard at `core.c:342–346`:
`!(flags & DL_FLAG_SYNC_STATE_ONLY) && device_is_dependent(consumer, supplier)`.

On either rejection, the Image unlocks both locks. If this call had acquired a
runtime-PM reference for `DL_FLAG_PM_RUNTIME|DL_FLAG_RPM_ACTIVE` and the link
result is NULL, it calls `pm_runtime_put(supplier)`; this matches
`core.c:472–473`. A failed early `pm_runtime_get_sync()` instead follows the
separate previously reviewed `pm_runtime_put_noidle()` path.

## Evidence boundary

The saved listing proves the supplier readiness branch, sync-only cycle-check
skip, dependency-walk argument order and reject/continue polarity. A focused
read-only Ghidra export now also confirms `device_is_dependent()` at
`0xffffff800887e0b4` against `core.c:108–157`, including both recursive
branches and the exact `flags == 0xc0` skip. Its incoming references and
pseudocode are recorded in
`device-is-dependent-image-refs-pseudo-20261213.json`; detailed branch mapping
is in `device-link-add-existing-new-links-image-source-review-20261212.md`.
The Image's exact byte/bit-field identity at `supplier+0x12c` with
`dev->power.in_dpm_list` is corroborated by the separate Android-extended
`struct device`/`dev_pm_info` layout report. This closes only the dependency
helper's static body comparison. Other `device_link_add()` helpers and
runtime supplier readiness/list state remain outside this check.

No source change is warranted by the checked branch shape. No conclusion
depends on attempt #103. No build, test, config generation, device action,
boot or flash was performed.
