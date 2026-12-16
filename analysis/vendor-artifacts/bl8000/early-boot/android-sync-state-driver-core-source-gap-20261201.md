# Android device-driver ABI and sync-state source gap — 2026-12-01

## Exact Image identity

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## ABI evidence and source restoration

The first pass incorrectly treated the stock `platform_match` ID-table access at `x1+0xa8` as unexplained. The BL8000 Android source reference `sources/bl8000-linux-4.19/include/linux/device.h` supplies an Android ABI extension that explains the exact machine offsets, and the relevant source was checked against the Image:

- `device_driver.sync_state` follows `probe`; this shifts `remove` and `shutdown` by one pointer.
- Four trailing `ANDROID_KABI_RESERVE` 64-bit slots extend `sizeof(struct device_driver)` from upstream `0x80` to `0xa8`.
- `platform_driver` embeds this structure at object `+0x28`, so its `id_table` is at object `+0xd0`; when `platform_match` receives the embedded `device_driver *`, the same field is at `x1+0xa8`.
- Stock `__platform_driver_register` (`0x809768`) writes callbacks at object `+0x60/+0x70/+0x78`; their CFI targets are `platform_drv_probe` (`0x11f26d0`), `platform_drv_remove` (`0x11f27b0`), and `platform_drv_shutdown` (`0x11eb0fc`). These positions match the `sync_state`-extended structure. The OF table remains at object `+0x50`.
- The adjacent KALLSYMS objects `mtk_disp_pwm_driver` (`0x1d0d9b0`) and `genericbl_driver` (`0x1d0da90`) are separated by `0xe0`; `mtk_wdt_driver` (`0x1d23fc0`) and `___modver_attr.4779` (`0x1d240a0`) are also separated by `0xe0`. This is consistent with the Android-extended platform-driver size `0xe0` (`callbacks 0x28 + driver 0xa8 + id_table 8 + bool/padding 8`). It is corroborating size evidence, not by itself proof of exact symbol-object boundaries.
- `platform_bus_type` has its match CFI pointer at `+0x30`. The Android `bus_type.sync_state` member follows `probe` and shifts later callbacks; four KABI reserve slots preserve its Android size. The active reconstruction header now restores `sync_state` and the reserve slots.

The active reconstruction now includes `include/linux/android_kabi.h` and restores the Android additions to `struct bus_type`, `struct device_driver`, `struct device`, `struct device_link`, and `struct dev_links_info`. `device_initialize()` initializes the added `needs_suppliers` and `defer_sync` list heads. These header/layout edits reconcile the observed driver/core ABI; full corresponding behavior is still pending below. No build or test was run.

## Stock sync-state symbols and initcall evidence

Exact Image KALLSYMS and initcall tables establish these stock routines:

| Function | Image offset | Role evidenced by name/call flow |
|---|---:|---|
| `device_links_supplier_sync_state_pause` | `0x7fe544` | defer provider sync-state dispatch |
| `device_links_supplier_sync_state_resume` | `0x7fe584` | release defer count and flush eligible suppliers |
| `sync_state_resume_initcall` | `0x7fe820` | late-initcall resume path; descriptor `0x1cb9d58` |
| `of_platform_sync_state_init` | `0x1c01c7c` | OF population resume path; descriptor `0x1cb9f18` |
| `clk_sync_state` | `0x63139c` | clock subtree reconciliation |
| `regulator_sync_state` | `0x674fc4` | regulator supply reconciliation |

The BL8000 source reference places `device_links_supplier_sync_state_pause()` at the beginning of `of_platform_default_populate_init` (`arch_initcall_sync`) and `device_links_supplier_sync_state_resume()` in `of_platform_sync_state_init` (`late_initcall_sync`). `drivers/base/core.c` also defines an initial defer count of 1 and a `sync_state_resume_initcall` at `late_initcall`; the two resumes balance the initial hold and OF-population hold. The donor `clk_sync_state` walks root and orphan clock trees under the prepare lock and disables/unprepares held provider subtrees whose `need_sync` is set. `regulator_sync_state` walks the regulator class and releases proxy-consumer requests once supplier state is synchronized. The reconstruction initially lacked these paths; their current source-presence status is recorded in the later restoration ledger below.

The exact Image also has `fw_devlink_pause` (`0x7feff4`), `fw_devlink_resume` (`0x7ff034`), and `of_link_to_suppliers` (`0xdf4e84`), plus BSS state `defer_sync_state_count` (`0x1da85b8`), `defer_fw_devlink_lock` (`0x1da85d0`), `deferred_fw_devlink` (`0x1da85f0`), and `defer_fw_devlink_count` (`0x2112b40`). This is direct evidence that firmware-node dependency link management is part of the stock path. The initial gap inventory found none of these implementations in the active reconstruction; they are now restored as source candidates in `drivers/base/core.c`, `drivers/of/property.c`, `drivers/of/platform.c`, `drivers/clk/clk.c`, and `drivers/regulator/core.c`. KALLSYMS and the two initcall bodies prove the paths are present in the factory Image. The exact two initcall wrappers each call `device_links_supplier_sync_state_resume()` and return zero; raw instructions are in `android-sync-state-initcall-disassembly-20261201.s`. The source restoration still needs function-body comparison against the Image before boot-critical source closure can be claimed. The local BL8000 source is a candidate for logic comparison; Image instructions remain the authority.

## Current reconstruction state — 2026-12-01

The previous section describes the gap before this restoration pass. The active tree now has a source candidate for the following behaviors, ported from the BL8000 reference source and cross-checked against the factory Image symbol/initcall inventory:

| Active implementation | Interface / arguments | Reconstructed behavior | Current evidence limit |
|---|---|---|---|
| `device_link_add(consumer, supplier, flags)` — `drivers/base/core.c` | `struct device *`, `struct device *`, `u32`; `DL_FLAG_SYNC_STATE_ONLY=BIT(7)` | Allows sync-only links, excludes them from dependency-cycle ordering, preserves/upgrades existing-link semantics, queues no PM reorder for sync-only links | Image has the dependency-link/sync-state family; full instruction-by-instruction equivalence of this long function is not yet closed |
| `device_links_check_suppliers(dev)` | consumer `struct device *` | Blocks devices waiting on mandatory suppliers; treats sync-only edges separately; transitions managed supplier links into consumer-probe state | Bounded source-semantic control-flow comparison closed in the 2026-12-03 addendum below; no compiler-byte parity claim |
| `device_links_driver_bound(dev)` / `device_links_no_driver(dev)` | bound/unbound `struct device *` | Clears supplier wait, updates link states, queues eligible bus/driver `sync_state` callbacks, drops sync-only managed links after consumer bind | Both routines have bounded Image/main-CFG semantic reviews in `device-links-driver-bound-image-source-review-20261212.md` and the detailed branch map below; outlined helper internals remain separate |
| `fw_devlink_link_device(dev)`, `fw_devlink_pause()`, `fw_devlink_resume()` | device pointer; pause/resume are ref-counted `void` APIs | Parses fwnode `add_links`, tracks mandatory/optional unresolved suppliers and defers population-time probes | Exact symbols are present; defer global/list operation sequence still needs disassembly audit |
| `of_fwnode_add_links(fwnode, dev)` → `of_link_to_suppliers(dev, node)` | fwnode/device; recursively walks a node and available children | Parses recognized supplier properties and creates normal or sync-only links; exposes `.add_links` in OF operations | All 22-entry order, standard/custom parser wrappers, shared phandle iterator/helper core, recursive error aggregation, disabled/ancestor decisions, and diagnostic/CFI target identities have direct Image evidence. Bounded main-CFG/source-semantic parity is now closed by `of-supplier-links-main-cfg-image-source-review-20261212.md`; individual callback/helper internals and downstream probe paths remain distinct. |
| `of_platform_default_populate_init()` / `of_platform_sync_state_init()` | initcalls | Pauses sync-state during OF population; brackets default population with fw_devlink pause/resume; late sync initcall resumes | Direct population body and both resume wrappers/descriptors are disassembled; lower-level DT population/probe outcomes and per-attempt DT attribution remain open |
| `clk_core_hold_state`, `clk_sync_state` | core pointer; callback receives provider `struct device *` | Keeps boot-enabled clocks enabled for a provider with a sync-state callback, then recursively releases held clocks in root/orphan trees at sync-state | Exact `clk_sync_state` symbol at `0x63139c`; all clock registration/reparent branches still need body-level comparison |
| regulator proxy consumer + `regulator_sync_state(dev)` | regulator device and supplier parent device | Registers proxy boot requests at regulator registration; removes proxy requests when parent sync-state runs | Exact `regulator_sync_state` at `0x674fc4`; active source restores proxy file/header/config wiring, but Image callsites/config and proxy bodies still need comparison |

Supporting fields/APIs were added to the active reconstruction: fwnode `add_links`, `fw_devlink_pause/resume` declarations, `dev_has_sync_state()`, clock `need_sync`/`boot_enabled`, `CLK_DONT_HOLD_STATE`, regulator `proxy_consumer`, and proxy-consumer Kconfig/Makefile wiring. `device_add()` now associates the fwnode with the new device and invokes supplier-link processing before `bus_probe_device()`. Wait-list hooks and OF population initcall placement also come from the BL8000 candidate tree.

As a source-integrity check, brace-bounded comparisons against the local BL8000 reference tree found identical function text for active `device_link_add`, supplier wait-list implementation, `device_links_check_suppliers`, `device_links_driver_bound`, `__device_links_no_driver`, sync-list flushing/resume, fw_devlink resume, OF supplier parser, OF population initcalls, clock sync callback, and regulator sync callback. This confirms the port matches that candidate source for those bodies; it does not prove the reference itself matches the factory Image.

This closes the source-presence gap for the listed subsystem surfaces, **not** their exact equivalence to the Image. The Xiaomi source is not used as a device-specific oracle. No build, test, flash, reboot, or live-device operation was run. Next static work is to disassemble the Image bodies for `device_link_add`, supplier state transitions, fw_devlink/OF property parsing, and clock/regulator sync-state to verify callback order, list/field offsets, return branches, and config-gated paths. Boot audit is still open.

## Immediate source references

- Factory function addresses and `platform_match` behavior: `platform-driver-layout-watchdog-review-20261201.md` and `platform-match-stock-disassembly-20261201.s`.
- Active header edits: `sources/linux-4.19.191-stock-reconstruction/include/linux/device.h`, newly copied Android KABI macro definitions in `include/linux/android_kabi.h`.
- Candidate function bodies: `sources/bl8000-linux-4.19/drivers/base/core.c` lines around 718–945; `drivers/of/platform.c` around 524–562; `drivers/clk/clk.c` around 1431; `drivers/regulator/core.c` around 4575.

## Image instruction audit: `device_link_add` — partial, 2026-12-01

The listing `device-link-add-stock-image-disassembly-20261201.s` was generated directly from the hash-verified factory Image with an ELF wrapper for `llvm-objdump`; the wrapper does not relocate or rewrite Image bytes. KALLSYMS gives `device_link_add` at Image offset `0x7fdc3c` (kernel VA `0xffffff800887dc3c`). Its main body returns at `0x7fe0b0`; `0x7fe0b4` starts a separate helper reached from it. The listing continues through adjacent symbols and must not be read as one function past that boundary.

Confirmed by the main body:

- AArch64 calling convention inputs are `x0=consumer`, `x1=supplier`, `w2=flags`; null consumer/supplier return NULL. The return pointer is `x0`.
- It rejects caller-supplied bits outside the accepted public flag set, incompatible state-less/managed combinations, invalid `SYNC_STATE_ONLY` combinations, and `AUTOPROBE_CONSUMER` combined with either auto-remove flag. This agrees with the validation expression in the active reconstruction, including `MANAGED` being internally derived rather than accepted from callers.
- `PM_RUNTIME|RPM_ACTIVE` first calls the supplier runtime-PM get path and unwinds the reference on failure / link-creation failure.
- It conditionally adds `MANAGED`, then takes device-link and device-PM locks. Supplier initialization is checked before link creation. Reverse-dependency rejection is bypassed for `SYNC_STATE_ONLY`.
- It scans supplier-side consumer links for an existing edge. New edges allocate a zeroed link, initialize its refcount and both list nodes, store the consumer/supplier pointers and flags, establish initial status, and link it into both endpoint lists. Corrected offsets from the Image are: supplier at `+0`, supplier list node at `+8`, consumer at `+0x18`, consumer list node at `+0x20`, status at `+0x30`, flags at `+0x34`, RPM refcount at `+0x38`, and kref at `+0x3c`.
- The sync-only new-link branch skips device-list reordering and the ordinary consumer-link log path. Normal links reach `device_reorder_to_tail`. Existing-link logic can promote a sync-only link to a managed dependency and route through reordering.
- `0x7fe0b4` is called as a dependency-graph helper with two pointer arguments; its independent symbol/name/prototype and full CFG still need identification before assigning a source-level name.

This confirms substantial behavior and structure offsets against the Image, but it is not yet a full source-to-binary equivalence proof: call targets are still mostly unnamed, compiler transformations obscure some conditions, and all existing-edge, error-unwind, PM and ordering branches need a complete annotated CFG comparison. Do not mark `device_link_add` closed yet. The next audit items remain supplier state-transition routines and fw_devlink/OF parsing, followed by clock/regulator callbacks and the broader LK-to-kernel entry path.

## Image instruction audit: `device_links_check_suppliers` — partial, 2026-12-01

Listing: `device-links-check-suppliers-stock-disassembly-20261201.s`; Image offset `0x7fe400` (`x0=dev`, return in `w0`), ends at `0x7fe540`. The implementation first locks the wait-for-suppliers mutex and rejects probing with `-EPROBE_DEFER` (`-517`) when `dev->links.needs_suppliers` is non-empty and `need_for_probe` is set. Image offsets observed: `needs_suppliers` list head `dev+0xe0`, `need_for_probe` byte `dev+0x100`, device-links status `dev+0x104`.

After taking the device-links write lock it walks `dev->links.suppliers` at `dev+0xc0`. Unmanaged links are skipped. A managed link not in AVAILABLE state defers probing unless its `SYNC_STATE_ONLY` bit (bit 7) is set; in that failure case the code walks links already moved to CONSUMER_PROBE and restores them to AVAILABLE if their supplier is DRIVER_BOUND, otherwise DORMANT. The normal path writes CONSUMER_PROBE (enum value 2) to each managed link and finally writes PROBING (device-link status value 1) to `dev+0x104`. The active source implements the same high-level sequence and matches these observed offsets/flag values.

Detailed branch map from `0x7fe400–0x7fe540`:

- `0x7fe414–0x7fe454`: lock `wfs_lock`; if `needs_suppliers` at `dev+0xe0` is non-empty and `need_for_probe` at `dev+0x100` is nonzero, set return `-EPROBE_DEFER` (`-517`) and exit after unlocking. Otherwise derive `dev->links.suppliers` head (`dev+0xc0`) and release `wfs_lock`.
- `0x7fe458–0x7fe4a0`: acquire device-links lock and scan supplier links at `c_node`. Unmanaged links skip. A managed `SYNC_STATE_ONLY` link bypasses availability enforcement; every other managed link must be AVAILABLE (`1`), else switch to rollback and defer. Node-relative flags/status offsets `+0x14/+0x10` map to struct `+0x34/+0x30`.
- `0x7fe4a0–0x7fe518`: on failure, rescan supplier links, but only links currently CONSUMER_PROBE (`2`) are rolled back. If supplier `links.status` at `supplier+0x104` is DRIVER_BOUND (`2`), restore AVAILABLE (`1`). Otherwise SYNC_STATE_ONLY must be set; set DORMANT (`0`). A missing SYNC_STATE_ONLY flag emits `printk` at `0x227870`, then `brk #0x800`, and continues to the dormant write if execution resumes. Return becomes `-EPROBE_DEFER`.
- `0x7fe510–0x7fe540`: success returns 0; either path stores device link status PROBING (`1`) at `dev+0x104`, unlocks the device-links lock, and returns. The early wait-list defer path returns before taking the device-links lock or changing status.

Direct lock helpers resolve to `mutex_lock` (`0x11be594`) and `mutex_unlock` (`0x11be5e0`); warning path is `printk` (`0x227870`) plus `brk #0x800`. This confirms the `device_links_missing_supplier(dev)` rollback is inlined and the active reconstruction's high-level order, errno, and state transitions match the observed Image. The matching manual CFG audit for `device_links_driver_bound`, `device_links_no_driver`, and `__device_links_no_driver` is recorded immediately above; full source compiler-CFG equivalence and broader probe call-chain audit remain open.

## Image instruction audit: `device_links_driver_bound` — bounded main-CFG/source-semantic review, 2026-12-12

The dated focused comparison is `device-links-driver-bound-image-source-review-20261212.md`. It maps the saved full listing at Image offset `0x7fe838` / VA `0xffffff800887e838` to active `drivers/base/core.c` and closes the supplier-wait removal, incoming consumer transitions and deferred-probe enqueue, own-device and supplier sync-state defer/queue branches, outgoing normal/sync-only link handling, final DRIVER_BOUND publication, unlock, and post-unlock flush at bounded semantic scope. No source discrepancy or patch was found. This supersedes the older “partial” disposition below for this bounded scope; helper bodies, compiler-byte parity, and T-PHY runtime success are still outside it.

The exact Image SHA-256 is `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; active `drivers/base/core.c` SHA-256 at review time is `eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`.

## Historical detailed Image CFG notes (2026-12-01)

Listing: `device-links-driver-bound-stock-disassembly-20261201.s`; `x0=dev`, Image entry `0x7fe838`. The symbol `__device_links_no_driver` starts at `0x7fec40`; its instructions are included at the end of this listing and are a separate routine.

Confirmed in `device_links_driver_bound` before its return at `0x7febc8`:

- Removes and reinitializes `dev->links.needs_suppliers` at `+0xe0`, then walks outgoing consumer links from `dev+0xd0` (link supplier-side node). Managed dormant links become AVAILABLE; links already CONSUMER_PROBE or ACTIVE are left alone. `AUTOPROBE_CONSUMER` (flag bit 5) schedules deferred probing.
- Walks `dev->links.suppliers` at `+0xc0`: managed SYNC_STATE_ONLY links have the managed bit cleared and their status set to `-1` before the unlink/free helper; ordinary managed supplier links are expected to be CONSUMER_PROBE and transition to ACTIVE (`3`).
- The Image contains deferred sync-state queue bookkeeping when the global defer count at `0x1da85b8` is nonzero; otherwise it evaluates supplier readiness and queues sync callbacks. It sets device link status to DRIVER_BOUND (`2`), unlocks, and calls `device_links_flush_sync_list(local_list, dev)`.
- Corrected `struct device_link` offsets from this routine agree with the allocation/use sequence in `device_link_add`: flags `+0x34`, link status `+0x30`, consumer pointer `+0x18`; `dev` links lists/status offsets are consistent with the prior check-suppliers audit.

The bounded listing now maps the full routine's state transitions and principal helper calls, but this is still a manual compiler-CFG correspondence rather than a mechanically proven source-to-binary match. In particular, the warning/trap behavior and each list-add failure edge are retained below so later source restoration does not silently simplify them.

### Detailed Image CFG and helper map

Address intervals below refer to raw Image offsets in the listing; calls use AArch64 ABI. The function takes `x0=dev`. Be careful that list iteration keeps a pointer to the list node in a working register: for `s_node`/`c_node`, fields loaded at node-relative `+0x20/+0x28` or `+0x10/+0x14` resolve to link status/flags at struct-relative `+0x30/+0x34`. They are not evidence for the obsolete `status+0x28`/`flags+0x2c` layout.

| Image range | Observed action | Exact helper / source relation |
|---|---|---|
| `0x7fe858–0x7fe8ac` | `mutex_lock(wfs_lock)`; remove then self-link `dev->links.needs_suppliers` at `dev+0xe0`; release mutex | `mutex_lock` `0x11be594`, `__list_del_entry_valid` `0x5e3c64`, `mutex_unlock` `0x11be5e0` |
| `0x7fe8b0–0x7fe934` | Take device-link write lock; scan `dev->links.consumers` head `dev+0xd0`, with iterator at `s_node`. Filter MANAGED bit 6. States 2 and 3 are skipped; any other nonzero state warns; DORMANT 0 becomes AVAILABLE 1. AUTOPROBE_CONSUMER bit 5 calls deferred-probe enqueue with `link->consumer` | Warning calls `printk` `0x227870`, followed by `brk #0x800`; enqueue is `driver_deferred_probe_add` `0x8055e0`. Status/flags are link-relative `+0x30/+0x34` |
| `0x7fe934–0x7fe974` | Read `defer_sync_state_count` at `0x1da85b8`. If nonzero, splice `dev->links.defer_sync` (`dev+0xf0`) into global `deferred_sync` (`0x1da85c0`) after validating list pointers. A failed `__list_add_valid` branches to the shared deferred path without the splice | `__list_add_valid` `0x5e3b9c`; global count/list were independently identified in the pause/resume audit |
| `0x7fe978–0x7fe9f8` | With count zero, inspect `state_synced` bit 3 at `dev+0x370`. If not set, scan managed consumer links; any state other than ACTIVE 3 prevents queueing. When all are active, set bit 3, `kobject_get(&dev->kobj)` as the device reference, then append `dev->links.defer_sync` to the stack-local flush list | `kobject_get` `0x11aca9c`; `__list_add_valid` `0x5e3b9c`. This is the inlined `__device_links_queue_sync_state(dev, &sync_list)` logic |
| `0x7fe9f8–0x7fea78` | Iterate supplier links at `dev+0xc0`, iterator at `c_node`; skip unmanaged. SYNC_STATE_ONLY bit 7 clears MANAGED bit 6, writes state NONE `-1`, decrements the link kref, and deletes/frees the link only when the count reaches zero. Ordinary managed links must be CONSUMER_PROBE 2 or warn/trap, then become ACTIVE 3 | `refcount_dec_and_test_checked` `0x5dd92c`; `__device_link_del` `0x802a8c`; warning/trap as above. Node-relative status/flags are `+0x10/+0x14` (struct-relative `+0x30/+0x34`); kref refcount is struct-relative `+0x3c` |
| `0x7fea78–0x7feb5c` | For each supplier, nonzero defer count adds that supplier's `links.defer_sync` node to the global deferred list; zero count checks supplier `state_synced` and all managed outgoing consumer links, then sets the flag, holds a device ref, and queues it locally if every link is ACTIVE. Already-synced or blocked suppliers continue without a local callback | Inlined `__device_links_supplier_defer_sync()` / `__device_links_queue_sync_state()` logic; `kobject_get` `0x11aca9c`; list validation/add `0x5e3b9c`. WARN path at `0x7feb38–0x7feb48` |
| `0x7feb60–0x7feb7c` | Write DRIVER_BOUND 2 to `dev->links.status` at `dev+0x104`; unlock device-links lock; call `device_links_flush_sync_list(&sync_list, dev)` | `mutex_unlock` `0x11be5e0`; flush function `0x7fe710`. Passing `dev` suppresses relocking its mutex during its own probe callback |
| `0x7feb80–0x7febc8` | Check stack canary; mismatch calls `__stack_chk_fail` | `__stack_chk_fail` `0x1acdd8` |

This resolves all direct non-inline helpers seen in the routine and the two queueing/defer branches. `__list_add_valid` failure is intentionally not treated as successful insertion; the Image follows the `list_add` debug contract and omits pointer writes after a failed validation. The associated source warning behavior should remain consistent with the active `list_add` implementation. The routine is now substantially audited; remaining source-parity work is to compare each branch's exact C condition and list ordering, then close adjacent `__device_links_no_driver` and `device_links_check_suppliers` with equivalent granularity.

## Image instruction audit: fw_devlink pause/resume — initial partial review, 2026-12-01

Listing: `fw-devlink-pause-resume-stock-disassembly-20261201.s`. `fw_devlink_pause()` at `0x7feff4` locks the mutex at runtime/link address `0x1da85d0`, increments `defer_fw_devlink_count` at `0x2112b40`, and unlocks. `fw_devlink_resume()` at `0x7ff034` checks for an unmatched resume, decrements the count, and does nothing further while nested pauses remain. On the transition to zero it calls `device_link_add_missing_supplier_links()` (`0x7ff158`), splices the global deferred list at `0x1da85f0` to a local list under the mutex, unlocks, then removes each device's `defer_sync` node and invokes `bus_probe_device()` outside the mutex. This initial review left the precise splice and retry branches open; the gap is closed at bounded Image/source scope by `fw-devlink-resume-image-source-review-20261213.md` and the read-only Ghidra export indexed there. Runtime queue contents remain unknown.

## Image instruction audit: `__device_links_no_driver` — high-level match, 2026-12-01

Listing: `device-links-no-driver-stock-disassembly-20261201.s`; offset `0x7fec40`, argument `x0=dev`. It walks supplier links in reverse from `dev+0xc0` using the list's previous pointer. Unmanaged links are skipped. Managed links with AUTOREMOVE_CONSUMER (bit 1) are dropped through the link cleanup path. For other managed links, only statuses CONSUMER_PROBE (`2`) and ACTIVE (`3`) are processed: if the supplier device-link state at `supplier+0x104` is DRIVER_BOUND (`2`), status becomes AVAILABLE (`1`); otherwise SYNC_STATE_ONLY (bit 7) is required and status becomes DORMANT (`0`). The function finishes with `dev->links.status=NO_DRIVER` (`0`). These conditions, traversal direction, observed field offsets and state constants agree with active `drivers/base/core.c::__device_links_no_driver`.

The routine's instruction-level branch map is now closed against the active source candidate:

- `0x7fec58–0x7fec8c`: reverse traversal from the tail of `dev->links.suppliers` (head `dev+0xc0`, iterator at `c_node`, therefore the previous pointer is node-relative `+8`).
- `0x7fec90–0x7fecbc`: skip unmanaged links; AUTOREMOVE_CONSUMER bit 1 takes the deletion path. Otherwise `(status & ~1) == 2` admits only CONSUMER_PROBE 2 or ACTIVE 3. The supplier pointer is recovered from `c_node - 0x20`; supplier link-state `supplier+0x104 == DRIVER_BOUND(2)` changes link status to AVAILABLE 1.
- `0x7fecc0–0x7fecc8`: if supplier is not DRIVER_BOUND, SYNC_STATE_ONLY bit 7 is required (otherwise warn + `brk #0x800`); accepted sync-only link becomes DORMANT 0. The status/flags accesses are node-relative `+0x10/+0x14`, equivalent to struct-relative `+0x30/+0x34`.
- `0x7feccc–0x7fecf0`: clear MANAGED bit 6, set status NONE `-1`, decrement refcount at struct `+0x3c`; if zero, call `__device_link_del`.
- `0x7fed04`: store NO_DRIVER 0 at `dev->links.status` (`dev+0x104`) and return.

KALLSYMS resolves cleanup calls to `refcount_dec_and_test_checked` (`0x5dd92c`) and `__device_link_del` (`0x802a8c`); warning site calls `printk` (`0x227870`) and executes `brk #0x800`. There is no lock acquisition in this helper body; its public caller `device_links_no_driver` at `0x7febcc` takes the device-links write lock, handles links to consumers, calls this helper, then releases the lock. Source comments and caller sequencing agree with this lock contract.

### Public `device_links_no_driver` caller

The same listing continues from `0x7febcc` with the distinct public routine `device_links_no_driver(dev)`. It takes the device-links lock, iterates consumers from `dev+0xd0` through `s_node`, skips links without MANAGED bit 6, and tests `(status & ~1) == 2`, which selects only CONSUMER_PROBE 2 and ACTIVE 3; those states become DORMANT 0. It then calls `__device_links_no_driver(dev)` at `0x7fec40` under the lock, unlocks at `0x7fec28–0x7fec30`, and returns. This matches the candidate source's failed-probe cleanup ordering. The instruction sequence does not call wait-list or sync-state flush helpers here; it only normalizes link states and status under the link lock.

## Image instruction audit: retrying missing supplier links — partial, 2026-12-01

Listing: `device-link-add-missing-supplier-links-stock-disassembly-20261201.s`; Image offset `0x7ff158`, no explicit arguments. Under the wait-for-suppliers mutex, the routine walks the global list at `0x1da8690`, obtains each device's fwnode from `dev+0x220`, and dispatches fwnode `add_links` at operations-table offset `+0x78` with `(fwnode, dev)`. The callback address comparison at `0x7ff1c4` recognizes the CFI jump-table thunk for `of_fwnode_add_links` at Image offset `0x11dab44`; disassembly of that thunk shows it branches to the implementation at `0xdf4e24`. Other callbacks take the CFI-checked indirect dispatch path. On callback result `0`, the device is removed from the wait list. On `-ENODEV`, it remains queued unchanged; another nonzero error clears `dev->links.need_for_probe` at `+0x100`. This agrees with the active `device_link_add_missing_supplier_links()` source flow and gives direct Image evidence for the `fwnode_operations.add_links` slot and device fwnode offset. The exact CFI helper and list-lock layering should still be annotated before declaring parity closed.

### Follow-up closure — 2026-12-12

The saved raw function listing was re-read through its complete return and loop
paths and matched against active `drivers/base/core.c:531–545` and
`include/linux/fwnode.h:109–118`. The wait-list mutex is at Image offset
`0x1da8598`; empty-list handling unlocks and returns. Each pass caches the next
node before callback dispatch. A null fwnode, absent ops/callback, or callback
return other than zero/`-ENODEV` clears `need_for_probe`; `-ENODEV` preserves
both queue membership and the flag; zero deletes and self-initializes the
wait-list node. The OF callback uses its recognized CFI thunk path; other
callbacks go through `__cfi_slowpath`. Final unlock and return match source.
See `device-link-add-missing-suppliers-image-source-review-20261212.md` for
the address-by-address map and hashes. The earlier “partial” disposition for
this function is superseded; no source edit was required. This is static
function-body parity only, not runtime provider or probe evidence.

## Image instruction audit: OF supplier recursion — partial, 2026-12-01

Listing: `of-link-to-suppliers-stock-disassembly-20261201.s`; KALLSYMS entry `of_link_to_suppliers` at `0xdf4e84`, ending before `parse_msm_bus_name` at `0xdf5118`. The entry takes `x0=dev`, `x1=con_np`. Image loads the node's property-list pointer at `con_np+0x58` and the device's primary OF node at `dev+0x2f8`. For each property it iterates the supplier parser pointer table at Image offset `0x1aadb60`, 8-byte entries, stopping after 22 callbacks / null. The valid callback CFI thunks occupy `0x11e8e70..0x11e8ec8` in 4-byte steps; the pointer table entries target those thunks.

The 22 Image KALLSYMS parser entries, in pointer-table order, are: `parse_msm_bus_name`, `parse_qcom_wrapper_core`, `parse_qcom_any`, `parse_clocks`, `parse_interconnects`, `parse_iommus`, `parse_iommu_maps`, `parse_mboxes`, `parse_io_channels`, `parse_interrupt_parent`, `parse_dmas`, `parse_power_domains`, `parse_hwlocks`, `parse_extcon`, `parse_phys`, `parse_pinctrl0`, `parse_pinctrl1`, `parse_pinctrl2`, `parse_pinctrl3`, `parse_regulators`, `parse_gpio`, `parse_gpios`. This exact order agrees with active `of_supplier_bindings[]`, followed by a null pointer at `0x1aadc10`.

| Image offset | Parser | Binding in active source |
|---:|---|---|
| `0xdf5118` | `parse_msm_bus_name` | vendor MSM bus binding |
| `0xdf5174` | `parse_qcom_wrapper_core` | `qcom,wrapper-core` |
| `0xdf520c` | `parse_qcom_any` | `qcom,*` match-only rule |
| `0xdf5254` | `parse_clocks` | `clocks` / `#clock-cells` |
| `0xdf52e8` | `parse_interconnects` | `interconnects` / `#interconnect-cells` |
| `0xdf537c` | `parse_iommus` | `iommus` / `#iommu-cells` |
| `0xdf5410` | `parse_iommu_maps` | `iommu-map` |
| `0xdf546c` | `parse_mboxes` | `mboxes` / `#mbox-cells` |
| `0xdf5500` | `parse_io_channels` | `io-channel` / `#io-channel-cells` |
| `0xdf5594` | `parse_interrupt_parent` | `interrupt-parent` |
| `0xdf562c` | `parse_dmas` | `dmas` / `#dma-cells` |
| `0xdf56c0` | `parse_power_domains` | `power-domains` / `#power-domain-cells` |
| `0xdf5754` | `parse_hwlocks` | `hwlocks` / `#hwlock-cells` |
| `0xdf57e8` | `parse_extcon` | `extcon` |
| `0xdf5880` | `parse_phys` | `phys` / `#phy-cells` |
| `0xdf5914` | `parse_pinctrl0` | `pinctrl-0` |
| `0xdf59ac` | `parse_pinctrl1` | `pinctrl-1` |
| `0xdf5a44` | `parse_pinctrl2` | `pinctrl-2` |
| `0xdf5adc` | `parse_pinctrl3` | `pinctrl-3` |
| `0xdf5b74` | `parse_regulators` | `*-supply` |
| `0xdf5c24` | `parse_gpio` | `*-gpio` / `#gpio-cells` |
| `0xdf5cd0` | `parse_gpios` | `*-gpios` / `#gpio-cells` |

Representative wrapper check: `parse_clocks` at Image `0xdf5254` has a standalone listing in `of-parse-clocks-stock-disassembly-20261201.s`. A mismatch in the property name returns NULL; a match passes node, literal `"clocks"`, literal `"#clock-cells"`, index, and an output `of_phandle_args` buffer to exact KALLSYMS `of_parse_phandle_with_args` at `0xdf0fac`; it returns the referenced supplier node only on helper success. This matches `DEFINE_SIMPLE_PROP(clocks, "clocks", "#clock-cells")` and `parse_prop_cells()` in the reconstruction. At this point this is only the representative generated parser; see the direct batch audit below for the remaining standard callbacks.

Suffix parser check: `parse_regulators` at `0xdf5b74` has a standalone listing in `of-parse-regulators-stock-disassembly-20261201.s`. It calls `strlen`, requires the property name to be longer than seven bytes, compares the final seven bytes with the Image literal `"-supply"` at `0x18a6c15`, then calls `of_parse_phandle_with_args(node, property_name, NULL, index, args)` at `0xdf0fac`. This matches the reconstructed `DEFINE_SUFFIX_PROP(regulators, "-supply", NULL)`.

GPIO suffix wrappers are now checked in `of-parse-gpio-stock-disassembly-20261201.s`: `parse_gpio` (`0xdf5c24`) tests the `"-gpio"` suffix and passes `"#gpio-cells"`; `parse_gpios` (`0xdf5cd0`) tests `"-gpios"` and passes the same cells property. Both call `of_parse_phandle_with_args` with the original property and requested index. These literals and calls match the corresponding `DEFINE_SUFFIX_PROP` entries.

Custom `iommu-map` check: `parse_iommu_maps` at `0xdf5410` has listing `of-parse-iommu-maps-stock-disassembly-20261201.s`. It requires exact property name `"iommu-map"`, forms phandle index `(index << 2) | 1`, and calls exact KALLSYMS `of_parse_phandle` at `0xdf0d94` with that index. This matches the active parser and confirms the non-obvious four-cell stride plus supplier-phandle slot 1 used by IOMMU map tuples.

### Custom MSM/QCOM callbacks

Listing: `of-parse-msm-qcom-stock-disassembly-20261201.s`.

- `parse_msm_bus_name` at `0xdf5118`: only index 0; exact `strcmp` against Image string `"qcom,msm-bus,name"` at `0x179a71b`; on match returns cached static pointer `parse_msm_bus_name.bus_dev_np` at `0x27e4378`, or initializes it with `of_find_compatible_node(NULL, NULL, "qcom,msm-bus-device")` (`0xdf0524`) and stores the result. This matches the recovered source exactly.
- `parse_qcom_wrapper_core` at `0xdf5174`: exact `strcmp` for `"qcom,wrapper-core"` at `0x191942f`, then calls `of_parse_phandle_with_args(node, same_name, NULL, index, args)` at `0xdf0fac`; returns `args.np` only on success. Matches `DEFINE_SIMPLE_PROP(qcom_wrapper_core, ...)`.
- `parse_qcom_any` at `0xdf520c`: returns NULL for nonzero index; for index 0 compares the first five property-name bytes with Image literal `"qcom,"` at `0x17153ac`, returning the original node on prefix match and NULL otherwise. This matches the source's deliberate match-only sentinel behavior, preventing unknown QCOM properties from falling through as unmatched supplier properties.

Before resolving each phandle, the code sets device-link flags to zero when `con_np == dev->of_node`, and to `BIT(7)` (`DL_FLAG_SYNC_STATE_ONLY`) when parsing a descendant node. It passes `(dev, supplier_node, flags)` to the link-creation path. The OF phandle path calls `of_device_is_available`, climbs parents until a compatible node is found, rejects disabled/descendant suppliers, checks population/device availability, and returns retry when the node exists but its device is not yet created. The outer function recursively walks available children and preserves retry/error state while continuing to find other supplier links. These are consistent with `of_link_to_phandle`, `of_link_property`, and `of_link_to_suppliers` in the active reconstruction.

Important caveat: the phandle helper body is inlined into this function; the binding table has now been extracted and compared against `of_supplier_bindings`, confirming its exact entry names/order, descendant sync-only policy, and broad control flow. Custom MSM/QCOM, `clocks`, the standard callbacks listed below, regulator/GPIO suffix, and iommu-map callbacks have direct checks. Exact debug/CFI targets are resolved in the later addenda. The bounded main-CFG/source-semantic comparison is now recorded in `of-supplier-links-main-cfg-image-source-review-20261212.md`; this does not assert compiler-byte parity.

### Batch audit of standard supplier parser callbacks

Raw listing: `of-parse-simple-callbacks-stock-disassembly-20261201.s`, generated with `llvm-objdump -D` over the hash-verified Image bytes (`0xdf52e8..0xdf5b74`). Entries are bounded by the next KALLSYMS parser symbol listed in the table above; the listing covers 15 standard bodies through `parse_pinctrl3` and stops at the already separately audited `parse_regulators` (`0xdf5b74`). Each callback has ABI `x0=consumer device_node`, `x1=property name`, `w2=property index`, returns supplier `device_node *` in `x0` or NULL. The normal generated form compares `x1` to the exact property string, and on match calls `of_parse_phandle_with_args` (`0xdf0fac`) with `x0=node`, `x1=property`, `x2=cells property or NULL`, `w3=index`, `x4=&args`; helper success returns `args.np`, all non-success paths return NULL. The call at `0xc72c` is the same `strcmp` target identified in the separately annotated `platform-match-stock-disassembly-20261201.s`.

| Image offset | Callback | Exact property | Cells property | Image-specific observation |
|---:|---|---|---|---|
| `0xdf52e8` | `parse_interconnects` | `interconnects` | `#interconnect-cells` | Standard 5-argument phandle-with-args wrapper |
| `0xdf537c` | `parse_iommus` | `iommus` | `#iommu-cells` | Same wrapper; distinct cells string |
| `0xdf546c` | `parse_mboxes` | `mboxes` | `#mbox-cells` | Same wrapper |
| `0xdf5500` | `parse_io_channels` | `io-channel` | `#io-channel-cells` | Singular property name is intentional |
| `0xdf5594` | `parse_interrupt_parent` | `interrupt-parent` | `NULL` | Calls helper with `x2=0`; no args-cell property |
| `0xdf562c` | `parse_dmas` | `dmas` | `#dma-cells` | Same wrapper |
| `0xdf56c0` | `parse_power_domains` | `power-domains` | `#power-domain-cells` | Same wrapper |
| `0xdf5754` | `parse_hwlocks` | `hwlocks` | `#hwlock-cells` | Same wrapper |
| `0xdf57e8` | `parse_extcon` | `extcon` | `NULL` | Calls helper with `x2=0` |
| `0xdf5880` | `parse_phys` | `phys` | `#phy-cells` | Same wrapper |
| `0xdf5914` | `parse_pinctrl0` | `pinctrl-0` | `NULL` | Calls helper with `x2=0` |
| `0xdf59ac` | `parse_pinctrl1` | `pinctrl-1` | `NULL` | Calls helper with `x2=0` |
| `0xdf5a44` | `parse_pinctrl2` | `pinctrl-2` | `NULL` | Calls helper with `x2=0` |
| `0xdf5adc` | `parse_pinctrl3` | `pinctrl-3` | `NULL` | Calls helper with `x2=0` |

The property/cells literals are recovered from each body's `ADRP+ADD` operands and checked against strings in the raw Image (file offsets account for the ELF wrapper's `0x200`-byte header). This confirms the exact wrapper selection and call arguments for all standard callbacks in the extracted table, including NULL-cell variants. It does not prove the internals of `of_parse_phandle_with_args`, all CFI stack-protector failure handling, or recursive supplier traversal/error aggregation; those remain separate audit items.

### Shared phandle iterator and `of_parse_phandle_with_args`

Raw listing: `of-phandle-iterator-and-args-stock-disassembly-20261201.s`, exact Image range `0xdf0af8..0xdf0fd8`. KALLSYMS bounds identify `of_phandle_iterator_init` (`0xdf0af8`), `of_phandle_iterator_next` (`0xdf0bd0`), `of_phandle_iterator_args` (`0xdf0d0c`), `of_parse_phandle` (`0xdf0d94`), `__of_parse_phandle_with_args` (`0xdf0e00`), and public `of_parse_phandle_with_args` (`0xdf0fac`). Their public interfaces match the reconstruction headers:

- `of_phandle_iterator_init(it, np, list_name, cells_name, cell_count)` — `x0..x3` pointers, `w4` count. Image clears iterator storage through `+0x38`, scans `np->properties` (`device_node+0x58`, each property name at `+0`) using `strcmp` (`0xc72c`), and on a name match records cells-name/count, parent node, list bounds/current cursor and zeroed current-argument state. No matching property returns `-ENOENT` (`-2`).
- `of_phandle_iterator_next(it)` — `x0=it`, integer result in `w0`. It clears the previous node field (the source `of_node_put` is compiled out in stock config), checks list cursor/bounds, reads each big-endian phandle, resolves it through `of_find_node_by_phandle` (`0xdf0964`), and obtains argument count from the provider's cells property when `cells_name != NULL`; the fixed-count path uses the iterator's configured count. End-of-list returns `-ENOENT`. For a nonzero phandle, a missing provider, unreadable cells property, or argument span past the property emits the matching diagnostic, clears the iterator node field, and returns `-EINVAL`; a zero phandle is retained as an empty entry with configured count semantics.
- `of_phandle_iterator_args(it, args, size)` — `x0=it`, `x1=args`, `w2=size`. It copies the lesser of caller capacity and current argument count, converting each BE32 cell to CPU order and advancing the iterator cursor. If capacity is smaller than the current count, the Image executes the `WARN_ON` diagnostic path (`printk`, `brk #0x800` warning site) and then continues through the min-count copy path; the listing's branch after the BRK reaches that continuation. This is a warning/truncation path, not a parser `-EINVAL` return.
- `__of_parse_phandle_with_args(np, list_name, cells_name, cell_count, index, out_args)` — registers show `x0=np`, `x1=list_name`, `x2=cells_name`, `w3=cell_count`, `w4=index`, `x5=out_args`. It initializes a stack iterator, advances through the requested entry (index is zero-based), returns the selected provider in `out_args->np`, stores `args_count`, and copies up to `MAX_PHANDLE_ARGS` (16) cells. If `out_args` is NULL, a found entry returns success without filling it. Counts above 16 take the Image `WARN_ON` path (`printk`, `brk #0x800` warning site), then continue with 16 copied/output arguments. Source cleanup calls `of_node_put`; under stock config this is a no-op for the static tree.
- Public `of_parse_phandle_with_args(np, list_name, cells_name, index, out_args)` (`0xdf0fac`) rejects a negative signed index with `-EINVAL` (`-22`), then calls the internal routine with fixed `cell_count=0`. `of_parse_phandle(np, list_name, index)` (`0xdf0d94`) also rejects negative indices, uses `cells_name=NULL` and count zero, and returns NULL on any helper error.

The extracted assembly therefore confirms the parser wrapper contracts and the core index/iterator/args behavior used by OF supplier discovery. Recursive property/child error aggregation and its retry categories are recorded below. Node reference operations compile to no-ops for this stock configuration; no runtime success is inferred from this static audit.

### Recursive property/child error aggregation — `of_link_to_suppliers`

Re-read `of-link-to-suppliers-stock-disassembly-20261201.s` (`0xdf4e84..0xdf5114`) against the active `property.c` candidate at `of_link_property`/`of_link_to_suppliers` (source lines around 1268–1313). The Image's locals and branches match these return rules:

1. For each property, parser callbacks are tried in table order until one returns a supplier node; callback results are iterated by increasing index. A parser error is represented as NULL at this interface, so it does not itself escape as a return code. The caller adds a device link for every returned supplier, continuing after a failed link attempt so later suppliers still get considered.
2. `of_link_to_phandle` outcomes other than `-EAGAIN` are ignored by `of_link_property`; only a device-not-yet-created retry or failed `device_link_add` leaves `ret=-EAGAIN`. The source calls `of_node_put()` on the callback result after each attempt, but it is a compile-time no-op in the observed stock config. At the higher `of_link_to_suppliers` property loop, any nonzero property result is normalized to `-ENODEV` (`-19`), replacing the previous aggregate.
3. Available children are walked with exact `of_get_next_available_child` at `0xdeff40`; recursion continues through all children. A nonzero recursive result becomes `-EAGAIN` (`-11`) only while the current aggregate is zero. Thus an earlier property error `-ENODEV` is preserved, while a child-only failure promotes success to `-EAGAIN`.
4. Phandle resolution is done only after `of_device_is_available`; it climbs through `of_get_next_parent` (`0xdefe9c`) to a node with `compatible`, rejects a supplier descendant with `-EINVAL`, obtains the supplier `struct device` using `get_device` on `sup_np->fwnode.dev`, and distinguishes populated-without-device (`-ENODEV`) from not-yet-populated (`-EAGAIN`). The latter and failed `device_link_add` are the retry-producing cases that can reach the recursive aggregate.


Stock config resolves an apparent reference-count gap in the inlined parent walk: `CONFIG_OF_DYNAMIC` is absent from the complete saved factory config, and the matching `include/linux/of.h` makes `of_node_get/put` dummy inline no-ops when that option is disabled. The Image correspondingly has no `of_node_get`/`of_node_put` symbols. `of_get_next_parent` at `0xdefe9c` protects the parent read at `device_node+0x68` with exact `_raw_spin_lock_irqsave` (`0x11c2ba8`) and `_raw_spin_unlock_irqrestore` (`0x11c2cec`) calls, but has no node refcount operations. Thus the parser/link helper's source-level `of_node_get/put` calls are compiled out for this stock configuration; they are not missing runtime decrements. The independent supplier-device reference remains real: Image `get_device` at `0x7fe1b8` is paired with `put_device` at `0x7fefd8` after `device_link_add`.

The Image offsets at `dev->of_node=+0x2f8`, `device_node.fwnode.dev=+0x30`, node `properties=+0x58`, and OF_POPULATED bit 3 at flags `+0xe0` agree with the earlier sections. This closes the main node-reference concern under the observed stock config and the supplier-device get/put pair. The diagnostic/CFI target names are resolved; whole-function instruction-to-C statement mapping for all disabled/ancestor branches remains open.

### OF link diagnostic and callback CFI targets

KALLSYMS resolves the inlined diagnostic/indirect-call targets from `of-link-to-suppliers-stock-disassembly-20261201.s`: `0x5f405c` is `__dynamic_dev_dbg`; `0x2f2bc8` is `__cfi_slowpath`. The three `__dynamic_dev_dbg` call sites carry the device pointer plus OF node/string arguments and use dynamic-debug descriptors at `0x1f25598`, `0x1f255c0`, and `0x1f255e8`; the literal messages at Image offsets `0x19063bf`, `0x18cd929`, and `0x192caba` are respectively the no-compatible-device, populated-node-without-struct-device, and descendant-rejection diagnostics. The availability/debug conditionals therefore gate diagnostics and do not change the previously mapped return transitions.

The callback-table dispatch calculates the callback's position relative to the CFI thunk base `0x11e8e70`, verifies four-byte alignment and range `< 22`, then executes `blr x23` for an in-table callback. An out-of-range pointer reaches `__cfi_slowpath` with `x0=0x006d9587db67c2d1` (the embedded type id) and `x1=callback`, then resumes the loop if the handler returns. This identifies the compiler CFI edge and type id; the CFI table's 22 valid entries remain the separately extracted thunk sequence.

Together with the `CONFIG_OF_DYNAMIC` result above, this resolves the previously open symbol/refcount/diagnostic target names. Disabled/ancestor branch decisions are mapped below. Whole-function compiler CFG parity in the active reconstruction remains open; the control-flow/error aggregate is documented but not declared source-equivalent.

### Disabled, missing-device, and descendant branches

The same bounded listing closes the remaining branch shape at `0xdf4f84..0xdf5070`:

- A supplier node failing `of_device_is_available` is discarded for this index. The callback index advances and the parser table's matched flag is retained, so the property is not reclassified as an unrelated property.
- An available node without `compatible` is replaced by `of_get_next_parent()` and checked again. If the parent chain ends, the Image emits the optional `"Not linking ... No device"` debug event and continues without a link; its source helper's `-ENODEV` return is intentionally ignored by `of_link_property` (which only preserves `-EAGAIN`).
- If the first compatible node is the consumer node or one of its ancestors in the candidate's parent walk, the Image emits the optional descendant debug event and continues without linking. This is the `-EINVAL` helper outcome, also ignored by `of_link_property`.
- For a compatible non-descendant, `fwnode.dev` is read at `+0x30` and passed through `get_device`. Existing device: attempt `device_link_add(dev, sup_dev, dl_flags)`, save `-EAGAIN` only on a NULL link, then `put_device`. Missing device with OF_POPULATED bit set: optional no-struct-device diagnostic, no retry. Missing device without OF_POPULATED: save `-EAGAIN` for the property result. The property loop maps any such retry into top-level `-ENODEV`, while the child recursion's `-EAGAIN` rule remains as recorded above.
- `dl_flags` is `0` for `con_np == dev->of_node`; recursive child nodes use `BIT(7)` (`DL_FLAG_SYNC_STATE_ONLY`). The callback CFI range guard and its `__cfi_slowpath` fallback are recorded in the preceding subsection.

This maps the disabled/ancestor/missing-device decisions and property-versus-child error aggregation. The source candidate and Image have matching branches and state transitions. The 2026-12-12 focused review walks the complete bounded main CFG against active source; remaining limits are compiler-byte parity and independently checking every outlined callback/helper body.

### `of_fwnode_add_links` callback wrapper

Standalone listing: `of-fwnode-add-links-stock-disassembly-20261201.s`; implementation at `0xdf4e24`, CFI table entry/thunk at `0x11dab44`. ABI is `x0=fwnode`, `x1=dev`; when enabled it converts the OF fwnode pointer to its containing `device_node` (`-0x20`) and calls `of_link_to_suppliers(dev, node)`. The `of_devlink` bool is KALLSYMS object at `0x1e9c1e0`; false returns zero immediately. `is_of_node()` is verified by comparing `fwnode->ops` at `+8` with `of_fwnode_ops` at Image offset `0x1aadae0` (VA `0xffffff8009b2dae0`); non-OF or null/error fwnodes also return zero. This directly matches the restored wrapper and confirms the exact ops object and runtime switch. The two T-PHY property callback slots and CFI-to-body targets are subsequently mapped in `of-fwnode-ops-callback-address-image-source-review-20261211.md`.

### Inlined `of_link_to_phandle` path

The latter part of `of-link-to-suppliers-stock-disassembly-20261201.s` (`0xdf4f84..0xdf5070`) maps the phandle resolution path against `property.c::of_link_to_phandle`:

- Calls exact `of_device_is_available` (`0xdefd18`) on each candidate node. For unavailable nodes it releases/skips the candidate; otherwise it calls exact `of_find_property` (`0xdef444`) for `"compatible"`. Missing compatible data advances to `of_get_next_parent` (`0xdefe9c`) until a usable supplier node or chain end.
- Compares the candidate's parent chain against `dev->of_node` at `dev+0x2f8`; an ancestor match rejects the candidate as a descendant supplier and takes the debug/error path.
- Reads `device_node.fwnode.dev` from the node's embedded fwnode pointer at `sup_np+0x30`, calls exact `get_device` (`0x7fe1b8`), and tests the OF_POPULATED flag bit 3 in `sup_np->flags` at `+0xe0`. Missing device + populated returns `-ENODEV`; missing device + not populated records `-EAGAIN` for deferred retry.
- When a supplier device exists, calls exact `device_link_add(dev, sup_dev, dl_flags)` at `0x7fdc3c`, then balances the reference with exact `put_device` (`0x7fefd8`). A NULL link result becomes `-EAGAIN`; a created link returns success.

This closes the main phandle ancestor/device/defer decision shape and confirms the source field offsets and real supplier-device get/put calls. Later Image/config comparison establishes that OF node get/put is compiled out (`CONFIG_OF_DYNAMIC` unset); debug/CFI target identities and the broad disabled/ancestor branch outcomes are mapped in the subsequent sections. Whole-function compiler CFG parity remains open.

## Image instruction audit: `device_add` fw_devlink hook — high-level match, 2026-12-01

Listing: `device-add-stock-disassembly-20261201.s`; `device_add` KALLSYMS entry `0x7ffad0`, end before `get_device_parent` at `0x800528`. The previously source-only `fw_devlink_link_device(dev)` is inlined in this body at approximately `0x8001dc..0x80035c` (no separate KALLSYMS function entry).

Image confirms the active source ordering and state transitions:

1. Load `dev->fwnode` at `dev+0x300`; if absent or its `fwnode->dev` at `+0x10` is already set, skip this initialization. Otherwise set `fwnode->dev=dev`, lock `defer_fw_devlink_lock` (`0x1da85d0`), and when the global count at `0x2112b40` is zero call `device_link_add_missing_supplier_links()` (`0x7ff158`) before inspecting this device's own `add_links` op.
2. Load `fwnode->ops` and its `add_links` callback at `ops+0x78`. If absent, unlock. If present and not paused, dispatch `(fwnode, dev)`; the OF callback is recognized through its CFI thunk at `0x11dab44`, while other callbacks use the CFI dispatch path.
3. If paused, splice this device's `links.defer_sync` node (`dev+0xf0`) onto `deferred_fw_devlink` (`0x1da85f0`) under the mutex and synthesize `-ENODEV` so it waits for mandatory suppliers. When the callback returns, `-ENODEV` adds the device to `wait_for_suppliers` with `need_for_probe=1`; another nonzero result adds it with `need_for_probe=0`; zero does not wait. The wait list head is `0x1da8690`, node `dev+0xe0`, flag byte `dev+0x100`.
4. The hook completes and unlocks before `bus_probe_device()` at `0x803d00`, matching the required add-links-before-probe ordering in active `device_add()`.

This establishes the core fw_devlink handoff and its field/global addresses from the Image. The surrounding rollback map is added below; exact source/compiler-CFG equivalence of the callback CFI and every rollback branch remains an open check.

## Image instruction audit: `bus_probe_device` — static call-order map

Listing: `bus-probe-device-stock-disassembly-20261201.s`; KALLSYMS entry `0x803d00`, next function `bus_remove_device` at `0x803dd4`. ABI is `x0=dev`, return `void`.

- `0x803d14–0x803d38`: load `dev->bus` at `dev+0xa0`; NULL returns. Load `bus->p`; test `drivers_autoprobe` bit 0 at `subsys_private+0x170`. If set, call `__device_attach(dev, true)` at `0x80679c`; this is the inlined `device_initial_probe()` wrapper path.
- `0x803d3c–0x803d44`: lock `subsys_private->mutex` at `+0xb8` (`mutex_lock` `0x11be594`). This lock covers the interface callback traversal.
- `0x803d48–0x803db8`: walk `subsys_private->interfaces` list at `+0xa8`; node pointer is `sif->node` at `sif+0x10`. Load `sif->add_dev` at node-relative `+0x10` (= `sif+0x20`), skip NULL callbacks, otherwise call with `x0=dev`, `x1=sif` (`node-0x10`). The callback `cpufreq_add_dev` CFI thunk at `0x11d3388` is directly called on its recognized special case; other non-NULL function pointers pass through `__cfi_slowpath` (`0x2f2bc8`) with type id `0xc7a9ed9656a25f44`, then are invoked with `blr`.
- `0x803db8–0x803dc0`: unlock the same mutex (`mutex_unlock` `0x11be5e0`) and return.

The active reconstruction's `drivers/base/bus.c::bus_probe_device` has the same source order: optional initial driver attach first, then lock and enumerate subsystem interfaces. Brace-bounded comparison against the BL8000 reference yields exact function-body text identity (355 characters); header offsets agree with `drivers/base/base.h::struct subsys_private` and `include/linux/device.h::struct subsys_interface`. This proves where driver probing is attempted relative to interface callbacks, but does not prove any particular driver bound or probe succeeded; the next path is `__device_attach` → driver iteration → `driver_probe_device`/`really_probe`.

## Image instruction audit: initial attach and `really_probe` path — high-level closure

Raw listings added for `driver_probe_device` (`0x805e44..0x805f80`), `really_probe` (`0x805f80..0x806748`), `__device_attach` (`0x80679c..0x806938`), and its `device_initial_probe` wrapper (`0x806938..0x806950`). These cover the automatic probe edge reached from `bus_probe_device`.

### `__device_attach(dev, allow_async)` / `device_initial_probe(dev)`

- `__device_attach`: `x0=dev`, `w1=allow_async`; locks `dev->mutex` (`dev+0x80`). It checks `dev->p->dead` (bit 0 at `p+0xa0`), then `dev->driver` (`dev+0xa8`). Dead devices return 0. Existing bound devices return 1; an assigned-but-not-bound driver takes `device_bind_driver` (`0x805b30`), with a failed bind clearing `dev->driver` and returning 0.
- With no driver, the Image prepares stack `device_attach_data`, gets the parent runtime-PM reference when present, and calls `bus_for_each_drv` (`0x803abc`) with the CFI thunk for `__device_attach_driver` (`0x11dd174`). It releases/requests parent idle, optionally holds a device ref and schedules async probing (`async_schedule`/`__async_schedule`, `0x1dc650`) only when `allow_async` and an async candidate were recorded, unlocks, and returns the iterator result.
- `device_initial_probe` is a five-instruction wrapper: `x0=dev`, sets `w1=1`, calls `__device_attach`, discards its result, returns. `device_attach(dev)` uses the same helper with `allow_async=false`; the bus's initial path uses the async-allowed wrapper.

### `driver_probe_device(drv, dev)`

ABI `x0=drv`, `x1=dev`; it first tests `kobj.state_in_sysfs` bit 1 (at `dev+0x4c`) and returns `-ENODEV` if the device is not registered. It emits a dynamic-debug match message when that descriptor is enabled, then calls `pm_runtime_get_suppliers(dev)`, parent `__pm_runtime_resume(..., 4)`, and `pm_runtime_barrier(dev)`. The Image reads the actual `initcall_debug` global at `0x20611bc`: if set, it wraps `really_probe` with `ktime_get` (`0x251468`) and prints elapsed time; otherwise it calls `really_probe` directly. After either branch it requests device idle, releases parent runtime PM, calls `pm_runtime_put_suppliers`, and returns the probe result. Runtime `initcall_debug` is a boot-time variable; the symbol's presence does not prove it was enabled for attempt #103.

### `really_probe(dev, drv)` and the bind/failure fork

Image state/global addresses include `defer_all_probes` `0x2112b90`, `deferred_trigger_count` `0x2112b9c`, `probe_count` `0x2112b94`, `deferred_probe_pending_list` `0x1da88f0`, and the associated mutex `0x1da88d0`. At entry it snapshots the trigger counter. A global defer-all hold queues the device for deferred probing and returns `-EPROBE_DEFER` (`-517`). Otherwise it calls the already audited `device_links_check_suppliers(dev)` (`0x7fe400`); `-EPROBE_DEFER` enters the same trigger-aware queue path and returns `-517`, while another nonzero result returns without binding. On success it increments `probe_count` and rejects a non-empty pre-probe `devres` list at `dev+0x318` with `-EBUSY`.

The normal binding path stores `dev->driver=drv` (`dev+0xa8`), then calls `pinctrl_bind_pins` (`0x80b0814`), `dma_configure` (`0x244720`), and `driver_sysfs_add` (`0x805b30`). If a PM domain has `activate`, that callback runs before driver probe. Next the Image prefers `bus->probe` (`bus+0x40`); only if absent does it call `drv->probe` (`drv+0x38`). Both callbacks receive `dev` in `x0`, are guarded by the Image's CFI range checks, and are followed by `bootprof_probe` (`0x9be3b8`) with elapsed time and callback metadata (`CONFIG_MTPROF=y` in the saved factory config). Successful probing performs `pinctrl_init_done` (`0x60a7dc`), optional PM-domain `sync`, then `driver_bound` (`0x805c00`, which updates `device_link` state). A missing probe callback is treated as success and reaches `driver_bound` too.

On probe/setup failure the Image's common cleanup reports BUS_NOTIFY_DRIVER_NOT_BOUND where the failure label requires it, calls `device_links_no_driver` (`0x7febcc`), releases devres (`0x80b570`), deconfigures DMA, removes driver sysfs, clears `dev->driver` and drvdata, dismisses/reinitializes the PM domain/runtime state, and clears driver PM flags. `-EPROBE_DEFER` requeues with the sampled trigger generation; `-ENODEV`/`-ENXIO` mean this driver declines the match; other failures emit a warning. After a probe attempt failure, `really_probe` normalizes the return to 0 so the bus iterator can try another driver. Early defer returns remain `-517`. The test-remove loop is absent in this Image config (`CONFIG_DEBUG_TEST_DRIVER_REMOVE` unset).

Exact helper identities and call flow now establish how device registration reaches driver code, and why a failed probe can leave the device unbound without rebooting by itself. It does not establish which specific BL8000 USB driver matched in attempt #103, whether its callback completed, or what LK watchdog event followed. Brace-bounded active-vs-BL8000-reference comparisons show exact function-body identity for `really_probe` (3755 chars), `driver_probe_device` (590), `__device_attach` (1125), `device_initial_probe` (78), and `__device_attach_driver` (740); this validates source transfer only, not binary equivalence. Full callback-by-callback CFI and trace-event parity remains open.

## `really_probe` Image/source branch review update — 2026-12-12

The focused bounded comparison is `really-probe-image-source-review-20261212.md`. It maps the retained Image branches to active `drivers/base/dd.c` lines 449–597 and closes the defer-before-bind and supplier gate, pre-probe `devres` check, pinctrl/DMA/sysfs/PM setup, `bus->probe` precedence over `drv->probe`, failure cleanup and return normalization, and successful `driver_bound` tail at bounded semantic scope. The historical branch map above supplies offsets and observed calls; the dated report supplies the explicit source mapping and current hashes. No discrepancy or source patch was identified. Outlined helpers remain separate review scope; this does not assert which callback ran during any experiment.

## `driver_probe_device` Image/source review update — 2026-12-12

The focused bounded comparison is `driver-probe-device-image-source-review-20261212.md`. It maps the retained Image body at `0x805e44..0x805f80` to active `drivers/base/dd.c::driver_probe_device()` and `really_probe_debug()`: registration guard, dynamic debug branch, supplier and parent runtime-PM references, barrier, `initcall_debug` timing split, common idle/reference-release tail and return. No discrepancy or source patch was identified. The Image proves the branch exists; it does not prove `initcall_debug` was set in a historical run. Runtime-PM helper internals and the preceding driver iteration/match callback remain separate.

## `__device_attach` Image/source review update — 2026-12-12

The focused bounded comparison is `device-attach-iteration-image-source-review-20261212.md`. It maps the retained Image CFG at `0x80679c..0x806938` to active `drivers/base/dd.c::__device_attach()`: lock/dead/already-bound branches, existing-driver rebind, bus-driver enumeration setup, async candidate scheduling, parent runtime-PM release and return. No source discrepancy or patch was identified.

## `__device_attach_driver` Image/source review update — 2026-12-12

The formerly missing callback identity is now resolved from the exact factory Image's full 168,096-symbol KALLSYMS table: `__device_attach_driver$38a700ab0af8aef3d1f918ee097e1682` at VA `0xffffff8008887198` / Image offset `0x807198`, size `0x1f4`; the next KALLSYMS symbol is `__device_attach_async_helper` at `0xffffff800888738c`. Its CFI jump-table entry is `__device_attach_driver$38a700ab0af8aef3d1f918ee097e1682.cfi_jt` at VA `0xffffff800925d174` / Image offset `0x11dd174`. Full Ghidra instructions and entry-reference export are `device-attach-driver-ghidra-readonly-export-20261212.txt`; identity and target maps are `device-attach-driver-stock-kallsyms-lookup-20261212.txt` and `device-attach-driver-call-targets-kallsyms-20261212.txt`.

The bounded comparison in `device-attach-driver-image-source-review-20261212.md` maps bus match and CFI, zero/defer/negative returns, deferred-list duplicate suppression, async-policy selection and pass filtering, and the final `driver_probe_device()` call to active `drivers/base/dd.c`, `drivers/base/base.h`, and `include/linux/module.h`. The factory config confirms `CONFIG_CFI_CLANG=y` and `CONFIG_MODULES=y`. No discrepancy or source patch was found. The next distinct edge is platform-specific bus matching (`platform_match()` → OF table → `platform_drv_probe()`); this review does not prove which driver matched in a particular boot.

#### `really_probe` return and unwind branch map — exact Image offsets

The bounded listing `really-probe-stock-disassembly-20261201.s` starts at
`0x805f80` and ends before `really_probe_debug` at `0x806748`. ABI is
`x0=dev`, `x1=drv`, return in `w0`. The active implementation is
`drivers/base/dd.c::really_probe()` around lines 449–599.

| Image edge | Exact behavior | Source-level consequence |
|---|---|---|
| `0x805fac` → `0x80601c` → `0x806028` | `defer_all_probes` set; add device to deferred list; return `-EPROBE_DEFER` before `probe_count` increment | Early forced defer, no driver setup |
| `0x806030` → `0x80603c` | Call `device_links_check_suppliers(dev)`; nonzero other than `-EPROBE_DEFER` returns directly; `-EPROBE_DEFER` enters queue/generation path and returns `-517` | Supplier readiness is checked before accounting or binding |
| `0x806150` onward | Increment `probe_count`; check `devres_head` at `dev+0x318`; nonempty list returns `-EBUSY` via common `done` | This pre-probe invariant error is preserved, not normalized to zero |
| `0x80619c` → `0x8061a4` | Set `dev->driver`, call `pinctrl_bind_pins`; error skips BUS_NOTIFY_DRIVER_NOT_BOUND and enters cleanup | Pinctrl failure has a distinct early cleanup edge |
| `0x8061b0` → `0x8061bc` | `dma_configure`; error falls into bus-notifier and common cleanup | DMA error is a post-driver-assignment probe failure |
| `0x8063f8` onward | Add driver sysfs, optionally activate PM domain, then select `bus->probe` before `drv->probe` | Probe callback is attempted only after setup succeeds |
| `0x8061dc..0x806270` cleanup | Notify where required, call `device_links_no_driver`, release devres, deconfigure DMA, remove driver links, clear driver/drvdata, dismiss PM domain and reinitialize runtime PM | Failed callback/setup rolls back the bind attempt |
| `0x806274..0x80628c` | Distinguish `-ENODEV`, `-ENXIO`, `-EPROBE_DEFER`, and other errors | Declined matches are quiet; defer is queued; other probe errors warn |
| `0x8063ac..0x8063e0` | Set return to zero, decrement `probe_count`, wake waiters; early `-EBUSY` bypasses the zeroing store | Ordinary setup/probe failures let the bus iterator try another driver; `-EBUSY` remains visible |
| `0x806504..0x806554` success tail | `pinctrl_init_done`, optional PM-domain sync, `driver_bound`; set return to 1, then share the accounting/wakeup tail | Only the fully bound path reports a positive match |

This return distinction matters for boot reasoning: supplier defer and ordinary
probe failures do not by themselves stop initcalls, and a logged device
registration is not evidence that a particular consumer bound. The review
covers the listed control-flow edges; full source-to-instruction parity for
every inlined helper, CFI callback, and unwind side effect remains open.

#### `really_probe` indirect-call CFI groups

The indirect callback slots and type groups are now resolved against the exact
KALLSYMS table from the same factory Image SHA:

| Callback slot | Image call/check | CFI type group | Source prototype |
|---|---|---|---|
| `dev->pm_domain->activate` (`dev+0x260`, domain `+0xc0`) | load/check `0x80640c..0x806428`, call `0x806430`, reject edge `0x8066f4` | `__typeid__ZTSFiP6deviceE_global_addr` at VA `0xffffff80092724d8`; image-relative table index limit `0x13b` | `int (*)(struct device *)` |
| `dev->bus->probe` (`dev+0xa0`, bus `+0x40`) | load/check `0x80643c..0x80646c`, call `0x806474`, reject edge `0x8066d8` | same `int(struct device *)` group at `0xffffff80092724d8`, limit `0x13b` | `int (*)(struct device *)` |
| `drv->probe` (`drv+0x38`) | load/check `0x8064b0..0x8064d8`, call `0x8064e0`, reject edge `0x806710` | same `int(struct device *)` group at `0xffffff80092724d8`, limit `0x13b` | `int (*)(struct device *)` |
| `dev->pm_domain->sync` (`dev+0x260`, domain `+0xc8`) | load/check `0x80650c..0x806530`, call `0x806538`, reject edge `0x80672c` | `__typeid__ZTSFvP6deviceE_global_addr` at VA `0xffffff800926b014`; image-relative table index limit `0xa7` | `void (*)(struct device *)` |

For all four sites the Image subtracts the CFI-group base from the function
pointer, rotates right by two, and rejects an unsigned result at or above the
group limit before `blr`. This checks both 4-byte alignment and membership in
the signature-specific CFI-jump-table range; these sites do not call
`__cfi_slowpath` or pass its numeric hash ABI. The type spellings decode as
`int(struct device *)` and `void(struct device *)`, matching the declarations
in reconstructed `include/linux/device.h` (`bus_type::probe`,
`device_driver::probe`) and `include/linux/pm.h` (`dev_pm_domain::activate`,
`sync`). The slot addresses and instruction ranges are observed; the CFI
symbol spellings and prototypes are confirmed by exact factory KALLSYMS and
source headers. Whether any of these callbacks ran in attempt #103 remains
unknown.

#### `platform_drv_probe` and the platform-driver callback chain

The factory Image's exact function starts at offset `0x8097b0` (VA
`0xffffff80088897b0`); its bounded raw slice is
`/tmp/bl8000-platform-drv-probe-exact.bin`, SHA-256
`4b37380a79ae0a4094e8a596c06491d793b084867f27fa8b9781d2f46aeaa430`.
Ghidra's pseudocode resolves this body as `platform_drv_probe` (KALLSYMS name
has CFI suffix `$19754a7a35d53b12a9d180bfe567e9fd`). Its flow is:

1. Call `of_clk_set_defaults(dev->of_node, false)`; propagate a negative
   result. Exact KALLSYMS target: VA `0xffffff80086bdda8`, Image offset
   `0x63dda8`.
2. Call `dev_pm_domain_attach(dev, true)`; return a nonzero result. Exact
   target: VA `0xffffff8008892240`, Image offset `0x812240`.
3. Load the platform driver's callback from the enclosing object start and
   invoke it as `probe(struct platform_device *)`. On callback error call
   `dev_pm_domain_detach(dev, true)` before returning the error. A null
   callback returns success after domain attachment.
4. If `prevent_deferred_probe` is set and the result is `-EPROBE_DEFER`
   (`-517`), warn and convert it to `-ENXIO` (`-6`).

In the Ghidra output `param_1+0xa8` is `dev->driver`; subtracting `0x28` from
that embedded `device_driver *` reaches the enclosing `platform_driver`,
whose `probe` field is at its object start. This negative-looking offset is
the expected Android extended platform-driver layout. The body and field
interpretation match active `drivers/base/platform.c::platform_drv_probe()`;
`__platform_driver_register()` installs the wrapper into
`device_driver.probe`.

Static factory data completes the USB-relevant callback chain: `mtu3_driver`
at VA `0xffffff8009e95898` and `mtk_tphy_driver` at VA
`0xffffff8009e03c10` each store, in the outer platform-driver `probe` field,
their respective CFI thunks `mtu3_probe$...cfi_jt` at
`0xffffff800926f470` and `mtk_tphy_probe$...cfi_jt` at
`0xffffff800926f72c`. Both are within the exact
`int(struct platform_device *)` CFI group beginning at VA
`0xffffff800926f0ac`. The static initial driver objects have zero in the
embedded `device_driver.probe` slot at `+0x60`; `__platform_driver_register`
populates it during init. These zero bytes are pre-initcall image state, not
evidence of a null runtime generic probe. The `platform_bus_type` probe slot
at `+0x40` is also zero in static Image data; normal dispatch is therefore
generic `really_probe` -> installed `device_driver.probe=platform_drv_probe`
-> platform driver's `probe`.

This establishes static callback reachability and ABI/CFI compatibility. It
does not prove either driver registered, matched a device, or ran in attempt
#103; exact #103 DT handoff and runtime binding evidence remain missing.

### `device_add` registration and error unwinding — preliminary branch map

The same bounded Image listing starts at `0x7ffad0` and ends before `get_device_parent` (`0x800528`). The active reconstruction body at `drivers/base/core.c::device_add` has the same registration order. The Image confirms the following control-flow landmarks; rollback action names below are checked against the source labels and direct calls in the listing:

| Stage / failure | Image evidence | Unwind or continuation |
|---|---|---|
| Entry / private state | `0x7ffaf8–0x7ffb10`: null device or failed `get_device` returns `-EINVAL`; otherwise initialize `dev->p` if absent. Allocation requests `0xa8` bytes (`0x7ffb68–0x7ffb84`), matching the Android-extended `struct device_private` | Failed private allocation returns `-ENOMEM` via the no-private cleanup path; an absent device name returns `-EINVAL` and frees `dev->p` |
| Parent and kobject | `0x7ffc28–0x7ffc3c` calls `get_device_parent`; error-pointer result enters parent cleanup. The successful path reaches `kobject_add` (`0x7ffca4–0x7ffcb4`) | A `get_device_parent` error releases the parent reference and private state. If `kobject_add` itself fails, obtain/clean the glue dir, then release parent/private state; `kobject_del` is reserved for failures after successful kobject registration |
| Sysfs/bus/PM/devt registration | Source rollback labels and Image call/branch edges cover `device_create_file(uevent)`, class links/attrs, `bus_add_device`, DPM sysfs/PM, and devt file/sysfs entry. Failure branches converge on several shared cleanup blocks (including `0x800004..0x800024` and `0x800128..0x800138`) before reaching earlier-stage unwind; the exact label-to-address mapping is still being annotated | Reverse only completed stages: remove devt entry/file, PM/DPM registration, bus membership, attrs/class links, uevent file, then issue KOBJ_REMOVE and `kobject_del`; clean glue directory and references/private state |
| Post-registration | Image fw_devlink hook at `0x8001dc..0x80035c` precedes `bus_probe_device` at `0x803d00`; parent/class-list insertions follow probing | These hooks are void/represented as deferred link state and do not feed an errno rollback into `device_add`; `device_add` returns 0 after registration even when the later probe is deferred/fails |

The registration/rollback sequence matches the candidate source's labels `SysEntryError`, `DevAttrError`, `DPMError`, `BusError`, `AttrsError`, `SymlinkError`, `attrError`, `Error`, `parent_error`, and `name_error`. The following direct-edge map annotates the principal failure transitions visible in the Image; cleanup inside `device_add_attrs()` and `device_add_class_symlinks()` is compiled inline, so the source helper boundary is an interpretation corroborated by its instruction sequence and source body, not a separately called binary symbol:

| Stage / Image edge | Image cleanup path | Source-level label / consequence |
|---|---|---|
| `device_create_file(uevent)` returns nonzero at `0x7ffd40–0x7ffd44` | Branches directly to `0x800018`; there is no attempt to remove a file whose creation failed. It sends KOBJ_REMOVE, gets the glue-dir if applicable, calls `kobject_del`, then common glue/parent/private cleanup | `attrError`; this differs from later failures, which first remove the successfully created uevent attribute |
| Optional `of_node` symlink creation at `0x7ffd50–0x7ffd78` | Nonzero result goes to `_dev_warn` and rejoins at `0x7ffd7c`; it does not enter unwind | Matches `device_add_class_symlinks`: OF-link failure is diagnostic only |
| Required class symlink(s) at `0x7ffd94`, `0x7ffdd0`, or `0x7ffdf8` fail | `0x7ffda0→0x7ffe24` and `0x7ffdd8→0x7ffe14` enter partial link cleanup; failure at `0x7ffdf8` falls through `0x7ffe00..0x800014`, removing the already-created links and uevent file before KOBJ_REMOVE/kobject cleanup. The `0x7ffdfc→0x800080` conditional branch is the success edge, not the error edge | `SymlinkError`; a later failure from adding device attributes also calls `device_remove_class_symlinks` |
| `device_add_attrs` group creation at `0x7ffe54` or `0x7ffe68` fails | Branches to `0x7ffe84`; the `x24`/`w26` state gates removal of the previously completed group set (`sysfs_remove_groups`, `0x4339b4`). Then removes class symlinks and continues through uevent/KOBJ_REMOVE cleanup | `AttrsError`; partial group cleanup is conditional on which group stage completed |
| `bus_add_device` at `0x7fff1c` fails | `0x7fff24→0x7fff40`; no `bus_remove_device` is called because membership was not added. Existing sysfs attrs/symlinks are unwound | `BusError` |
| `dpm_sysfs_add` at `0x7fff2c` fails | `0x7fff34→0x7fff3c` calls `bus_remove_device`, then joins `0x7fff40` for attrs/symlink/uevent cleanup | `DPMError`; bus membership had succeeded, PM sysfs did not |
| `device_create_file(dev_attr_dev)` at `0x800118` fails | `0x800124→0x800128` calls `device_pm_remove` then `dpm_sysfs_remove`; `0x800138→0x7fff38` removes bus membership before common attr cleanup | `DevAttrError`; the dev attribute itself is not removed on its failed-create edge |
| `device_create_sys_dev_entry` at `0x800184` fails | If `MAJOR(dev->devt)` branch was taken, `0x800188–0x8001ac` removes the just-created `dev_attr_dev`; then `0x800128` removes PM/DPM state, `0x7fff3c` removes bus state, and the remaining common cleanup follows | `SysEntryError`; only completed devt sysfs stages are reversed |
| `dpm_sysfs_add`/bus/sysfs paths succeed | `0x8001b4–0x8001d8` notifies parent bus and emits KOBJ_ADD; `0x8001dc–0x80035c` runs fw_devlink; `bus_probe_device` is called by tail path at `0x80035c` onward | No registration errno rollback is fed from fw_devlink/probe; the function proceeds to post-registration list/interface work and returns its success value |

The `kobject_add()` failure edge is separate: `0x7ffcb4→0x7ffc40` skips KOBJ_REMOVE and `kobject_del`, but obtains/cleans the glue directory if required before releasing parent/private state. `get_device_parent()` error at `0x7ffc3c→0x7ffc94` releases a non-null parent reference, then frees `dev->p`; a `dev_name()==NULL` edge at `0x7ffb38→0x7ffbbc/0x7ffbf0` returns `-EINVAL` through private-state cleanup. Initial null-device and private-allocation failure edges return `-EINVAL`/`-ENOMEM` without entering the later kobject stages. At normal success, `bus_probe_device()` and class callbacks occur after KOBJ_ADD and do not redirect to the errno unwind blocks.

This closes the principal direct `device_add` registration error edges in the bounded Image listing, but it does not yet prove every inline helper's internal branch or every indirect callback's CFI ID. The source-to-Image comparison is therefore still partial. Also note the source build tree uses the Android-extended device layout, so observed `dev->p=+8`, `dev->parent=+0x10`, `dev->kobj.parent=+0x28`, `dev->fwnode=+0x300`, and `dev->devt=+0x30c` must be matched with the active header rather than upstream vanilla 4.19 offsets.

An exact brace-bounded comparison of active reconstruction `device_add()` against the BL8000 reference source found identical executable statements and control flow; the only diff is a shortened comment above the fwnode/fw_devlink hook. This confirms the active restoration preserves the candidate logic and its post-KOBJ_ADD / pre-probe position, but the candidate-to-Image instruction parity remains a separate proof obligation.

KALLSYMS direct-call resolution for this body adds these identities (all addresses are raw Image offsets): `dev_set_name` `0x7ffa58`; allocator `kmem_cache_alloc_trace` `0x36cddc` (request size `0xa8`); `klist_init` `0x11ab84c`; `__dynamic_pr_debug` `0x5f3e60`; `kobject_put` `0x11acae8`; `kobject_del` `0x11ace54`; `kfree` `0x36ee54`; `kobject_add` `0x11ac60c`; `__list_add_valid` `0x5e3b9c`; `sysfs_create_file_ns` `0x431e8c`; `sysfs_create_link` `0x432fe8`; `sysfs_delete_link` `0x4330e4`; `sysfs_remove_link` `0x433158`; `sysfs_create_groups` `0x43381c`; `sysfs_remove_groups` `0x4339b4`; `bus_add_device` `0x803bc0`; `dpm_sysfs_add` `0x810930`; `bus_remove_device` `0x803dd4`; `device_pm_add` `0x816ad4`; `device_pm_remove` `0x816dd0`; `dpm_sysfs_remove` `0x810b58`; `sysfs_remove_file_ns` `0x432220`; and CFI thunk `kobject_uevent` `0x11d16fc`. `get_device_parent` begins at `0x800528`, immediately after `device_add`'s return. The `device_create_file` wrapper resolves to direct `sysfs_create_file_ns` in this build; class links and attribute groups similarly compile to sysfs primitives. The exact `device_create_sys_dev_entry`/`device_remove_sys_dev_entry` resolution and error-edge correspondence remain under annotation.

Additional Image call targets in the same body resolve as follows: `klist_add_tail` (`0x11ab948`) is used for parent/class list insertion after `bus_probe_device`; `sprintf` (`0x11b7e48`) formats the major/minor path names; `blocking_notifier_call_chain` (`0x1da420`) notifies bus clients after sysfs/PM registration and before KOBJ_ADD; `_dev_warn` (`0x8027e8`) handles a device-specific diagnostic; `__cfi_slowpath` (`0x2f2bc8`) is used for instrumented indirect callbacks; `__warn_printk` (`0x1acd44`) is the diagnostic helper preceding `brk #0x800`; and `__stack_chk_fail` (`0x1acdd8`) is the stack-canary failure target. `get_device_parent` (`0x800528`) is an out-of-line callee immediately following the `device_add` body. The remaining work is to connect every direct error branch to its exact reverse-operation block and to identify the callback-table entries/CFI ids; helper identities alone do not close those branches.

### `device_add` class-interface callback ABI and CFI call site

After the `bus_probe_device()` call at `0x80035c`, the Image conditionally links the device into its parent's child list, then acquires `class->p->mutex` (`dev.class=+0x348`, class private data `+0x70`, mutex `+0xb8`). It links `dev->knode_class` (`dev+0x328`) into the class device list (`class_private+0xe0`) and iterates class interfaces from `class_private+0xa8`. Each interface's `add_dev` callback is loaded at `interface+0x18`; null is skipped; ABI is `x0=dev`, `x1=class_interface`.

CFI logic in `0x8003a0..0x800410` compares callbacks with local thunk address `0x11d10a30` (formed by `adrp/add`; symbol name is not identified in the current symbol extracts). Nonmatching callbacks go through `__cfi_slowpath` (`0x2f2bc8`) with type ID `0x99ae517ff2c5645e`, then indirect-call via `blr x21` at `0x8003cc`. On loop completion, mutex unlock is at `0x800414`. This establishes the callback prototype/type hash and synchronization order, but not all implementations registered on the class.

## Image instruction audit: flushing queued sync-state callbacks — high-level match, 2026-12-01

Listing: `device-links-flush-sync-list-stock-disassembly-20261201.s`; function entry `0x7fe710`, arguments `x0=list`, `x1=dont_lock_dev`. It walks `links.defer_sync` entries and recovers each `struct device *` by subtracting the device field offset `0xf0`. For each entry it removes/reinitializes the list node, locks `dev->mutex` at `dev+0x80` unless the current device equals `dont_lock_dev`, calls `bus->sync_state` first (bus pointer at `dev+0xa0`, callback at `bus+0x48`), else `driver->sync_state` (driver pointer at `dev+0xa8`, callback at `driver+0x40`), unlocks if needed, and drops the queued device reference. If neither callback is present, it still unlocks/releases the reference. Callback targets are CFI-validated against a compiler-generated jump-table region before the indirect call.

This matches `device_links_flush_sync_list()` and the Android-extended `bus_type`/`device_driver` layouts in the reconstruction, including bus callback precedence and the `dont_lock_dev` exception. `device_links_driver_bound()` reaches this function only after releasing the device-links write lock, so callbacks may safely call device-link APIs. Remaining work is exact identification of generated CFI/inline refcount helpers and exhaustive error/state parity across queue creation, deferred flush, and all callers.

## Image instruction audit: supplier sync-state pause/resume — high-level match, 2026-12-01

Listing: `device-links-sync-state-pause-resume-stock-disassembly-20261201.s`. Pause at `0x7fe544` takes the device-links lock at `0x1da8670`, increments `defer_sync_state_count` (`0x1da85b8`), and unlocks. Resume at `0x7fe584` uses the same lock, warns on a zero count, decrements otherwise, and only drains the deferred list on the transition to zero. Direct Image data confirms the initial count is **1** and `deferred_sync` at `0x1da85c0` is initialized as an empty self-linked list.

The zero-transition path removes each device from `deferred_sync`, skips already-`state_synced` devices (bit 3 at `dev->links.defer_sync + 0x280`, i.e. `dev+0x370`), and rechecks managed consumer links. It queues a device only when every managed outgoing link is ACTIVE (`3`): then marks `state_synced`, takes a device reference, and appends the existing `links.defer_sync` node to the local list. The lock is released before `device_links_flush_sync_list(local, NULL)` runs. If nested pauses remain, it still unlocks and flushes the empty local list. This is consistent with `device_links_supplier_sync_state_pause/resume()` plus `__device_links_queue_sync_state()` in the active source.

This confirms the initial hold and deferred-callback eligibility gate from Image instructions/data. Exact warning text/CFI helper names and all initcall callers remain to be checked, but the counter/list transition and callback ordering are established.

## Image instruction audit: OF population/initcall defer balance — high-level match, 2026-12-01

Listing: `of-platform-default-populate-init-stock-disassembly-20261201.s`; function at Image offset `0x1c01bb4`, ends before `of_platform_sync_state_init` at `0x1c01c7c`. The body first calls `device_links_supplier_sync_state_pause()` (`0x7fe544`), then checks `of_root` (KALLSYMS object `0x27e4338`) and returns `-ENODEV` if the tree is absent. With a populated tree it processes the `reserved_mem_matches` table (`0x1aad7a8`) via `of_find_matching_node_and_match` and `of_platform_device_create_pdata`, finds `"/firmware"` via `of_find_node_opts_by_path` (`0xdf0320`) and populates it when present, then brackets `of_platform_default_populate(NULL, NULL, NULL)` (`0xdf3320`) with `fw_devlink_pause/resume` (`0x7feff4` / `0x7ff034`). The strings `/firmware`, `"qcom,rmtfs-mem"`, `"qcom,cmd-db"`, and `"ramoops"` are in Image at the referenced data slots. This matches the active `drivers/of/platform.c` body.

Initcall inventory establishes the intended balance: `of_platform_default_populate_init` descriptor `0x1cb8388` is level `3s` (`arch_initcall_sync`), `of_platform_sync_state_init` descriptor `0x1cb9f18` is level `7s` (`late_initcall_sync`), and `sync_state_resume_initcall` descriptor `0x1cb9d58` is level `7` (`late_initcall`). The two late callbacks each call `device_links_supplier_sync_state_resume()` and return zero. The linked initcall dispatcher processes level-7 ordinary entries before the level-7s sync entries (the linker script emits `.initcall7.init` then `.initcall7s.init`); therefore, starting from the Image-initialized count of 1, level-3s increments to 2, level 7 reduces it to 1, and level 7s reduces it to zero and drains deferred callbacks. This explains why both the OF hold and initial core hold are required. The absence-of-tree error path returns before the later resume; this is also present in source and relies on the boot contract supplying a populated DT.

This closes the static count/order balance using Image instruction bodies, global initialization bytes, and exact initcall descriptors. It does not prove the factory LK supplied a valid DT in any specific saved attempt; exact current-stock FDT input and initcall runtime evidence remain separate boot-audit requirements.

## `device_links_check_suppliers` exact bounded source comparison — 2026-12-03

Revisited the previously labeled partial slice against `device-links-check-suppliers-stock-disassembly-20261201.s` and current `drivers/base/core.c`. Image entry is offset `0x7fe400` (VA `0xffffff800887e400`), ABI `x0=struct device *dev`; it returns at `0x7fe540` (VA `0xffffff800887e540`). The current stock-reconstruction source function begins at `device_links_check_suppliers()`; its ordered branches correspond as follows:

| Image offsets | Exact observed behavior | Source relation / ABI details |
|---|---|---|
| `0x7fe410–0x7fe454` | Lock `wfs_lock` at `0x1da8598`; inspect `dev->links.needs_suppliers` (`dev+0xe0`). If nonempty and `dev->links.need_for_probe` (`dev+0x100`) is true, return `-517` after unlock. Otherwise unlock and continue. | Matches the two-part early wait-list check. This path returns before the device-links lock and before any status writes. `mutex_lock=0x11be594`, `mutex_unlock=0x11be5e0`. |
| `0x7fe458–0x7fe49c` | Lock device-links mutex at `0x1da8670`; iterate supplier list rooted at `dev+0xc0` using `c_node`; inspect `link.flags` at `+0x34` (node-relative `+0x14`); skip unmanaged links. | Matches `device_links_write_lock()` and `list_for_each_entry()` with MANAGED bit 6 filter. |
| `0x7fe49c–0x7fe4a0` | AVAILABLE status 1 at `link+0x30` proceeds to status update; otherwise SYNC_STATE_ONLY bit 7 permits the link; if neither condition holds, start rollback. | Matches `status != DL_STATE_AVAILABLE && !(flags & DL_FLAG_SYNC_STATE_ONLY)`. Sync-only managed links are accepted regardless of status. |
| `0x7fe4a0–0x7fe4a8` | Reset iterator to the supplier-list head and enter inline rollback. | `device_links_missing_supplier(dev)` is inlined; no separate KALLSYMS body is expected. |
| `0x7fe4a8–0x7fe50c` | Roll back managed links currently CONSUMER_PROBE 2. Recover supplier as `c_node-0x20`; if `supplier->links.status` at `+0x104` is DRIVER_BOUND 2, restore link AVAILABLE 1. Otherwise require SYNC_STATE_ONLY bit 7; absent bit emits `printk(0x227870)` then `brk #0x800`, and the path writes DORMANT 0. | Matches the missing-supplier rollback state changes and warning contract. Link status is `+0x30`, flags `+0x34`; supplier/consumer list node offset is `+0x20`. |
| `0x7fe510–0x7fe518` | Successful full scan returns 0; mandatory missing supplier sets result `-517`. | Matches `ret=0` / `ret=-EPROBE_DEFER`. |
| `0x7fe51c–0x7fe52c` | Both scan outcomes write `dev->links.status=PROBING(1)` at `dev+0x104`, unlock, and return the saved result. | Matches the unconditional status update following the loop. The early wait-list return is the only path bypassing it. |

For this bounded function, current source and factory Image agree on condition ordering, list direction, lock balance, rollback, state writes, and return values. Object offsets established here: `device.links.suppliers=+0xc0`, `needs_suppliers=+0xe0`, `need_for_probe=+0x100`, `links.status=+0x104`; `device_link.c_node=+0x20`, `status=+0x30`, `flags=+0x34`. This closes the semantic CFG comparison for this function, not compiler-generated instruction parity, all driver-core callers, or proof of which supplier/DT edge was active on #103. The MTU3 PHY's exact provider and the runtime outcome of its deferred lookup remain open.

## Deferred-probe retry/initcall path — exact Image slice, 2026-12-03

Factory Image SHA-256 remains `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Three raw listings were added, using AArch64 disassembly at link base `0xffffff8008080000`:

| Function / evidence | Image address and ABI | Confirmed work |
|---|---|---|
| `driver_deferred_probe_add` | `0xffffff80088855e0` (`0x8055e0`), `x0=dev` | Locks `deferred_probe_mutex` (`0x9e288d0`); tests `dev->p->deferred_probe` at `p+0x88`; if empty, appends it to `deferred_probe_pending_list` (`0x9e288f0`) after list-add validation; unlocks. Existing entries are not duplicated. |
| `deferred_probe_initcall` body | `0xffffff8008885934..0xffffff8008885ab8` (`0x805934..0x805ab8`), `w0=0` | Sets `driver_deferred_probe_enable` (`0xa192b98`), runs trigger pass, flushes `deferred_probe_work` (`0x9e28908`), sets `initcalls_done` byte (`0xa192b91`), runs a second trigger/flush pass, then schedules timeout work only if `deferred_probe_timeout>0` (`0x9e28900`; delay uses `HZ=250`). Initcall descriptor `0x1cb9d60` is level 7; its CFI thunk at `0x9272430` branches to this body. |
| `deferred_probe_work_func` | `0xffffff80088870a0..0xffffff8008887198` (`0x8070a0..0x807198`), `x0=work` | Under the mutex, removes each active entry and obtains its `dev` via `device_private.device` at `p+0x10`; takes a device ref, unlocks, calls `device_pm_move_to_tail` (`0x887dafc`), emits the retry debug record, calls `bus_probe_device` (`0x8883d00`), relocks and `put_device`s (`0x887efd8`); repeats until active list empty. |

The initcall's inlined trigger blocks increment `deferred_trigger_count` (`0xa192b9c`), splice pending list (`0x9e288f0`) onto active list (`0x9e28950`) under the same mutex, then schedule work through `queue_work_on` (`0x824e1b8`). Both passes end in `flush_work` (`0x824f4f4`); after `initcalls_done`, the second pass allows dependencies that drivers intentionally did not defer during initcalls to be retried. The brace-bounded source bodies for `deferred_probe_initcall` (663 chars), `driver_deferred_probe_trigger` (662 chars), and `deferred_probe_work_func` (1535 chars) are byte-identical between `linux-4.19.191-stock-reconstruction/drivers/base/dd.c` and the preserved #103 baseline `linux-4.19.191-kernel103-baseline/linux-4.19.191-kernel70-usb/drivers/base/dd.c`; both correspond semantically to these Image paths. This validates only these three bodies, not whole `dd.c` parity.

The #103 log's `deferred_probe_initcall` interval and MTU3 retry fit this mechanism: a queued MTU3 device is retried via `bus_probe_device()` during the worker pass. This does **not** identify why its first PHY lookup failed, prove which trigger moved it to active, or identify the exact final FDT/provider list. The first PHY errno remains unavailable in the retained log. Raw evidence SHA-256: list helpers `6940d010d444aaf7fbab30dee47afc3ecbce9f178b12eda87120853d7aab2365`, initcall `2f5276a424da41b95315ec1efa57db466557f11fbac1ee1faeecdbc2aedb138d`, worker `fe0770195a54b48db48a06b3b0e55dc56c4183b09ba175487b27bf6941ab12cf`. No build, test, or device operation.

## Follow-up closure — `device_link_add` main CFG and cycle walk (2026-12-12)

The December 1 statement that the full function remained unclosed is superseded
for the main function CFG and its immediate cycle helper by
`device-link-add-existing-new-links-image-source-review-20261212.md`.
That report maps existing-link upgrades, new allocation and field initialization,
initial link-state branches, both RCU list insertions, sync-only/reorder/log
paths, common unlock/reference cleanup, and `device_is_dependent()` ancestry,
child and consumer-link recursion against the saved factory listing. This is a
bounded source-semantic review, not byte parity for outlined PM, refcount,
list-hardening, reorder-recursion or klist helper bodies. Those helper
internals and the downstream consumer probe path remain separate audit work.

## Platform match and MTU3 OF-table closure update — 2026-12-12

The generic `platform_match()` branch order is compared with the factory
Image at VA `0xffffff8008889f9c` / Image offset `0x809f9c` in
`platform-match-image-source-review-20261212.md`. Driver override, OF match,
config-disabled ACPI, ID-table scan and name fallback agree with active
`drivers/base/platform.c`; no source discrepancy was found.

The exact table-data edge is closed statically for the factory MTU3 device.
`mtu3_driver` at VA `0xffffff8009e95898` points to `mtu3_of_match` at VA
`0xffffff8009b14398`. The factory Image bytes contain ordered compatible
entries `mediatek,mt8173-mtu3` and `mediatek,mtu3`, then an empty terminator.
The authenticated factory FDT node `/usb0@11201000` has compatible
`mediatek,mtu3`, matching the second stock table entry. Raw bytes are retained
in `mtu3-of-match-stock-image-bytes-20261212.hex`; the index records both the
function and table under the factory Image hash/address. This establishes the
static selection/callback route, not a runtime event. Next: compare
`platform_drv_probe()` wrapper-to-callback dispatch and proceed through the
remaining MTU3 probe/resource helpers. No source patch was needed.

## Platform PM-domain gate closure — 2026-12-12

`platform_drv_probe()`'s `dev_pm_domain_attach(dev, true)` call is now followed
through the exact Image functions `dev_pm_domain_attach()` at VA
`0xffffff8008892240` and `genpd_dev_pm_attach()` at VA `0xffffff80088a13d8`.
Their read-only instruction/xref exports and source mapping are recorded in
`dev-pm-domain-attach-image-source-review-20261212.md`. The factory Image
returns zero when an existing PM domain is present; otherwise GenPD attachment
is considered only when `of_count_phandle_with_args(..., "power-domains", ...)
== 1`. The authenticated merged factory FDT has no `power-domains` property on
the MTU3 or T-PHY node, so neither acquires a PM-domain provider dependency on
this path. Active source matches. This closes the loading-relevant gate for
these two factory nodes, not generic PM-domain internals or runtime behavior.
No source patch was needed.

## MTU3 defer-preservation guard — 2026-12-12

The exact factory `mtu3_driver` object has `prevent_deferred_probe=0` at
object `+0xd8`; the field bytes and layout are in
`mtu3-platform-driver-defer-flag-image-bytes-20261212.hex`. Its registration
uses the ordinary `module_platform_driver()` → `__platform_driver_register()`
path, whose active source installs generic callbacks but does not set this
flag. The distinct `__platform_driver_probe()` helper is the path that sets it
true. Therefore the audited `platform_drv_probe()` wrapper does not convert an
MTU3 callback's `-EPROBE_DEFER` to `-ENXIO`; it preserves the error for the
already-reviewed driver-core deferred-probe callback. This is static Image,
object-data and source evidence, with no attempt-specific inference.

## Built-in USB attach policy and registration order — 2026-12-12

The previously unindexed Image facets for `driver_allows_async_probing()`,
`bus_add_driver()`, `driver_attach()`, `__driver_attach()` and `bus_register()`
are now exported read-only in
`usb-driver-registration-async-chain-ghidra-readonly-export-20261212.txt` and
`bus-register-ghidra-readonly-export-20261212.txt`. Image/source comparison
shows platform bus autoprobe enabled and the bus-add path selecting synchronous
`driver_attach()` when the async policy is false. Both static factory USB
driver objects have NULL owner and zero `probe_type`; factory config builds
both in, and `module_platform_driver()` uses a NULL built-in owner. Thus the
initial T-PHY and MTU3 attachment path is synchronous. Factory initcall records
place OF default population at level `3s`, T-PHY registration at level `6`
descriptor `0x01cb8ca8`, and MTU3 registration later at level `6` descriptor
`0x01cb93e0`. This gives T-PHY an earlier synchronous probe opportunity; it
does not prove successful provider insertion. The generic deferred retry is a
separate later worker path already reviewed. No source discrepancy or patch.

## Follow-up — exact devt sysfs-link expansion, 2026-12-12

This supplements the earlier preliminary `device_add` annotation above, whose
last sentence left `device_create_sys_dev_entry()` unresolved. The focused
review `device-add-devt-sysfs-link-image-source-review-20261212.md` maps
Image `0x80013c–0x800188` to `device_to_dev_kobj()` plus
`device_create_sys_dev_entry()`: class/default directory selection, NULL
guard, `format_dev_t()` major/minor formatting, `sysfs_create_link()` at
`0x432fe8`, and `SysEntryError` cleanup all correspond to active source.
MTU3's OF-created platform-device path leaves `devt` zero from kzalloc, so
the major-dependent branch is statically skipped for that construction path.
The teardown-side `device_remove_sys_dev_entry()` remains separate.
