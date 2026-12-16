# Factory PHY provider registration/list insertion — Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Function: `__of_phy_provider_register`, Ghidra VA `0xffffff8008685418`, Image-relative offset `0x605418`; saved instructions span offset `0x605418..0x6054f4`.  
Existing raw listing: `of-phy-provider-register-stock-disassembly-20261202.s`, SHA-256 `e6180cd771f38572b842e588e6a818c647d0b456248aa7fe0be012c8bebf650c`.  
Missing-evidence-only Ghidra 12.2 export SHA-256: `85a0319adeeda05e4ce4cb0dbdee875868869344b88e68d1e4af9035a4547854`.  
Active `drivers/phy/phy-core.c` SHA-256: `96f9843155d48f1a6d05855db2ab350586f61738d2bd084d51d1be04982ba649`; active MTK T-PHY source SHA-256: `cff7159b8a22d3ec71f22131c2ecd71bbb794b1bd5890c6a7edb063cc6256a1d`.

## Evidence inventory

Before this pass raw instructions were available, but standalone Ghidra xrefs and pseudocode were missing. The read-only/no-analysis query exported only those two missing facets. The JSON contains three references to the entry (two calls and one data reference); computed or otherwise unrecorded references are not excluded. Text derivatives: `of-phy-provider-register-ghidra-pseudocode-20261212.c` and `of-phy-provider-register-ghidra-xrefs-20261212.tsv`. The provider list is a runtime linked list; no runtime table snapshot is implied by these static references. The adjacent managed wrapper raw listing is `devm-of-phy-provider-register-stock-disassembly-20261202.s` (SHA-256 `0bd73f36b1774e82505328a89759c889a2106435734fe1a77be8685e98f88ad5`).

## Registration branch checked

The Ghidra pseudocode and saved raw listing agree with active `__of_phy_provider_register()` (`phy-core.c:915–962`):

- If `children` is non-null, walk its parent chain and require it to reach `dev->of_node`; otherwise return `ERR_PTR(-EINVAL)`. If `children` is null, use `dev->of_node` directly. The MTK T-PHY macro call uses this NULL-children form.
- Allocate a 0x30-byte provider record; allocation failure returns `ERR_PTR(-ENOMEM)`. The Image initializes `dev`, `children`, `owner` and `of_xlate`; the two list-link words occupy offsets `+0x18/+0x20`, matching `struct phy_provider` in `include/linux/phy/phy.h`.
- Lock `phy_provider_mutex`, append the record to `phy_provider_list` with the list-add helper, unlock, then return the record. The same mutex/list are used by the already-reviewed `_of_phy_get` lookup.

The T-PHY source calls `devm_of_phy_provider_register(dev, mtk_phy_xlate)` after child PHY creation at `phy-mtk-tphy.c:1983`, then returns `PTR_ERR_OR_ZERO(provider)`. The header macro expands to `__devm_of_phy_provider_register(dev, NULL, THIS_MODULE, mtk_phy_xlate)`. The wrapper listing at Image offset `0x6054f8` confirms: allocate devres storage first; return `-ENOMEM` if that allocation fails; call the core registrar; on an error pointer free the temporary devres record and propagate the pointer; on success save the provider pointer and attach the devres record. Active `phy-core.c:977–999` has the same order. The already-completed `THIS_MODULE` owner analysis is not repeated here.

No Image/source semantic mismatch was found on this registration path. No source edit was made.

## Boundaries

This establishes how a successful T-PHY probe path adds its provider record and what errors prevent registration. It does not prove that the T-PHY probe reached this call or that its list entry existed at a particular MTU3 lookup in #103. Exact runtime list membership is not recoverable from the retained pstore. Continue using the factory static FDT/source for source reconstruction; keep the #103 list-state question as one outstanding attribution item and revisit only if a new same-run artifact becomes available. No build, test, config generation, device action, boot or flash was performed.
