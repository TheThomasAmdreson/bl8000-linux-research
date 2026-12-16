# Factory extcon → MTU3 role-switch lookup — Image/FDT/source review (2026-12-13)

## Artifact identity and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Factory helper is Ghidra auto-name
`FUN_ffffff80088905d8` at VA `0xffffff80088905d8` (Image offset `0x8105d8`),
body through `0xffffff8008890707`, 76 instructions and six direct entry
references (five calls and one data ref). Its exact factory KALLSYMS name is
not confirmed; the active-source mapping is based on body, callsite and the
same logic in `drivers/base/devcon.c::device_connection_find_match()`. The
known caller `usb_role_switch_get` is KALLSYMS at VA `0xffffff8008cfefa0`
(Image offset `0xc7efa0`); it calls the helper at
`0xffffff8008cfefc0`. Ghidra 12.2 was run against the saved analyzed project
with `-readOnly -noanalysis`. The JSON SHA-256 is
`9ec65c03787eb322421776154f182272480dc37bdede2af37a8f405a67ffc98e`; raw instructions, pseudocode and direct xrefs are
saved beside this report as `.s`, `.c`, and `-xrefs.tsv`. Computed/unrecorded
references may be absent. No fixed connection table is present: the function
walks a runtime global list guarded by a mutex.

## Factory FDT join

Authenticated stock merged base+DTBO FDT
`lk-main-dtb-overlay0-20261130.fdt` SHA-256 `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5` has:

- `/usb0@11201000`: phandle `0xcc`, `usb-role-switch` present.
- `/extcon_usb`: compatible `mediatek,extcon-usb`, `dev-conn = <0xcc>`.

The live Android stock FDT SHA-256 `44f29a20fca188932955bf6db6ec6699462e32cd5aaf40ea0cc809b2f254d854` carries the same phandles
and property relation. This is a useful independent cross-check of the
official base+overlay input; neither artifact is claimed to be the exact
post-LK FDT for attempt #103. The extcon endpoint is consequently a static
consumer of the MTU3 role-switch parent on both retained factory inputs.

## Checked Image path and return classes

Factory `usb_role_switch_get()` passes `dev`, the string `usb-role-switch`,
NULL data, and the matcher to `device_connection_find_match()`. For each
runtime `device_connection` record, the helper obtains the caller's device
name from `dev->init_name` with `kobj.name` fallback; it searches the two
endpoints for that name, applies the optional connection-id filter, and passes
the opposite endpoint index to the matcher. The callsite in
`usb_role_switch_get()` is `0xffffff8008cfefc0`; the caller helper arguments
match active `drivers/usb/roles/class.c:113–125` and the extcon's preceding
`device_connection_add()` setup at `drivers/misc/mediatek/extcon/extcon-mtk-usb.c:581–605`.

### Factory matcher target and return branches

The previously missing indirect-callback target is now resolved from the
factory Image. At `usb_role_switch_get()` (`0xffffff8008cfefa0`, Image offset
`0xc7efa0`), `x3` is formed as `0x11e0e78`. The matching CFI jump-table entry is
at Ghidra VA `0xffffff8009260e78` and branches to the callback body at
`0xffffff8008cff00c` (Image offset `0xc7f00c`). Its 15-instruction function
body and two recorded entry references are exported in
`usb-role-switch-match-20261213.s/.c` and
`usb-role-switch-match-20261213-xrefs.tsv`; the batched JSON is
`usb-role-switch-matchers-ghidra-evidence-20261213.json` (SHA-256
`e165417355438b499d406a2bbf232a03bfd6698032f620f6289d66219a0a97e0`). The
factory pseudocode names remain Ghidra auto-names; the function behavior is
mapped by callsite, CFI target and body. The callback body
passes the global role class, NULL data, `con->endpoint[ep]`, and the comparator
CFI thunk at `0xffffff8009264370` to factory `class_find_device` at
`0xffffff8008888610`. That thunk branches to the endpoint comparator at
`0xffffff8008cff1ac`; its factory body compares the requested name with
`dev->init_name`, falling back to `kobj.name`. The resulting call/argument and
name-compare logic matches active `drivers/usb/roles/class.c:90–104` at
bounded scope.

If `class_find_device` finds no role-class endpoint, the factory callback
returns `-517` (`-EPROBE_DEFER`); otherwise it returns the found device. The
factory `device_connection_find_match` helper propagates a non-NULL callback
result. If no runtime connection record matches the caller and connection id,
the helper returns NULL instead; `usb_role_switch_get()` returns NULL, and
the extcon caller's `IS_ERR()` test does not reject it. These are distinct
static outcomes. A matching connection record plus a missing role-class device
is the factory-confirmed defer branch; absent list membership alone is not
shown to yield that errno.

The MTU3 role-switch registration name is formed from the parent device name
plus `-role-switch`, which is the same endpoint construction used by the extcon
consumer. Factory FDT `dev-conn=<0xcc>` joins that consumer to the MTU3 device;
Image/source role-class lookup and endpoint formats align at bounded semantic
scope. This is an independent extcon-consumer defer gate, downstream of MTU3
probe. It is not the earlier MTU3 `devm_of_phy_get_by_index()` lookup and does
not explain the PHY defer observed historically.

## Limits and result

The active `drivers/base/devcon.c` SHA-256 is
`c4744e39ee408823c98ee8a52ce6918122021478968f4fd6724cd673048a2684`; active role-switch `class.c` SHA-256
is `28645f76bc22a5a67bae7f23e1bbdb66c3aea3dc2e99349cfd0ee9d1de5ba70d`; active MTK extcon source SHA-256
is `0f83dfc5910c7a80a0f992e2c0db977df9183af10cb97a0f7248d7fa14ca5456`. The checked
list walk, callback target, callback arguments and return flow match the active
source at bounded scope. This read-only export closes the callback-target
mapping; it does not resolve runtime list membership. No source discrepancy or
patch was found.

Factory KALLSYMS resolves the `class_find_device` call target. The two local
callback names remain source-mapped rather than claimed as exact KALLSYMS
symbols. The focused exports include 15 instructions / two recorded refs for
the role callback and 13 instructions / two recorded refs for its endpoint
comparator; the CFI entry listings are separate. The Ghidra ReferenceManager
results are direct recorded refs only and do not rule out computed references.

Static Image/FDT evidence does not establish that the dynamic connection record
was present, the MTU3 role device had registered, or extcon probe took a
specific branch in #103. The exact final LK FDT and runtime connection-list /
role-class state at that probe are absent; numeric #103 errno is not inferred.
No fixed data table applies. Static only; no build, test, config generation,
device action, boot or flash.
