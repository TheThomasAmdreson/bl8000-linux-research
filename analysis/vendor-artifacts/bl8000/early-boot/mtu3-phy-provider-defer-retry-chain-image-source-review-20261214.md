# MTU3 PHY provider and deferred retry — factory Image/source chain review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory merged base+DTBO FDT decode SHA-256: `46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`.  
Scope: one bounded static chain from MTU3 resource order through first PHY lookup, factory T-PHY provider publication, and generic deferred-probe retry. Existing Image exports were reused; no new Ghidra operation was needed.

## Factory consumer request and FDT edge

Factory `mtu3_probe` is KALLSYMS `mtu3_probe` at VA `0xffffff8008ca2b8c`; its saved complete listing is indexed as `mtu3-probe.s`. At call site VA `0xffffff8008ca2e44`, it passes `(dev, node, index=0)` to `devm_of_phy_get_by_index` at `0xffffff8008685058`; the next loop iteration requests index 1. Active `drivers/usb/mtu3/mtu3_plat.c:377–415` preserves acquisition order: regulator `vusb33`, mandatory `sys_ck`, optional `ref_ck`, `mcu_ck`, `dma_ck`, `host_ck`, count/allocate `phys`, then indexed PHY gets. Therefore PHY index 0 is the first PHY lookup, but not the first possible provider-related `-EPROBE_DEFER` in the callback: earlier clock gets can propagate defer. OF population/fw_devlink can also defer a device before `mtu3_probe()` is entered; that is a separate dispatch gate.

In the authenticated factory FDT `factory-stock-merged-fdt-dtc-20261213.dts`, `/usb0@11201000` is enabled and has `phys = <0xcb 3 0xd0 4>`. Phandle `0xcb` is enabled child `/usb-phy0@11e40000/usb2-phy0@11e40000` under enabled `/usb-phy0@11e40000`, compatible `mediatek,generic-tphy-v2`; phandle `0xd0` names the corresponding enabled USB3 child. Thus the factory static graph binds MTU3 index 0 to USB2 child + argument 3, then index 1 to USB3 child + argument 4. This FDT is not substituted for an unavailable final LK FDT from a historical attempt.

## PHY lookup and provider registration

At `devm_of_phy_get_by_index()` VA `0xffffff8008685058`, the Image allocates a devres slot, calls `_of_phy_get()` at `0xffffff8008684998`, frees the slot and propagates an error pointer, or obtains the PHY-ops module owner, takes a device reference, and records the result in devres. Active `drivers/phy/phy-core.c:733–760` matches.

The factory `_of_phy_get()` parses `phys` / `#phy-cells`, then under `phy_provider_mutex` searches `phy_provider_list` for either the provider node or a direct child. Parse failure, disabled requested node, and translator errors follow separate returns. No matching provider or failure to get the provider-record owner returns `-EPROBE_DEFER`; after a match, the selected `of_xlate` result is returned. Active `phy-core.c:438–489` matches. The devm wrapper has a second owner gate on `phy->ops->owner`, also returning `-EPROBE_DEFER` on failure; the previously audited `T-PHY .owner = THIS_MODULE` result is not re-evaluated here.

Factory `mtk_tphy_probe` is KALLSYMS entry `mtk_tphy_probe$0ae67f2d6b707bc6d41bca9e28dbff1d` at `0xffffff8008685780` (Image offset `0x605780`); its exact raw listing is `tphy-probe.s`. The probe creates child PHY objects and completes per-child resource setup before its final `devm_of_phy_provider_register(dev, mtk_phy_xlate)` call at source `drivers/phy/mediatek/phy-mtk-tphy.c:1983`. The factory wrapper at `0xffffff80086854f8` calls `__of_phy_provider_register()` at `0xffffff8008685418` with `(dev, NULL, THIS_MODULE, mtk_phy_xlate)`. The core uses `dev->of_node` for NULL children, initializes the provider record, and adds it to `phy_provider_list` under the same mutex used by `_of_phy_get()`. Allocation/registration failures propagate through `PTR_ERR_OR_ZERO`; active `phy-core.c:915–999` and the T-PHY probe source match the saved Image reviews. Registration occurs only if the probe reaches this tail successfully; static code alone does not establish a successful boot-time bind.

## Deferred-probe retry after callback defer

If MTU3's probe callback returns `-EPROBE_DEFER`, factory `really_probe` at `0xffffff8008885f80` first releases device-managed acquisitions, then puts the device on the pending deferred list. The PHY wrapper also frees its temporary devres slot before returning an error. Active `drivers/base/dd.c:555–581`, `drivers/base/devres.c:419–529`, and `drivers/phy/phy-core.c:742–745` match the saved factory branches.

After a device probe succeeds, factory `driver_bound` at `0xffffff8008885c00` removes that bound device from a deferred list, moves all pending entries to the active list, and queues `deferred_probe_work`. Factory worker `deferred_probe_work_func` at `0xffffff80088870a0` removes each active entry, takes a device reference, drops the mutex around `bus_probe_device(dev)`, restores the PM-list order, then reacquires the lock and drops the reference. Active `drivers/base/dd.c:71–180,324–352` agrees. This proves the generic source retry mechanism; it does not identify which supplier bind triggered a retry for MTU3.

A different path, OF `fw_devlink_resume()` after the population pause, can redispatch a device deferred before its driver callback because a required supplier device was missing. It must not be conflated with `really_probe()` queuing MTU3 after a callback-level PHY lookup defer. Factory FDT, Image and active-source audits for that path are listed in `mtu3-of-fwdevlink-supplier-graph-image-source-review-20261214.md` and `fw-devlink-resume-image-source-review-20261213.md`.

## Disposition, limits, and exact missing runtime evidence

The checked source branches form a consistent static chain: factory MTU3 argument/order → USB2 direct-child FDT phandle → PHY lookup/provider-list and owner gates → T-PHY provider publication → `-EPROBE_DEFER` unwind/pending-list insertion → successful-bind trigger → worker retry. No confirmed Image/source discrepancy was found in this chain; no source patch is indicated. This closes the source-semantic chain, not row 66 as a whole; checklist row 66 remains Partial for broader boot-critical USB/MTU3/xHCI closure.

To attribute a particular historical first defer, the exact missing artifact is either (a) that attempt's final LK-handed-off FDT (or the exact flashed image plus verified LK fixup reconstruction), or (b) a same-run snapshot of parsed PHY node, provider-list membership/owner result and numeric first `PTR_ERR`. Neither is needed to compare factory Image to reconstruction source. Runtime outcome is not inferred from pstore, attempt #103, later retry, or this factory FDT. No build, test, config generation, device access, boot, or flash was performed.

## Retained evidence

- Factory Image `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory listing/probe and wrapper/lookup/provider exports: `mtu3-probe.s`; `devm-of-phy-get-by-index-stock-disassembly-20261202.s` and its Ghidra JSON/`.c`/TSV; `of-phy-get-stock-disassembly-20261202.s` and its Ghidra JSON/`.c`/TSV; `devm-of-phy-provider-register-stock-disassembly-20261202.s` and its Ghidra export; `of-phy-provider-register-stock-disassembly-20261202.s` and its Ghidra export; `driver-bound-function-image-evidence-20261213.json`/`.s`/`.c`/TSV; `deferred-probe-worker-stock-disassembly-20261203.s`.
- Focused comparisons: `mtu3-phy-lookup-call-edge-review-20261212.md`; `devm-of-phy-get-by-index-image-source-review-20261212.md`; `of-phy-get-provider-lookup-image-source-review-20261212.md`; `devm-of-phy-provider-register-image-source-review-20261212.md`; `of-phy-provider-registration-image-source-review-20261212.md`; `mtu3-deferred-probe-devres-unwind-image-source-review-20261213.md`; `driver-bound-deferred-reprobe-image-source-review-20261213.md`; `deferred-probe-worker-image-source-review-20261213.md`.
