# MTK T-PHY NVMEM trim helper

Stock Image: analysis/vendor-artifacts/bl8000/vendor-4.19.Image  
SHA-256: d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35  
Listing: mtk-tphy-nvmem-trim-helper.s  
Helper Image offset: 0x607d58..0x607f44; no KALLSYMS name found.

## Recovered interface

x0 is the T-PHY instance pointer; w1 is a trim slot number in [0,3]. It obtains a per-instance device/property context, uses the slot to index four name pointers at Image 0x19d1658, reads the corresponding nvmem-cell-masks entry and NVMEM u32, normalizes the mask field with __ffs(mask), then directly read-modify-writes a hardware register. It does not store a trim in the T-PHY instance.

The observed call sites are in stock mtk_phy_init:

| Caller offset | Slot | Branch | Result handling |
|---:|---:|---|---|
| 0x6066ac | 1 | USB3 | return value ignored |
| 0x6066b8 | 2 | USB3 | return value ignored |
| 0x6066c4 | 3 | USB3 | return value ignored |
| 0x6067d0 | 0 | USB2 | return value ignored |

Before the USB3 and USB2 call groups, stock checks bit 2 of dynamic-debug descriptor flag bytes at Image offsets 0x1eed66a and 0x1eed642. When set, each branch prints a diagnostic and rejoins immediately before the trim calls (USB3 at 0x60691c -> 0x6066a4; USB2 at 0x606940 -> 0x6067c8). These are logging branches, not trim-enable gates. Do not model them as disable_trim state.

## Slot map from machine code

The name pointer table entries resolve against strings in the same Image. The code validates mask != 0 and (mask >> __ffs(mask)) == range[slot], then reads the NVMEM word. It skips application when the word is zero; otherwise it inserts (word & mask) >> __ffs(mask) into the destination field. A resulting field value of zero is still written if the original word was nonzero. On this successful nonzero-word path it calls `_dev_info` at `0x7fe1d8` with format "%s, %s=0x%x\n" and arguments "phy_efuse_set", cell name and extracted value; reconstructed C uses `dev_info`. Property/mask/NVMEM failures branch directly to return with no local diagnostic; init call sites ignore the return code.

| Slot | Cell name | Validated range | Destination pointer expression | Register field |
|---:|---|---:|---|---|
| 0 | intr_cal | 0x1f | instance +0x20 (USB2 COM) +0x04 | [23:19] |
| 1 | iext_intr_ctrl | 0x3f | instance +0x28 (USB3 PHYA) +0x00 | [15:10] |
| 2 | rx_impsel | 0x1f | instance +0x20 (USB3 PHYD) +0x14 | [28:24] |
| 3 | tx_impsel | 0x1f | instance +0x20 (USB3 PHYD) +0x10 | [28:24] |

The apparent intr_cal / eye_rev6 overlap in the comparison-tree C layout was false: trim data is applied through the bank pointers and not stored at the eye-property offsets. The reconstructed copy removes that trim-field overlay.

### Reachable-call source review (2026-12-01)

Compared `tphy_apply_trim()` against helper `0x607d58..0x607f44` and all four call sites. For the reachable IDs 0..3, current C matches the stock name-table selection, `of_property_match_string`, indexed mask read, zero/`__ffs`/range checks, `nvmem_cell_read_u32`, zero-word skip, `_dev_info` format/arguments, destination register selection, bitfield update, and silent error returns. The caller arguments are exactly slots 1, 2, 3 for USB3 and slot 0 for USB2; all callsite return values are ignored. One unreachable-input difference remains: stock loads the table entry before checking `id <= 3`, while C rejects `id >= 4` before lookup. No stock callsite passes an invalid ID, so this is outside the established boot path but should remain documented if the helper is later exposed or reused.

## Calls inside the helper and recovered symbols

Exact kallsyms lookups in the stock Image resolve the three data-path calls:

| Image offset | Exact symbol | Observed arguments / use |
|---:|---|---|
| `0xdf3bb8` | `of_property_match_string` | OF node, `"nvmem-cell-names"`, selected cell name; returned property index |
| `0xdf3718` | `of_property_read_u32_index` | OF node, `"nvmem-cell-masks"`, index, output mask |
| `0xe4dc08` | `nvmem_cell_read_u32` | device, selected cell name, output word |

The success path calls `_dev_info` at Image offset `0x7fe1d8`, with device, format, `"phy_efuse_set"`, cell name and extracted value. This is an exact kallsyms match in the stock Image. The reconstructed helper now uses `dev_info()` rather than `dev_dbg()` for this success message. The same `_dev_info` wrapper is used by the T-PHY probe's non-fatal proc-root failure message.

## Consequence for reconstruction

Do not keep trim values in `mtk_phy_instance` or overlay them on USB2 eye fields. Keep the binary listing with this note. For the four reachable stock callsite IDs, property/NVMEM behavior, return handling, MMIO ordering/fields, bank pointer offsets and success logging have been source-compared. The only known behavioral difference is handling of an invalid helper ID, which no stock caller supplies. Broader probe/xlate/resource and USB/T-PHY boot closure remain in their respective audit notes. No build, test, boot or flash was performed.

### Authenticated factory FDT inputs and defer boundary (2026-12-12)

The official base-plus-factory-DTBO merged FDT
`analysis/vendor-artifacts/bl8000/lk-main-dtb-overlay0-20261130.fdt` has
SHA-256 `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
Direct `fdtget` reads of the two referenced T-PHY child nodes confirm:

| Factory child | `nvmem-cell-names` | `nvmem-cells` | `nvmem-cell-masks` |
|---|---|---|---|
| `/usb-phy0@11e40000/usb2-phy0@11e40000` | `intr_cal` | `<0xd1>` | `<0x1f>` |
| `/usb-phy0@11e40000/usb3-phy0@11e40700` | `iext_intr_ctrl`, `rx_impsel`, `tx_impsel` | `<0xd2> <0xd2> <0xd2>` | `<0x3f0000> <0x1f00> <0x1f>` |

Active `phy-mtk-tphy.c` SHA-256 at this check is
`cff7159b8a22d3ec71f22131c2ecd71bbb794b1bd5890c6a7edb063cc6256a1d`.
The trims run from `mtk_phy_init()` after a PHY object has been acquired; its
four reachable `tphy_apply_trim()` calls ignore the helper's return. The
helper itself has no error return path into T-PHY probe or provider
registration: missing/invalid property data or an NVMEM read error exits the
helper silently, and successful trim writes update MMIO. Generic `phy_init()`
returns `mtk_phy_init()`'s status, but the trim helper is `void` and does not
change that status. Thus NVMEM cell/provider failure is not a probe-time
`-EPROBE_DEFER` route for this checked chain. This closes the factory-input
mapping and error-propagation boundary only; it does not prove runtime efuse
read success or exact final LK FDT identity.
