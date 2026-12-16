# Factory PM sysfs attribute groups — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Active source: `drivers/base/power/sysfs.c`, SHA-256 `5b9c979ed33939a6905ace55aee3a9c7a64603232764552e9ac514f308977974`; `include/linux/sysfs.h` defines a 40-byte `struct attribute_group`.

## Evidence and table addresses

The saved `dpm_sysfs_add()` export already supplied its four group arguments
and call order. Its only missing facet was the initialized table content. A
single Ghidra 12.2 read-only/no-analysis pass exported the four group records,
attribute-pointer arrays, attribute structures and recorded references:

- Group structure bytes: `dpm-sysfs-group-table-image-bytes-20261214.txt`,
  SHA-256 `75a6905d4555d84897b43ac8f87757661b1825c6d2ad8009743aeda3ff93e469`.
- Batched groups and attribute tables: `dpm-sysfs-attribute-groups-image-evidence-20261214.tsv`,
  SHA-256 `5d4ef095ab7b17de89180528e0e1075446ef3e5a1723c44317ec1e06f3cda0fb`.

The four group objects all name the
`power` directory and appear in the same order passed by the factory function:

| Factory group VA | Active-source mapping | Factory attributes |
|---|---|---|
| `0xffffff8009a9afc0` | `pm_attr_group` | Empty. Its `attrs` points to BSS `0xffffff800a192bd0`, outside Ghidra's file-backed memory. KALLSYMS places `pm_runtime_init.__key` at `0xffffff800a192bd8`, immediately after the one pointer slot. `CONFIG_PM_ADVANCED_DEBUG=n` in the matching-banner stock config and the active `power_attrs[]` conditional both select the sole NULL terminator. The Image entry code clears BSS; exact initial BSS value is a startup-derived fact, not bytes exported from the file. |
| `0xffffff8009a9afe8` | `pm_runtime_attr_group` | `runtime_status` (0444), `control` (0644), `runtime_suspended_time` (0444), `runtime_active_time` (0444), `autosuspend_delay_ms` (0644), then NULL. |
| `0xffffff8009a9b010` | `pm_wakeup_attr_group` | `wakeup` (0644), `wakeup_count`, `wakeup_active_count`, `wakeup_abort_count`, `wakeup_expire_count`, `wakeup_active`, `wakeup_total_time_ms`, `wakeup_max_time_ms`, `wakeup_last_time_ms` (the latter eight 0444), then NULL. |
| `0xffffff8009a9b038` | `pm_qos_latency_tolerance_attr_group` | `pm_qos_latency_tolerance_us` (0644), then NULL. |

The mode values above come from each Image `struct device_attribute` record;
`0x0124` is octal 0444 and `0x01a4` is octal 0644. All four records have
NULL visibility callbacks and binary-attribute arrays. The shared `power`
directory name is read from the Image string at `0xffffff8009a9afb8`.

## Comparison with active source and config evidence

The lists and order match `drivers/base/power/sysfs.c:566–641`:
`power_attrs[]`, `runtime_attrs[]`, `wakeup_attrs[]`, and
`pm_qos_latency_tolerance_attrs[]`. The omitted advanced-debug entries are
consistent with `CONFIG_PM_ADVANCED_DEBUG=n`; the absent
`wakeup_prevent_sleep_time_ms` is consistent with `CONFIG_PM_AUTOSLEEP=n`.
Both selectors are unset in the active BL8000 defconfig and default to off in
the corresponding Kconfig paths. The captured stock kernel config with the
matching full `linux_banner` also records both unset and `CONFIG_PM_SLEEP=y`.
These config facts corroborate the Image table comparison; the captured config
is not a cryptographic binding to the Image.

No Image/source table discrepancy was found, and no source or defconfig change
is indicated. This closes the four `dpm_sysfs_add()` group-content tables at
bounded static scope; it does not prove which conditional groups were merged
for a particular runtime device or whether sysfs operations succeeded.

## Limits

The Ghidra project did not map the BSS target `0xffffff800a192bd0`; the empty
base table is derived from the exact group pointer, the adjacent KALLSYMS
boundary, zeroing of the factory BSS, and the same-build config/source
condition. No runtime sysfs result, PM callback state, attempt #103 condition,
compiled-object parity, build, test, config generation, device access, boot or
flash is claimed.
