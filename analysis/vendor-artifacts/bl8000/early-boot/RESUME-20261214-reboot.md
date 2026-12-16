# BL8000 static source audit — reboot save point (2026-12-14)

## Current checkpoint (2026-12-15)

Corrected the verified MTU3 resume PHY-error branch to call `ssusb_ip_sleep()`
and preserve `ret`. Current source `drivers/usb/mtu3/mtu3_plat.c` SHA-256 is
`b91e0a04ad13b4e4a34c59d2acbc172b92cc58f6a014134f9fbecd96419c9f8d`.
Focused report: `mtu3-clock-role-pm-image-source-correction-20261215.md`.
Checklist row 66 remains Partial, with the correction appended. Evidence index
was regenerated from seeds and verified against the factory Image, 506
functions / 1658 unique artifacts. Next inspect the remaining row-66 factory
USB branch and close another concrete Image/source mismatch if one is present.
Static audit only.


> **Latest checkpoint (2026-12-14):** Completed bounded factory/source reviews
> of `usb_add_hcd()` and the xHCI callback-table → `xhci_run()` start chain.
> Factory data maps the reset callback to `xhci_mtk_setup` and start to
> `xhci_run`; these are static table/branch facts, not runtime callback
> outcomes. The callback batch and byte table are saved in
> `xhci-callback-chain-ghidra-evidence-20261214.json` and
> `xhci-mtk-hc-driver-callback-table-image-bytes-20261214.txt`. Current index:
> 492 functions / 1557 artifacts; all indexed paths exist and factory Image
> SHA is verified. Checklist row 66 remains Partial. Next inspect the factory
> HCD IRQ slot and `usb_hcd_irq()` → `xhci_irq()` dispatch path.
> Preserve all existing source edits. Static audit only; no build/test/device/
> boot/flash. Image SHA-256:
> `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

> **Current checkpoint (2026-12-14, latest):** The MTU3 host chain now has
> bounded factory/source reviews through HCD registration, callback-table
> construction and `xhci_run()` startup. Address index: 492 functions / 1557
> artifacts; factory Image SHA verified.
> Checklist: 40 primary items, 30 bounded-closed, 8 Partial, 2 historical or
> non-gating; row 66 remains Partial. The former `xhci_mem_cleanup` layout gap
> is superseded by the paired-field map and current source comparison. Next
> resolve the factory HCD-add call targets in `xhci_mtk_probe`, then compare
> the USB HCD/IRQ registration path with active source. Those bounded reviews
> are complete; continue with the factory IRQ slot and `usb_hcd_irq()` dispatch
> in the latest checkpoint. Do not treat the Intel PCI helper
> as BL8000 startup evidence. Older counts/next-step text are historical.

## Latest save point before the next reboot (2026-12-14)

Completed a bounded factory Image/source comparison for
`fdt_init_reserved_mem()` at VA `0xffffff8009c83cac` (Image offset
`0x01c03cac`). The retained 87-instruction slice confirms the phandle
fallback, cell decoding, zero-size-only dynamic allocation, allocation-error
skip, node-init call, ignored callback result and record iteration against
active `drivers/of/of_reserved_mem.c:257–283`. No source patch. Report:
`fdt-init-reserved-mem-image-source-review-20261214.md`; focused raw slice:
`fdt-init-reserved-mem-image-instructions-20261214.s`. The coordinator helper
is closed only at this bounded scope; the checklist row for FDT/memory remains
Partial for wider reservation/resource and vendor callback closure.

Latest address index: 469 functions / 1454 unique artifacts; independent
path/size/SHA validation found no errors. Factory Image SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Checklist has 40 primary rows: 30 Closed / 8 Partial / 2 historical or
non-gating. This supersedes older tally prose in this file. No source was
changed in the reserved-memory review; preserve all existing worktree edits.

Next after restart: inspect whether `__reserved_mem_init_node()` already has
indexed body evidence and compare the retained callback/registration table
listing with active `drivers/of/of_reserved_mem.c`. If already covered, choose
another open static checklist edge. Static audit only: no build, test, config
generation, device access, boot, or flash; do not stage, commit, reset, clean,
or revert.

Resume the active static reconstruction in
`sources/linux-4.19.191-stock-reconstruction`; preserve the broad existing
worktree. No stage, commit, reset, or cleanup.

## Completed continuation — xHCI root-hub port array (2026-12-14)

The saved read-only Ghidra export and xrefs were compared with active
`drivers/usb/host/xhci-mem.c:2492–2519` and `include/linux/slab.h:380–393,
663–677`. Allocation size/zeroing flags, 0x20-byte scan stride, hub filter,
duplicate marker, sequential numbering and pointer-array stores match. The
Image calls `__kmalloc`; this is consistent with the non-NUMA inline path, but
the retained candidate configs are not authenticated as the exact factory
config. The Ghidra DATA xref at `0xffffff80092ce488` remains unclassified. No
source discrepancy or patch. Focused report:
`xhci-create-rhub-port-array-image-source-review-20261214.md`. Address index
now has 487 functions / 1528 artifacts; factory Image hash verified. Row 66
remains Partial; overall tally is unchanged at 40 / 30 / 8 / 2. Next select
the next open factory-backed static branch from the checklist/index. Static
only; no build/test/config/device/boot/flash. Preserve all worktree edits;
do not stage, commit, reset, clean or revert.

## Latest completed source comparison

Used the already saved, batched, read-only Ghidra export for factory
`device_del()` (`0xffffff8008880714`) and `device_unregister()`
(`0xffffff8008880c10`); no new Ghidra request was needed.

Two Image-confirmed corrections are in `drivers/base/core.c`:

- After `device_unlock(dev)`, clear `dev->fwnode->dev` only if it still
  equals `dev`.
- In `device_links_purge()`, remove `dev->links.needs_suppliers` with
  `list_del()`, matching the Image's unlink and LIST_POISON stores instead of
  the former `list_del_init()`.

Reports:
- `analysis/vendor-artifacts/bl8000/early-boot/device-del-fwnode-device-clear-image-source-correction-20261214.md`
- `analysis/vendor-artifacts/bl8000/early-boot/device-del-links-purge-image-source-correction-20261214.md`
- Shared raw/pseudocode/xrefs: `device-del-unregister-image-evidence-20261214.json`

Current `drivers/base/core.c` SHA-256:
`6d6d986d5c6cc92e1cbdc39d9a7e53bd28e85680a9633753802c5e3d7d24c21a`.
`git diff --check` passes; the diff contains these two source corrections.

The address index was regenerated and independently validated: 444 functions,
1366 unique artifacts, zero missing paths or size/SHA mismatches. Factory
Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Checklist and next step

Checklist tally remains 40 segments / 30 bounded-closed / 8 Partial /
2 historical or non-gating. Rows 65 and 67 remain Partial; the broader boot
audit is not complete.

After reboot, select one statically checkable open MTU3/OF branch in Partial
rows 66–67. First inspect retained IRQ/resource and OF-probe reports/listings;
reuse saved Ghidra evidence and request only missing facets. Keep final-LK-FDT
and provider runtime state, and historical #103 observations, separate from
factory Image/source conclusions.

Static audit only: no build, test, config generation, device access, boot, or
flash.

## Continuation after this save point

Reconciled the stale checklist note for generic `irq_startup()`: it claimed
the concrete MTU3 GIC callback was still unknown, while the adjacent checklist
entry and retained reports already establish the selected chip-table callback
and SPI INTID 160 unmask/RWP path. Updated that row to reference
`mtu3-selected-gic-chip-table-image-review-20261212.md` and
`mtu3-gic-unmask-rwp-image-source-review-20261212.md`. This closes the stale
documentation inconsistency only; runtime descriptor/MMIO/interrupt behavior
remains unknown. Next continue at the still-Partial MTU3/OF or IRQ-allocation
source branch, identifying the remaining evidence gap from its report before
any new export.

## Correction to the `device_links_purge()` edit

Diff review caught that the first `list_del()` edit had matched the earlier
same-expression call in `device_links_driver_bound()`, while the Image branch
belongs to `device_links_purge()`. Restored `device_links_driver_bound()` to
`list_del_init()` and moved the Image-backed `list_del()` to
`device_links_purge()` at line 1167. The corrected report is
`device-del-links-purge-image-source-correction-20261214.md`. Current source
hash is recorded above. The final diff now shows only the intended purge-list
change plus the fwnode backpointer clear.

## Latest continuation — `device_remove_properties()` teardown helper

The saved `device_del()` export showed a direct call at
`0xffffff800888e1a8`, but the helper had no address-index record. A focused
Ghidra 12.2 `-readOnly -noanalysis` export now records its 61 raw instructions,
pseudocode and eight entry refs in
`device-remove-properties-image-evidence-20261214.json`. Compared it with
active `drivers/base/property.c`: primary-vs-secondary fwnode selection,
property-set ops identity, device ownership guards, association clearing and
property/set frees match. No source patch. The focused report is
`device-remove-properties-image-source-review-20261214.md`.

Index regenerated and independently validated at 445 functions / 1368
artifacts, with zero missing paths or digest/size mismatches; factory Image
SHA-256 unchanged. Checklist tally remains 40 / 30 / 8 / 2 and row 65 remains
Partial. Continue with another statically checkable open boot-source branch;
do not infer a runtime removal/provider state. Static only.

## Latest continuation — complete `device_del()` caller CFG

Reused the full saved `device_del()` raw/pseudocode/xrefs to compare its main
control flow with active `core.c:2763–2825` and inlined
`device_remove_attrs()`. Bus, parent, devt, class/interface, notifier,
attribute/group, bus/PM/deferred/property/link teardown, platform callback,
kobject and reference-release gates/order match at bounded caller scope.
Together with the focused fwnode and purge-list comparisons and the
`device_remove_properties()` helper review, no further caller discrepancy was
found. Nested helper internals remain open. Report:
`device-del-main-cfg-image-source-review-20261214.md`.

The address index is now 445 functions / 1369 unique artifacts; independent
path/size/SHA validation found zero errors, and the factory Image hash matches.
Checklist tally remains 40 / 30 / 8 / 2; row 65 remains Partial. Next select
another open static boot-source branch from the current checklist. Static
only; no build, test, config generation, or device operation.

## Latest continuation — deferred-probe removal helper

Exported factory `driver_deferred_probe_del()` at `0xffffff800888568c`, called
by `device_del()` at `0xffffff80088809bc`. The focused read-only/no-analysis
Ghidra evidence has 38 instructions, pseudocode and two recorded entry refs.
Its empty-list return, optional debug message, list validation/unlink/init and
mutex order match active `drivers/base/dd.c:133–142`; no source patch.
Report: `driver-deferred-probe-del-image-source-review-20261214.md`.

The address index is 446 functions / 1371 artifacts, independently validated
with zero path/size/hash errors against the factory Image SHA. Checklist
remains 40 / 30 / 8 / 2; row 65 remains Partial. Continue with the next
uncovered boot-critical helper or caller branch, reusing indexed evidence
first. Static only; no build/test/config/device/boot/flash.

## Latest continuation — `sysfs_remove_groups()` wrapper

Exported factory `sysfs_remove_groups()` at `0xffffff80084b39b4` from the saved
Ghidra project in read-only/no-analysis mode. Its NULL/empty-array exits and
forward NULL-terminated loop calling `sysfs_remove_group(kobj, groups[i])`
match active `fs/sysfs/group.c:279–289`. Raw register setup was used to retain
the second argument because Ghidra's rendered pseudocode omitted it at the
call. No source patch. Report:
`sysfs-remove-groups-image-source-review-20261214.md`.

Index: 447 functions / 1373 artifacts, independently validated with zero
missing paths or size/hash mismatches and factory Image SHA verified.
Checklist tally remains 40 / 30 / 8 / 2; row 65 remains Partial because
sysfs_remove_group/kernfs internals and other registration unwind edges are
still open. Continue with the next specific open nested helper. Static only.

## Save point for the next reboot

No additional audit branch was run in this save-only turn. Resume from the
`sysfs_remove_group()` nested helper at factory VA `0xffffff80084b38a4` only
after checking the saved address index and
`device-add-groups-image-source-review-20261213.md` for existing body-level
evidence. The currently indexed totals are 447 functions / 1373 artifacts;
factory Image SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

Preserve the complete active reconstruction worktree. It contains many earlier
uncommitted source reconstructions across core, USB, memory management,
scheduler, cgroups and power management; the latest Image-confirmed
`drivers/base/core.c` corrections are only two of those changes. Do not reset,
clean, stage, or commit. There was no build, test, config generation, Ghidra
operation, or device/boot/flash operation in the save-only turn.

## Latest continuation — `sysfs_remove_group()` wrapper branches

The saved reports had xrefs to factory `sysfs_remove_group()` but no indexed
function body. One focused read-only/no-analysis Ghidra export now records
`0xffffff80084b38a4` (60 raw instructions, pseudocode, 58 incoming refs) in
`sysfs-remove-group-image-evidence-20261214.json`. Compared its named/unnamed
node acquisition, missing-group WARN/trap path, both attribute-array removal
loops, named-group kernfs lock/removal sequence, and final node put with active
`fs/sysfs/group.c:23–34,247–277` and `fs/kernfs/dir.c:1275–1352`. The wrapper
matches; no patch. Exact identity of the inner removal body and deeper kernfs
internals/refcount behavior remain open. Report:
`sysfs-remove-group-image-source-review-20261214.md`.

The explicit index seed now includes this function. Regenerated index:
448 functions / 1375 artifacts; factory Image SHA remains
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Independent validation found zero missing artifact paths or size/hash
mismatches, and the factory Image hash matches the indexed digest. Next inspect
the retained `device_add()`/sysfs unwind evidence for the next row 65 edge
whose Image branch is not yet body-compared; reuse exports and request only
missing facets. Do not equate that source closure with runtime state.
Checklist remains 40 / 30 / 8 / 2 and row 65 remains Partial. Preserve the
whole uncommitted source tree. Static only; no build/test/config/device/boot/
flash.

## Latest continuation — nested kernfs removal body

To resolve the specific open callee in `sysfs_remove_group()`, exported only
factory body `0xffffff80084af70c` from the saved Ghidra project, read-only and
with analysis disabled. The 182-instruction body, pseudocode and 11 exact-entry
references are in `kernfs-remove-inner-image-evidence-20261214.json`. Its
entry/removed-node guard, post-order deactivation, activated/inactive drain
branches, mutex drop/wait/open-file drain/relock, sibling unlink, parent
timestamp update, and conditional/unconditional reference drops match active
`fs/kernfs/dir.c:1275–1341` and
`fs/kernfs/kernfs-internal.h:30`. Function identity as `__kernfs_remove()` is
body/context attribution; its exact factory KALLSYMS label remains unresolved.
No source patch. Focused report:
`kernfs-remove-inner-image-source-review-20261214.md`.

The address index now has 449 functions / 1377 artifacts. Independent
validation found zero missing paths or size/hash mismatches and verified the
factory Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Checklist remains 40 / 30 / 8 / 2; row 65 remains Partial. Next select a
remaining `device_add()` teardown/unwind edge by inspecting its saved full
caller evidence and indexed helper coverage. Static only; no build/test/config/
device/boot/flash.

## Earlier save point (superseded by the continuation entries below)

At that save point, the auditable state was the full active reconstruction tree at
`sources/linux-4.19.191-stock-reconstruction` plus the evidence directory next
to this file. Preserve every existing source edit and uncommitted change; do
not reset, clean, stage, or commit.

The address index currently records 449 functions and 1382 artifacts. Its
factory Image SHA-256 is
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Recent device-model work compared the indexed factory `device_add()` error
edges (`SysEntryError`, `BusError`, `DPMError`) to active source; these matched
and required no source change. Prior Image-confirmed source corrections remain
in the tree, including `device_del()` fwnode/link cleanup and the devtmpfs
selector. The `of_reserved_mem_device_init_by_idx()` body and its factory USB
FDT absent-property branch were already reviewed in
`of-reserved-mem-device-init-by-idx-image-source-review-20261212.md`.

Checklist tally: 40 segments, 30 bounded-closed, 8 Partial, 2 historical or
non-gating. Rows 65–67 remain Partial; the audit is not complete. The retained
MTU3 probe, PHY lookup, fw_devlink graph, IRQ, and provider reports are indexed
and should be consulted before requesting any more Ghidra export. In
particular, the authenticated merged factory FDT resolves MTU3 clock and PHY
phandles statically, but does not establish provider registration/binding or
runtime resource/IRQ state. Do not spend the next pass re-evaluating attempt
#103; it is historical runtime evidence and is not the source-parity criterion.

Next session: reopen `SESSION_CONTEXT.md`, this save point, and
`boot-critical-source-closure-checklist-20261211.md`. Continue one concrete,
boot-critical source edge from Partial rows 66–67, beginning with the retained
`mtu3-phy-lookup-call-edge-review-20261212.md` and
`mtu3-phys-fwdevlink-supplier-gate-image-source-review-20261213.md`. Identify
for each relevant address whether raw instructions, xrefs, pseudocode, or
table/FDT data is missing. Request only that missing facet; patch active source
only for a factory-Image-confirmed mismatch. Keep Image/source conclusions
separate from provider runtime state and LK handoff unknowns.

Static audit only. No build, test, config generation, device access, boot, or
flash.

## Current save point before reboot — 2026-12-14

After the preceding save point, the indexed factory `device_add()` error
edges `SysEntryError`, `BusError`, and `DPMError` were checked against active
source. All three caller routes match; no new source change was made. The
reserved-memory helper body and the authenticated factory USB FDT
missing-`memory-region` branch were already reviewed in
`of-reserved-mem-device-init-by-idx-image-source-review-20261212.md`.

Current export index: 449 functions / 1382 artifacts; factory Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Checklist remains 40 / 30 / 8 / 2, with rows 65–67 Partial. Continue by
checking retained MTU3 PHY lookup and fw_devlink reports before asking Ghidra
for any missing facet. The merged factory FDT resolves clock/PHY phandles
statically but does not prove provider registration/binding or runtime
resource/IRQ state. Do not treat attempt #103 as the source-parity criterion.

On resume, read `SESSION_CONTEXT.md`, this section, and
`boot-critical-source-closure-checklist-20261211.md`. Static audit only: no
build, test, config generation, device access, boot, or flash.

## Latest continuation — factory devtmpfs branch

Reused the full saved `device_add()` Image export. After the nonzero-major
branch creates `dev_attr_dev` and the `/dev` sysfs link, success flows directly
to bus notification; the factory body has no `devtmpfs_create_node()` call.
The 168,096-symbol factory KALLSYMS query also found no create/delete helper
symbols. The same-build stock capture (matching full `linux_banner`) reports
`CONFIG_DEVTMPFS=n`; active `include/linux/device.h` supplies no-op stubs when
disabled, while the active defconfig had it enabled. Changed that single
selector to not set, based on the factory Image control flow and matching
stock capture. No generated config or build/test was run. Report:
`device-add-devtmpfs-disabled-image-config-review-20261214.md`.

Index regenerated to 449 functions / 1379 artifacts. Independent validation
found zero missing paths or size/hash mismatches and verified the factory
Image SHA. The change concerns
generic nonzero-major devices; the reconstructed MTU3 OF source path has
`devt == 0`, so that path skips the block. Checklist remains 40 / 30 / 8 / 2;
row 65 remains Partial. Preserve the full pre-existing worktree and continue
through the remaining `device_add()` teardown/unwind evidence gaps. Static
only; no generated config, build, test, device, boot, or flash.

## Latest continuation — `SysEntryError` caller unwind

Reused the saved full 651-instruction factory `device_add()` body; no new
Ghidra export was needed. The sysfs `/dev`-link failure stores its errno in
`w22`, removes `dev_attr_dev` when the major is still nonzero, then joins the
shared PM/DPM, bus, attributes/groups, class links, uevent, kobject, glue,
parent and private-state cleanup. The errno remains in `w22` through cleanup
and is returned after the registration-reference drop. The complete caller
route matches active `drivers/base/core.c:2600–2602,2643–2668`, with nested
helpers checked in retained reports. No source patch. Report:
`device-add-sys-entry-error-unwind-image-source-review-20261214.md`.

The address index now has 449 functions / 1380 artifacts. Independent
path/size/hash validation found zero errors and verified the factory Image
SHA-256. Checklist remains 40 / 30 / 8 / 2; row 65 remains Partial. Next
continue with a remaining `device_add()` error label or another boot-critical
partial row, guided by missing facets in the index. Preserve all prior source
changes. Static only; no build/test/config/device/boot/flash.

## Latest continuation — `BusError` and `DPMError` caller routes

Reused the full saved `device_add()` body; no new Ghidra export was needed.
For `BusError`, a failing `bus_add_device()` returns its original errno after
its own partial groups/link rollback; the caller skips `bus_remove_device()`
and removes only earlier device attrs/class/sysfs/kobject state. For
`DPMError`, `dpm_sysfs_add()` is called only after bus registration succeeds;
its failure triggers `bus_remove_device()` and then the earlier-stage cleanup.
The caller correctly omits `device_pm_remove()`/`dpm_sysfs_remove()` because
`device_pm_add()` has not run, while `dpm_sysfs_add()` performs its own partial
PM-group rollback. Both routes match active source; no patch.

Focused reports:
`device-add-bus-error-unwind-image-source-review-20261214.md` and
`device-add-dpm-error-unwind-image-source-review-20261214.md`.
Index: 449 functions / 1382 artifacts; independent path/size/hash validation
found zero errors and verified factory Image SHA
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Checklist remains 40 / 30 / 8 / 2; row 65 remains Partial. Next select a
remaining boot-critical partial edge from the checklist and confirm its saved
facets before requesting any new export. Static only; no build/test/config/
device/boot/flash.

## Final reboot handoff — 2026-12-14

The immediately preceding `device_add()` `BusError` and `DPMError` routes were
reviewed from the saved factory body and match active source; there is no new
patch. Current index: 449 functions / 1382 artifacts; factory Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Checklist tally is 40 / 30 / 8 / 2, rows 65–67 remain Partial. Resume with
the retained MTU3 PHY lookup and fw_devlink reports, inspecting existing raw,
xref, pseudo and FDT evidence first. The factory FDT's phandles are statically
resolved; provider registration/binding and runtime resource/IRQ state are
still unproven. Attempt #103 is not a source-parity criterion. Preserve the
whole reconstruction tree. Static only; no build/test/config/device/boot/flash.

## Latest continuation — `device_pm_check_callbacks()` helper

The missing direct helper body from factory `device_pm_add()` is now exported
from the saved Ghidra project read-only/no-analysis at VA
`0xffffff8008896bd0` (Image offset `0x816bd0`): 128 raw instructions,
pseudocode and six recorded entry refs. It checks the bus, class, type,
PM-domain and driver callback sets under `spin_lock_irq()`, then updates only
`no_pm_callbacks`; all checked branches match active `drivers/base/power/main.c`
`pm_ops_is_empty()` / `device_pm_check_callbacks()` at lines 2138–2165. No
source patch. Report and evidence: `device-pm-check-callbacks-image-source-review-20261214.md`
and adjacent `.json`, `.s`, `.c`, `-xrefs.tsv`.

The index now contains 450 functions / 1386 artifacts. Independent validation
verified the factory Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`, all
artifact paths/sizes/hashes, and all three function evidence facets. Checklist
remains 40 / 30 / 8 / 2; row 65 remains Partial for broader device_add/PM/sysfs
closure. Continue with the next concrete Image-backed boot-critical branch;
first inspect the remaining row 65/66/67 gaps and retained evidence. Static
audit only; no build, test, config generation, device access, boot, or flash.

## Latest continuation — factory PM `attribute_group` tables

The four `dpm_sysfs_add()` group objects and their attribute lists are now
exported together from the saved Ghidra project in read-only/no-analysis mode.
Factory group pointers resolve to active `pm_attr_group`,
`pm_runtime_attr_group`, `pm_wakeup_attr_group`, and
`pm_qos_latency_tolerance_attr_group`; the names, order and mode bits match
`drivers/base/power/sysfs.c`. Factory table contents show an empty base power
array (its single pointer slot is in BSS and zeroed by the entry clear), five
runtime attrs, nine device-wakeup attrs and one latency-tolerance attr. These
match the captured `PM_ADVANCED_DEBUG=n`, `PM_AUTOSLEEP=n`, `PM_SLEEP=y` config
and active Kconfig/source defaults. No source or defconfig edit was needed.
The focused report is `dpm-sysfs-attribute-groups-image-source-review-20261214.md`;
tables are in `dpm-sysfs-group-table-image-bytes-20261214.txt` and
`dpm-sysfs-attribute-groups-image-evidence-20261214.tsv`. The earlier
call-order report now links this table follow-up.

The index contains 450 functions / 1389 artifacts. Independent validation
verified the factory Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`, all
indexed artifact paths/sizes/hashes, and marks `dpm_sysfs_add` table evidence
present. Checklist remains 40 / 30 / 8 / 2; row 65 remains Partial for broader
PM/device_add teardown and runtime-state unknowns. Continue with the next
concrete source-verifiable boot-critical branch; inspect existing evidence
before any new Ghidra export. Static only; no build, test, config generation,
device access, boot, or flash.

## Save point before reboot — exact next evidence gap

Do not treat this as a completed audit. The next narrow candidate is
`sysfs_unmerge_group()` at factory VA `0xffffff80084b3b20`, called by
`dpm_sysfs_add()` at `0xffffff80088909e8`, `0xffffff80088909f8`, and
`0xffffff8008890a08` on PM-group rollback. Saved caller pseudocode/raw listing
and KALLSYMS identity exist, but the address index has no body-level entry for
the helper. After reboot, verify the gap in `image-export-index.json`, inspect
active `fs/sysfs/group.c` and the existing caller report, then request one
focused read-only/no-analysis Ghidra export for this VA (instructions,
pseudocode, xrefs) if still missing. Compare its rollback semantics and source
before changing anything. Reuse the current index state: 450 functions / 1389
artifacts, with factory Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Checklist remains 40 / 30 / 8 / 2; rows 65–67 remain Partial. Preserve the
whole worktree and keep the #103/runtime observations separate from factory
Image conclusions.


## Latest continuation — `sysfs_unmerge_group()` rollback helper

Filled the previously missing function-body evidence for factory
`sysfs_unmerge_group()` at `0xffffff80084b3b20` (KALLSYMS exact symbol; body
ends `0xffffff80084b3b83`). One focused Ghidra 12.2 DEV
`-readOnly -noanalysis` export saved raw instructions, pseudocode and 25
incoming references in `sysfs-unmerge-group-image-evidence-20261214.json`.
Its named/unnamed directory lookup, NULL-namespace attr-name removal loop and
parent-node put match active `fs/sysfs/group.c:330–347`; it only iterates
`grp->attrs`, not the binary-attribute list. The three `dpm_sysfs_add()` error
unwind calls are among the refs. No source correction. Review:
`sysfs-unmerge-group-image-source-review-20261214.md`; the caller-order report
and checklist row 65 now link to it. Checklist remains 40 / 30 / 8 / 2, row 65
Partial. Index regenerated to 451 functions / 1392 artifacts; independently
validate all inventory paths, sizes and hashes plus factory Image digest
before relying on those totals. Next inspect remaining row-65 sysfs/kernfs
internals and other `device_add()` rollback edges, starting from indexed
evidence. Static only; no build, tests, config generation or device operation.


## Latest continuation — `kernfs_find_and_get_ns()` from rollback path

Exported exact factory `kernfs_find_and_get_ns()` at `0xffffff80084aebd8`
(33 instructions, 18 incoming refs; includes the call from
`sysfs_unmerge_group()`). Lock/find/refcount/unlock behavior matches active
`fs/kernfs/dir.c:903–915` and NULL-safe `kernfs_get()` at 491–498. A focused
Ghidra range export stops at the BRK because the analyzed function body ends
there; a retained Image-byte record cross-checks the function-entry mapping and
decodes the following raw word at `0xffffff80084aec5c` as a branch back to the
atomic-increment setup. This confirms the `WARN_ON(); atomic_inc()` source
sequence at code-layout scope. Warning-handler runtime behavior remains outside
the claim. No source patch. Reports/evidence: `kernfs-find-and-get-ns-image-
source-review-20261214.md`, `kernfs-find-and-get-ns-image-evidence-20261214.json`,
`kernfs-find-get-post-brk-image-range-20261214.json`, and
`kernfs-find-get-post-brk-image-bytes-20261214.txt`. The unmerge report and
checklist now reference this helper. Index is 452 functions / 1396 artifacts;
factory Image digest unchanged. Checklist remains 40 / 30 / 8 / 2, row 65
Partial. Next inspect the direct removal target at `0xffffff80084afc08`; resolve
its KALLSYMS identity from retained evidence before a focused body export, and
compare active `kernfs_remove_by_name_ns()` only if the identity is established.
Static only.

## Latest continuation — sysfs/kernfs PM-group rollback — 2026-12-14

Continued checklist row 65 from saved factory Image evidence. Factory
`sysfs_unmerge_group()` (`0xffffff80084b3b20`) and its direct
`kernfs_find_and_get_ns()`, `kernfs_find_ns()`,
`kernfs_remove_by_name_ns()`, `kernfs_put()` paths match active
`fs/sysfs/group.c` and `fs/kernfs/dir.c` at the reviewed bounded scope,
including NULL-namespace lookup/removal, reference release and the warning
continuation branch. `sysfs_merge_group()` (`0xffffff80084b3a00`) also matches
its active wrapper and reverse rollback semantics. The factory base PM group
created by `dpm_sysfs_add()` is the empty `power` group for the inspected table
and config; its `internal_create_group()` path and temporary `kernfs_get()`
reference match active source. Reports and focused evidence are linked in
checklist row 65. No source patch was needed in this slice.

Current export index: 458 functions / 1410 artifacts. Checklist: 40 total,
30 bounded-closed, 8 Partial, 2 historical/non-gating; row 65 remains Partial
for broader device registration/error teardown closure. The index state is
recorded in `image-export-index.json`; factory Image SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Previous profile reports and checklists are preserved. No build, test, config
generation, device access, boot, or flash was performed.

This was the pending branch at the time of this save point; it is now completed
in the later “Latest continuation” section below. The concrete callback target
and paired runtime-suspend callback were resolved against factory KALLSYMS,
Ghidra table exports and active source. Continue with a different open static
boot-path edge, keeping runtime state and #103 observations non-gating.


## Latest continuation — direct kernfs lookup/removal/ref-release bodies

From the KALLSYMS-resolved direct callees of `sysfs_unmerge_group()`, one
read-only/no-analysis Ghidra export batched `kernfs_find_ns()`
(`0xffffff80084aec60`, 80 instructions / 6 refs),
`kernfs_remove_by_name_ns()` (`0xffffff80084afc08`, 35 / 29), and `kernfs_put()`
(`0xffffff80084ae2ac`, 111 / 47). Their namespace/hash/RB-tree lookup,
missing-parent and not-found errno, conditional `__kernfs_remove()`, refcount
exit, node and iattr release, IDR lock/removal, parent recursion and root free
branches match active `fs/kernfs/dir.c:506–556,828–859,1495–1518` at bounded
semantic scope. The three symbols are tied to the factory Image by
`kernfs-unmerge-call-targets-kallsyms-lookup-20261214.txt`; grouped evidence and
comparison are in `kernfs-unmerge-kernfs-helper-image-evidence-20261214.json`
and `kernfs-unmerge-kernfs-helper-image-source-review-20261214.md`. The
`sysfs_unmerge_group()` and `kernfs_find_and_get_ns()` reports/checklist now link
to this work. No source patch. Index is 455 functions / 1399 artifacts; factory
Image SHA remains unchanged. Checklist remains 40 / 30 / 8 / 2, row 65 Partial
for broader PM/device_add registration and unwind closure. Next inspect the
other `dpm_sysfs_add()` direction, `sysfs_merge_group()` at factory VA
`0xffffff80084b3a00`, after checking its retained caller evidence and KALLSYMS
identity. Static only.

## Final reboot save point — 2026-12-14

Latest completed scope is the sysfs/kernfs PM-group rollback chain described
above, including `sysfs_merge_group()`, `sysfs_unmerge_group()`, their reviewed
kernfs lookup/removal/ref helpers, the factory base `power` group creation,
and `kernfs_get()`. Active source matches at bounded scope; no patch in this
slice. Current index: 458 functions / 1410 artifacts. Checklist: 40 total,
30 bounded-closed, 8 Partial, 2 historical/non-gating; row 65 remains Partial.
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

Resume by checking retained KALLSYMS/index/table evidence for the MTU3
runtime-PM callback target (`platform_dev_pm_ops`,
`pm_generic_runtime_resume()`, `mtu3_pm_ops`). The attempted lookup output file
was absent at save time, so first recheck available files and do not assume a
result. Continue static-only; no build, test, config generation, device
access, boot, or flash. Preserve the active worktree and keep #103 runtime
observations non-gating.


## Latest continuation — MTU3 runtime-PM concrete callback — 2026-12-14

Closed the previously unknown concrete callback target for the factory MTU3
runtime-PM request using exact KALLSYMS, saved `rpm_resume()` pseudocode,
factory platform bus data, and two focused Ghidra read-only/no-analysis table
exports and focused generic suspend/resume callback exports. Factory `platform_bus_type.pm` points to `platform_dev_pm_ops`; its
`runtime_resume` slot is the CFI entry for
`pm_generic_runtime_resume()` (`0xffffff8008891768`). Factory `mtu3_pm_ops`
(`0xffffff8009b145f0`) has NULL runtime-resume slot; its system-sleep callbacks
remain in the earlier reviewed slots. The runtime-suspend slot is also NULL;
the paired generic suspend callback likewise returns zero without entering a
driver runtime callback. Factory generic callback body at
`0xffffff8008891768` checks `driver->pm->runtime_resume` and returns zero
without calling a driver callback when that slot is NULL. This matches active
`platform.c`, `generic_ops.c`, `runtime.c`, `mtu3_plat.c`, and `pm.h`; no patch.
Report: `mtu3-runtime-pm-concrete-callback-image-source-review-20261214.md`.
The earlier generic runtime-PM report now links this as closure of its former
callback-target unknown.

Index: 460 functions / 1416 artifacts; independent artifact path/size/SHA
validation found zero errors, and factory Image SHA-256 matches
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Checklist remains 40 / 30 / 8 / 2; USB/MTU3 row 66 remains Partial. This
proves the statically selected callback branch only; runtime execution,
supplier-link state, and overall `pm_runtime_get_sync()` result are still
unknown. Next select another source-verifiable branch from Partial boot-path
rows, prioritizing MTU3 probe/defer/start or the remaining `device_add()` /
OF-population closure; inspect retained exports before any new Ghidra request.
Static only, no build/test/config/device/boot/flash; do not stage or commit.


**2026-12-14 shutdown save point — `idr_alloc_cyclic()` export captured, comparison pending:** Began a bounded source-verifiable IDR allocation sub-edge used by factory `__kernfs_new_node()` (`0xffffff80084ae5dc`) while creating kernfs nodes. Read-only/no-analysis Ghidra export is saved as `idr-alloc-cyclic-image-evidence-20261214.json`; factory function entry `0xffffff800922a820`, body `0xffffff800922a820–0xffffff800922a9ff`, with raw instructions, pseudocode and entry references. KALLSYMS identity and direct targets are saved in `idr-alloc-cyclic-kallsyms-targets-20261214.txt`: `idr_alloc_cyclic`, `idr_get_free` (`0xffffff80092310d4`), `__radix_tree_replace` (`0xffffff800922fd20`), and `radix_tree_iter_tag_clear` (`0xffffff8009230360`). The previously retained callsite in `__kernfs_new_node()` is `0xffffff80084ae68c`.

The first pseudocode read suggests the expected cursor/start selection, `end` conversion, IDR allocation, retry on `-ENOSPC`, and `idr_next` update, but active `lib/idr.c` parity has **not yet been verified** and no source change or checklist closure is claimed. Next: read the entire saved export and active `lib/idr.c` (`idr_alloc_u32()` and `idr_alloc_cyclic()`), map each branch and helper/guard, then write the focused review and update the row-59 checklist/index only after that comparison. Current known index/checklist checkpoint before indexing this new evidence: 460 functions / 1416 artifacts; 40 total / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Factory Image SHA-256 remains `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Static-only; no build, test, config generation, device action, boot, or flash. Preserve all active-tree changes; do not stage/commit/reset/clean.


**2026-12-14 continuation — `idr_alloc_cyclic()` kernfs helper source parity:** Completed the bounded comparison begun above. Factory `idr_alloc_cyclic()` at `0xffffff800922a820`, called by `__kernfs_new_node()` at `0xffffff80084ae68c`, matches active `lib/idr.c:34–59,120–139` for end-to-inclusive-max conversion, `max(start, idr_next)` selection, `idr_base` normalization, `idr_get_free()`, insertion/tag clear, `-ENOSPC` wrap retry, error return and success-only cursor update. Factory KALLSYMS names the direct targets `idr_get_free` (`0xffffff80092310d4`), `__radix_tree_replace` (`0xffffff800922fd20`) and `radix_tree_iter_tag_clear` (`0xffffff8009230360`). Focused report: `idr-alloc-cyclic-image-source-review-20261214.md`. No source patch. The low-bit internal-node and `ROOT_IS_IDR` guards lead to `BRK #0x800`; Ghidra treats those as non-returning, so arm64 WARN/bug-table recovery, exceptional continuation and runtime `panic_on_warn` are explicitly outside this conclusion. Lower allocator internals/runtime allocation and global kernfs lifecycle remain open.

Checklist row 59 now cites the report and export but its disposition and overall tally are unchanged: 40 total / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Address index regenerated to 461 functions / 1419 artifacts; independent path/size/SHA validation reports zero errors and factory Image SHA-256 remains `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Next: resume a different partial boot-critical source branch, preferably MTU3 probe/defer/start or remaining `device_add()`/OF-population edges, checking retained evidence first. Static only; no build/test/config/device/boot/flash; do not stage/commit/reset/clean.


**2026-12-14 continuation — MTU3 gadget `udc_start` callback:** Checked the callback selected by the factory `mtu3_gadget_ops` table. Reused the retained raw listing and exact KALLSYMS/CFI table identity, then made one focused read-only/no-analysis Ghidra export for missing pseudocode/xrefs at `mtu3_gadget_start$e942fe1a0e92e78cee604e2c023d008d`, VA `0xffffff8008caa05c`. It confirms already-bound → `-EBUSY`; otherwise dynamic-debug log, IRQ-save lock, clear `softconnect`, store gadget driver, call `mtu3_start()` only for `USB_DR_MODE_PERIPHERAL` (enum 2), unlock and return 0. This matches active `mtu3_gadget.c`; no patch. For authenticated factory FDT `dr_mode=otg`, this callback stores the driver but does not directly start hardware; role-switch startup remains the relevant path. Report/export/target map: `mtu3-gadget-start-image-source-review-20261214.md`, `mtu3-gadget-start-image-evidence-20261214.json`, `mtu3-gadget-start-kallsyms-targets-20261214.txt`. Runtime ConfigFS/ACM bind and callback invocation remain unproven.

Checklist row 66 now cites this bounded callback review; row remains Partial. Index has 462 functions / 1424 artifacts and independent path/size/SHA validation has zero errors; factory Image SHA-256 verified. Tally remains 40 / 30 / 8 / 2. Next continue the remaining source-verifiable boot-critical edges in rows 65–67, consulting the saved index/reports first; prioritize any uncovered MTU3 probe/defer/start or OF/device-add branch. Static only; no build/test/config/device/boot/flash; do not stage/commit/reset/clean.

**Callback ordering clarification:** The factory machine code writes the gadget-driver pointer before clearing the packed `softconnect` bit, while active C lists those independent assignments in the reverse order. Both occur under `mtu->lock`; this is recorded in the callback report as an observed machine-store ordering difference, not as proven object parity or a source discrepancy. Index revalidated after the report update.


**2026-12-14 continuation — `kernfs_find_ns()` inlined hash/comparator:** Used the existing exact KALLSYMS `kernfs_find_ns` entry (`0xffffff80084aec60`) and saved Ghidra JSON; no new decompilation was needed. Compared the inlined namespace guard, `strlen`-seeded namespace/name hash, `partial_name_hash` updates, 64-bit golden-ratio hash reduction, reserved-hash clamp, hash/namespace/`strcmp` ordering, node return and RB child selection against active `fs/kernfs/dir.c:298–327,828–859`, `stringhash.h`, and `hash.h`. Factory call targets resolve to `strlen` (`0xffffff800808c880`) and `strcmp` (`0xffffff800808c72c`). No source mismatch or patch. Report: `kernfs-find-ns-name-hash-compare-image-source-review-20261214.md`; KALLSYMS target lookup: `kernfs-name-helper-call-targets-20261214.txt`. The WARN branch sets NULL and has an encoded branch to the shared return epilogue; active arm64 WARN handling skips the BRK, but the factory bug-table record is not independently decoded.

Checklist row 59 now cites the hash/comparison review, with disposition/tally unchanged (40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating). Index is 462 functions / 1426 artifacts; independent path/size/SHA validation: zero errors; factory Image hash verified as `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Next: continue an uncovered source-verifiable branch in rows 65–67 after consulting the address index and latest reports; avoid #103 runtime attribution. Static only, no build/test/config/device/boot/flash; do not stage/commit/reset/clean.

**SUPERSEDED audit note:** This earlier candidate wrongly associated the neighboring 0x0903 bug-table record with `kernfs_find_ns()`. See the latest verified record below in this file.

**Correction / latest resume point — `kernfs_find_ns()` WARN record verified:** The preceding save note contains an incorrect candidate attribution and is superseded. Factory BRK is at VA `0xffffff80084aecbc` (Image offset `0x42ecbc`); its exact relative entry is Image offset `0x1f470f0`, bytes `cc7b4efe0109`, displacement `-0x01b18434`, flags `0x0901` (`BUGFLAG_WARNING`, taint 9). The candidate entry at `0x1f470e0` with flags `0x0903` resolves to unrelated VA `0xffffff80084aebb4`, below the `kernfs_find_ns()` entry. The 8-byte record interpretation is grounded in archived config `GENERIC_BUG_RELATIVE_POINTERS=y`, `DEBUG_BUGVERBOSE` unset, and confirmed against factory USB WARN entry at `0x1f4f5e0`. Thus factory and active formatted `WARN(1, ...)` agree; no source edit. Updated the focused report and checklist row 59. Continue with another uncovered static source branch in Partial rows 65–67 after consulting saved evidence. Checklist/index remain 40 / 30 / 8 / 2 and 462 functions / 1426 artifacts; factory Image hash unchanged. Static-only; no build/test/config/device/boot/flash; preserve all uncommitted changes.


**2026-12-14 continuation — factory `device_pm_add()` list registration:** Reused indexed raw/pseudocode/xrefs for `device_pm_add()` at VA `0xffffff8008896ad4` (caller `device_add()` at `0xffffff80088800c4`). The no-PM bit-7 early return, callback-check-before-lock order, parent `is_prepared` warning, list mutex and `dev->power.entry` tail insertion match active `drivers/base/power/main.c:124–143`. With archived `CONFIG_DEBUG_LIST=y`, the Image calls `__list_add_valid()` and performs list stores only on true; it sets `in_dpm_list` (bit 2 at `dev+0x12c`) regardless, matching active `list_add_tail()` → `__list_add()` semantics and caller flag update. No source discrepancy or patch. Focused report: `device-pm-add-list-registration-image-source-review-20261214.md`; checklist row 65 and index seed updated. Index regenerated to 462 functions / 1427 artifacts; next select another open, statically checkable branch in rows 65–67 after consulting indexed evidence. Overall checklist remains 40 / 30 / 8 / 2. Factory Image SHA-256 unchanged. Static only; no build/test/config/device/boot/flash; preserve all existing source edits.


**2026-12-14 latest continuation — WARN attribution corrected; PM-list and MTU3 caller CFG reviewed:** Factory `kernfs_find_ns()` BRK `0xffffff80084aecbc` resolves to bug-table entry `0x1f470f0`, flags `0x0901`; the adjacent 0x0903 record belongs to VA `0xffffff80084aebb4`. Updated the focused report/checklist; no source patch. Also compared factory `device_pm_add()` (`0xffffff8008896ad4`) against active `main.c:124–143` and `list.h` using retained raw/pseudocode/xrefs. Under archived `CONFIG_DEBUG_LIST=y`, Image and source gate list stores on `__list_add_valid()` but set `in_dpm_list` regardless; no discrepancy. Compared the full saved `mtu3_probe()` caller CFG (`0xffffff8008ca2b8c`) against active `mtu3_plat.c:475–571`: allocation/DMA and resource gates, PM/async order, mode dispatch, nested error cleanup labels, common teardown, and success-only work initialization match. No source patch. Reports: `device-pm-add-list-registration-image-source-review-20261214.md` and `mtu3-probe-top-level-cfg-image-source-review-20261214.md`; checklist rows 65–66 and index seeds updated. Address index regenerated to 462 functions / 1428 unique artifacts; independent path/size/SHA validation: 0 errors; factory Image SHA-256 verified. Checklist remains 40 / 30 / 8 / 2; rows 65–67 remain Partial. Next: choose another checkable open edge in rows 65–67 from saved evidence, keeping provider-list/runtime and #103 attribution non-gating. Static only; no build/test/config/device/boot/flash; preserve all existing uncommitted changes.


## Save point before reboot — deferred-probe decision helper (2026-12-14)

The latest audit step is **in progress, not yet reported or indexed**. A focused read-only/no-analysis Ghidra export was successfully saved to
`analysis/vendor-artifacts/bl8000/early-boot/driver-deferred-probe-check-state-image-evidence-20261214.json`. Factory symbol lookup identified `driver_deferred_probe_check_state` at VA `0xffffff80088858b0` (Image offset `0x8058b0`). The export contains 32 raw instructions, pseudocode, and four incoming references. It was absent from the address index before export.

Initial body reading: if `initcalls_done` is set and `deferred_probe_timeout == 0`, the factory calls the device-name helper, logs `deferred_probe_timeout` and executes BRK; otherwise it logs “ignoring dependency…” and returns `-ENODEV`. If `initcalls_done` is clear, it returns `-EPROBE_DEFER`. The active-source comparison, same-build identity for referenced globals/callees, report, checklist citation, seed/index regeneration, and independent artifact validation have **not** been done. Do not claim this helper caused MTU3's first defer or infer #103 runtime state from it.

On resume: first compare the saved pseudocode/raw branches against active `drivers/base/dd.c` around `driver_deferred_probe_check_state()` and resolve exact factory globals/callees using KALLSYMS and raw address calculations. Then write the bounded review, update the relevant checklist row without closing the wider Partial segment, add the seed and regenerate/validate the index. Current previously validated index checkpoint: 462 functions / 1428 artifacts; Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Rows 65–67 remain Partial; tally 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating.

Preserve the active reconstruction worktree and all existing modifications; do not stage, commit, reset, or clean. Static audit only: no build, test, config generation, device access, boot, or flash.


## Latest continuation — deferred-probe decision helper compared (2026-12-14)

The saved factory Ghidra export for `driver_deferred_probe_check_state()` is now compared with active `drivers/base/dd.c:243–253`. Factory Image SHA-256 remains `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; exact KALLSYMS VA `0xffffff80088858b0`, Image offset `0x8058b0`. `initcalls_done` at VA `0xffffff800a192b91` controls `-EPROBE_DEFER`; after initcalls, nonzero `deferred_probe_timeout` at `0xffffff8009e28900` logs and returns `-ENODEV`, while zero executes `dev_WARN()` and returns `-ETIMEDOUT`. The raw instruction after warning BRK (`0xffffff8008885924`) explicitly loads `-ETIMEDOUT`. Call targets resolve to `_dev_warn`, `dev_driver_string`, `__warn_printk`; direct call sites are in `pinctrl_dt_to_map`, `of_iommu_configure`, and `__genpd_dev_pm_attach`. No direct MTU3 caller or runtime invocation is established; this does not explain the first MTU3 defer or #103. No source discrepancy or patch.

Report: `driver-deferred-probe-check-state-image-source-review-20261214.md`; raw/pseudocode/xrefs: `driver-deferred-probe-check-state-image-evidence-20261214.json`. Checklist row 46 cites this bounded helper result; its disposition and total tally are unchanged at 40 segments / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Address index regenerated to 463 functions / 1430 artifacts. Independent validation found zero missing paths or size/SHA mismatches; factory Image hash verified. Existing reconstruction source changes remain untouched; `git diff --check` reports no whitespace errors.

Next: continue the active static audit in Partial boot-critical rows 65–67. First map one still-uncovered `device_add()`/OF-population or supplier/resource edge against the saved `device-add-image-evidence-20261213.json` and reports; use the index before requesting any new Ghidra facet. The factory `of_iommu_configure()` review already records that MTU3 FDT has no `iommus`, so do not spend a new export on that skipped branch. Rows 65–67 remain Partial. Static only; no build, test, config generation, device access, boot, or flash.


## Latest continuation — bounded OF-population closure for factory USB (2026-12-14)

Revalidated row 67 against current active source and authoritative factory artifacts. The exact KALLSYMS `of_default_bus_match_table` VA `0xffffff8009b2d230` / Image offset `0x1aad230` table was extracted from factory Image (four records `simple-bus`, `simple-mfd`, `isa`, `arm,amba-bus`, then terminator); active source table matches. The authenticated base+DTBO FDT (`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`) has root child `/usb0@11201000`, `mediatek,mtu3`, status okay. It is not a default-recursion bus match, so the 3s OF initcall creates the controller but does not recurse into xHCI there. The direct `xhci0@11200000` child is populated later via the `ssusb_host_init()` → `of_platform_populate(parent_dn, NULL, NULL, parent_dev)` call on the conditional MTU3 host path; the child is status okay and compatible `mediatek,mtk-xhci`. Saved Image listings, exact caller/child reports, active `platform.c`, `device.c`, `core.c`, `mtu3_host.c`, and factory FDT agree at bounded static source/control-flow scope. No source patch. Runtime OF flag state, device/resource success, provider binding, Linux virq, and final LK FDT for other runs are not claimed.

Integrated report: `analysis/vendor-artifacts/bl8000/early-boot/of-platform-population-bl8000-usb-static-closure-review-20261214.md`; table bytes: `of-default-bus-match-table-image-bytes-20261214.txt`. Row 67 is now closed only for this bounded factory MTU3/xHCI static path; general unrelated nodes and runtime outcomes remain outside its claim. The former population report's `kernel6` source statement is explicitly marked historical and points to the current active-tree recheck. Checklist tally: 40 segments / 31 bounded-closed / 7 Partial / 2 historical/non-gating. Index: 464 functions / 1433 artifacts; independent path/size/SHA check returned zero errors and Image SHA verified. `git diff --check` passes; no source code was modified in this continuation.

Next: continue Partial row 66 (MTU3 probe/start/OTG) using saved Image evidence, selecting a specific branch not already reviewed; retain factory Image/FDT as authority and keep runtime #103 attribution non-gating. Static only; no build, test, config generation, device access, boot, or flash.

## Final save point before reboot — 2026-12-14

This addendum supersedes older tally/next-step notes earlier in this file.

- Closed checklist row 67 at bounded static source/FDT scope for the factory
  MTU3/xHCI path. The default bus table does not recurse into `mediatek,mtu3`;
  the conditional `ssusb_host_init()` path later populates the xHCI child.
  Factory Image table bytes, authenticated merged FDT/DTBO and active source
  agree. Report: `of-platform-population-bl8000-usb-static-closure-review-20261214.md`;
  table bytes: `of-default-bus-match-table-image-bytes-20261214.txt`.
  Runtime node/resource/IRQ/provider success and unrelated OF nodes are not
  included in the closure claim. No source-code patch was made for this review.
- Checklist: 40 segments / 31 bounded-closed / 7 Partial / 2 historical or
  non-gating. Rows 65 and 66 remain Partial; the overall boot audit is not
  complete. Index: 464 functions / 1433 artifacts, independently validated;
  factory Image SHA-256 is
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- The tree already contains broad reconstruction edits. Preserve all of them;
  do not stage, commit, reset, clean, or revert. No build, test, config
  generation, device action, boot, or flash.
- Next: resume Partial row 66. Inspect retained `mtu3_probe`/OTG startup reports
  and raw exports first; determine whether the `dr_mode=otg` → `is_host` seed and
  initial role-NONE transition have any genuinely unreviewed branch. Avoid
  duplicating the already reviewed `mtu3_start`, gadget start, role-switch set,
  host-init population and PHY/defer slices. Then choose one missing static
  branch, record only factory-supported conclusions, and update report,
  checklist, index and this resume. Keep #103/runtime hypotheses separate.

## Latest continuation — role-switch getter after initial OTG NONE — 2026-12-14

The proposed `dr_mode=otg` / `is_host` seed / initial NONE check was already
covered by retained probe, role-set, mailbox and `mtu3_stop()` reports; no
repeat export was needed for those branches. A missing focused facet was the
factory `ssusb_role_sw_get` entry (`0xffffff8008cade04`, Image offset
`0x00c2de04`). The saved Ghidra project RAM block begins at
`0xffffff8008080000`; this mapping explains why a request using an assumed
`0xffffff8008000000` base landed at the wrong address. Reopened the existing
corrected project with `-readOnly -noanalysis` and exported six instructions
plus the recorded entry xrefs only. Ghidra has no Function object at this
entry, so pseudocode is unavailable without changing the database; no function
was created. Raw/xrefs and comparison are in
`ssusb-role-switch-getter-image-source-review-20261214.md`,
`ssusb-role-switch-get-image-instructions-20261214.s`, and
`ssusb-role-switch-get-image-xrefs-20261214.tsv`.

The Image getter returns HOST (`1`) when `is_host` is set and DEVICE (`2`)
otherwise, matching active `mtu3_dr.c`. Composed with the already reviewed
initial NONE setter → HOST exit → `ID_FLOAT` mailbox path, a later getter call
would report DEVICE even though `latest_role` is NONE. This is static behavior,
not a claim that the getter ran on any boot. No source patch. Checklist row 66
remains Partial. Index: 465 functions / 1437 artifacts; independent path/size/
SHA validation found zero errors, and factory Image SHA-256 is unchanged.

Next: continue row 66 by consulting its saved IRQ/EP0/QMU slices for a specific
remaining function/call edge with absent source comparison evidence, checking
the address index first. Avoid reopening already reviewed `dr_mode` dispatch,
initial role-NONE setter, `mtu3_start`, gadget-start, host population, or the
getter. Preserve runtime/#103 separation. Static only; no build/test/config/
device/boot/flash; preserve all source-tree changes.

## Latest continuation — factory `mtu3_gadget_stop()` call edge — 2026-12-14

Selected an unreviewed KALLSYMS callback from the saved USB inventory:
`mtu3_gadget_stop` at `0xffffff8008caa114` (Image offset `0x00c2a114`).
Read-only/no-analysis Ghidra export saved raw instructions and recorded xrefs;
there is no Function object at the entry, so the Ghidra pseudocode facet is
missing and no analysis database mutation was made. Details and limits are in
`mtu3-gadget-stop-image-source-review-20261214.md` and the paired `.s`/`.tsv`.
The factory body is registered as `udc_stop`; it is a stop/unbind callback,
not on successful probe startup.

One source discrepancy was confirmed: Image calls `mtu3_nuke_all_ep(mtu)`;
active `stop_activity()` duplicated that helper's EP0/IN/OUT drain loops.
Replaced the duplicate loop with the exact helper call. The helper performs the
same endpoint drain under the held lock. Source SHA-256 for `mtu3_gadget.c` is
`75c5b0229e438d30ecd45a336954fe7a3d778a85728bd7b45087596b46dfd087`.
No build/test/device action. Checklist row 66 remains Partial. Index: 466
functions / 1441 artifacts; factory Image SHA unchanged. Preserve all earlier
source edits.

Next: audit the saved `usb_gadget_giveback_request` raw body against
`drivers/usb/gadget/udc/core.c` as the generic endpoint between MTU3 QMU
completion and ACM callback. Reuse `usb-gadget-giveback-stock-disassembly-20261205.s`
and `acm-qmu-tx-giveback-chain-20261205.md`; only export missing facets if a
specific unanswered branch requires them. Static only; no build/test/config/
device/boot/flash; do not stage/commit/reset/clean.

## Latest continuation before next reboot — reserved-memory initializer return edge (2026-12-14)

The `__reserved_mem_init_node()` gap was checked at VA `0xffffff8009c84208`. One focused read-only/no-analysis saved Ghidra export added pseudocode, raw instructions, and two entry refs; the existing raw listing was reused. Factory body has no explicit `-ENOENT` exhaustion return and Ghidra renders the function as `void`; active C returns `-ENOENT`. The sole direct caller shown in the saved function xrefs (`fdt_init_reserved_mem` at `0xffffff8009c83dec`) ignores `w0`, so no source patch is justified for this call path. The exact compiler optimization cause and an adjacent data-reference target remain unresolved. Report: `reserved-mem-init-node-image-return-review-20261214.md`.

Index: 470 functions / 1461 artifacts, independently validated with no missing paths or digest/size mismatches. Image SHA-256 remains `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Checklist: 40 rows / 30 Closed / 8 Partial / 2 historical or non-gating; row 3 remains Partial. Continue with a different concrete open static checklist edge after checking existing exports. Static only; no build/test/config/device/boot/flash and no stage/commit/reset/clean.


## Latest continuation — allocator kswapd wake edge (2026-12-14)

Compared the exact factory `wakeup_kswapd()` body at `0xffffff80083ad9e4` with active `mm/vmscan.c:3825–3867`, and its two `__alloc_pages_nodemask()` callers at `0xffffff8008398580` and `0xffffff80083987a0` with `mm/page_alloc.c:3914–3926`. The call gate and argument flow, zone/cpuset checks, pgdat wake-order/classzone updates, waitqueue/balance/retry branches, conditional kcompactd wake, trace dispatch and kswapd wake match at bounded scope. No source discrepancy or patch. Report: `wakeup-kswapd-image-source-review-20261214.md`; exact-entry read-only Ghidra raw/pseudocode/xrefs are materialized and indexed.

Index regenerated to 471 functions / 1465 unique artifacts; independent path/hash reads found no missing evidence paths, and the index retains the factory Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Checklist: 40 primary rows / 30 Closed / 8 Partial / 2 historical or non-gating; IRQ-domain/allocation row 944 remains Partial. The compared branch does not prove runtime state or close allocator/reclaim/GIC globally.

Next: continue row 944 from its remaining slowpath/reclaim/allocation edges, checking the index before requesting any more Ghidra output. Preserve all source edits. Static only; no build, test, config generation, device access, boot, or flash; no stage/commit/reset/clean.


## Latest continuation — kswapd worker and confirmed PSI correction (2026-12-14)

Reviewed factory `kswapd_run` (`0xffffff80083adc18`) and worker `kswapd` (`0xffffff80083adcc4`) from one batched `-readOnly -noanalysis` export of the saved Ghidra project. The run helper's `kthread_create_on_node`/`wake_up_process` and failure path map to active `mm/vmscan.c::kswapd_run()`. The worker wait/freezer/order/classzone and wait/sleep subflows match active `kswapd()`/`kswapd_try_to_sleep()` at bounded scope. The inlined scan-budget, order-reduction, and progress/priority gate also maps to `kswapd_shrink_node()`/`balance_pgdat()`; deeper reclaim internals remain independently scoped.

Confirmed source gap: factory calls `psi_memstall_enter()` before balancing/reclaim and `psi_memstall_leave()` after it, while active `mm/vmscan.c` lacked the bracket. Added `<linux/psi.h>`, local `pflags`, and those calls around `balance_pgdat()` at source lines 3809–3811. This is supported by exact factory call targets and the already reviewed helper bodies; no runtime inference. Report: `kswapd-worker-image-source-correction-20261214.md`.

Index regenerated: 473 functions / 1473 unique artifacts; independent path/size/SHA validation found no errors. Checklist remains 40 rows / 30 Closed / 8 Partial / 2 historical or non-gating; row 944 remains Partial for allocator/reclaim breadth and compiled ABI/layout. Next continue the remaining Image-backed allocator/reclaim helpers after checking the refreshed index. Static only: no build/test/config/device/boot/flash; preserve all source edits and do not stage/commit/reset/clean.

## Pre-reboot save point — 2026-12-14

No additional source or audit edits followed the kswapd worker review. Resume
by reading `reclaim-pages-from-list-image-source-gap-20261212.md` and the
matching `image-export-index.json` entry, then select one bounded factory-
backed reclaim branch. Reuse retained exports before requesting Ghidra data.
Index last recorded at 473 functions / 1473 artifacts; checklist at 40 rows /
30 Closed / 8 Partial / 2 historical or non-gating; row 944 remains Partial.
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Static audit only. No build, test, config generation, device access, boot, or
flash; do not stage, commit, reset, clean, or revert.

## Latest continuation — radix-tree cache initialization (2026-12-14)

The saved `reclaim_pages_from_list()` gap was checked and remains classified as
the optional PROCESS_RECLAIM/madvise route outside this boot path. Continued
row 944 through the boot-relevant `start_kernel()` → `radix_tree_init()` edge
instead. Read-only/no-analysis Ghidra evidence now covers `radix_tree_init()`
(`0xffffff8009c9b2a8`), `radix_tree_init_maxnodes()` (`0xffffff8009c9b328`),
and the constructor (`0xffffff80092314a4`). Cache arguments, constructor
zero/list initialization, `height_to_maxnodes` recurrence, and CPUHP nocalls
registration match active source at bounded scope. No patch. Report:
`radix-tree-init-image-source-review-20261214.md`.

Index now has 476 functions / 1486 unique artifacts. Checklist remains 40 rows
/ 30 Closed / 8 Partial / 2 historical or non-gating; row 944 remains Partial.
Next check the updated index and choose another open boot-relevant static edge.
Factory Image SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Static only; preserve all source changes; no build/test/config/device/boot/
flash and no stage/commit/reset/clean.


## Superseded save point — kmem_cache_create chain (2026-12-14)

This earlier save point is completed and superseded by the latest continuation
below. Its export is split and indexed; the sanity-check/alias branches were
reviewed, and the confirmed invalid-usercopy source mismatch was corrected.
Resume from the newest section at the end of this file.


## Latest continuation — radix cache creation source correction (2026-12-14)

Continued row 944 through the boot path `radix_tree_init()` → factory
`kmem_cache_create_usercopy()` → static helper `create_cache()`. Reused the
saved read-only Ghidra JSON; no new decompilation run was needed. Materialized
137 and 147 raw instructions, pseudocode and direct entry refs, then indexed
both addresses. Factory Image SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; index
now has 478 functions / 1494 unique artifact paths. Independent path/size/SHA
validation passed. The two xref exports are recorded as partial because the
ReferenceManager list does not prove complete/computed references.

Factory args for the radix cache are name `radix_tree_node`, size `0x240`,
flags `0x60000`, alignment 0, useroffset/usersize 0, and constructor thunk
`0xffffff80092622e4`. The normal input path maps to active
`mm/slab_common.c`. A confirmed generic-source mismatch was found on invalid
usercopy bounds: factory warning branches clear `useroffset` and defer final
range normalization to `create_cache()`, while the active wrapper cleared
`usersize` early too. Split the warning checks and changed each wrapper branch
to clear only `useroffset`; `create_cache()` retains the later both-fields
normalization. This does not change the radix cache's zero-bound call. Report:
`radix-cache-create-image-source-review-20261214.md`.

Checklist remains 40 / 30 bounded-closed / 8 Partial / 2 historical or
non-gating; row 944 remains Partial. Next, inspect the next uncovered
boot-critical edge after checking the refreshed index. Static only: no
build/test/config/device/boot/flash; preserve all source edits, no
stage/commit/reset/clean/revert.


## Latest continuation — create_cache memcg parameter initialization (2026-12-14)

Reused the already indexed factory `create_cache()` raw/pseudocode/xrefs to
map its inlined `init_memcg_params()` branches against active
`mm/slab_common.c:146–170`. The Image has matching root-cache and child-cache
paths. For a root cache it clears root/array pointers, initializes the root
children list and `dying` byte, reads a count from data address
`0xffffff800a173f6c`, and conditionally allocates `0x10 + count * 8` bytes
through target `0xffffff80083b74f4` with node `-1`; allocation failure takes
the `-ENOMEM` cleanup path. The source mapping is consistent with
`memcg_nr_cache_ids`, but that data address/name is not KALLSYMS-confirmed in
retained exports and the runtime count is unknown, so neither branch is
claimed as taken. No patch. Focused report:
`radix-cache-create-memcg-params-image-source-review-20261214.md`.

Index now has 478 functions / 1495 artifact paths; independent path/hash
validation passed. Checklist remains 40 / 30 bounded-closed / 8 Partial / 2
historical or non-gating; row 944 remains Partial. Next, inspect the next
uncovered boot-critical edge after checking the refreshed index. Static only;
no build/test/config/device/boot/flash; preserve all source edits and do not
stage/commit/reset/clean/revert.


## Latest continuation — radix cache SLUB sizing (2026-12-14)

Reused the indexed factory `__kmem_cache_create()` and `calculate_sizes()`
exports to follow the `radix_tree_node` cache into SLUB sizing. Corrected an
address typo in the earlier kmalloc-512 report: call site is
`0xffffff80083efb18`, target `calculate_sizes` is
`0xffffff80083f1688`. Factory inputs are object size `0x240`, alignment 8,
flags `0x60000`, non-NULL constructor, and forced order `-1`. The Image sets
`inuse/offset=0x240`, slot size `0x248`, and minimum order-0 count 7; chosen
automatic order remains dependent on tunables/geometry and is not asserted.
These operations map to current `calculate_alignment()` and
`calculate_sizes()`; no source patch. Report:
`radix-cache-slub-size-image-source-review-20261214.md`.

Checklist stays 40 / 30 bounded-closed / 8 Partial / 2 historical or
non-gating; row 944 remains Partial. Next select another uncovered factory
boot edge after checking the refreshed index. Static only; no
build/test/config/device/boot/flash; preserve all source edits and no
stage/commit/reset/clean/revert.


## Latest continuation — factory SLUB tunable data check (2026-12-14)

Checked the missing initialized-data facet for `calculate_sizes()` using the
KALLSYMS address map and raw factory Image bytes. Correct VA-to-file mapping is
`0xffffff8009ddaa18` → `0x1d5aa18`; little-endian word is `3`, matching the
active `PAGE_ALLOC_COSTLY_ORDER` default. An earlier scratch read used an
incorrect base and is invalidated in the new evidence file. The effective
value at cache creation may still be overridden by `slub_max_order=`; final LK
bootargs remain unknown, so no selected runtime order is claimed. No source
patch. Evidence `radix-cache-slub-tunables-image-data-20261214.txt` is now
indexed as the missing data facet; report and prior kmalloc-512 report updated.

Index refresh completed: 478 functions / 1497 artifacts; independent path/size/hash validation passed and the factory Image SHA-256 was verified. Checklist
remains 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating; row 944
remains Partial. Continue with the next uncovered Image-backed boot edge.
Static only; no build/test/config/device/boot/flash.

## Save point before reboot — 2026-12-14

The indexed factory Image evidence is saved in `analysis/vendor-artifacts/bl8000/early-boot/image-export-index.json` (478 functions / 1497 artifact paths). Independent path, size and digest validation passed; factory Image SHA-256 remains `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. The SLUB tunable data check is complete: `slub_max_order` at VA `0xffffff8009ddaa18` maps to Image offset `0x1d5aa18`, whose word is 3. The earlier value 9 from the wrong load base is invalid and must not be used. Effective call-time value is still unknown because LK bootargs are not authenticated.

Checklist tally remains 40 items: 30 bounded-closed, 8 Partial, 2 historical/non-gating. Rows 66 and 944 remain Partial. No new checklist closure or source edit was made in this save step.

A stale xHCI report/resume says the active tree lacks secondary-event-ring support, but current active `drivers/usb/host/xhci.c`, `xhci.h`, and `xhci-mem.c` contain implementation changes and are already modified in the worktree. Preserve them. The next audit action is to compare those exact current source sections with saved factory exports/reports, identify which conclusions are stale, and update the focused report/checklist only after bounded Image parity is established. Do not infer parity merely from the code's presence. Existing related reports include `xhci-get-sec-event-ring-phys-addr-image-source-review-20261214.md` and `xhci-secondary-event-ring-usb-hcd-dispatch-image-source-gap-review-20261214.md`.

Continue static-only from saved exports first. No build, tests, config generation, device access, boot or flash. Do not stage, commit, reset, clean or revert.

## Save point — xHCI IRQ callback comparison in progress (2026-12-14)

This is the newest continuation point and supersedes the older next-step
paragraphs above that name stale xHCI/secondary-event-ring or `usb_add_hcd()`
work. The Image-backed comparisons for `usb_add_hcd()` and the xHCI callback
table / `xhci_run()` have been completed with no confirmed source mismatch and
no source patch. Reports:
`usb-add-hcd-image-source-review-20261214.md` and
`xhci-hcd-callback-table-run-image-source-review-20261214.md`.

Current open edge: factory HCD IRQ callback slot → `usb_hcd_irq()` →
`xhci_irq()`. Factory Image SHA-256 is
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The callback table slot at `0xffffff8009b149c8` resolves to
`xhci_irq.cfi_jt` (`0xffffff8009253264`), with body
`xhci_irq` at `0xffffff8008cbe1d4`. `usb_hcd_irq` is at
`0xffffff8008c8a690`; the saved Ghidra project has no Function object there,
so its raw bounded range is retained separately. The active `hcd.c` wrapper
matches its checked dead/inaccessible and indirect IRQ dispatch behavior.

Saved evidence already present: `xhci-irq-ghidra-evidence-20261214.json`
(raw instructions, pseudocode and saved xrefs),
`usb-hcd-irq-raw-range-20261214.json`, and
`xhci-irq-switch-targets-raw-range-20261214.json`. Ghidra's decompiler does
not resolve the computed seven-entry event switch; some switch-target ranges
are not defined as Ghidra instructions. A local GNU AArch64 objdump was used
for those missing raw blocks, so label that evidence accurately if retained.
The table bytes at VA `0xffffff8009b14bbc` are recorded in the working notes;
verify target arithmetic and all seven event branches against active
`xhci-ring.c` before making a parity claim. In particular, inspect the exact
transfer, command-completion, port-status, unknown/vendor, and device-notify
targets. Do not equate pstore or #103 runtime observations with static branch
selection.

At this save point, the focused IRQ report, checklist row 66 addendum,
SESSION_CONTEXT entry and address-index entries for the IRQ evidence are still
pending. The index currently contains 492 functions / 1557 unique artifacts;
refresh it only after those report/seed links are added, then validate paths
and hashes. Ghidra skill checked: REA advertises function listings,
pseudocode, references and instruction inspection; use existing saved exports
first and request only missing facets. Continue static-only; no build, test,
config generation, device access, boot or flash. Preserve all worktree changes;
do not stage, commit, reset, clean or revert.

## Continued audit — reconcile xHCI secondary-ring reports (2026-12-14)

Compared the current worktree with the saved factory Ghidra exports and the newer recovery report. Current hashes for `xhci.c`, `xhci-mem.c`, and `xhci.h` exactly match the recorded restored-source hashes. The implementation absent in the older getter and USB-HCD dispatch reports is present now; added correction sections to both reports and a row-66 checklist addendum. No kernel source was changed in this continuation. The factory getter's `intr_num > max_interrupters` boundary behavior is preserved and documented; setup/cleanup use `>=`. The missing ordinary in-image indirect caller/runtime index remains unresolved and is not needed to establish that the source implementation exists. Row 66 stays Partial for broader MTU3/xHCI startup/provider closure; tally stays 40 / 30 / 8 / 2.

Next: select the next statically checkable open boot-critical source edge from the current checklist and saved index; prefer any remaining branch with retained factory body and an active-source comparison gap. Static only; no build/test/config/device/boot/flash.

## Save point — xHCI report reconciliation indexed (2026-12-14)

The xHCI stale-report corrections and checklist addendum are now included in the refreshed address index. It contains 478 functions / 1497 unique artifacts; independent existence, size and SHA-256 validation found zero errors, and the factory Image hash matches `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. The current three xHCI source file hashes still match the recovery report. Row 66 stays Partial; the secondary-event-ring source-absence issue is corrected, not a row closure.

Next audit remains an open boot-critical source-closure item selected from rows 36, 42, 65, 66, 68 or 944. Favor a bounded factory Image branch with saved evidence and an active-source gap; do not investigate #103 runtime attribution. Static only; no build/test/config/device/boot/flash.

## Continued audit — CCF prepare/VDD error unwind (2026-12-14)

Selected row 42's remaining CCF helper work. Reused the retained raw Image listing (no Ghidra export needed) and materialized a focused instruction slice for factory `clk_core_prepare()` (`0xffffff80086b6bdc`). The VDD-vote call at `0xffffff80086b6d98` targets KALLSYMS `clk_vote_rate_vdd` (`0xffffff80086b08ec`). On nonzero return, Image preserves the errno, unprepares the parent at `0xffffff80086b6da8`, then returns without `clk_pm_runtime_put`; active `drivers/clk/clk.c:924–950` matches that path. No source discrepancy or patch. This remains a generic error edge; no USB runtime branch is inferred. Report and focused `.s` slice are linked from row 42 and the address index. Checklist remains 40 / 30 / 8 / 2; row 42 remains Partial for other provider/helper and inner parent/rate work. Next continue the remaining statically checkable CCF or MTU3 source edge from the checklist, saved index first. Static only; no build/test/config/device/boot/flash.

## Continued audit — factory CCF regulator rollback correction (2026-12-14)

Reused the complete saved raw function `clk_update_vdd()` at `0xffffff80086b05f0` (Image SHA unchanged); no Ghidra query. Found one confirmed Image/source difference: when `regulator_disable()` fails at target level 0, Image calls `regulator_set_voltage()` for the current regulator at `0xffffff80086b0794` before rolling back earlier entries. Active source had `if (level && i < num_regulators)` and skipped that call. Removed only the `level` guard. The distinct `regulator_set_voltage()` failure edge already jumped to `restore_previous` and matches the Image; no change there. Report `clk-update-vdd-image-source-correction-20261214.md`, with the prior review explicitly marked historical in an addendum. Added `clk_update_vdd` to the address index. Row 42 remains Partial; no runtime VDD/USB state is inferred. Static only; no build/test/config/device/boot/flash.

## Save point before reboot — 2026-12-14 (latest)

The audit remains open. This continuation verified the exact saved Image branch in `clk_core_prepare()` against active `drivers/clk/clk.c` and found parity; it also found and applied one minimal factory-backed correction in `clk_update_vdd()`: remove the `level` condition from the `restore_current` guard so a failed regulator disable at target level 0 restores that regulator's prior voltage. The separate voltage-set failure branch already matched and was not changed. See `clk-core-prepare-vdd-unwind-image-source-review-20261214.md` and `clk-update-vdd-image-source-correction-20261214.md`.

The latest address index is reported as 480 functions / 1503 unique artifacts; independent path, size and SHA-256 validation passed and the Image SHA-256 remains `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Checklist remains 40 total / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Row 42 remains Partial; no runtime VDD/USB or #103 attribution is inferred. Preserve all active-tree edits, including prior xHCI modifications. On resume, inspect current checklist and index, then continue with the next bounded, Image-backed open source edge (CCF or MTU3); use saved exports first. Static only: no build, test, config generation, device, boot or flash.

## Latest continuation — factory MTU3 initial OTG role reconciliation (2026-12-14)

Joined the saved factory Image path `mtu3_probe` (`0xffffff8008ca2b8c`) → `ssusb_otg_switch_init` (`0xffffff8008cad190`) → `ssusb_role_sw_set(dev, USB_ROLE_NONE)` (`0xffffff8008cad678`) → `ssusb_set_mailbox(ID_FLOAT)` (`0xffffff8008cacb84`) with the authenticated factory base+overlay FDT (`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`). Static OTG startup seeds host/ID_GROUND, then successful initial NONE reconciliation exits host: the present `clk-mgr` property selects `of_platform_depopulate`, ID_FLOAT marks `is_host=false` and switches toward device, then the code sleeps the IP block and powers off PHYs/clocks. The present `spm-mgr` property selects the mode-0 helper call, which returns without issuing SMC. This NONE path does not call `mtu3_start`; `noise-still-tr` and `force-vbus` are not consulted in this mailbox case. No runtime child, regulator, later role or ACM outcome is inferred. Active source hashes were rechecked; no mismatch/patch. Report: `mtu3-stock-otg-initial-none-fdt-flags-image-source-review-20261214.md`.

The address index now includes this chain and has 482 functions / 1508 unique artifacts; independent path/size/SHA validation passed with zero errors and the factory Image hash matches. The checklist header tally was corrected to 40 total / 30 bounded-closed / 8 Partial / 2 historical/non-gating; row 66 remains Partial. Next select a still-open static branch from row 66 (the inlined OF child allocation/supplier/resource path is explicitly listed) or row 42, saved evidence first. Static only; no build/test/config/device/boot/flash.

## Save point before reboot — MTU3 OF child creation (2026-12-14, latest)

Continued row 66 through factory `ssusb_host_init()` → `of_platform_populate()` → direct xHCI child path. Authenticated merged FDT identifies `/usb0@11201000/xhci0@11200000` as enabled `mediatek,mtk-xhci`, MEM `0x11200000/0x1000`, IRQ `<0 0x81 4>`, and clock spec `<0x45 0x33>`. Factory `of_platform_bus_create()` passes it to `of_platform_device_create_pdata()`; `matches=NULL` prevents descendant recursion. Per-child creation errors are ignored by `of_platform_populate()`, which returns 0 for this non-NULL root, so those errors do not propagate through this wrapper into MTU3 host-init. This does not prove device registration, supplier readiness, xHCI probe, or runtime defer outcome. Active source matches; no patch. Report: `mtu3-host-of-platform-xhci-child-create-image-source-review-20261214.md`.

Checklist row 66 remains Partial; tally is 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Refreshed address index: 482 functions / 1509 unique artifacts; independent artifact path/size/SHA validation found zero errors, and factory Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35` verifies. The new report is indexed against `of_platform_bus_create`, `of_platform_device_create_pdata`, `of_platform_populate`, and `ssusb_host_init`. On resume, read this save point and checklist, then select the next bounded factory-Image-backed open edge (row 66 or 42) and reuse indexed exports first. Static only: no build, test, config generation, device access, boot, or flash. Preserve active-tree edits; do not stage/commit/reset/revert.

## Latest save point — xHCI child fw_devlink supplier (2026-12-14)

Applied the retained complete factory `of_link_to_suppliers()` evidence to the authenticated xHCI child clock edge. `/usb0@11201000/xhci0@11200000` has `sys_ck=<0x45 0x33>`; phandle `0x45` is `/syscon@10001000` (IFRAO), and ID 51 is `ifrao_ssusb_xhci`. The own-node `clocks` property creates a normal supplier link (flags 0). Static defer stages are now distinguished: OF population wait if the supplier device is not created; device-link gate if it exists but is unbound; then, only after xHCI callback entry, mandatory CCF `devm_clk_get(sys_ck)` can defer on missing clock provider, while an in-range NULL slot can return NULL. None of these runtime states is inferred. Active sources match; no source patch. Report: `xhci-child-fwdevlink-clock-supplier-image-source-review-20261214.md`.

Updated row 66 addendum and the factory address index, now 482 functions / 1510 unique artifacts. Independent artifact existence/size/SHA check: zero errors; factory Image hash verified. Row 66 stays Partial; tally 40 / 30 / 8 / 2. Next continue the remaining statically verifiable supplier/provider branch from checklist/index, saved Image evidence first. Static only; no build/test/config/device/boot/flash. Preserve all tree changes.

## Latest save point — IFRAO ID 51 gate constructor (2026-12-14)

Continued the xHCI `sys_ck` supplier path through factory `mtk_clk_register_gate()` at `0xffffff80086c000c`. Reused its complete raw body in `clock-evidence/clock-code.s` and exact KALLSYMS identity; standalone pseudocode/xrefs were absent, but were not needed for this straight-line allocation/init/return comparison. The Image allocates 0x40 bytes, initializes the optional parent and flags (`flags | 0x1004`), stores gate fields through `pwr_regmap@+0x38`, calls `clk_register(NULL, &cg->hw)`, frees on ERR_PTR and returns the result. Active `clk-gate.c:298–339` matches; no patch. The reviewed IFRAO loop continues after per-gate errors, so failure for ID 51 can leave an in-range NULL slot; this is only a possible static branch, not runtime attribution. Report: `mtk-clk-register-gate-image-source-review-20261214.md`.

Address index refreshed: 483 functions / 1512 artifacts, independently validated with zero missing/size/hash errors; factory Image SHA verified. Checklist row 66 remains Partial; tally 40 / 30 / 8 / 2. Next select another bounded open branch from current checklist; row 42 still has provider/helper and inner parent/rate work. Static only; no build/test/config/device/boot/flash. Preserve all tree edits.

## Latest save point — xHCI OF child registration unwind (2026-12-14)

Compared the full saved raw `of_platform_device_create_pdata()` body at VA `0xffffff8008e72bb8` with active `drivers/of/platform.c:173–206` (SHA-256 `78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`). Unavailable/already-populated gates preserve their existing flag state; allocation failure clears the newly set `OF_POPULATED`; `of_device_add()` failure calls `platform_device_put()`, clears the flag and returns NULL; success leaves the flag set. This matches the Image. Joined with the existing populate wrapper result, child registration failure does not propagate through `of_platform_populate()` to `ssusb_host_init()`. Runtime error/retry is not inferred. Report: `of-platform-device-create-add-failure-image-source-review-20261214.md`. No patch.

Checklist row 66 remains Partial; tally 40 / 30 / 8 / 2. Address index: 483 functions / 1513 artifacts; independent artifact path/size/SHA check reports zero errors and Image SHA is verified. Next continue another statically checkable open provider/probe edge from current checklist and index. Static only; no build/test/config/device/boot/flash; preserve tree edits.

## Registration failure versus deferred-probe retry — clarification (2026-12-14)

Joined the OF child registration-error branch with the exact `device_add()` supplier gate. If `of_device_add()` returns an error, `of_platform_device_create_pdata()` puts the platform device, clears `OF_POPULATED`, and returns NULL; `device_add()` exits before its final `bus_probe_device()` dispatch. That failed registration does not produce a registered device for driver-core deferred-probe retry. The cleared flag permits a later explicit population call, but no such retry is claimed. If registration succeeds and fw_devlink defers during bus probe, the device stays registered and `fw_devlink_resume()` can redispatch it. This separates OF creation failure from supplier defer statically; neither runtime branch is attributed. Report addendum: `of-platform-device-create-add-failure-image-source-review-20261214.md`.

Index remains 483 functions / 1513 artifacts; independent path/size/SHA check passed with zero errors and Image hash verified. Row 66 remains Partial, tally 40 / 30 / 8 / 2. Continue from current checklist; static only, no build/test/config/device/boot/flash.

## Latest save point — xHCI `sys_ck` CCF parent tree (2026-12-14)

Mapped the authenticated xHCI `sys_ck=<0x45 0x33>` request through the factory Image clock tables: IFRAO ID 51 `ifrao_ssusb_xhci` → TOP factor ID 100 `fssusb_xhci_ck` → TOP mux ID 155 `ssusb_xhci_sel`. The mux offers four parents (`tck_26m_mx9_ck`, `univpll_d5_d4`, `univpll_d6_d4`, `univpll_d5_d2`) and selects via CLK_CFG_9 bits [9:8]; its gate/update bits and source table are documented. Active `clk-mt6877.c` entries and provider registration order match the retained factory table; CCF orphan reparenting handles factor-before-mux registration. Actual mux value, provider probe, ID 51 slot and gate state remain unknown. No source patch. Report: `xhci-sys-ck-parent-chain-image-source-review-20261214.md`.

Index now 483 functions / 1514 artifacts; independent artifact path/size/SHA check reports zero errors, factory Image hash verified. Row 66 Partial; checklist tally 40 / 30 / 8 / 2. Next continue another statically checkable open provider/startup branch from checklist/index. Static only; no build/test/config/device/boot/flash; preserve tree edits.

## xHCI TOP mux callback applied to the factory descriptor (2026-12-14)

Reused the retained factory `mtk_clk_mux_get_parent()` export at `0xffffff80086c0790` and applied it to TOP ID 155: `(CLK_CFG_9 >> 8) & 3`, with four parents, so all physical 2-bit encodings map to valid parent indices. The selected gated ops report enabled when gate bit 15 is clear and enable it by writing `BIT(15)` to clear register `0xa8`, without changing the selector. Parent selection is a separate callback; scoped USB/xHCI startup has no `clk_set_parent()` call. Active `clk-mux.c`, `clk-mux.h`, and `clk-mt6877.c` hashes match the prior mux review. Live selector/gate values remain unknown; no patch. Updated report: `xhci-sys-ck-parent-chain-image-source-review-20261214.md`.

Index stays 483 functions / 1514 artifacts, with zero path/size/SHA errors and factory hash verified. Row 66 Partial; checklist 40 / 30 / 8 / 2. Continue next statically checkable open supplier/startup branch. No build/test/config/device/boot/flash; preserve tree edits.

## xHCI `sys_ck` enable recursion composition (2026-12-14)

Joined the Image-backed xHCI helper order (`ref_clk` then `sys_clk`) to the static CCF parent tree. On the first enabled reference, the TOP mux parent callback precedes the IFRAO ID 51 gate callback; if either core is already enabled, CCF increments its reference count and skips that hardware callback. If the IFRAO gate callback fails, CCF rolls back any parent it enabled on this attempt; the xHCI helper then unprepares sys and unwinds ref. This is branch composition only, not a claim about runtime counters or callbacks. Added to `xhci-sys-ck-parent-chain-image-source-review-20261214.md` and checklist. Index remains 483 functions / 1514 artifacts; independent artifact verification has zero errors and Image SHA verified. Row 66 Partial; checklist 40 / 30 / 8 / 2. Continue next statically checkable open provider/startup branch. No build/test/config/device/boot/flash; preserve tree edits.

## Reboot checkpoint — 2026-12-14

The immediately preceding xHCI sys_ck enable-recursion review is the latest completed item. It joins the factory clock table (IFRAO ID 51 → TOP factor ID 100 → TOP mux ID 155), retained mux callbacks, and the already reviewed CCF parent-first enable/error-unwind path. This is static branch composition; no live selector, provider/slot state, enable count, or callback execution is claimed. No source patch was made in this slice.

Current saved evidence: factory Image SHA-256 d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35, address index 483 functions / 1514 artifacts with independent path/size/SHA check clean; checklist 40 items: 30 bounded-closed, 8 Partial, 2 historical or non-gating. Row 66 (USB startup/provider closure) remains Partial. The profile report is xhci-sys-ck-parent-chain-image-source-review-20261214.md; the checklist is boot-critical-source-closure-checklist-20261211.md.

Next: inspect saved exports and the checklist for another concrete, Image-backed provider/startup branch that can be compared to active source. For the first MTU3 defer attribution specifically, the required factory provider population/bind and CCF provider-list / ID 51 slot state is still unavailable; do not infer it from attempt #103 or pstore. Continue static audit only: no build, test, config generation, device access, boot, or flash. Preserve all existing worktree edits; do not stage, commit, reset, clean, or revert.

## Latest continuation — xHCI helper reviews (2026-12-14)

After the TRB self-check review, compared factory
`xhci_create_rhub_port_array` (`0xffffff8008cbcbe8`) with active
`xhci-mem.c:2492–2519` and slab macros. Its zeroed count*8 array allocation,
hub/duplicate filtering, sequential numbering and pointer stores match. The
Image's `__kmalloc` is consistent with the non-NUMA macro path, but the
available candidate configs are not authenticated as the exact factory
config. Report: `xhci-create-rhub-port-array-image-source-review-20261214.md`.

Then compared factory `xhci_ext_cap_init` (`0xffffff8008cbcc98`) with active
`xhci-ext-caps.c:19–89`, the inline capability walker, and
`devm_add_action_or_reset()`. Intel vendor-capability gate, role-switch quirk,
resource range, pdev cleanup and list iteration match. Active source calls
this from the PCI xHCI path; the BL8000 FDT node is `mediatek,mtk-xhci`, so
this is not evidence that the helper runs for BL8000 and it does not close
row 66. Its CFI jump-table xref is not a proven runtime caller. Report:
`xhci-ext-cap-init-image-source-review-20261214.md`.

Also compared the inlined `xhci_add_in_port()` duplicate mapping branch in
factory `xhci_mem_init` (`0xffffff8008cbb31c`) with active
`xhci-mem.c:2465–2488`. Empty port entries receive hub/port-cap ownership;
cross-hub duplicates decrement the former hub count once and receive marker
`0xff`, which the already reviewed root-hub array helper skips. The Image and
source agree. Report:
`xhci-port-duplicate-hub-map-image-source-review-20261214.md`.

Finally, checked the final zero-root-hub-port guard in the inlined
`xhci_setup_port_arrays()` path. Factory `xhci_mem_init` warns and jumps to
the shared halt/reset/cleanup/`-ENOMEM` tail when both hub port counts are
zero. Active `xhci_setup_port_arrays()` returns `-ENODEV`, and its caller
normalizes that to the same `-ENOMEM` tail. This compares caller-level flow;
`xhci_mem_cleanup()` internals still have unresolved layout deltas. Report:
`xhci-mem-init-zero-port-failure-image-source-review-20261214.md`.

Also compared the found-protocol-capability count and array setup, inlined in
factory `xhci_mem_init`, with active `xhci_setup_port_arrays()` and
`xhci_find_next_ext_cap()`. The ID-2 walk, count, zeroed `count*4` and
`count*16` arrays, allocation-failure convergence, and early completion when
USB2+USB3 counts reach the hardware maximum match at bounded scope. Exact
factory config, no-cap path, detailed port decoder, and runtime MMIO remain
open. Report:
`xhci-protocol-cap-array-setup-image-source-review-20261214.md`.

Closed the separate no-protocol-capability edge using only the missing
string xref from the saved read-only Ghidra project. Factory logs the exact
source message and branches from `0xffffff8008cbc51c` to the common
halt/reset/cleanup/`-ENOMEM` tail; active helper returns `-ENODEV`, then its
caller reaches that same tail. Report:
`xhci-no-protocol-cap-failure-image-source-review-20261214.md`; focused xref
and Ghidra log are indexed under `xhci_mem_init`. Cleanup internals remain
outside this comparison.

Then compared the inlined `xhci_add_in_port()` decode block against active
`xhci-mem.c:2355–2463`: major/minor revision selection and normalization,
port-offset/count bounds, 16-byte port-cap records, optional PSI zeroed
allocation and failure fallback, PSIV unique-ID counting, USB2 cache and
LPM-bit gates match. A retained KALLSYMS descriptor exists but no standalone
text body. Exact factory NUMA config and runtime capability values remain
unknown. Report: `xhci-port-cap-psi-decode-image-source-review-20261214.md`.

Address index: 488 functions / 1543 unique artifacts; factory Image SHA
verified. Checklist remains 40 / 30 bounded-closed / 8 Partial / 2 historical
or non-gating; row 66 Partial. Next continue the MTU3 host/xHCI probe/provider
path from saved artifacts, static-only, with no build/test/config/device/
boot/flash. Preserve all existing worktree changes.

## Latest continuation — xHCI TRB self-check helper chain (2026-12-14)

Used the saved Ghidra project `bl8000-vendor-4.19-corrected` read-only with
analysis disabled. Added missing factory raw/pseudocode/xrefs for
`xhci_test_trb_in_td` at `0xffffff8008cbcaa0`; batched the two direct callees:
KALLSYMS `trb_in_td` at `0xffffff8008cbdfa8` and
`xhci_trb_virt_to_dma` at `0xffffff8008cbcf24`. The inlined `xhci_mem_init`
self-check has eight simple and eight complex vectors; helper failure
diagnostics/retry, wrapped TD segment membership and virtual-to-DMA conversion
match active `xhci-mem.c` and `xhci-ring.c` at bounded scope. No mismatch and
no source patch. The report and limits are in
`xhci-trb-math-image-source-review-20261214.md`.

Refreshed address index: 486 functions / 1524 unique artifacts, including all
three addresses and split raw/pseudocode/xref facets. Factory Image SHA-256
remains `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Checklist remains 40 / 30 bounded-closed / 8 Partial / 2 historical or
non-gating; row 66 remains Partial. Next select another concrete open,
Image-backed boot/provider edge from the checklist/index. Static only; no
build, test, config generation, device access, boot or flash. Preserve all
worktree edits and do not stage, commit, reset, clean or revert.


## Newest continuation — IRQ dispatch table checked (2026-12-14)

Supersedes earlier next-step text in this file. Completed the factory IRQ
callback-to-xHCI dispatch comparison. `usb_hcd_irq` at
`0xffffff8008c8a690` matches active `drivers/usb/core/hcd.c:2509–2523`;
`xhci_irq` at `0xffffff8008cbe1d4` matches the reviewed status and event-loop
branches in `drivers/usb/host/xhci-ring.c:2741–2817`. The factory callback slot
`0xffffff8009b149c8` contains `xhci_irq.cfi_jt` at `0xffffff8009253264`.

Verified seven unsigned byte offsets at table VA `0xffffff8009b14bbc` (Image
offset `0x1a94bbc`, bytes `00 56 32 4c 4c 4c 5a`) relative to target base
`0xffffff8008cbe4d0`: event types 32–38 map to transfer, command completion,
port status, unknown (types 35–37), and device notification targets. Types
39–47 take the unknown warning path; 48+ take vendor handling with the
type-48 NEC quirk gate. Active `xhci_handle_event()` agrees at
`xhci-ring.c:2630–2698`; no confirmed source mismatch or patch.

Focused report: `xhci-irq-switch-image-source-review-20261214.md`. Saved missing
target blocks are in `xhci-irq-switch-targets-objdump-20261214.s`, explicitly
GNU AArch64 objdump output from the exact Image, not Ghidra. The saved Ghidra
export's computed switch remains unresolved; exact-address REA/Ghidra queries
were submitted but have not returned, so their results are not claimed.

Address index refreshed to 494 functions / 1565 artifact paths. Independent
path/size/SHA validation passed before the final metadata-required flag update;
rerun it after the index refresh. Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Checklist row 66 remains Partial; overall tally unchanged at 40 / 30 bounded
closed / 8 Partial / 2 historical or non-gating. Next inspect the remaining
inlined transfer-event branch in `xhci_irq` from target
`0xffffff8008cbe4d0` against active `handle_tx_event()` (`xhci-ring.c:2260–2622`),
using the saved raw/pseudocode and requesting only missing address facets.
Static only; no build/test/config/device/boot/flash. Preserve all worktree
changes and do not stage/commit/reset/clean/revert.


## Latest continuation — saved Ghidra IRQ facets retrieved (2026-12-14)

Supersedes the preceding IRQ save text. The IRQ dispatch comparison is
complete at bounded static scope. No confirmed source mismatch or kernel patch.
The full report is `xhci-irq-switch-image-source-review-20261214.md`. The
address index is 494 functions / 1567 artifact paths; independent path/size/SHA
validation passed with zero errors and the factory Image hash verified.

Ghidra evidence facets are now explicit: `xhci-irq-ghidra-evidence-20261214.json`
contains `xhci_irq` raw instructions/pseudocode/three incoming refs, but does
not resolve the computed switch. A direct read-only/noanalysis Ghidra 12.2
query of the saved project produced
`xhci-irq-switch-targets-ghidra-window-20261214.txt`; the saved Listing has
only the common unknown/vendor blocks in the queried window and no function or
instruction at the start of the transfer target. The same saved project read
the seven table bytes into `xhci-irq-switch-table-ghidra-data-20261214.txt`.
Undefined transfer, port-status and device-notification target blocks remain
from exact-Image GNU AArch64 `objdump` output
`xhci-irq-switch-targets-objdump-20261214.s`, clearly labeled as such.
`usb_hcd_irq` has a raw bounded Ghidra listing but no saved Function object,
so its pseudocode/xrefs remain missing; the index records this.

REA's Ghidra import on the Image timed out at its 390,000 ms startup limit. The
remediation increased `ghidra.startup_timeout_ms` to 600,000 ms. A subsequent
single-address REA call ended at the client deadline (450s) without Evidence;
`binary_session` reports the session open and cleanup not pending, which does
not prove the timed-out request stopped. No further unchanged REA query was
made; the saved Ghidra 12.2 project provided the needed missing table/window
facets without whole-Image import.

Next: compare the inlined transfer-event target beginning at
`0xffffff8008cbe4d0` against active `handle_tx_event()` in
`drivers/usb/host/xhci-ring.c:2260–2622`, starting with slot/endpoint validation
and the shared error tail. Reuse retained Ghidra/objdump exports and ask only
for a missing address facet. Checklist row 66 remains Partial; tally stays
40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Static only; no
build/test/config/device/boot/flash. Preserve all worktree changes; no
stage/commit/reset/clean/revert.


## Latest reboot save point — xHCI transfer-event continuation (2026-12-14)

Supersedes earlier “Next” instructions in this file: factory `xhci_irq` transfer-event validation/error handling and the `ep_ring == NULL` branch are now compared with active `drivers/usb/host/xhci-ring.c`; no confirmed discrepancy or source patch. Focused reports: `xhci-irq-transfer-validation-image-source-review-20261214.md` and `xhci-irq-ring-null-completion-image-source-review-20261214.md`. Evidence distinguishes saved Ghidra 12.2 Listing/table exports from GNU AArch64 `objdump` used only for undefined Listing gaps. The adjacent 36-entry completion-code jump table at VA `0xffffff8009b14bc4` is still open; do not confuse it with the ring-null masks already reviewed.

Index independently revalidated at 494 functions / 1581 artifact paths: zero missing/size/SHA errors; factory Image SHA-256 verified as `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Checklist remains 40 items / 30 bounded-closed / 8 Partial / 2 historical or non-gating; USB/xHCI row 66 remains Partial. Next: decode and compare the common completion-code dispatch at `0xffffff8009b14bc4` / source `handle_tx_event()` around line 2330, using retained table bytes and target listing first. Record only bounded parity; continue to successful-transfer/TD lookup branches afterward.

Preserve all existing edits and untracked reconstruction files; no stage/commit/reset/clean/revert. Static audit only: no build, test, config generation, device access, boot, or flash. Pstore/#103 runtime observations are not source truth and are not needed to close this static branch.


## Newest continuation — completion switch and TD lookup branches checked (2026-12-14)

This supersedes earlier next-step text. The common 36-entry `handle_tx_event()` completion-code jump table at `0xffffff8009b14bc4` is decoded and compared with active `xhci-ring.c:2329–2459`; all bounded cases/default/vendor-info behavior match. The adjacent TD-list-empty/skip/counter/first-TD/force-stopped-event branches at `2461–2517` also match. Finally, the `!ep_seg` branch at `2519–2545` matches: inline isoch skip sets the ISO frame to zero length / `-EXDEV`, advances through the TD's final TRB, and calls `xhci_td_cleanup` at factory VA `0xffffff8008cc46d4`; the spurious-success guard and `trb_in_td(..., true)` error path returning `-ESHUTDOWN` match. Focused reports: `xhci-irq-completion-code-switch-image-source-review-20261214.md`, `xhci-irq-td-list-empty-skip-stopped-image-source-review-20261214.md`, and `xhci-irq-no-ep-seg-isoc-spurious-error-image-source-review-20261214.md`. Undefined Listing blocks use exact-Image GNU AArch64 objdump; Ghidra provenance is separately identified. No source patch.

Address index regenerated and independently validated: 494 functions / 1597 artifact paths, zero missing/size/SHA errors; factory Image hash matches `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Active `xhci-ring.c` hash remains `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`. Checklist remains 40 items / 30 bounded-closed / 8 Partial / 2 historical/non-gating; USB/xHCI row 66 remains Partial. Next inspect the remaining successful/non-null-segment transfer path from source line 2546 onward, beginning with `last_td_was_short`, clearing `ep->skip`, selecting the event TRB and handling No-op TRBs. Later transfer completion/URB handlers remain open.

Static only: no build, test, config generation, device access, boot or flash. Preserve all modified/untracked source files; no stage/commit/reset/clean/revert. Pstore/#103 execution is not source authority and is not required for this static branch.


## Newest continuation — transfer event through endpoint-type selection (2026-12-14)

Supersedes earlier next-step text. The common completion-code switch (`xhci-ring.c:2329–2459`), TD-list/skip/first-TD and stopped-event branches (`2461–2517`), missing-`ep_seg` isoch/spurious/error handling (`2519–2545`), No-op TRB hard-reset guard/action (`2546–2579`), and endpoint-type dispatch (`2582–2589`) have all been bounded-compared to the active tree. No confirmed source discrepancy or patch. Focused reports are `xhci-irq-completion-code-switch-image-source-review-20261214.md`, `xhci-irq-td-list-empty-skip-stopped-image-source-review-20261214.md`, `xhci-irq-no-ep-seg-isoc-spurious-error-image-source-review-20261214.md`, `xhci-irq-noop-hard-reset-image-source-review-20261214.md`, and `xhci-irq-endpoint-type-dispatch-image-source-review-20261214.md`. For undefined blocks the report distinguishes exact-Image GNU AArch64 objdump from saved-project Ghidra Listing; helper symbols are cross-checked against factory KALLSYMS.

Address index regenerated and independently revalidated: 494 functions / 1602 artifact paths, zero missing/size/SHA errors. Factory Image SHA-256 is verified as `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; active `xhci-ring.c` SHA-256 remains `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`. Checklist remains 40 items / 30 bounded-closed / 8 Partial / 2 historical/non-gating; USB/xHCI row 66 remains Partial. Next: compare the selected control, isochronous, and bulk/interrupt handler bodies and their inner completion tables, starting with the bounded entry branch targets retained at `0xffffff8008cbfb9c`, the isoch fallthrough after `0xffffff8008cbfac8`, and bulk/intr `0xffffff8008cbfc40`.

Static only: no build, test, config generation, device access, boot, or flash. Preserve the active tree's modified and untracked files; no stage/commit/reset/clean/revert. Runtime pstore/#103 attribution is separate and not a requirement for this static branch.


## Latest continuation — bulk/interrupt transfer completion handler (2026-12-14)

Factory `xhci_irq` bulk/intr arm at `0xffffff8008cbfc40` has been compared with active `process_bulk_intr_td()` (`xhci-ring.c:2196–2252`). The 28-byte table at `0xffffff8009b14c0c` routes codes 1/13/27/28 to success, short-packet, stopped-length-invalid, and stopped-short-packet arms; remaining codes use the default length path. The byte-count walk, no-op/link exclusions, `remaining > requested` guard, and `finish_td()` tail call match source. No source discrepancy or patch. Report: `xhci-bulk-intr-transfer-processing-image-source-review-20261214.md`; retained artifacts include the Ghidra read-only table bytes/reference results and exact-Image LLVM disassembly. Ghidra Listing had no instruction objects in the target range and its outer pseudocode does not render this computed arm; table-start ReferenceManager has no edges, which does not rule out a computed reference. The arm is therefore compared from exact Image bytes.

Index: 494 functions / 1607 artifacts; missing/size/SHA validation pending this save update. Factory Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; active `xhci-ring.c` SHA-256 `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`. Checklist remains 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating; row 66 Partial. Next: compare the control branch at `0xffffff8008cbfb9c` and isoch branch after `0xffffff8008cbfac8`, then continue the shared `finish_td()` cleanup body starting from factory target `0xffffff8008cc4840`; retain exact-image provenance and bounded conclusions. Static only; no build/test/config/device/boot/flash; preserve tree edits, no stage/commit/reset/clean/revert.


## Latest continuation — control-transfer handler (2026-12-14)

Factory control handler beginning at `0xffffff8008cbfb9c` and its 36-entry completion table at `0xffffff8009b14c66` were compared against active `process_ctrl_td()` (`xhci-ring.c:1979–2076`). The nested stopped-event table at `0xffffff8009b14cae` maps TRB types 1–4 to NORMAL/DATA length, SETUP zero, and STATUS requested length. Success, short packet, stall/manual halted-error, stopped/stopped-short, invalid-length and control-stage length paths match at bounded scope. No mismatch or source patch. Report: `xhci-control-transfer-processing-image-source-review-20261214.md`; exact-image LLVM disassembly, read-only Ghidra table bytes/reference results, and empty Listing window are retained. Ghidra xref lists at computed table starts are empty and not a complete indirect xref inventory.

Index independently validated after regeneration: 494 functions / 1612 artifacts, zero missing/size/SHA errors; factory Image hash `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; active `xhci-ring.c` hash `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`. Checklist remains 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating; USB/xHCI row 66 Partial. Next: review the isoch arm starting just after `0xffffff8008cbfac8`, including its `0xffffff8009b14c28` completion table, then compare the shared `finish_td()` body at `0xffffff8008cc4840`. Static only; no build/test/config/device/boot/flash; preserve tree edits, no stage/commit/reset/clean/revert.


## Latest continuation — isochronous transfer completion handler (2026-12-14)

Factory `xhci_irq` isoch arm reached from `0xffffff8008cbfac8`, including its 31-entry completion table at `0xffffff8009b14c28`, was compared with active `process_isoc_td()` (`xhci-ring.c:2081–2163`). The success-with-residue quirk, short-packet sum, status classes, USB transaction-error early return, stopped cases, frame length and URB accumulation match at bounded scope. No mismatch/source patch. Report: `xhci-isoc-transfer-processing-image-source-review-20261214.md`; exact-image raw disassembly and saved-project Ghidra table evidence are linked there. Computed xrefs are incomplete; Ghidra has no rendered inner handler pseudocode.

Index independently validated after regeneration: 494 functions / 1614 artifacts, zero missing/size/SHA errors; factory Image hash `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; active `xhci-ring.c` hash `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`. Checklist remains 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating; USB/xHCI row 66 Partial. Next: compare common factory helper `finish_td` at `0xffffff8008cc4840` against active `xhci-ring.c:1914–1958`, then continue other open row-66 USB paths. Static only; no build/test/config/device/boot/flash; preserve tree edits, no stage/commit/reset/clean/revert.


**2026-12-14 xHCI common `finish_td` checkpoint (row 66 remains Partial):** Factory KALLSYMS `finish_td` at `0xffffff8008cc4840` was compared with active `xhci-ring.c:1914–1958`, including cleanup call to `xhci_td_cleanup` at `0xffffff8008cc46d4`. The saved Ghidra export covers 125 instructions and pseudocode; exact-image direct call path and function-pointer table context were checked. Completion-code early returns (26/27/28), halt/reset cleanup cases, dequeue advancement and final TD cleanup match the active source in the bounded paths reviewed. One DATA pointer to the function is recorded, but table consumer/role is unknown. Ghidra models the function return as void while source declares int; checked direct callers ignore the return, so ABI return equivalence is not asserted. No discrepancy/source patch. Report: `xhci-finish-td-image-source-review-20261214.md`.

Index regenerated and independently revalidated: **495 functions / 1622 unique artifact paths**, zero missing/size/SHA errors. Corrected the `finish_td` seed path for its JSON export; data-table evidence now reports present, xrefs partial. Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; active `xhci-ring.c` SHA-256: `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`. Checklist count remains 40 / 30 bounded-closed / 8 Partial / 2 historical or non-gating; USB/xHCI row 66 remains Partial. Next: resume the wider row-66 USB audit from the saved checklist, focusing on the nearest provider/defer/retry edge with sufficient factory evidence; if that edge lacks final LK FDT/provider inventory, record the precise missing artifact and take the next verifiable branch. Static audit only; no build/config/test/device/boot/flash.


**2026-12-14 MTU3 PHY provider/deferred-retry chain (row 66 remains Partial):** Joined the already-retained exact-Image and Ghidra evidence into one bounded source chain: `mtu3_probe` VA `0xffffff8008ca2b8c` requests PHY index 0 at `0xffffff8008ca2e44` as `(dev,node,0)`; factory FDT phandle `0xcb`, argument 3 resolves to the enabled USB2 direct child of the enabled T-PHY provider; `devm_of_phy_get_by_index` (`0xffffff8008685058`) → `_of_phy_get` (`0xffffff8008684998`) preserves distinct parse/disabled/translator errors versus no-provider/provider-owner defer; T-PHY probe (`0xffffff8008685780`) registers `mtk_phy_xlate` at its successful tail through managed/core provider registration; callback-level `-EPROBE_DEFER` releases devres in `really_probe` (`0xffffff8008885f80`), and successful bind trigger (`driver_bound`, `0xffffff8008885c00`) schedules worker retry (`deferred_probe_work_func`, `0xffffff80088870a0`) via `bus_probe_device()`. OF `fw_devlink_resume()` pre-callback redispatch remains a distinct path. Active source locations, exact factory/FDT identities, branch limits, and retained exports are in `analysis/vendor-artifacts/bl8000/early-boot/mtu3-phy-provider-defer-retry-chain-image-source-review-20261214.md`. No Image/source mismatch or patch. Exact #103 final LK FDT/provider-list/first numeric errno are missing historical runtime evidence and are not gates for this source comparison.

Address index regenerated and independently revalidated: **496 functions / 1624 unique artifact paths**, zero missing/size/SHA errors; factory Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Checklist remains 40 segments / 30 bounded-closed / 8 Partial / 2 historical/non-gating; row 66 remains Partial for broader boot-critical USB closure. Next: continue from the primary checklist's remaining Partial source rows, starting with the still-open MTU3/USB path after this PHY subchain; use the address index and current reports to identify a specific not-yet-compared factory branch before exporting anything. Static audit only; no build/test/config/device/boot/flash; preserve tree edits and do not stage/commit/reset/clean/revert.
## Reboot checkpoint — CCF prepare continuation (2026-12-14)

Latest save point. Next inspect checklist row 42 (MT6877 USB clock suppliers), specifically the remaining factory `clk_core_prepare()` branch. Reuse `clk-core-prepare-unprepare-stock-disassembly-20261202.s` (VA `0xffffff80086b6bdc`) plus `clk-core-prepare-vdd-unwind-image-source-review-20261214.md` and `clk-core-prepare-vdd-unwind-image-instructions-20261214.s`. The VDD-vote failure/unwind already matches active `drivers/clk/clk.c:924–950`; it is not evidence that a selected USB provider callback ran.

Unreviewed slice: inline rate-level lookup, optional `core->ops->prepare(hw)` and callback-error cleanup, successful prepare-count increment, and `CLK_SET_RATE_GATE`/`clk_core_rate_protect()`. Verify helper names in factory KALLSYMS and source lines against the active tree, hash current `clk.c`, then write a bounded profile report. No new Ghidra export unless the retained raw listing is insufficient. No mismatch means no patch. Row 42 remains Partial; checklist 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Factory Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`. Static only; no build/test/config/device/boot/flash; preserve tree edits, no stage/commit/reset/clean/revert.
## Latest continuation — CCF speculative VDD failure rollback (2026-12-14)

This supersedes the earlier unfinished CCF checkpoint. The `clk_core_prepare()` rate-level lookup, provider prepare callback/error unwind, count increment and `CLK_SET_RATE_GATE` path now have bounded Image/source parity. Its helper target at `0xffffff80086b0d84` was read from the saved BL8000 project using Ghidra 12.2 `-readOnly -noanalysis`; body matches active `clk_core_rate_protect()` at `clk.c:783–795`. Focused output: `clk-core-rate-protect-ghidra-readonly-20261214.txt`, SHA-256 `c5be12dc9dbf78d159a803d064271624f06aa169496c76b35188c9e8878563b9`.

The next rate-tree failure branch also has bounded Image/source review: failed VDD update rolls back the tentative counter; nonzero subtree result propagates as a NULL rate-tree result; `clk_core_set_rate_nolock()` returns its outer `-EINVAL` and, only at nesting depth zero, unvotes speculative levels, resets pending-to-committed fields and clears the transaction list. Replacing an old pending vote also restores its count when `clk_update_vdd()` fails. Report: `clk-speculative-vdd-subtree-failure-cleanup-image-source-review-20261214.md`. No mismatch/patch; no runtime USB claim.

Checklist row 42 remains Partial. Index is **500 functions / 1634 artifacts** and independently has zero existence/size/SHA errors; factory Image hash is verified as `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`; active `clk.c` hash is `a0ad9404dd6fcd1a3639f0f29bc3cd2f1b703ac1c3b65916b59961524f7d0c75`. Overall tally 40 / 30 / 8 / 2. Next choose a concrete remaining MTU3/xHCI boot branch from the current checklist/index. Static only; no build/test/config/device/boot/flash; preserve tree edits, no stage/commit/reset/clean/revert.

## Latest continuation — IFRAO ID 36 registration error (2026-12-14)

Batch-exported the exact factory bodies `mtk_alloc_clk_data` (`0xffffff80086be590`), `mtk_clk_register_gates` (`0xffffff80086be86c`), and `mtk_clk_register_gate` (`0xffffff80086c000c`) from the saved Ghidra project using `-readOnly -noanalysis`, including raw instructions, pseudocode and direct recorded xrefs. Active helper bodies match. This corrects the prior NULL-slot implication for the selected IFRAO table: ID 36 starts as `ERR_PTR(-ENOENT)` and remains so after that gate's constructor failure; the gate loop logs/continues and returns zero, allowing the provider probe's already reviewed provider-add path to proceed. A registered IFRAO provider with that failed ID therefore propagates `-ENOENT`; absence of a matching OF provider is the separate `-EPROBE_DEFER` path. Generic CCF's NULL-slot behavior remains possible for other providers but is not assigned to this IFRAO construction path. Report: `mt6877-ifrao-gate-onecell-slot-error-image-source-review-20261214.md`; the previous IFRAO/consumer reports and checklist now carry the correction. No source patch.

Index regenerated and independently validated: **502 functions / 1637 artifacts**, zero missing/size/SHA errors and zero duplicate function keys; factory Image SHA-256 verified as `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`. Checklist remains 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating; rows 42 and 66 remain Partial. Next select another not-yet-compared, factory-backed boot-critical edge from the current checklist/index. Static only; no build/test/config/device/boot/flash; preserve all source edits, no stage/commit/reset/clean/revert.
# Savepoint before reboot — 2026-12-14

After the IFRAO ID 36 gate-slot clarification, completed a read-only Ghidra
export of factory `__of_add_property_sysfs()` at
`0xffffff8008e75d90` (factory Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`). The
factory pseudocode/listing and xrefs are saved in
`of-add-property-sysfs-helper-ghidra-readonly-20261214.txt` and
`of-add-property-sysfs-helper-xrefs-ghidra-readonly-20261214.txt`; factory
KALLSYMS identity is in `of-add-property-targets-kallsyms-20261214.txt`.
Focused checkpoint: `of-add-property-sysfs-helper-image-source-review-20261214.md`.
Next: inspect active `drivers/of/kobj.c:63+` and compare every branch and
attribute field to the factory helper. Then append row 66 checklist evidence,
add the function to `image-export-index-seeds.json`, regenerate and validate
the index. No source change/index update has been made for this helper yet.

Current checklist tally remains 40 / 30 bounded-closed / 8 Partial / 2
historical or non-gating; rows 42 and 66 remain Partial. No build, test,
configuration, device, boot, or flash actions. Preserve all existing changes.

# Latest continuation before reboot — 2026-12-14

Completed the bounded static comparison of factory `__of_add_property_sysfs`
(`0xffffff8008e75d90`) against active `drivers/of/kobj.c:14–17,63–89`.
Factory `strncmp("security-", 9)`, `of_kset`/attached-state gates, `safe_name`,
secure/nonsecure mode and size, `of_node_property_read` callback,
`sysfs_create_bin_file`, and WARN-plus-return-rc flow match in the checked
paths. The saved Ghidra body stops on `BRK #0x800`; exact Image bytes just
after it branch to the shared epilogue. Warning-table/runtime behavior is
outside scope. Report: `of-add-property-sysfs-helper-image-source-review-20261214.md`;
target map, post-BRK bytes, function export and xrefs are adjacent. No source
patch.

Address index regenerated and independently rechecked: 503 functions / 1643
artifacts, zero missing/size/SHA errors, zero duplicate function keys; factory
Image SHA-256 unchanged. Row 66 remains Partial; overall checklist 40 / 30 / 8
/ 2. Next select another open factory-backed boot path from the primary
checklist and index. Static only; no build/test/config/device/boot/flash.

# Latest continuation before reboot — 2026-12-14

Audited factory `safe_name()` at `0xffffff8008e75e7c` after closing the
adjacent `__of_add_property_sysfs` comparison. Saved-project Ghidra 12.2
read-only/no-analysis output includes raw instructions, pseudocode and entry
refs. It matches active `drivers/of/kobj.c:40–60` plus sysfs/kernfs wrappers.
The exact loop boundary is recorded: 16 lookups (base through `#15`), with
potentially untested `#16` returned after all collide. Report:
`of-safe-name-image-source-review-20261214.md`. No source patch.

REA exact-address requests again hit a 450-second client timeout without
Evidence; they were not treated as completed. The local saved-project export
completed and supplied the evidence instead. Address index independently
validated at **504 functions / 1647 artifacts**, no missing/size/SHA errors,
no duplicate keys; factory Image hash verified. Checklist remains 40 / 30 /
8 / 2, rows 42 and 66 Partial. Next select another open factory-backed
boot-critical branch from checklist/index. Static only; no build/test/config/
device/boot/flash.

# Latest continuation before reboot — 2026-12-14

Audited factory `sysfs_create_bin_file()` at `0xffffff80084b2340` after the
MTU3 property helper and `safe_name()` comparisons. A local saved-project
Ghidra 12.2 read-only/no-analysis export includes raw instructions, pseudocode
and xrefs; same-Image KALLSYMS resolves its call targets and five ops tables.
It matches active `fs/sysfs/file.c:247–323,531–547` and
`lib/kobject.c:48–57` for BUG input guards, kobject ownership, ops selection,
mode/uid/gid/size/namespace/key arguments, `__kernfs_create_file`, success and
`-EEXIST` warning/error return. Report:
`sysfs-create-bin-file-image-source-review-20261214.md`. No code patch.

Index: 505 functions / 1652 artifacts; independently validated, no missing,
size/SHA or duplicate-key errors, factory Image hash verified. Checklist 40 /
30 / 8 / 2; rows 42 and 66 Partial. Next select another open boot-critical
source branch from the current checklist/index. Static only; no
build/test/config/device/boot/flash.

## Latest continuation before reboot — 2026-12-14

Compared the retained factory `of_add_property()` at `0xffffff8008e71754`
with active `drivers/of/base.c:1730–1770`. Mutex/spinlock order, list walk and
duplicate-name error, append path, nested sysfs-helper call and ignored return
match. The no-op dynamic-property notify path is consistent with the archived
config, whose provenance remains supporting rather than binding evidence.
Report: `of-add-property-image-source-review-20261214.md`. No patch. Together
with the separate `__of_add_property_sysfs`, `safe_name`, and
`sysfs_create_bin_file` comparisons, this closes the gadget-ready property
creation chain at bounded static scope. It does not establish runtime branch
execution or successful registration.

Index: 506 functions / 1656 artifacts, independently validated with zero
missing/size/SHA errors and duplicate keys; factory Image hash verified.
Checklist remains 40 / 30 / 8 / 2; row 66 remains Partial for broader USB and
provider closure. Next select another open factory-backed branch from the
checklist/index. Static only; no build/test/config/device/boot/flash.

