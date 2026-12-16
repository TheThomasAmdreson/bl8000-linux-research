# `device_add()` supplier-link gate before probe — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Image symbol: `device_add`, Image offset `0x7ffad0`, runtime VA `0xffffff800887fad0`; the fw_devlink block is inlined at offsets `0x8001dc..0x80035c`.  
Saved raw listing: `device-add-stock-disassembly-20261201.s`, SHA-256 `0e0660dac4f3978d29053a1689690c053a35b3c2bdb70e27202dc800634dbe6c`.  
Existing symbol/global evidence: `android-sync-state-driver-core-source-gap-20261201.md` and `android-device-link-kallsyms-20261201.txt` (SHA-256 `15013e9d14890a7cac527fe6de33cde1f93b7897c9b79a8309560c3edf6b19e3`).  
Active source SHA-256: `drivers/base/core.c` `eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`; `include/linux/fwnode.h` `110ddea46ab5af714e10cffab543e0e6dd10a01de284a25d2233fe30dfc4389b`.

## Evidence inventory for this edge

- Raw AArch64 instructions are already saved for the full `device_add()` body; the selected branch is `0x8001dc..0x800360`.
- The symbol entry and core global identities are recorded in the existing driver-core audit and KALLSYMS extract. Calls from OF population, PHY creation and USB gadget registration have separate saved listings; a complete reference-manager xref export is not needed to decide the selected intra-function branches.
- No data table is consumed by this edge. The relevant callback pointer is read through `fwnode->ops->add_links` at ops offset `+0x78`.
- A separate pseudocode export was not requested: the saved raw listing exposes the branch conditions, calls, list operations and return-code tests needed for this comparison. `fw_devlink_link_device()` is a C source helper but is inlined into the factory `device_add()` body.

## Branch-to-source comparison

| Factory Image branch | Active source correspondence | Result |
|---|---|---|
| `0x8001dc..0x8001e8`: read `dev->fwnode` at `dev+0x300`; null fwnode or already-set `fwnode->dev` at `+0x10` skips to `bus_probe_device` | `drivers/base/core.c::device_add()`, lines 2617–2622 | Match |
| `0x8001ec..0x800208`: set `fwnode->dev=dev`, lock `defer_fw_devlink_lock` (`0x1da85d0`); if `defer_fw_devlink_count` (`0x2112b40`) is zero, call `device_link_add_missing_supplier_links()` (`0x7ff158`) | `device_add()` lines 2617–2619; `fw_devlink_link_device()` lines 1196–1198 | Match |
| `0x80020c..0x800220`: null/missing `fwnode->ops->add_links` unlocks without callback | `fw_devlink_link_device()` lines 1205–1206; `fwnode_has_op()` in `include/linux/fwnode.h` lines 113–114 | Match |
| `0x800224..0x80025c`: when fw_devlink is paused, append `dev->links.defer_sync` (observed `dev+0xf0`) to `deferred_fw_devlink` (`0x1da85f0`) and synthesize `-ENODEV` | `fw_devlink_link_device()` lines 1214–1224 | Match |
| `0x8002dc..0x8002f4`: when not paused, dispatch `add_links(fwnode, dev)` through the callback/CFI path; zero goes directly to unlock, `-ENODEV` selects mandatory wait, another nonzero result selects optional wait | `fwnode_call_int_op()` in `include/linux/fwnode.h` lines 115–118; `fw_devlink_link_device()` lines 1214–1229. The OF callback CFI thunk/body is separately mapped at `0x11dab44` / `0xdf4e24` in the driver-core report. | Match |
| `0x800300..0x800358` and `0x800424..0x800464`: under `wfs_lock`, append `dev->links.needs_suppliers` (observed `dev+0xe0`) to the wait list and set `need_for_probe` byte (`dev+0x100`) to true for mandatory defer or false for optional defer; unlock both mutexes | `device_link_wait_for_supplier()` lines 494–501 and its mandatory/optional wrappers lines 503–510; `fw_devlink_link_device()` lines 1226–1232 | Match |
| `0x80035c..`: call `bus_probe_device(dev)` only after the fw_devlink mutex is released | `device_add()` line 2622 | Match |

## Conclusion and limits

The checked factory branches match the active source at bounded control-flow and
semantic scope. The source correctly registers the device's fwnode as a supplier,
retries already-waiting consumers when fw_devlink is not paused, links or defers
the new device's own supplier parsing, records mandatory versus optional wait
state, releases the fw_devlink mutex, and then calls `bus_probe_device()`.
No source change is justified by this comparison.

This establishes the generic device-registration gate; it does not prove that a
particular MTU3 supplier callback succeeded, that a given device was deferred at
runtime, or that its eventual driver probe ran. It also does not close every
callee in `device_link_add_missing_supplier_links()`, `of_link_to_suppliers()`,
or the later driver-probe path; those remain separately scoped in the driver-core
and PHY/OF reports. No conclusion depends on attempt #103. No build, test,
configuration generation, device action, boot or flash was performed.

## Population-pause clarification — 2026-12-13

The paused branch still reaches `device_add()`'s subsequent
`bus_probe_device(dev)` call. However, it has appended `dev->links.defer_sync`
to `deferred_fw_devlink` and recorded a mandatory supplier wait. The matching
`really_probe()` call reaches `device_links_check_suppliers()` before invoking
the driver's callback; while the mandatory wait remains, that check returns
`-EPROBE_DEFER` and the driver callback is not entered. When the population
pause ends, factory `fw_devlink_resume()` re-dispatches those devices through
`bus_probe_device()` after adding missing supplier links and dropping the
fw_devlink mutex; see `fw-devlink-resume-image-source-review-20261213.md`.
This distinguishes a bus-probe dispatch from an actual MTU3 `mtu3_probe()`
callback/resource attempt. Runtime wait-list contents and provider binding are
not inferred.
