# `of_phandle_iterator_next` — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS symbol: `of_phandle_iterator_next`; Image-relative offset `0xdf0bd0`; Ghidra VA `0xffffff8008e70bd0`.  
Ghidra project: `bl8000-vendor-4.19-corrected`, Ghidra 12.2, read-only / no-analysis export.  
Active tree: `sources/linux-4.19.191-stock-reconstruction`; `drivers/of/base.c` SHA-256 `714fcb01b76383c5a157f7973372367abbd28f0cee06fc34cec3c80a5ec50440`.

## Evidence and gaps closed

The saved Ghidra JSON now has the function body (`0xffffff8008e70bd0..0xffffff8008e70d0b`), 79 decoded instructions, pseudocode and seven references to the entry (six call references and one data reference). The reference-manager export does not rule out computed or otherwise unrecorded references. Retained text sidecars are `of-phandle-iterator-next-image-export-20261212.s` and `.c`; the unmodified evidence record is `of-phandle-iterator-next-ghidra-evidence-20261212.json`. Factory Image hash was rechecked against `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`.

This resolves the evidence gaps previously listed for this function: raw instructions, pseudocode and saved entry xrefs were all absent as a dedicated export (the December 1 assembly listing already included the span but had no standalone Ghidra reference set). No separate binary data table is consumed by this function; the relevant phandle and `#phy-cells` values come from the separately authenticated merged FDT report.

## Checked Image control flow against active source

The Image loads the iterator fields using the active `struct of_phandle_iterator` layout in `include/linux/of.h`: `cells_name +0x00`, fixed `cell_count +0x08`, parent `+0x10`, list end `+0x18`, phandle end `+0x20`, current cursor `+0x28`, current count `+0x30`, phandle `+0x34`, node `+0x38`. It clears the previous node pointer; returns `-ENOENT` when current cursor is null or the previous entry end reaches the list end; sets the cursor to `phandle_end`; reads and byte-swaps the BE32 phandle; and branches on zero/nonzero phandle.

For a zero phandle, Image sets argument count to zero and advances only past the phandle, matching the source's empty-entry comment and flow (`base.c:1273–1275`, `1314–1315`). For a nonzero phandle it calls `of_find_node_by_phandle` at `0xffffff8008e70964`. When `cells_name` is non-null, it rejects a missing node, reads the provider's u32 cell-count property, and rejects an argument span beyond `list_end`; otherwise it uses the fixed `cell_count`. The success path updates `phandle_end` and `cur_count`, returning zero. The parser error paths clear node and return `-EINVAL`. These branches map to `base.c:1276–1317` and `1319–1325` without a confirmed semantic discrepancy. The source's `of_node_put` calls compile to the observed pointer clearing/no-op behavior under the stock configuration evidence already recorded in the source-gap report; this report does not independently establish config provenance for #103.

## USB-chain application and limits

The reviewed caller is `of_count_phandle_with_args` at `0xffffff8008e715d8`, whose saved export was checked in `of-count-phandle-with-args-image-source-review-20261212.md`. For MTU3's `phys` list, the authenticated factory merged FDT records `<0xcb 3 0xd0 4>`; `#phy-cells=<1>` on the referenced T-PHY child nodes. Thus the factory static parse consumes one argument cell for each nonzero phandle and yields two entries: index 0 USB2 child `0xcb`, index 1 USB3 child `0xd0`. This is consistent with the MTU3 index-0 lookup call reviewed in `mtu3-phy-lookup-call-edge-review-20261212.md`.

This parser function cannot establish that the exact same `phys` bytes, resolved nodes, or `#phy-cells` values reached the first MTU3 lookup in run #103, nor whether a matching PHY provider was already present in `phy_provider_list`. The retained #103 pstore separately shows first PHY-get defer followed by successful retry; it does not contain the numeric first `PTR_ERR`, final LK-handed-off FDT, or provider-list snapshot. The missing decisive evidence remains either the exact #103 final LK FDT (including post-fixup topology) or a same-run provider-list/parsed-node snapshot at the first lookup plus its errno. No runtime conclusion is inferred from factory FDT alone.

No confirmed source mismatch was found; no source edit was made. This is a bounded parser-branch review, not closure of T-PHY/MTU3 supplier or full boot audit. No build, test, config generation, device action, boot or flash was performed.
