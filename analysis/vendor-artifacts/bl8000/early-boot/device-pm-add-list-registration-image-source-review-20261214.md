# Factory `device_pm_add()` list-registration branch — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS: `device_pm_add`, VA `0xffffff8008896ad4`, Image offset `0x816ad4`; body ends `0xffffff8008896bcf`.  
Known caller: `device_add()` call at `0xffffff80088800c4`.  
Saved evidence reused: `device-pm-add-image-export-20261213.txt` (raw instructions and pseudocode) and `device-pm-add-image-xrefs-20261213.tsv` (two recorded entry references). No new Ghidra export was needed.  
Active source: `drivers/base/power/main.c:124–143`, `include/linux/list.h:32–94`, `include/linux/pm.h:585–610`.

## Checked branch

The Image's first gate reads bit 7 of the device power flags at `dev+0x12c`; if set, it returns without entering the PM list setup. This maps to `device_pm_not_required(dev)` / `no_pm` in active source and is consistent with the separate Image/source review of the `no_pm` producer and consumers.

Otherwise the Image conditionally emits the `PM: Adding info for %s:%s` debug message, calls `device_pm_check_callbacks(dev)` before taking the PM list mutex, then locks the same mutex used around `dpm_list`. Under the lock it checks `dev->parent` and the parent's `is_prepared` flag (bit 3 at parent `+0x12c`); when set, it selects the parent's device name and calls the warning helper with `parent %s should not be sleeping`. This matches the active `pr_debug()`, callback-check, mutex, and parent-warning order in `device_pm_add()`.

The list node is `dev->power.entry` at `dev+0x138`. The Image calls `__list_add_valid(entry, dpm_list.prev, &dpm_list)` and only performs the four link stores when the helper returns true. It then sets `dev->power.in_dpm_list` (bit 2 at `dev+0x12c`) regardless of the helper result, and unlocks. Active `list_add_tail()` calls `__list_add()`, which has the same validation gate and returns early before the link stores on false; `device_pm_add()` then unconditionally sets `in_dpm_list = true`. The archived same-build config has `CONFIG_DEBUG_LIST=y`, consistent with the out-of-line validator call in the Image. This is branch-for-branch source-semantic agreement, including the validator-false bookkeeping behavior; it does not assert that the validator returned either value in any boot.

`device_pm_check_callbacks()` is separately compared to active source in `device-pm-check-callbacks-image-source-review-20261214.md`; this report treats that helper as a call and does not duplicate its internal review. The return behavior of mutex/diagnostic helpers is not expanded here.

## Result and limits

No source discrepancy was found and no source patch was made. This closes the bounded `device_pm_add()` PM-list insertion branch relevant to the `device_add()` call path. It does not establish whether the factory MTU3 device reached `device_pm_add()`, the runtime `no_pm` or parent-prepared values, list-validation outcome, PM-list membership, or any sysfs/runtime-PM result. No #103 pstore or runtime observation is used. No build, test, config generation, device action, boot, or flash was performed.
