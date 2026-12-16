# Factory USB driver registration and initial probe ordering

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory config SHA-256: `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.

## Missing evidence retrieved

The saved Image project already contained several surrounding probe/defer reviews, but did not have indexed bounded instruction/xref exports for the async-policy decision and the registration-to-attach path. One read-only/no-analysis Ghidra export now covers `driver_register` (`0xffffff8008887f44`), `bus_add_driver` (`0xffffff8008883f38`), `driver_attach` (`0xffffff8008886950`), `__driver_attach` (`0xffffff80088836b4`), and `driver_allows_async_probing` (`0xffffff8008886748`): `usb-driver-registration-async-chain-ghidra-readonly-export-20261212.txt`. The missing bus initialization facet was exported separately for `bus_register` at `0xffffff80088844c8`: `bus-register-ghidra-readonly-export-20261212.txt`. The export set includes full bounded instructions, entry refs and direct call refs. KALLSYMS identities are in `driver-async-policy-stock-kallsyms-lookup-20261212.txt`.

Raw bytes at both static driver objects are in `usb-driver-sync-probe-object-bytes-20261212.hex`. `mtk_tphy_driver` is VA `0xffffff8009e03c10`, Image offset `0x1d83c10`; `mtu3_driver` is VA `0xffffff8009e95898`, offset `0x1e15898`. In both objects, the embedded `device_driver` begins at object `+0x28`; `owner` at object `+0x38` is NULL and `probe_type` at object `+0x4c` is zero (`PROBE_DEFAULT_STRATEGY`). Both drivers are factory built-ins (`CONFIG_PHY_MTK_TPHY=y`, `CONFIG_USB_MTU3=y`). Their `module_platform_driver()` registrations therefore pass NULL `THIS_MODULE`; `__platform_driver_register()` assigns that NULL owner and does not change `probe_type`.

## Verified Image branches and source mapping

- `bus_register()` sets `subsys_private.drivers_autoprobe` at `+0x170` to one. The exact store is Image VA `0xffffff800888456c`; active `drivers/base/bus.c::bus_register()` sets the same field to `1` at line 872.
- `driver_register()` calls `bus_add_driver()` at Image VA `0xffffff8008887fb4`. `bus_add_driver()` checks the bus autoprobe flag and calls `driver_allows_async_probing()`. The Image's true branch schedules the async attach helper; its false branch calls the `driver_attach` CFI thunk and handles the registration result. This matches active `drivers/base/bus.c::bus_add_driver()` around lines 666–674.
- `driver_allows_async_probing()` tests `probe_type == 1` as async, `probe_type == 2` as sync, otherwise reads `owner`; NULL owner returns false, and a non-NULL owner checks the module's async-request byte. Active `drivers/base/dd.c` lines 687–701 and the `module_requested_async_probing()` inline in `include/linux/module.h` have the same behavior.
- `driver_attach()` passes `__driver_attach` to `bus_for_each_dev()`. The Image listing shows this direct iterator call. The callback then performs match and `driver_probe_device()` inline on this registration path. Active `drivers/base/dd.c::driver_attach()` / `__driver_attach()` matches.

For the factory T-PHY and MTU3 objects, the default probe type plus NULL owner selects the synchronous branch in `bus_add_driver()`. The factory initcall table places OF default population at level `3s` (`of_platform_default_populate_init`, descriptor `0x01cb8388`), T-PHY driver registration at level `6` (`0x01cb8ca8`), then MTU3 driver registration at level `6` (`0x01cb93e0`). Thus the OF devices are statically populated before these driver registrations, and synchronous T-PHY attach is ordered before the MTU3 driver attach. This proves an ordering opportunity, not a successful probe or provider insertion.

## Effect on the MTU3 PHY defer route

If the earlier synchronous T-PHY probe completes successfully, its reviewed tail registers the generic PHY provider before the later MTU3 registration begins attaching to the existing MTU3 device. If T-PHY has not registered a provider, the reviewed `_of_phy_get()` lookup can return `-EPROBE_DEFER`; the factory MTU3 object's zero `prevent_deferred_probe` flag makes `platform_drv_probe()` preserve that code, and the reviewed driver-core path queues a retry. Deferred retry is a separate workqueue pass; the static reports do not prove which branch or provider-list state occurred in a particular boot.

No source discrepancy was found and no patch was needed. This closes the factory static registration/async-policy/order branch for these two built-in drivers, but not T-PHY runtime probe success, the full initcall execution trace, or lower resource/provider helper parity. No build, test, config generation, device operation, boot, or flash was performed.
