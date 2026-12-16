# T-PHY child `phy_create()` and optional `phy-supply` — Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Function: `phy_create`, KALLSYMS/Ghidra VA `0xffffff8008685110`, Image offset `0x605110`.  
Active sources: `drivers/phy/phy-core.c` SHA-256 `96f9843155d48f1a6d05855db2ab350586f61738d2bd084d51d1be04982ba649`; `drivers/regulator/core.c` SHA-256 `8e8af5930c48de6389c1f9cdaf5645192888b6554f9d6bf31d7fa4ffff4e0c72`.

## Evidence and retained-data status

The saved raw Image listing is `phy-create-stock-disassembly-20261204.s`
(SHA-256 `0ccec93f8d0273613daeb1bc2e35ac404deabcea3dd11ac20ef5c8fd4705251b`).
It was already present; the address index had no dedicated `phy_create`
entry. The saved Ghidra 12.2 project was queried read-only with
`-noanalysis` for the missing pseudocode and entry xrefs only. Export:
`phy-create-ghidra-evidence-20261212.json`, SHA-256
`d4807aa8b5aceb74318d73f3f2aef8825dd9c37a693be693d04b51fe8ab44c9b`;
text sidecars: `phy-create-ghidra-pseudocode-20261212.c` and
`phy-create-ghidra-xrefs-20261212.tsv`. Ghidra reports three entry references
(two calls, one data reference); computed or otherwise unrecorded references
are not excluded. The managed `devm_phy_create` wrapper's raw listing remains
`devm-phy-create-stock-disassembly-20261204.s`.

## Factory Image behavior

The T-PHY probe passes each direct child node to `devm_phy_create`; its wrapper
calls `phy_create` at `0xffffff80086852fc`. The factory `phy_create` allocates
a zeroed `struct phy`, obtains an ID, initializes the embedded device and
mutex, sets the class/parent and child `of_node`, stores the ops pointer, and
sets the device name. It then calls `_regulator_get()` at
`0xffffff80086ee824` for supply name `phy` with get type `2`
(`OPTIONAL_GET`). The result is stored at `phy+0x3f8`. If it is an error
pointer, only `-EPROBE_DEFER` takes the cleanup/return path; all other errors
are replaced by NULL and execution proceeds to `device_add()`. A successful
device add is followed by runtime-PM setup only when enabled on the parent.

The relevant branches are Image VA `0xffffff80086851f8` (optional regulator
call), `0xffffff8008685204` (error-pointer gate), `0xffffff8008685208`
(`-EPROBE_DEFER` comparison), and `0xffffff8008685214` (defer return). This is
the resource edge that could otherwise keep the T-PHY probe from reaching
provider registration.

## Authenticated factory FDT and source comparison

The authenticated factory base-plus-DTBO FDT is
`lk-main-dtb-overlay0-20261130.fdt`, SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`. Its
enabled U2/U3 children are
`/usb-phy0@11e40000/usb2-phy0@11e40000` and
`/usb-phy0@11e40000/usb3-phy0@11e40700`. Direct `fdtget -p` inspection lists
their properties and neither child has `phy-supply`. The T-PHY probe passes
those child nodes to `devm_phy_create`, so these are the nodes used for the
optional `phy` regulator lookup.

Active `phy-core.c::phy_create()` (`phy-core.c:770–827`) has the same
allocation, child-node assignment, optional regulator call, special
`-EPROBE_DEFER` propagation, normalization of other regulator errors to
NULL, device-add and runtime-PM order. Active `regulator_get_optional()`
calls `_regulator_get(..., OPTIONAL_GET)`; `regulator_dev_lookup()` returns
`-ENODEV` when no supply mapping/name matches, and `_regulator_get()` does not
select the normal-get dummy fallback for this optional request. Thus absent
factory `phy-supply` is a tolerated `-ENODEV`/NULL outcome and does not by
itself defer T-PHY child creation. No Image/source mismatch or source edit was
found.

## Limits

This closes the optional child-supply branch for the authenticated merged
FDT. It does not prove that the exact same FDT, provider registration state,
or regulator state reached an individual runtime boot, and it does not explain
any #103 event. Other T-PHY child-creation, clock, resource-map, NVMEM and
provider-registration failures remain governed by their own reviewed or
unclosed branches. No build, test, config generation, device action, boot or
flash was performed.
