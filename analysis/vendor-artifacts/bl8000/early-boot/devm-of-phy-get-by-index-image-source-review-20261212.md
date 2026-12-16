# `devm_of_phy_get_by_index()` — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS entry: `devm_of_phy_get_by_index`, VA `0xffffff8008685058`, Image-relative offset `0x605058`.  
Active source: `drivers/phy/phy-core.c`, SHA-256 `96f9843155d48f1a6d05855db2ab350586f61738d2bd084d51d1be04982ba649`.

## Evidence previously present and missing

The address index had the full raw instruction listing but only a partial xref
record and no pseudocode. I reused the saved Ghidra 12.2 project
`bl8000-vendor-4.19-corrected` read-only with `-noanalysis`, exporting only
these missing facets for this function. The JSON is
`devm-of-phy-get-by-index-ghidra-evidence-20261212.json` (SHA-256
`fabef00f1a2a6bfeb085b15b1f1a94522d0956775971e93a830658d942781e74`); text
derivatives are `devm-of-phy-get-by-index-ghidra-pseudocode-20261212.c` and
`devm-of-phy-get-by-index-ghidra-xrefs-20261212.tsv`. Ghidra reports five
references to the function entry: four direct calls and one data reference;
this reference-manager result does not exclude computed or otherwise
unrecorded references. Existing raw listing SHA-256 is
`eefb20463e46b298a4f8ca33b5305207484200cf48883b9e40f145b96a9e640b`.

## Checked branch and source comparison

At factory Image call site `0xffffff8008ca2e44`, MTU3 passes
`(dev, node, index)` in `(x0, x1, w2)` to this helper. The helper allocates an
8-byte devres slot using `devm_phy_release`; allocation failure returns
`-ENOMEM`. It calls `_of_phy_get(node, index)`. If that returns an error
pointer, the temporary devres allocation is freed and the original error is
returned. For a PHY result it reads `phy->ops->owner` and calls
`try_module_get`; failure frees the devres slot and returns `-EPROBE_DEFER`.
Success takes a device reference, stores the PHY pointer in the devres slot,
registers it with `devres_add`, and returns the PHY.

This matches active `drivers/phy/phy-core.c::devm_of_phy_get_by_index()` at
lines 733–760. Image callees resolve through factory KALLSYMS/evidence as
`devres_alloc_node` (`0xffffff800888aef4`), `_of_phy_get`
(`0xffffff8008684998`), `try_module_get` (`0xffffff80082edfc0`),
`devres_free` (`0xffffff800888b07c`), `get_device`
(`0xffffff800887e1b8`), and `devres_add` (`0xffffff800888b0a4`). This extends
the previous call-edge review, which recorded the wrapper's ABI and error
branches but lacked dedicated wrapper pseudocode/xrefs. No semantic mismatch
was found; no source edit was warranted.

## Boundary

This closes the wrapper's bounded control flow and its Image/source parity.
It does not prove which provider was present at runtime. `_of_phy_get()`'s
factory-FDT provider graph and static list insertion path are separately
reviewed in `of-phy-get-provider-lookup-image-source-review-20261212.md` and
`of-phy-provider-registration-image-source-review-20261212.md`.
