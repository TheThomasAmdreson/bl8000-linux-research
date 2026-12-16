# Factory `device_del()` supplier-wait list removal — Image/source correction

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory exact symbol: `device_del` at `0xffffff8008880714`.  
Active source: `drivers/base/core.c`; source SHA-256 at the time of the initial edit was `1eda0da315a4926c028b9a3732e8f7e0b807b1c1a2a6d2784967633f43bcd76a`. After correcting the edit location, current SHA-256 is `6d6d986d5c6cc92e1cbdc39d9a7e53bd28e85680a9633753802c5e3d7d24c21a`.

## Saved evidence

Reused the same batch raw/pseudocode/reference export produced from the saved
Ghidra 12.2 project in read-only/no-analysis mode:
`device-del-unregister-image-evidence-20261214.json`, SHA-256
`7020d28b454e14af5e6e0a243c727defa1afcca08d963573caff8e7ca413356b`. No new Ghidra export was needed.
Factory instructions at `0xffffff80088809d0..0xffffff8008880a14` cover the
`wfs_lock` critical section; `0xffffff80088809d4..0xffffff8008880a08` covers
validation, unlink, poison stores and unlock. The inlined `device_links_purge()`
branch uses the same saved function body that also supported the preceding
fwnode-cleanup report.

## Checked Image/source difference

The active helper `device_links_purge()` in `drivers/base/core.c:1162–1168`
called `list_del_init(&dev->links.needs_suppliers)` under `wfs_lock`. In the
factory body, the corresponding list head is `dev+0xe0`, consistent with
`dev_links_info.needs_suppliers`. The Image calls the list-entry validator,
conditionally unlinks the neighbors, then stores `LIST_POISON1` and
`LIST_POISON2` to the removed entry's `next`/`prev` fields before unlocking.
That is `list_del()` behavior. `list_del_init()` instead rewrites both fields
to the list-head address after deletion, which the factory instructions do not
do. The active `include/linux/list.h` implementations confirm that distinction.

The loops after the `wfs_lock` section also match active
`device_links_purge()` at bounded control-flow scope: under the device-link
write lock, the Image walks supplier links in reverse and warns on ACTIVE
state, then walks consumer links in reverse and warns unless state is DORMANT
or NONE, deleting each through exact factory `__device_link_del()`; it then
releases the write lock.

## Minimal source correction and limits

Changed the `needs_suppliers` removal in `device_links_purge()`
(`drivers/base/core.c:1167`) from `list_del_init()` to `list_del()` to preserve
the Image's poison stores. During review of the diff, the first edit was found
to have matched the earlier same-expression call in `device_links_driver_bound()`
instead. That unrelated call was restored to `list_del_init()`; only the
`device_links_purge()` call now uses `list_del()`. The final diff was checked
to confirm both locations. This is a confirmed behavior correction, not a
runtime-failure diagnosis. It does not prove a later re-registration path or
compiled ABI. No #103 evidence was used. No build, test, config generation,
device access, boot, or flash was performed.
