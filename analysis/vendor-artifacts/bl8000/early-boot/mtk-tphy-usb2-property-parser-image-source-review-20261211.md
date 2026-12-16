# MTK T-PHY USB2 property parser — Image/source review

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image listing: `mtk-phy-xlate-stock-disassembly-20261203.s`  
Parser is inlined in `mtk_phy_xlate()` at Image offsets `0x605ce8..0x605dd8`; the type gate is at `0x605cdc..0x605ce4`.  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/phy/mediatek/phy-mtk-tphy.c`.

## Image-derived behavior

The translator loads the selected instance type from `instance+0x3c`, compares
it to 3 (USB2), and skips the property block for every other type. For USB2,
the Image first calls the bool-property helper for `mediatek,bc12` and stores
the low result byte at `instance+0x64` (decimal 100). It then invokes the
single-u32 property helper (fourth argument/count is 1) for the following
name/destination pairs:

| Read order | Property | Instance offset | Reconstructed field |
|---:|---|---:|---|
| 1 | `mediatek,eye-src` | `+0x40` | `eye_src` |
| 2 | `mediatek,eye-vrt` | `+0x44` | `eye_vrt` |
| 3 | `mediatek,eye-term` | `+0x48` | `eye_term` |
| 4 | `mediatek,eye-rev6` | `+0x4c` | `eye_rev6` |
| 5 | `mediatek,eye-disc` | `+0x50` | `eye_disc` |
| 6 | `mediatek,rx-sqth` | `+0x58` | `rx_sqth` |
| 7 | `mediatek,fsrxlvl` | `+0x54` | `fsrxlvl` |
| 8 | `mediatek,eq-leq-shift` | `+0x5c` | `stock_field_5c` |
| 9 | `mediatek,rev4` | `+0x60` | `rev4` |

The order-six/seven destinations are intentionally not ascending: the Image
reads `rx-sqth` before `fsrxlvl`, while writing the former at `+0x58` and the
latter at `+0x54`. Raw string offsets corroborate the ADRP/ADD references in
the listing: `rx-sqth` `0x17795ca`, `fsrxlvl` `0x17feb8b`, and
`eq-leq-shift` `0x17795db`. The other parser names likewise resolve to their
listed Image strings (`eye-src` `0x16f3a16`, `eye-vrt` `0x16cdbb3`,
`eye-term` `0x190ba49`, `eye-rev6` `0x179ff78`, `eye-disc` `0x18ac872`,
`rev4` `0x1706e3b`, `bc12` `0x1886423`).

## Source comparison and correction

The AArch64 layout of the reconstructed `struct mtk_phy_instance` places the
PHY pointer at `+0x00`, port base at `+0x08`, bank union at `+0x10`, reference
clock at `+0x30`, index at `+0x38`, type at `+0x3c`, tuning fields beginning
at `+0x40`, `rev4` at `+0x60`, and `bc12_en` at `+0x64`. The field offsets
and all nine property-to-field mappings match the Image.

One real source-order discrepancy was found: `phy_parse_property()` read
`fsrxlvl` before `rx-sqth`, unlike the Image's two helper calls. Reordered
those two independent reads to match the factory instruction order. The
separate USB-host `mtk_phy_set_mode()` path already reads `rx-sqth` before
`fsrxlvl`, consistent with this ordering. The `eq-leq-shift` property writes
the raw `+0x5c` slot, which the USB3 power-on path also consumes; the stock
USB3 xlate branch skips this USB2 parser. Preserve the observed shared slot
and do not rename it based only on the property name.

## Property API path in active source

`device_property_read_bool()` is an inline wrapper for
`device_property_present()`. The latter gets the device's firmware node and
calls `fwnode_property_present()`; the OF node's operations route this to
`of_property_read_bool()`. For each u32 call, the inline
`device_property_read_u32()` wrapper supplies `nval=1` to
`device_property_read_u32_array()`, which dispatches through the device's
fwnode to `of_fwnode_property_read_int_array()` and then
`of_property_read_u32_array()`. That OF inline wrapper requests one element
from `of_property_read_variable_u32_array()`. For an OF-backed PHY device
(required by the translator's node identity match), property read errors
propagate through these wrappers; the T-PHY parser ignores those returns.
This API route is established by active 4.19 source. Exact Image instruction
slices for `dev_fwnode()`, the device bool-property call,
`device_property_read_u32_array()`, and the generic fwnode integer-array
dispatcher now match the corresponding active source control flow and
arguments; see `tphy-device-property-helper-image-source-review-20261211.md`.
The concrete callback pointers in the `of_fwnode_ops` table are not yet
independently resolved from Image, so do not mark that table-to-callback edge
instruction-closed.

## Stock USB2 child property values

Read the authenticated official boot-base + factory DTBO merge
`analysis/vendor-artifacts/bl8000/lk-main-dtb-overlay0-20261130.fdt`
(SHA-256 `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`)
directly with `fdtget`. On
`/usb-phy0@11e40000/usb2-phy0@11e40000`, the properties present are
`eye-vrt=6`, `eye-term=6`, `eye-rev6=1`, `eye-disc=7`, `rx-sqth=5`, and
`rev4=1`. `bc12`, `eye-src`, `fsrxlvl`, and `eq-leq-shift` are absent. The
captured live Android stock DTS at
`diagnostics/hardware/device-tree-live.dts` (SHA-256
`98929fe92be126321e4df6bd0e2ec4c9d674beabf5ff1b0a57bb6930d2e4e9e4`) shows
the same six present properties and additionally documents HOST-mode eye
properties; the four absent properties are absent there too. The official
merge and live capture are corroborating stock inputs, but neither establishes
the exact final LK FDT for experimental #103.

The candidate source allocates each instance with `devm_kzalloc`; on initial
USB2 xlate the absent optional u32 reads leave their zero-initialized fields
unchanged because their return values are ignored, and absent BC12 evaluates
false. This derives expected initial field values from the stock input plus
the source allocation/read path; it does not prove #103 used those exact
values or that later HOST-mode reloads did not replace some of them.

## Scope and limits

This closes the Image-backed USB2 property names, destination offsets, and
read order for the inline xlate parser, plus the selected generic property
wrapper/dispatcher paths at semantic scope. It does not establish exact #103
runtime DT property values, concrete OF ops-table callback target addresses,
or byte identity of a future compiled object. No build, config generation,
test, device operation, boot, or flash was done.
