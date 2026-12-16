# Factory regulator supply-alias call graph and MTU3 applicability

## Artifact identity and queried facets

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- The saved Ghidra 12.2 project was opened `-readOnly -noanalysis`; no import, reanalysis, or project write was requested.
- First, only the previously missing incoming-reference facet was queried for factory `regulator_register_supply_alias` at `0xffffff80086ef4cc` and `regulator_bulk_register_supply_alias` at `0xffffff80086ef688`. The retained direct-ref listing is `regulator-supply-alias-callers-ghidra-20261213.txt`, SHA-256 `5c009b9f79765767b5d53a5f84988b3d8ef9531d9b593f6ff7b8a13d72ffd261`.
- The referenced bodies were then exported in one read-only pass: `devm_regulator_register_supply_alias` at `0xffffff80086f8220`, `devm_regulator_bulk_register_supply_alias` at `0xffffff80086f838c`, and `mfd_add_device` at `0xffffff8008c04350`. Combined pseudocode/raw export: `regulator-supply-alias-callers-ghidra-evidence-20261213.txt`, SHA-256 `a899e5a1c6f2061346313ce80c83801b99a3501d4379358fe4a3f1cbfdb807dc`.
- Recomputed factory KALLSYMS lookup is retained in `regulator-supply-alias-kallsyms-lookup-20261213.txt`, SHA-256 `b04a0df34bf0a2f80c79e3046e723c0f763473bb6d716dc8df819e59f72d1625`; its decoder validates all 168,096 symbols and recomputed marker offsets.
- Authenticated merged base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.

## Factory Image references and path

KALLSYMS names the three caller functions exactly as listed above. Ghidra's
recorded direct code references are:

| Target | Direct call site(s) and caller | Interpretation |
|---|---|---|
| `regulator_register_supply_alias` `0xffffff80086ef4cc` | `0xffffff80086ef6d4` in `regulator_bulk_register_supply_alias`; `0xffffff80086f827c` in `devm_regulator_register_supply_alias`; `0xffffff80086f841c` in `devm_regulator_bulk_register_supply_alias` | Core bulk loop and devres wrappers |
| `regulator_bulk_register_supply_alias` `0xffffff80086ef688` | `0xffffff8008c04420` in `mfd_add_device` | MFD child-device parent-supply alias registration |

The other recorded references are the corresponding CFI jump-table entries
(`regulator_register_supply_alias.cfi_jt` at `0xffffff8009254da8` and
`regulator_bulk_register_supply_alias.cfi_jt` at `0xffffff8009253838`) and
their symbol-table data references. The export does not show a direct Image
callsite to either registration API beyond the wrappers and MFD path above.

The `mfd_add_device` call is reached while creating an MFD cell child. Its
arguments match active `drivers/mfd/mfd-core.c`: child device, the cell's
parent-supply IDs, MFD parent, parent-supply IDs, and parent-supply count.
That mechanism can alias a child consumer supply to the MFD parent's supply.

The authenticated MTU3 node is `/usb0@11201000` at the FDT root, has
`compatible = "mediatek,mtu3"`, and lacks `vbus-supply`. The reviewed OF
population path creates this node through `of_platform_device_create_pdata`
(`drivers/of/platform.c`); it is not shown as an MFD cell child. Therefore the
factory MFD alias callsite does not establish a `vbus` alias for this MTU3
device.

## Active-source comparison and limits

The alias wrappers and the `mfd_add_device` argument order match the active
4.19 sources at the reviewed level. Source hashes are `drivers/mfd/mfd-core.c`
`9ec003483f06a2f5d6e05c23e68048707c73888ec7865c68d3b625224d4a96d1` and
`drivers/of/platform.c`
`78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`. No
source discrepancy or patch was found.

This closes the direct factory call graph for the supply-alias APIs at bounded
reference scope. The follow-up review
`mtu3-vbus-map-name-fallback-image-fdt-review-20261213.md` checked the
captured FDT's regulator names, exact `"vbus"` string references and
regulator-registration callers. It found no static `vbus` provider-name or
consumer-map reference and no MFD alias path for the root-level OF-created
MTU3 node. Indirect/dynamically constructed registrations, actual runtime
alias/map/provider state and the final LK FDT remain unknown. Static only; no
build, test, config generation, device action, boot, or flash was performed.
