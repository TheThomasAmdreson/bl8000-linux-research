# MTU3 `vbus` regulator map/name fallback — factory Image and FDT review

## Scope and evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Authenticated merged base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
- Image alias-registration call graph: `regulator-vbus-supply-alias-image-source-review-20261213.md`.
- Read-only Ghidra direct refs for `regulator_register` and the exact `"vbus"` string: `regulator-register-and-vbus-string-xrefs-ghidra-20261213.txt`, SHA-256 `d99843580f771fec3c92e735734114e8cfa2301419247518a8dc1e32689e1095`.
- Read-only Ghidra refs for `devm_regulator_register`: `devm-regulator-register-callers-ghidra-20261213.txt`, SHA-256 `cd42c07115eecc50e32c7c211073cb77d8e0ca44f1e5ed00149ad4f8aefb96ea`.
- Factory symbol address mapping for the callers and CFI entries: `devm-regulator-register-caller-kallsyms-20261213.txt` and `regulator-vbus-xref-symbol-lookup-20261213.txt`.
- Saved read-only Ghidra pseudocode and raw instructions for factory `mtk_regulator_init` at `0xffffff80088cbda0`: `mtk-regulator-init-ghidra-evidence-20261213.txt`, SHA-256 `7fc446c415faba0fb9edba57318408ad83d3fb97d748bf5ebbd06295bb4a76ca`.

## Lookup order and captured input

Factory `regulator_dev_lookup()` first applies a supply alias, tries the DT
mapping, searches the non-DT `regulator_map_list`, then calls the global
regulator-name lookup. A DT supply node that exists but has no registered
provider yields `-EPROBE_DEFER`; an exhausted lookup yields `-ENODEV`.
`_regulator_get()` sends only `-ENODEV` to the normal-get dummy fallback when
full constraints apply. The generic Image/source path is detailed in
`mtu3-vusb33-regulator-dummy-image-source-review-20261212.md`.

For the authenticated captured FDT, MTU3 `/usb0@11201000` has no
`vbus-supply`, and no regulator node has `regulator-name = "vbus"`. Thus this
input provides no DT supplier node for that request and no FDT regulator with
the exact global name. The same FDT report is
`factory-usb-fdt-resource-closure-20261211.md`.

The exact Image string `"vbus"` is at `0xffffff8009797f70` (Image offset
`0x1717f70`). Ghidra records three parameter-use references: MTU3's call at
`0xffffff8008ca339c`, `xhci_mtk_probe` at `0xffffff8008117778`, and
`mtk_usb_extcon_probe` at `0xffffff8008ba74e8`. It records no data reference
from a static provider descriptor or consumer-supply table to this string.
These are request-name uses, not evidence that any request succeeded.

For regulator registration, Ghidra records direct calls to
`regulator_register()` from `devm_regulator_register()`, factory
`mtk_regulator_init()` (`0xffffff80088cbda0`, two sites), and the dummy
regulator probe. `devm_regulator_register()` callers in the Image resolve to
the MT6359, MT6360, WL2864C, RT5133, fixed-voltage and MT6315 regulator probe
paths. The factory `mtk_regulator_init` body walks PMIC buck/LDO descriptors
and calls `regulator_register()` with parser-provided regulator data. The
active `upmu_regulator.c` source fills that data through OF regulator matching
and does not set `consumer_supplies` for a `vbus` mapping. No static `"vbus"`
data-table xref is present in the factory Ghidra reference query.

Supply aliases are separately bounded in the linked alias call-graph review:
the only recorded factory bulk registration caller is `mfd_add_device()` for
MFD child supplies. This does not assign an alias to the root-level,
OF-populated MTU3 node. The exact MFD argument order matches active
`drivers/mfd/mfd-core.c`; OF creation matches active `drivers/of/platform.c`.

## Result and limits

For the authenticated base+DTBO capture, static evidence supports this
conditional path for MTU3 `vbus`: no DT supplier is declared; no direct
factory MFD alias path applies; no exact static `vbus` name or consumer-map
data reference is found; therefore an exhausted lookup is expected to return
`-ENODEV`, after which `NORMAL_GET` selects the dummy regulator if full
constraints and dummy registration are in effect. This narrows the possible
first defer: the absent `vbus-supply` does not explain one on this captured
input.

This is not a runtime assertion. The final LK FDT for an arbitrary boot,
indirect registration paths, successful dummy-regulator registration, and
actual device/map/provider state remain unproven. The factory exact string
xref query is not a proof against dynamically constructed names. The
separate clock and PHY requests still precede `vbus` in the MTU3 resource
sequence and remain earlier possible supplier-defer edges. No source discrepancy
or patch; no build, test, config generation, device action, boot, or flash.
