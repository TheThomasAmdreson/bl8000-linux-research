# MTU3 `phys` fw_devlink supplier gate — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Authenticated base-plus-DTBO FDT SHA-256:
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.  
Active tree: `sources/linux-4.19.191-stock-reconstruction`.

## Evidence availability and newly exported facets

Started from the saved exports. Raw instructions already existed for
`of_link_to_suppliers()` (`of-link-to-suppliers-stock-disassembly-20261201.s`)
and `device_links_check_suppliers()`
(`device-links-check-suppliers-stock-disassembly-20261201.s`). The callback
table bytes were already retained in
`of-supplier-binding-cfi-table-image-bytes-20261212.hex`, and previous source
reviews had the FDT/parser and probe-gate branch ledgers. Missing facets were
function pseudocode and direct entry xrefs for these two addresses; no raw
listing, FDT table, or MTU3 probe export was re-requested.

A single Ghidra 12.2 `-readOnly -noanalysis` batch against the existing
`bl8000-vendor-4.19-corrected` project exported only pseudocode and entry
xrefs for both functions. The prior attempt using installed Ghidra 12.1.4
could not read the newer project and produced no export; it is not evidence.
The successful batch output is
`mtu3-fwdevlink-gate-ghidra-refs-pseudo-20261213.json`, SHA-256
`12c93e9a69a3f4baaeffce830032de2c8f45d322506397e6041919e0697d57e3`.
Per-function pseudocode and xrefs are split into the adjacent `.c` and
`-xrefs.tsv` files for indexing/search. Decompiler errors were null for both.

| Factory function | KALLSYMS VA / Image offset | Existing evidence before this pass | Added evidence |
|---|---|---|---|
| `of_link_to_suppliers` | `0xffffff8008e74e84` / `0xdf4e84` | raw instructions, parser-table bytes, source/FDT branch ledger | pseudocode; 3 database entry refs: calls from `0xffffff8008e74e6c` and `0xffffff8008e750d0`, data ref from `0xffffff80092d8a10` |
| `device_links_check_suppliers` | `0xffffff800887e400` / `0x7fe400` | raw instructions, prior exact source mapping and `really_probe()` callsite review | pseudocode; 2 database entry refs: call from `0xffffff8008886034`, data ref from `0xffffff80092b2e78` |
| `really_probe` | `0xffffff8008885f80` | raw instructions and callsite/branch report | no new export requested; see `really-probe-image-source-review-20261212.md` |
| MTU3 `mtu3_probe` | first PHY call `0xffffff8008ca2e44` | raw listing, call-edge report, authenticated FDT mapping | no new export requested; see `mtu3-phy-lookup-call-edge-review-20261212.md` |

Ghidra entry xrefs represent references recorded in that database; indirect or
computed references may be absent. The named callers are assigned here only
where another retained listing/review identifies their behavior.

## Checked branch: factory `phys` supplier graph to pre-callback gate

The authenticated factory FDT places `phys = <0xcb 3 0xd0 4>` on
`/usb0@11201000`. The first specifier is USB2 PHY child phandle `0xcb`; it is
an enabled child of the enabled `mediatek,generic-tphy-v2` provider. Existing
parser-table evidence maps `parse_phys` among the stock supplier callbacks.
The newly retained pseudocode for `of_link_to_suppliers()` confirms the
outer behavior represented in active `drivers/of/property.c:1308–1323`:
walk every property, attempt recognized supplier-property parsers, normalize
a property-link failure to `-ENODEV`, continue across properties, recursively
visit available children, and preserve the specified aggregate error order.
The earlier detailed parser-table and helper report
(`of-supplier-links-main-cfg-image-source-review-20261212.md`) resolves the
indirect callback loop and its phandle handling; this pass does not claim each
individual callback body was newly re-exported.

For `phys`, the prior Image/source review of `of_link_to_phandle()` establishes
the relevant supplier-node walk: start from the child phandle, climb until an
available node with `compatible` is found (the T-PHY parent), reject disabled
or invalid descendant suppliers, then obtain the supplier device. If a device
does not exist yet, the OF_POPULATED state distinguishes an already-populated
node without a device (`-ENODEV`) from a node whose device may be created later
(`-EAGAIN`). A successfully found device is passed to `device_link_add()`;
failed link creation is classified as retryable. The exact callback and
phandle branches are documented in the linked parser/helper reports.

Newly exported pseudocode for factory `device_links_check_suppliers()` at
`0xffffff800887e400` matches active `drivers/base/core.c:684–719` at the
checked branch level. Before the managed-link walk it locks `wfs_lock`; a
nonempty `needs_suppliers` list together with `need_for_probe` returns
`-EPROBE_DEFER` (`-517`) immediately. Otherwise it walks supplier links,
ignores unmanaged links, accepts `DL_STATE_AVAILABLE` and sync-state-only
links, and defers on a mandatory link whose supplier is not available. That
failure path updates consumer-probe links to available/dormant according to
supplier driver-bound status before returning defer. The success path marks
each accepted link `DL_STATE_CONSUMER_PROBE`, then marks the consumer
`DL_DEV_PROBING`. Its observed caller at `0xffffff8008886034` is the
`really_probe()` supplier gate; the retained report shows this executes before
the MTU3 driver callback.

This establishes the factory implementation and source correspondence for
the static edge:

`MTU3 phys property -> parse_phys(phandle 0xcb, index 0) -> T-PHY compatible parent -> managed supplier link -> really_probe supplier gate`.

The link-generation conclusion is conditional on fw_devlink being enabled at
runtime. The Image has a default-enabled `of_devlink` switch, but this report
does not claim the final LK command line or runtime state of that parameter.
The initialized switch byte, Image read reference, and retained factory
FDT/config command-line inputs are examined separately in
`of-devlink-default-captured-bootargs-image-review-20261213.md`. Those inputs
support the enabled default for the 2026-11-25 ordinary factory capture, with
the captured-config/Image provenance limit stated there; they still do not
prove runtime link creation or provider binding.

## Result and limits

No source mismatch was found in the newly checked supplier-aggregation and
supplier-readiness branches; no source patch is justified. This closes the
bounded Image/source comparison for these two functions and adds their missing
pseudocode/xref facets to the address-index evidence. It does not show that a
particular boot actually created the MTU3-to-T-PHY link, that the provider
bound, or that a historical first defer came from this gate. Those runtime
claims would need the final LK FDT/command line and supplier-link/provider
state for that run; they are not prerequisites for this static parity result.
The later in-callback resource order (`vusb33`, mandatory `sys_ck`, optional
clocks, then PHY0) is separately documented in
`mtu3-stock-resource-provider-defer-graph-20261211.md`. Do not conflate that
path with the pre-callback fw_devlink defer or the ordinary deferred-probe
retry after a driver callback returns `-EPROBE_DEFER`.

No build, config generation, test, device operation, boot, or flash was
performed.
