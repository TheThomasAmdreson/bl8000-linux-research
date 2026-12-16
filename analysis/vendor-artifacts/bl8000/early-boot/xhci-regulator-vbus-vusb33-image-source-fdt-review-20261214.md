# BL8000 xHCI regulator lookup edges — Image/source/FDT review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Authenticated merged base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`  
Active-source hashes: `xhci-mtk.c` `1b3b96d25c9d3a17dfe166c38210e1516a365dfc2ca380aac58bfd086b2d8fdf`; regulator `core.c` `8e8af5930c48de6389c1f9cdaf5645192888b6554f9d6bf31d7fa4ffff4e0c72`; `devres.c` `fe84e6fc72d2915c962593ea706b1d212941608ceb727031f679c6fa13468556`; `dummy.c` `c112ca05821d980fcb29e33ba08fcbe094c650d29ac57e9259b1b8a2fa8221d2`.

## Factory call sequence and supplied arguments

The saved bounded `xhci_mtk_probe` listing and pseudocode show the first
regulator request passing string `"vbus"` at VA
`0xffffff8008117778` and calling `devm_regulator_get` at
`0xffffff8008117780`. The returned error is checked before the second request.
The second request passes `"vusb33"` at `0xffffff80081177b4` and calls the
same callee at `0xffffff80081177bc`; its error is also returned from probe.
Factory KALLSYMS identifies the common callee as `devm_regulator_get` at
`0xffffff80086f7dc8`. The two string-use edges and sequence are present in
`xhci-mtk-probe-stock-disassembly-20261214.s` and
`xhci-mtk-probe-ghidra-pseudocode-20261214.c`.

For `vbus`, the saved Image reference query
`regulator-register-and-vbus-string-xrefs-ghidra-20261213.txt` records the
xHCI use at `0xffffff8008117778`, MTU3 at `0xffffff8008ca339c`, and extcon at
`0xffffff8008ba74e8`. The exact `vusb33` string reference was the missing
facet; it was queried once from the existing Ghidra 12.2 project in
`-readOnly -noanalysis` mode. The retained result is
`xhci-vusb33-string-xrefs-ghidra-readonly-20261214.txt`, SHA-256
`f159aefc3c17218f193703aedf70e9bf8e6853ee203c414a76da4c1ec982918a`. It
records parameter uses from MTU3 at `0xffffff8008ca2cec` and xHCI at
`0xffffff80081177b4`. No Image import, reanalysis, saved-project mutation,
table export, or pseudocode re-export was needed.

## Shared Image/source regulator branch

The retained factory export
`mtu3-vusb33-regulator-chain-ghidra-readonly-export-20261212.txt` contains
the shared bodies and call references: `devm_regulator_get`
`0xffffff80086f7dc8` calls `_regulator_get` `0xffffff80086ee824` at
`0xffffff80086f7e10` with get type zero (`NORMAL_GET`); `_regulator_get`
calls `regulator_dev_lookup` `0xffffff80086eead0` at
`0xffffff80086ee898`. The Image branches distinguish `-ENODEV` from other
errors. Non-`-ENODEV` errors, including a defer returned by lookup, propagate.
For `-ENODEV`, normal-get reaches the dummy fallback when full constraints
apply.

Factory lookup order matches active `drivers/regulator/core.c:1522-1567`:
supply alias, OF `<supply>-supply` phandle, consumer supply-map list, then
global regulator-name lookup. If the OF phandle exists but its provider has
not registered, lookup returns `-EPROBE_DEFER`; if no phandle and no map/name
match exists, it returns `-ENODEV`. Active `_regulator_get()` at
`core.c:1684-1722` propagates errors other than `-ENODEV`; with
`NORMAL_GET` and full constraints it selects `dummy_regulator_rdev`.
`devres.c:27-61` supplies the normal-get type. Active `dummy.c` matches the
factory init/probe wiring documented in
`mtu3-vusb33-regulator-dummy-image-source-review-20261212.md`.

The factory merged FDT's enabled node
`/usb0@11201000/xhci0@11200000` is at lines 8334-8342 of
`factory-stock-merged-fdt-dtc-20261213.dts`. It declares compatible,
`mac` register range, IRQ and `sys_ck`, but no `vbus-supply` or
`vusb33-supply`. The captured tree contains no `regulator-name = "vbus"` or
`regulator-name = "vusb33"`. Thus these two consumer nodes have no direct DT
supplier phandle for either requested ID in this authenticated FDT.

The factory config snapshot records `CONFIG_OF=y` and `CONFIG_REGULATOR=y`;
its exact autoconf hash is
`905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`, and the
olddefconfig snapshot hash is
`c4728a5113e368f8520ffc9a192d35f2a8c6cd6f761410e588294ad73046cf4e`.
Active `have_full_constraints()` is true when the OF tree is populated
(`core.c:124`, `include/linux/of.h:186-189`); xHCI is itself created by OF
population under the already populated root. This is a static condition for
the captured DT path, not a claim about a different final LK FDT.

## Finding and limits

For the authenticated captured FDT, the absence of either supply property
does not create an OF-provider defer edge for these xHCI requests. With no
direct phandle, lookup continues through map/name fallback. The prior exact
`vbus` reference and alias reviews found no static consumer-map/provider-name
literal or applicable alias data path; the targeted `vusb33` reference result
likewise shows the two request-name uses, not a static mapping declaration.
At this bounded static scope, an exhausted lookup yields `-ENODEV`, which
selects the dummy regulator branch under full constraints if the dummy rdev is
available. A map/name match could instead return a registered regulator.
Either path differs from a missing-phandle `-EPROBE_DEFER`.

This does not prove the final LK FDT has the same properties, exclude every
indirect/dynamically constructed alias or map, prove dummy-regulator probe
success, or establish that either xHCI request returned successfully at
runtime. In particular it does not claim xHCI child binding or deferred retry.
If the two regulator gets complete, the required `sys_ck` lookup is the next
supplier edge in the observed probe sequence; its provider identity and
possible defer are addressed by the separate clock-consumer reports. No
source discrepancy or patch was found. No build, test, config generation,
device operation, boot, flash, or pstore evidence was used.
