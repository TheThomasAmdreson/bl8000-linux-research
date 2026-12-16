# T-PHY device-property helpers — factory Image/source review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Saved raw listing: `device-property-helpers-stock-disassembly-20261211.s`, SHA-256 `5420e5cf30e2aa82378c44b054c8797dddf0e5e5de9512e052021eba95d1fe90`  
Source roots: `sources/linux-4.19.191-stock-reconstruction/include/linux/property.h`, `drivers/base/property.c`, `drivers/of/property.c`, `include/linux/of.h`, and `drivers/of/base.c`.

## Factory call edges from the USB2 xlate parser

The saved xlate listing at Image `0x605cf8` calls `0x80d530` with
`x0=instance->phy->dev`, `x1="mediatek,bc12"`; the result is reduced to bit 0
and stored at `instance+0x64`. The nine u32 calls target `0x80d814`, with
`x0=device`, `x1=property string`, `x2=destination`, and `w3=1`.

The corresponding absolute Image helpers and behavior are:

| Factory Image VA / range | ABI and behavior | Active source counterpart |
|---|---|---|
| `0xffffff800888d518..0xffffff800888d52c` | `x0=device`; return `&dev->of_node->fwnode` when `of_node` is set, otherwise `dev->fwnode`. | `dev_fwnode()` in `drivers/base/property.c`. |
| `0xffffff800888d530..0xffffff800888d654` | `x0=device`, `x1=property`; obtains firmware node, calls `ops->property_present`, and if false checks `fwnode->secondary` and calls that operation. Returns normalized bool. CFI range guards protect indirect callbacks. | `device_property_present()` / `fwnode_property_present()` in `drivers/base/property.c`; `device_property_read_bool()` is the inline caller in `include/linux/property.h`. |
| `0xffffff800888d658..0xffffff800888d768` | `x0=fwnode`, `x1=property`; calls `ops->property_present`, then falls back to secondary on false. | `fwnode_property_present()` in `drivers/base/property.c`. |
| `0xffffff800888d814..0xffffff800888d844` | `x0=device`, `x1=name`, `x2=output`, `w3=count`; obtains firmware node, sets `w2=4` (u32 element size), and calls `0xffffff800888db44`. | `device_property_read_u32_array()` plus inline `device_property_read_u32()` in `drivers/base/property.c` and `include/linux/property.h`. The Image's xlate caller passes count 1. |
| `0xffffff800888db44..0xffffff800888dcd8` | Generic integer-array dispatcher: `x0=fwnode`, `x1=name`, `w2=element size`, `x3=output`, `x4=count`; invokes `ops->property_read_int_array`. Only `-EINVAL` triggers a retry through `fwnode->secondary`; missing fwnode/operation returns `-EINVAL`/`-ENXIO` as observed. CFI guards check both callback paths. | `fwnode_property_read_int_array()` in `drivers/base/property.c`. |

These selected wrapper/dispatch bodies match active 4.19 source at bounded
control-flow/argument scope, including the secondary-fwnode fallback rule.
The USB2 xlate parser intentionally ignores the u32 helper return values, so
the previously established zero-initialized fields stay unchanged for absent
factory properties. Its BC12 bool read is false when the property is absent.

## OF-backed behavior and limits

The T-PHY translator matches the parsed OF child node to `phy->dev.of_node`.
Active `dev_fwnode()` therefore selects that child's OF fwnode for the factory
stock route. The OF fwnode operations in active `drivers/of/property.c` map
presence through `of_property_read_bool()` → `of_find_property()`, and integer
reads through `of_property_read_u32_array()` →
`of_property_read_variable_u32_array()`. The latter variable-u32 routine,
`of_find_property()`, and their lower OF lookup/decode logic have separate
factory Image/source reviews in
`of-tree-property-helpers-image-source-review-20261211.md`.

The initial wrapper listing did not independently recover the concrete
callback pointers. This gap is now closed for the two T-PHY operations by
`of-fwnode-ops-callback-address-image-source-review-20261211.md`, which maps
the exact factory table slots through CFI jump entries to both callback body
addresses and compares their bounded source routes. Exact #103 final
FDT/runtime property state remains unknown. No source was changed; no build,
test, config generation, device, boot, or flash action was performed.
