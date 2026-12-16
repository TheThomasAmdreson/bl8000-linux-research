# `_of_phy_get` provider lookup — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Recovered active-source symbol: static `_of_phy_get(struct device_node *, int)`; Ghidra VA `0xffffff8008684998`, Image-relative offset `0x604998`; saved Image function instructions run through offset `0x604b64`.  
Raw listing: `of-phy-get-stock-disassembly-20261202.s`, SHA-256 `feef8ceb0daeaa13ffa830d6f35342a44665ef8926371e3ed9300417ad6b5775`.  
Missing-evidence-only Ghidra export SHA-256: `33a7b13039cf4f40cb7cea0b2300444072436260f00218ab2d088121da7854ce`.  
Active `drivers/phy/phy-core.c` SHA-256: `96f9843155d48f1a6d05855db2ab350586f61738d2bd084d51d1be04982ba649`.

## Evidence inventory

Before this check, raw instructions existed, while complete references and pseudocode did not. The read-only Ghidra 12.2 query exported only those missing facets; it did not regenerate the raw listing. The JSON contains five references to the entry (four unconditional calls, one data reference); computed/unrecorded references are not excluded. Text derivatives: `of-phy-get-ghidra-pseudocode-20261212.c` and `of-phy-get-ghidra-xrefs-20261212.tsv`. The provider list is a runtime linked list, not a static table snapshot. Its membership at #103's first lookup remains missing runtime data.

## Checked lookup and return branches

The function first calls `of_parse_phandle_with_args(np, "phys", "#phy-cells", index, &args)`. Any nonzero parser result is collapsed to `ERR_PTR(-ENODEV)`. A resolved PHY node compatible with `usb-nop-xceiv` also returns `-ENODEV`. These branches match active `drivers/phy/phy-core.c:438–453`.

It then locks `phy_provider_mutex` and searches `phy_provider_list`. The provider matches if its registered provider node equals `args.np`, or if `args.np` equals one of the provider's direct children. The Image traverses the provider list and direct child list under that mutex; no match returns `-EPROBE_DEFER` (`-517`). This corresponds to `of_phy_provider_lookup()` and its call under the lock in active `phy-core.c:464–470`, with the lookup helper at lines 142–155.

For a match, the Image checks the provider record's error-pointer shape and attempts `try_module_get(provider->owner)`. Either a failed provider lookup or failed owner acquisition takes the explicit `-EPROBE_DEFER` return. A matched provider with an unavailable requested PHY node logs and returns `-ENODEV`; otherwise the Image invokes the provider's `of_xlate` callback with the provider device and parsed phandle arguments, then drops the provider owner reference. It unlocks and puts the parsed node on the common exit. The callback result is returned unchanged. These branches correspond to active `phy-core.c:464–489`.

Thus the factory Image distinguishes: parse/type/disabled-node failures (`-ENODEV`), no provider or owner-reference failure (`-EPROBE_DEFER`), and the provider callback's own return. The separate `devm_of_phy_get_by_index()` caller has an additional `phy->ops->owner` gate, reviewed earlier; this report does not repeat the already-completed `THIS_MODULE` check.

## FDT and #103 attribution boundary

For the authenticated factory merged FDT, MTU3 index 0 parses `<0xcb 3>`; the corresponding USB2 child is under the enabled T-PHY node registered as a provider. Statically, if that exact resolved node is present and the provider record has already been registered, this lookup can reach T-PHY `of_xlate`. The #103 pstore separately shows first PHY-get defer followed by successful deferred retry; it does not expose the parsed node, provider-list membership or numeric first errno. Since the archived config is not tied to the loaded #103 kernel, provider-owner acquisition cannot be excluded unconditionally. If that config does apply and both parsed node and owner gate are as expected, the unresolved ordinary explanation is provider-list mismatch at the first lookup; this remains a hypothesis, not a demonstrated cause.

The decisive missing evidence remains the exact #103 post-LK FDT and/or a same-run snapshot of parsed node plus `phy_provider_list` at the first lookup and its numeric `PTR_ERR`. Factory FDT and later successful retry do not substitute for it. No source discrepancy was found in `_of_phy_get`; no source edit was made. This is a bounded function review, not closure of T-PHY registration/runtime, complete MTU3 probe, or boot audit. No build, test, config generation, device action, boot or flash was performed.
