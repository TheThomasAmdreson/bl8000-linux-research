# BL8000 xHCI child clock supplier fw_devlink edge — Image/source/FDT review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Authenticated merged base+overlay FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.  
Active `drivers/of/property.c` SHA-256: `55d057785cf4abd1e582555b398563ecbe46c79cd3b39497d712b6d5f550e2fd`.

## Evidence reused

No Ghidra export was needed. Reused the complete retained factory
`of_link_to_suppliers()` evidence at VA `0xffffff8008e74e84`: raw listing
`of-link-to-suppliers-stock-disassembly-20261201.s`, pseudocode
`of-link-to-suppliers-ghidra-evidence-20261213.c`, xrefs
`of-link-to-suppliers-ghidra-evidence-20261213-xrefs.tsv`, and parser callback
table `of-supplier-binding-cfi-table-image-bytes-20261212.hex`. The generic
`of_fwnode_add_links()`/`device_add()` entry path, `parse_clocks()` wrapper,
phandle iterator, missing-supplier handling and supplier probe gate were
already compared in the linked supplier-link and `device_add()` reports.
Factory xHCI consumer control flow is in
`xhci-mtk-probe-stock-disassembly-20261214.s` and its saved Ghidra
pseudocode/references.

## Factory child input and supplier identity

The authenticated factory FDT node
`/usb0@11201000/xhci0@11200000` has the sole clock property
`sys_ck = <0x45 0x33>`. Phandle `0x45` resolves to the compatible provider
node `/syscon@10001000` (`mediatek,mt6877-infracfg_ao`), with one clock cell;
argument `0x33` is clock ID 51 (`ifrao_ssusb_xhci`). The child has no child
nodes. These inputs are also recorded in
`xhci-mtk-probe-image-source-review-20261214.md` and
`xhci-sys-ck-provider-defer-image-source-fdt-review-20261214.md`.

When OF device links are added for this xHCI device, the Image's supplier
parser table dispatches its own-node `clocks` property through `parse_clocks`
and the generic phandle-argument path. The resolved provider node is used as
the supplier; because this property is on the consumer's own node, the link
flags are zero (not descendant `DL_FLAG_SYNC_STATE_ONLY`). If the provider
node is available but its device has not yet been created/populated, the
factory path records the unresolved-supplier condition, normalizes the
property failure as described in the main supplier-graph review, and retains
the consumer for population-time link retry. If a supplier device exists but
is not bound, the device-link supplier probe gate is a distinct pre-driver
defer path.

## Separation from xHCI's CCF lookup

Only after the xHCI driver callback is entered does `xhci_mtk_probe()` request
mandatory `sys_ck` with `devm_clk_get()` (Image VA of the function:
`0xffffff80081176e0`; request and consumer error check are bounded in the
saved listing). That CCF lookup is a later, separate defer opportunity:
missing registered OF clock provider can return `-EPROBE_DEFER`; an existing
provider with an in-range NULL onecell slot can instead return NULL. Provider
list membership and slot value at a particular lookup are not statically
recoverable from the FDT/source composition. The request order and ID mapping
are detailed in `xhci-sys-ck-provider-defer-image-source-fdt-review-20261214.md`.

Thus the static chain has three distinguishable stages: OF supplier-link
discovery/population wait, device-link supplier-bound gate before the driver
callback, and the callback's CCF `sys_ck` acquisition. The exact first stage
or error observed on any boot is not claimed. A final LK-mutated FDT, provider
device creation/binding and provider-list/slot state at lookup would be
required to attribute a particular first defer. No pstore or #103 runtime
evidence is used.

## Source comparison and scope

The retained Image branches match active `drivers/of/property.c`,
`drivers/base/core.c`, and the separately reviewed active `xhci-mtk.c` path at
this bounded semantic scope. No source discrepancy or patch was found. This
closes the static xHCI-child clock supplier graph and distinguishes it from
the later CCF lookup; it does not prove a device link was instantiated, a
supplier driver bound, a provider slot populated, or any retry occurred.
Static only; no build, test, config generation, device access, boot, or flash.
