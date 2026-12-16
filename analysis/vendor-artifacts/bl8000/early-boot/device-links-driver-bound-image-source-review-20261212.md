# `device_links_driver_bound` supplier transition — Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS symbol/address: `device_links_driver_bound`, VA `0xffffff800887e838` (Image offset `0x7fe838`).  
Active source: `drivers/base/core.c`, SHA-256 `eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`.

## Evidence inventory

Reused the complete bounded raw listing `device-links-driver-bound-stock-disassembly-20261201.s`, SHA-256 `f551664b44eb53f4b73d8c742f07ea0ead8fcb5e54d98db06e4beb09c3db2c5f`, and the adjacent `__device_links_no_driver` listing. The prior source-gap ledger supplies already resolved helper identities and field offsets. No pseudocode or standalone entry-xref export is retained for this function; neither is needed for this bounded branch comparison. The input symbol/address is cross-checked against `android-device-link-kallsyms-20261201.txt`.

## Branch comparison

1. **Clear supplier-wait membership.** Image takes `wfs_lock`, removes and reinitializes `dev->links.needs_suppliers` at `dev+0xe0`, unlocks, then takes the device-links write lock. This matches the first block of `device_links_driver_bound()` at source lines 740-745.
2. **Make incoming consumer links available.** Image walks `dev->links.consumers` from `dev+0xd0`. Unmanaged links are skipped. Managed links already in CONSUMER_PROBE (`2`) or ACTIVE (`3`) are left alone. Other managed links take the WARN_ON path unless DORMANT (`0`), then transition to AVAILABLE (`1`). If AUTOPROBE_CONSUMER (flag bit 5) is set, Image calls `driver_deferred_probe_add(link->consumer)`. This matches source lines 747-771.
3. **Schedule or defer this device's sync-state callback.** With `defer_sync_state_count != 0`, Image puts the device on the deferred-sync list; otherwise it calls `__device_links_queue_sync_state(dev, &sync_list)`. This is source lines 773-777. The queue helper's eligibility, `state_synced`, reference, and local-list details are independently tracked; this report does not re-audit its body.
4. **Update outgoing supplier links.** Image walks `dev->links.suppliers` safely because links may be deleted. Unmanaged links are skipped. A managed SYNC_STATE_ONLY link clears MANAGED, sets status NONE, drops its kref through the link-delete path, and still processes the supplier for sync-state scheduling. A normal managed link is expected to be CONSUMER_PROBE (`2`) and becomes ACTIVE (`3`). For each supplier it defers or queues `sync_state` according to `defer_sync_state_count`. This matches source lines 779-816 and the stated `DL_FLAG_SYNC_STATE_ONLY` drop contract.
5. **Publish the bound state and flush after unlock.** Image writes `dev->links.status=DL_DEV_DRIVER_BOUND` (`2`) at `dev+0x104`, releases the write lock, then calls `device_links_flush_sync_list(&sync_list, dev)`. This matches source lines 818-824 and avoids invoking sync-state callbacks while holding the global write lock.

The warning branches resume through the normal continuation when the kernel warning handler returns; they do not change the stated state-transition order. `device_links_driver_bound()` is reached by the successful driver-probe path documented in the existing `really_probe` report. The supplier-specific T-PHY probe's runtime success is not inferred here.

## Result and limits

The saved Image main CFG matches active source at bounded semantic scope for supplier-wait removal, incoming consumer-link transitions, AUTOPROBE retry scheduling, sync-state queue/defer branches, outgoing supplier-link activation/removal, final device-link status, lock release, and post-unlock flush. No source discrepancy or patch is indicated.

This does not independently close `device_links_no_driver()`, outlined link/refcount/list and sync-state helper bodies, CFI callback targets, or MTU3's runtime probe result. Exact #103 provider-list/first-errno attribution is not a closure requirement. No build, config generation, test, device operation, boot, or flash was performed.
