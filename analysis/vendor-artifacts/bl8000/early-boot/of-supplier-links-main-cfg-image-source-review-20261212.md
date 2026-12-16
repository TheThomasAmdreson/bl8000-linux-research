# OF supplier-link parser and retry aggregation — Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS symbol/address: `of_link_to_suppliers`, VA `0xffffff8008e74e84` (Image offset `0xdf4e84`).  
Active source: `drivers/of/property.c`, SHA-256 `55d057785cf4abd1e582555b398563ecbe46c79cd3b39497d712b6d5f550e2fd`.

## Evidence used

Reused the complete bounded raw listing `of-link-to-suppliers-stock-disassembly-20261201.s`, SHA-256 `920ad2a97e02aa6bf87b4269a29e34f3218271cb0ef973112654f33f17e43a44`, the wrapper listing `of-fwnode-add-links-stock-disassembly-20261201.s`, and the detailed address/argument/branch ledger in `android-sync-state-driver-core-source-gap-20261201.md`. The saved pseudocode and standalone entry-xref exports are absent for this function; raw instructions plus the recorded parser-table extraction and prior address ledger suffice for this bounded control-flow comparison, so neither was regenerated.

The 184-byte factory parser-pointer table is retained as `of-supplier-binding-cfi-table-image-bytes-20261212.hex`, SHA-256 `b0646451b6b04d8600a70bdee2b766c9ffebac7f8ef2286ba995ccf88328dbc2`. At Image offset `0x1aadb60`, it contains 22 eight-byte CFI-thunk pointers and a null pointer at `0x1aadc10`. Their values are the 22 aligned entries from CFI base `0xffffff8009268e70` through `+0x54`, matching the Image's `<22` range check. The prior ledger records their KALLSYMS-resolved parser names/order; that order matches active `of_supplier_bindings[]` in `property.c` (the 22 parser entries followed by `{}`).

## Checked function and source branches

### Callback wrapper and entry

`of_fwnode_add_links` at Image offset `0xdf4e24` returns zero if the global `of_devlink` switch is false, or if the fwnode is null/error/non-OF. For an OF fwnode it recovers `device_node` by subtracting `0x20` and calls `of_link_to_suppliers(dev, node)`. This matches active source lines 1330-1339 and the retained wrapper listing.

### Property and callback-table traversal

At `of_link_to_suppliers` entry the Image reads `con_np->properties` at node+`0x58`; an empty list skips directly to child traversal. For each property it loads `p->name` at property+`0x18`, sets `dl_flags=0` when `dev->of_node` (dev+`0x2f8`) equals the current node, otherwise sets `BIT(7)` (`DL_FLAG_SYNC_STATE_ONLY`), then walks the 22 parser callbacks in table order. The CFI check admits aligned callbacks in the 22-entry thunk range before the indirect call `(con_np, prop_name, index)`.

For a parser that does not recognize this property, its callback returns NULL at index 0 and the next parser is tried. Once a callback returns a supplier node, the Image marks the property matched, increments the zero-based index, attempts to link that supplier, and continues calling the same parser for further suppliers. When that parser returns NULL, it stops trying other parser types for that property. This matches the nested `while (!matched && s->parse_prop)` / indexed callback loops in active `of_link_property()` at lines 1278-1303. The Image still visits later suppliers after a failed link attempt.

Only `-EAGAIN` from the inlined `of_link_to_phandle()` is retained as the property result. Its disabled-node, no-compatible-node, and consumer-ancestor/descendant rejection paths do not request retry. For a compatible non-descendant, the Image obtains the supplier device from `fwnode.dev` at node+`0x30`; if absent, OF_POPULATED at node flags+`0xe0` distinguishes `-ENODEV` (already populated without a device) from `-EAGAIN` (device not created yet). If present, `device_link_add(dev, sup_dev, dl_flags)` is called and `put_device()` balances the acquired supplier reference; a NULL link is treated as `-EAGAIN`. These decisions match active `of_link_to_phandle()` lines 998-1049 and the previously recorded helper-return review.

After one property, any nonzero property result writes aggregate `ret=-ENODEV`, replacing an earlier aggregate, as in active `of_link_to_suppliers()` lines 1314-1317. It then advances to the next property. Available children are traversed recursively even when an earlier property had an error. A nonzero child result changes the aggregate to `-EAGAIN` only when the current aggregate is zero; an existing `-ENODEV` is preserved. The Image then advances to the next available child and returns the final aggregate. This matches lines 1319-1323 and the previously reviewed child/error paths.

For the factory config, `CONFIG_OF_DYNAMIC` is absent, so Image-omitted `of_node_get/put()` calls compile to no-ops. The supplier-device `get_device/put_device()` pair remains present. The optional debug-log branches and out-of-range CFI `__cfi_slowpath` do not alter the mapped return classes when execution resumes.

## Result and limits

The wrapper, parser-table range/order, property matching/index loop, link retry classification, supplier reference balancing, property error normalization, and recursive child aggregation match active source at bounded main-CFG/source-semantic scope. No source discrepancy or patch is indicated. This supersedes the older note that the entire main parser CFG still lacked a semantic comparison; it does not claim byte-for-byte compiler parity or independently close every parser callback and phandle-iterator helper.

The report does not prove a runtime supplier was present or absent for any particular device-tree node. It establishes how a missing supplier device becomes `-EAGAIN` within the recursive walk and how the outer property loop may normalize that condition to `-ENODEV`. Attempt #103's exact FDT/provider-list/first-errno remains historical evidence and is not an audit gate.

No build, config generation, test, device operation, boot, or flash was performed.

## Evidence-facet correction and MTU3 FDT join — 2026-12-14

The earlier evidence paragraph stating that pseudocode and standalone entry
xrefs were absent is superseded. Both facets were subsequently saved from the
read-only Ghidra project as
`of-link-to-suppliers-ghidra-evidence-20261213.c` and
`of-link-to-suppliers-ghidra-evidence-20261213-xrefs.tsv`; they are linked by
the address-keyed index. The exports support the bounded control-flow
comparison above and do not change its result.

The authenticated MTU3 supplier-phandle join is recorded in
`mtu3-of-fwdevlink-supplier-graph-image-source-review-20261214.md`. The
factory consumer's `clocks` references point to nodes `0x45` and `0x7a`, and
its two `phys` entries resolve through the PHY child nodes to their compatible
T-PHY parent. This is a static graph result, not a finding about the runtime
provider list or first-probe result.
