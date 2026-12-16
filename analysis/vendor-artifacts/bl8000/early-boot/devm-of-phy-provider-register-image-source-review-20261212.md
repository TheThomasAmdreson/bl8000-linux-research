# `__devm_of_phy_provider_register()` — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS/Ghidra entry: `__devm_of_phy_provider_register`, VA `0xffffff80086854f8`, Image offset `0x6054f8`.  
Active source: `drivers/phy/phy-core.c`, SHA-256 `96f9843155d48f1a6d05855db2ab350586f61738d2bd084d51d1be04982ba649`.

## Evidence gap filled

The saved raw Image listing already covered the full wrapper. The address index
showed missing pseudocode and no dedicated complete xrefs. I reused the saved
Ghidra 12.2 project in read-only `-noanalysis` mode and exported only these
missing facets. JSON:
`devm-of-phy-provider-register-ghidra-evidence-20261212.json`, SHA-256
`d231e5d00c2247b298ab1dd79c1b3e99750c3e1ddeaa5525acc72ee58f901476`; text
sidecars: `devm-of-phy-provider-register-ghidra-pseudocode-20261212.c` and
`devm-of-phy-provider-register-ghidra-xrefs-20261212.tsv`. Ghidra returns five
references to the function entry (four calls, one data reference); this does
not exclude computed or otherwise unrecorded references. Retained raw listing
SHA-256: `0bd73f36b1774e82505328a89759c889a2106435734fe1a77be8685e98f88ad5`.

## Factory Image branch and source comparison

The factory `mtk_tphy_probe()` calls the wrapper at Image offset `0x6054f8`
(VA `0xffffff80086854f8`) as its final operation. Arguments are
`(dev, NULL, THIS_MODULE, mtk_phy_xlate)`. The wrapper allocates an 8-byte
managed slot using `devm_phy_provider_release`; allocation failure returns
`-ENOMEM` without calling the registrar. It then calls
`__of_phy_provider_register(dev, NULL, THIS_MODULE, mtk_phy_xlate)`.

If the core registrar returns an error pointer, the wrapper frees the temporary
devres record and returns the original error unchanged. On success it stores
the provider record pointer into the devres slot, registers that slot with
`devres_add`, and returns the provider pointer. The T-PHY caller applies
`PTR_ERR_OR_ZERO` and returns that result, so core-provider registration
failure reaches the T-PHY probe caller; no later probe code overwrites it.

This matches active `drivers/phy/phy-core.c::__devm_of_phy_provider_register()`
at lines 977–999 and the already reviewed `__of_phy_provider_register()` list
insertion path. It confirms the factory error/ownership boundary through the
final provider-registration call. It does not show that registration
succeeded on a particular boot or establish runtime `phy_provider_list`
membership at MTU3 lookup. No source discrepancy or edit was found.
