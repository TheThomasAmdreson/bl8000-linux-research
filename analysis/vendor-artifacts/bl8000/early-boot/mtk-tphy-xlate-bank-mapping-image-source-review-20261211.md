# MTK T-PHY `mtk_phy_xlate()` and bank mapping — Image/source review

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Function VA / offset: `0xffffff8008685b44` / `0x605b44`  
Exact listing: `mtk-phy-xlate-stock-disassembly-20261203.s`, SHA-256
`e22348438ece499bf5df8d108cdb710e91577e7dec218ccf51663bb6375b9f77`  
Candidate source: `drivers/phy/mediatek/phy-mtk-tphy.c`, SHA-256
`45dbe6ba85d5c1615b7c64019eb9b7a95e0e3d263e8e8c91b4c9d0672e3fc34d`.

## Interface and failure gates

`mtk_phy_xlate(dev, args)` receives `x0=dev`, `x1=struct of_phandle_args *`.
The Image reads `args_count` at `args+8`, the parsed node at `args+0`, and
the first specifier at `args+12`. It reads `tphy` from driver data, `phys[]`
at `tphy+0x20`, and signed `nphys` at `tphy+0x28`. It requires exactly one
cell; scans the instances for `args->np == instance->phy->dev.of_node`; and
returns `ERR_PTR(-EINVAL)` after logging if no instance matches. It stores
the selected type byte at `instance+0x3c` and accepts the four binding values
SATA=1, PCIe=2, USB2=3, USB3=4. Other values fail with `-EINVAL`. The
translator then dispatches on `pdata->version` and returns `instance->phy`;
unsupported version returns `-EINVAL`. No branch in this function returns
`-EPROBE_DEFER`.

## Bank-pointer field map

The instance's bank union begins at `+0x10`:

| Field | Instance offset |
|---|---:|
| U2 `misc` / U3 `spllc` | `+0x10` |
| U2 `fmreg` / U3 `chip` | `+0x18` |
| U2 `com` / U3 `phyd` | `+0x20` |
| U3 `phya` | `+0x28` |

These are the pointers later consumed by T-PHY init/power callbacks. The
offsets follow the raw Image stores and active union layout.

## Version/type pointer construction

All offsets below are added to either the controller SIF mapping or the
per-instance `port_base`; the numerical macro values in the active source
match the immediate additions in the Image:

| Version / type | Stored bank pointers |
|---|---|
| V1 USB2 | `misc=NULL`; `fmreg=sif_base+0x100`; `com=port_base+0` |
| V1 USB3 / PCIe | `spllc=sif_base+0`; `chip=sif_base+0x300`; `phyd=port_base+0`; `phya=port_base+0x200` |
| V1 SATA | `phyd=port_base+0` only |
| V2 USB2 | `misc=port_base+0`; `fmreg=port_base+0x100`; `com=port_base+0x300` |
| V2 USB3 / PCIe | `spllc=port_base+0`; `chip=port_base+0x100`; `phyd=port_base+0x200`; `phya=port_base+0x400` |

Factory instruction groups at `0x605bfc..0x605c1c`,
`0x605c8c..0x605ca4`, `0x605c68..0x605c7c`, and
`0x605c90..0x605c9c` reproduce these pointer stores. They match
`phy_v1_banks_init()` / `phy_v2_banks_init()` and the constants in the active
4.19 source.

## Property parse and V2/SATA edge

The Image enters the inlined property parser only for type value 3 (USB2),
then returns the PHY. This matches `phy_parse_property()`; the factory USB3
and PCIe types skip USB2 eye/BC12 properties. The global type gate accepts
SATA for either version, but `phy_v2_banks_init()` has no SATA case: it logs
`incompatible PHY type` and returns `void`; the caller does not detect that
and still returns the PHY. The active source has the same behavior. This is
an Image-backed V2/SATA edge case, not a confirmed device-tree route.

The authenticated factory merged FDT identifies the provider as
`mediatek,generic-tphy-v2` and its MTU3 consumers request USB2 and USB3
children. Those map to supported V2 branches above. This closes the xlate to
bank-pointer source mapping for the stock USB route; it does not prove that
the exact #103 handoff FDT/provider instance matched the saved tree.

## Limits

Lower register-helper parity, complete xlate property-parser callee parity,
compiler-byte/source identity, exact #103 final FDT/provider-list contents,
and runtime provider success remain open. No source code was changed; no
build, test, config generation, device, boot, or flash action was performed.

## Factory callback pseudocode/xref supplement — 2026-12-13

The saved Ghidra 12.2 project was queried read-only/no-analysis for the
previously missing pseudocode and direct xrefs at factory
`mtk_phy_xlate` `0xffffff8008685b44` (Image offset `0x605b44`). The export is
`mtk-phy-xlate-ghidra-evidence-20261213.json`, SHA-256
`ac8a48cc925ed5d774a747d574a0ed9cf1c5830b6446d97d27c4cce96893778e`; its
raw listing, pseudocode and xref TSV are adjacent. The function covers
`0xffffff8008685b44..0xffffff8008685e37` (189 instructions) and has two
recorded entry references (one data, one call); computed/unrecorded references
are not ruled out.

The added pseudocode confirms the following Image branches against active
`drivers/phy/mediatek/phy-mtk-tphy.c::mtk_phy_xlate()` and the existing bank
mapping above:

- `args_count != 1`, no child instance matching `args->np`, unsupported type,
  and unsupported provider version return `-EINVAL`. The factory USB2/USB3
  FDT specifiers each have one cell and name the instantiated direct T-PHY
  children.
- Type 3 selects the V2 USB2 bank offsets and then runs the USB2-only property
  parser. Type 4 selects V2 USB3 banks and bypasses USB2 properties. For the
  authenticated factory provider version 2, the unusual accepted SATA type
  branch logs `incompatible PHY type` but still returns the instance PHY,
  matching the existing `void` V2-bank helper and caller behavior.
- No checked `mtk_phy_xlate` branch returns `-EPROBE_DEFER`; after provider
  lookup succeeds, this callback either returns the PHY or an `-EINVAL` error.
  Therefore the PHY-provider defer gate is before this function (provider-list
  lookup/owner acquisition), not in T-PHY translation.

No source discrepancy was found and no source patch was made. This closes the
factory callback body/xref facet for the reviewed USB2/USB3 translation edge;
the provider-list's boot-time population and matching provider at a particular
runtime lookup remain unknown. The factory Image SHA and active source hash at
the top of this report remain the comparison identities.
