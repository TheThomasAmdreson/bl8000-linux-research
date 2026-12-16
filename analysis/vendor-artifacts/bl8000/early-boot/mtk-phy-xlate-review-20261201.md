# BL8000 MTK T-PHY xlate and bank selection review

Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Stock symbol: `mtk_phy_xlate$0ae67f2d6b707bc6d41bca9e28dbff1d`, Image offset `0x605b44`  
Listing: `mtk-phy-xlate.s`  
Reconstruction: `sources/linux-4.19.191-stock-reconstruction/drivers/phy/mediatek/phy-mtk-tphy.c`

## Interface and validation

`mtk_phy_xlate(dev, args)` is registered through `devm_of_phy_provider_register(dev, mtk_phy_xlate)`. Stock requires `args->args_count == 1`; it scans the provider's `phys[]` entries for `args->np == phys[i]->phy->dev.of_node`; then stores the low byte of `args[0]` in `instance->type`. The accepted binding type values are the DT constants SATA=1, PCIe=2, USB2=3, USB3=4 (`include/dt-bindings/phy/phy.h`). A missing node or unsupported type returns `ERR_PTR(-EINVAL)` after the stock diagnostic path. The reconstructed `mtk_phy_xlate()` has the same validation order, lookup condition, type storage, and return behavior.

## Bank pointer mapping

The binary chooses bank setup using `tphy->pdata->version` at controller `+0x18`, then type at instance `+0x3c`. Current source's V1/V2 helpers match the pointer writes visible in the listing:

| Version/type | Stock bank pointers relative to base | Source helper |
|---|---|---|
| V1 SATA (1) | `phyd = port_base + 0x000` | `phy_v1_banks_init` |
| V1 PCIe (2) | `spllc = sif_base + 0x000`, `chip = sif_base + 0x300`, `phyd = port_base + 0x000`, `phya = port_base + 0x200` | same |
| V1 USB2 (3) | `fmreg = sif_base + 0x100`, `com = port_base + 0x000` | same |
| V1 USB3 (4) | same bank pattern as PCIe | same |
| V2 SATA (1) | rejected by V2 switch; emits incompatible-type diagnostic | same |
| V2 PCIe (2) | `spllc/chip/phyd/phya = port_base + 0x000/0x100/0x200/0x400` | `phy_v2_banks_init` |
| V2 USB2 (3) | `misc/fmreg/com = port_base + 0x000/0x100/0x300` | same |
| V2 USB3 (4) | same bank pattern as PCIe | same |

V1 bank setup is a four-entry jump table. V2 setup is a direct type switch. Unsupported V2 SATA does not make xlate return an error: stock logs in the bank helper, returns to xlate, parses properties (which are a no-op for non-USB2), and returns the PHY. This nuance is preserved by the current `void phy_v2_banks_init()` helper and xlate caller.

The captured stock live DT selects `mediatek,generic-tphy-v2`, so probe chooses `tphy_v2_pdata`; see `early-boot/mtk-tphy-probe-review-20261201.md` for the DT hashes and child tuples. In that captured tree, USB2/USB3 bank pointers are all offsets from their respective child `port_base`, and the parent has no SIF resource. Since V2 bank setup never dereferences `sif_base`, this is consistent. V1 uses the separate shared-SIF/per-port mapping shown above and should not be substituted for this handset DT.

## Property parsing and operations table

After bank init stock calls `phy_parse_property(tphy, instance)` and then returns `instance->phy`. The assembly enters property reads only for type 3 (USB2), matching the current helper's `if (instance->type != PHY_TYPE_USB2) return`. The provider's exact Image `phy_ops` pointer table is resolved below; its callback order and NULL slots match the reconstructed struct and initializer.

### Exact stock `mtk_tphy_ops` table

The USB KALLSYMS map names `mtk_tphy_ops` at runtime VA
`0xffffff8009a51610` / Image offset `0x019d1610`. Reading the 72-byte object
directly from the captured Image gives the following 64-bit fields:

| Offset | Raw pointer | Resolved callback/field |
|---:|---:|---|
| `+0x00` | `0xffffff8009266a20` | `mtk_phy_init.cfi_jt` |
| `+0x08` | `0xffffff80092669f8` | `mtk_phy_exit.cfi_jt` |
| `+0x10` | `0xffffff8009266a0c` | `mtk_phy_power_on.cfi_jt` |
| `+0x18` | `0xffffff80092669dc` | `mtk_phy_power_off.cfi_jt` |
| `+0x20` | `0xffffff80092535cc` | `mtk_phy_set_mode.cfi_jt` |
| `+0x28` | `0xffffff80092669e8` | `mtk_phy_get_mode_ext.cfi_jt` |
| `+0x30` | `0` | `.reset = NULL` |
| `+0x38` | `0` | `.calibrate = NULL` |
| `+0x40` | `0` | `.owner = NULL` for this built-in object |

The targets resolve to CFI thunks in `vendor-kallsyms-usb-20261130.txt`; each
thunk forwards to the corresponding function body listed in the T-PHY symbol
map. The object ends at `+0x48`; following words in the Image are adjacent
rodata and are not `phy_ops` fields. This directly verifies callback pointer
order and table extent rather than inferring them from pseudocode or source.

## Review result and remaining issues

### Exact xlate diagnostic callsites (2026-12-02)

The stock Image listing resolves each diagnostic branch and logger target. The
three calls below all target exact KALLSYMS `_dev_err` at Image offset
`0x802708`; strings are addressed from the Image rodata offsets shown here.

| Branch / callsite | Image string offset and text | Stock outcome | Reconstructed expression |
|---|---|---|---|
| `0x605b9c..0x605ba4` → `0x605c28` | `0x18e5aca` `invalid number of cells in 'phy' property` | `args_count != 1`; log then return `ERR_PTR(-EINVAL)` | `dev_err(dev, ...); return ERR_PTR(-EINVAL);` |
| no matching child at `0x605c20` → `0x605c28` | `0x171a5cf` `failed to find appropriate phy` | log then return `ERR_PTR(-EINVAL)` | same |
| unsupported binding type at `0x605c40` → `0x605c48` | `0x185fc95` `unsupported device type: %d` | log then branch to common `-EINVAL` return; `instance->type` has already received low byte of `args[0]` | same, with stored `instance->type` |
| V2 SATA / invalid version-type branch `0x605c80` → `0x605c28` | `0x18e5a96` `incompatible PHY type` | log but continue through property handling and return the PHY; this is not the common error return | `dev_err(...);` in the void bank helper |

This confirms the error-level choice and control-flow distinction for all four
xlate diagnostics. In particular, `incompatible PHY type` is diagnostic-only,
while the other three paths return `-EINVAL`. The captured handset DT uses V2
USB2/USB3 and therefore does not take the V2 SATA diagnostic branch.

No mismatch was found in the xlate validation, type handling, V1/V2 bank pointer formulas, USB2-only parse gate, or the `mtk_tphy_ops` callback table layout. This is not closure of probe: exact boot DT compatible and resource attribution, `sif_res` optionality, clock error/defer paths, child iteration/cleanup, procfs behavior, provider registration, and binary/source diagnostic parity remain open. No build, test, device operation, boot, or flash was performed.

### Static source-semantic closure of `mtk_phy_xlate` — 2026-12-05

The full bounded Image body at `0x605b44..0x605e38` is retained in
`mtk-phy-xlate-stock-disassembly-20261203.s` (SHA-256
`e22348438ece499bf5df8d108cdb710e91577e7dec218ccf51663bb6375b9f77`).
Rechecking it against active `phy-mtk-tphy.c` confirms the cell-count guard,
child-node identity scan, low-byte type store, unsupported-type errors,
V1/V2 bank selection and pointer offsets, V2 SATA diagnostic-only behavior,
USB2-only property parser, property read destinations/order, and returned PHY
pointer. The ops table layout and exact logger targets/diagnostics are covered
above. No source-semantic mismatch remains in `mtk_phy_xlate` for the reviewed
Image/configuration. This is not compiler-byte parity or proof that a specific
provider/FDT state occurred on #103; the final LK handoff remains unknown. No
build, test, boot, flash, or device operation was performed.
