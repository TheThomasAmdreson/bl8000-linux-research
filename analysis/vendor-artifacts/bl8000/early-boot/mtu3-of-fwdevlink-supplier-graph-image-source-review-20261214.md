# MTU3 OF fw_devlink supplier graph — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Authenticated base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.  
Active source: `drivers/of/property.c`, SHA-256 `55d057785cf4abd1e582555b398563ecbe46c79cd3b39497d712b6d5f550e2fd`.

## Evidence facets

No new Ghidra operation was needed. The saved export for
`of_link_to_suppliers()` at `0xffffff8008e74e84` contains the exact raw
listing, pseudocode and ReferenceManager xrefs:

- `of-link-to-suppliers-stock-disassembly-20261201.s`
- `of-link-to-suppliers-ghidra-evidence-20261213.c`, SHA-256
  `81735b9e704ae0b5b4f4b101e3f38487b5953c71ac39e7380ff781a9ec4533c3`
- `of-link-to-suppliers-ghidra-evidence-20261213-xrefs.tsv`, SHA-256
  `273dee5dfa2d5e98d3a1eae3a4a5cb31c686342ce046e8a5ff3717c6625f6df2`
- `of-supplier-binding-cfi-table-image-bytes-20261212.hex`, SHA-256
  `b0646451b6b04d8600a70bdee2b766c9ffebac7f8ef2286ba995ccf88328dbc2`

The table, parser callback order and main control flow are compared in
`of-supplier-links-main-cfg-image-source-review-20261212.md`; standard
`parse_clocks` and `parse_phys` wrappers and the common phandle iterator are
covered in `android-sync-state-driver-core-source-gap-20261201.md`. This
review applies those already checked branches to the authenticated MTU3 FDT.

## Factory consumer properties and supplier nodes

The decoded factory node `/usb0@11201000` is in
`factory-stock-merged-fdt-dtc-20261213.dts` (DTC decode SHA-256
`46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`). Its
direct recognized supplier properties are:

- `clocks = <0x45 0x24 0x7a 0x0c 0x45 0x2d 0x45 0x33>` with names
  `sys_ck`, `ref_ck`, `dma_ck`, `host_ck`. These resolve statically to the
  `infracfg_ao_clk` node (phandle `0x45`) and `apmixedsys_clk` node
  (phandle `0x7a`). The repeated `0x45` tuples refer to the same supplier
  node.
- `phys = <0xcb 3 0xd0 4>`. Phandles `0xcb` and `0xd0` name the enabled USB2
  and USB3 PHY child nodes; `of_link_to_phandle()` walks upward to their
  compatible supplier device, `/usb-phy0@11e40000` (phandle `0x1d5`,
  `mediatek,generic-tphy-v2`).

The node has no `*-supply`, `iommus`, or `extcon` property. It has an
`interrupts` property but no local `interrupt-parent`; the generic supplier
parser does not create an IRQ-domain dependency from `interrupts`. Its
`interrupt-parent` is inherited from the tree. The child xHCI node is also
visited recursively; child-derived links use `DL_FLAG_SYNC_STATE_ONLY` as
shown by the Image comparison. These static inputs do not establish which
supplier devices existed or were bound at runtime.

## Image control flow joined to the selected FDT

Factory `of_fwnode_add_links()` defaults enabled in Image data and, for an OF
fwnode, calls `of_link_to_suppliers()`. The latter walks each node property,
tries the 22-entry Image callback table, continues over every supplier index,
then recurses through available children. For this consumer, `parse_clocks`
and `parse_phys` recognize the two direct phandle-list properties above. The
Image resolves each supplier phandle to the first available compatible
ancestor before attempting `device_link_add()`; links for the consumer's own
node use flags 0.

When a supplier node has no device and is not yet marked populated, the
inlined phandle path yields `-EAGAIN`. The property aggregation converts a
nonzero property result to `-ENODEV`, while continuing later properties and
children. `device_link_add_missing_supplier_links()` retains the device on
its supplier-wait list for `-ENODEV`; after population the Image retries link
discovery and then dispatches the device probe path. The exact
`device_link_add()` flags/readiness branches and the fw_devlink resume order
are separately compared to active source in
`device-link-add-flag-validation-image-source-review-20261212.md`,
`device-link-add-existing-new-links-image-source-review-20261212.md`,
`device-link-add-missing-suppliers-image-source-review-20261212.md`, and
`fw-devlink-resume-image-source-review-20261213.md`.

This population-time supplier gate precedes the driver's resource requests.
Only after `mtu3_probe()` is entered do its `vusb33`, `sys_ck`, optional clock,
and PHY lookups run in their separately reviewed order. An absent `vusb33`
property does not produce an OF fw_devlink edge; its later regulator lookup
is a different path. Likewise, a PHY `-EPROBE_DEFER` from the driver callback
is distinct from a supplier-wait defer before the callback.

## Result and limits

The saved Image exports, active parser/link source and authenticated factory
FDT agree on the MTU3 supplier-graph construction at bounded semantic scope.
No kernel source discrepancy or patch was found. This adds a static map from
MTU3's `clocks` and `phys` phandles to their supplier nodes and clarifies the
two defer layers; it does not determine the first runtime provider failure.

The final LK FDT and supplier-list/device-binding state at an individual first
probe are not established by this base+DTBO input. Those facts would be needed
to attribute a historical attempt, but are not required for this Image/source
comparison. No #103 pstore/runtime result was used. No build, test, config
generation, device access, boot, or flash was performed.
