# Stock generic PHY mode API audit

Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Bounded disassembly: `phy-mode-api.s`; MTK callbacks: `mtk-tphy-mode-callbacks.s`.

## Recovered generic interface

The body at Image offset `0x604678` has the `phy_set_mode_ext` ABI:

- `x0 = struct phy *`, `w1 = enum phy_mode`, `w2 = int submode`.
- It reads `phy->ops` at `phy+0x3c0`, then the `set_mode` callback at `ops+0x20`.
- It locks the PHY mutex at `phy+0x3c8`, invokes the callback as `(phy, mode, submode)`, and if the callback returns zero stores `mode` at `phy+0x3f4` (`attrs.mode`).
- Null PHY or absent callback returns 0. An invalid callback pointer enters the CFI failure path before the indirect call.

The adjacent helper bodies establish the stock `phy_ops` layout:

| Offset in `phy_ops` | Field | Image evidence |
|---:|---|---|
| `+0x20` | `set_mode(phy, mode, submode)` | `0x604678` |
| `+0x28` | `get_mode_ext(phy)` | `0x60473c` |
| `+0x30` | `reset(phy)` | `0x6047e0` |
| `+0x38` | `calibrate(phy)` | next helper after `0x6047e0` |

`0x60473c` calls `get_mode_ext` under the same mutex and returns `attrs.mode` when the callback returns zero. No callback or a null PHY returns zero. `phy_reset` at `0x6047e0` uses the `ops+0x30` slot under the mutex. The recovered structure therefore includes `get_mode_ext` between `set_mode` and `reset`; this is required to preserve these offsets.

The BL8000 role callback calls the mode helper directly for each PHY: callsite `0xc2d748` passes `(phy, 6, 0)` (`PHY_MODE_USB_DEVICE` under the 4.19 mode numbering), and callsite `0xc2d8bc` passes `(phy, 1, 0)` (`PHY_MODE_USB_HOST`). See `ssusb-role-switch.s` for the parent flow.

## MTK T-PHY evidence

- `mtk_phy_set_mode` at `0x607410` accepts three arguments. It checks `instance->type == 3` (USB2) and consumes the third argument in its branch logic; this is not the old two-argument callback.
- `mtk_phy_get_mode_ext` at `0x607b14` accepts `struct phy *`, resolves the MTK instance, and for type 3 reads `u2_banks.com + 0x68`. If bits 31:30 are nonzero, it returns enum value 12; otherwise it returns 11. The stock enum ordering and the same meanings in the architecture comparison tree identify these as `PHY_MODE_UART` and `PHY_MODE_USB_OTG` respectively. Other PHY types return 0.
- The generic helper maps values 11/12 back to the cached `attrs.mode` only when the T-PHY getter returns zero; nonzero values are returned directly.
- The `mtk_phy_xlate` body (`0x605b44..0x605e38`, listing `mtk-phy-xlate.s`) parses the USB2 type (`type==3`) property values into instance-relative fields:

| Offset | Property / state | Source evidence |
|---:|---|---|
| `+0x64` | `mediatek,bc12` boolean | `device_property_read_bool`, result stored as byte |
| `+0x40` | `mediatek,eye-src` | `device_property_read_u32[_array]` |
| `+0x44` | `mediatek,eye-vrt` | same |
| `+0x48` | `mediatek,eye-term` | same |
| `+0x4c` | `mediatek,eye-rev6` | same |
| `+0x50` | `mediatek,eye-disc` | same |
| `+0x58` | `mediatek,rx-sqth` | same |
| `+0x54` | `mediatek,fsrxlvl` | same |
| `+0x5c` | `mediatek,eq-leq-shift` | same |
| `+0x60` | `mediatek,rev4` | same |

- `u2_phy_props_set` is called from stock `mtk_phy_init` at `0x6067d8`, `mtk_phy_power_on` at `0x607054`, and the role mode setter at `0x607834`. Before its writes it debug-logs BC12, eye-src/vrt/term/rev6/disc. Its direct RMWs map eye-src to `com+0x14[14:12]`, eye-vrt/term to `com+0x04[14:12]/[10:8]`, eye-rev6/disc/rx-sqth to `com+0x18[31:30]/[7:4]/[3:0]`, fsrxlvl to `com+0x08[3]`, and rev4 to `com+0x18[28]`; BC12 gates `com+0x80[0]`. The xlate function parses `mediatek,eq-leq-shift` into instance `+0x5c` only for type 3 (USB2). A different path, `mtk_phy_power_on` type 4 (USB3), reads the same raw offset and, if nonzero, writes its low three bits to PHYD `+0xdc[26:24]`. That type-4 path is now reconciled: instance allocation is zeroed (`0x70` bytes), the xlate parser is type-3-only, and the host-mode property reload is also behind the type-3 mode dispatch. Thus the inspected stock T-PHY setup does not populate `+0x5c` for type 4; the optional U3 write is retained but not reached under normal setup. This is static call-path reasoning, not proof against an external writer.
- The formerly unknown helper `0x607d58` is an NVMEM trim applier, not an instance-field reader. It takes `(mtk_phy_instance *, slot)`; slot indexes a four-pointer name table at `0x19d1658` (`intr_cal`, `iext_intr_ctrl`, `rx_impsel`, `tx_impsel`). It finds the corresponding `nvmem-cell-names` entry, reads the parallel `nvmem-cell-masks` value, validates its normalized range (`0x1f`, `0x3f`, `0x1f`, `0x1f`), calls the NVMEM u32 reader, extracts the masked field, and updates MMIO directly. The body is retained in `mtk-tphy-nvmem-trim-helper.s`.

| Slot | Cell | Destination from stock instance-relative pointers | Destination bits |
|---:|---|---|---|
| 0 | `intr_cal` | USB2 `com + 0x04` | `[23:19]` |
| 1 | `iext_intr_ctrl` | USB3 `phya + 0x00` | `[15:10]` |
| 2 | `rx_impsel` | USB3 `phyd + 0x14` | `[28:24]` |
| 3 | `tx_impsel` | USB3 `phyd + 0x10` | `[28:24]` |

Stock init calls slots 1–3 in the USB3 branch at `0x6066a4..0x6066c4` and slot 0 in the USB2 branch at `0x6067c8..0x6067d0`; before each call group a dynamic-debug descriptor flag is checked (`0x1eed66a` or `0x1eed642`). If enabled, code prints a diagnostic and rejoins at the trim calls; these flags do not gate trim application. The caller ignores the helper's return value. This resolves the suspected `intr_cal`/`eye_rev6` field collision: the stock helper never stores a trim in `mtk_phy_instance`, so the earlier union was an unsupported comparison-tree artifact. The reconstruction copy now removes those trim aliases and applies NVMEM values directly to the corresponding registers. Exact helper error/logging behavior remains open and the source change remains provisional.
- In the mode-zero submode branch, `PHY_MODE_USB_HOST (1)` loads host-specific `host-eye-src/vrt/term/rev6/disc`, `rx-sqth`, `fsrxlvl`, `eq-leq-shift`, and `rev4`; `PHY_MODE_USB_DEVICE (6)` reloads the generic `eye-*` properties. The callback then applies the common property helper before committing U2PHYDTM1. Property strings and stores are visible in `0x6076d8..0x607834` (host) and `0x607750..0x607838` (device).
- The exact function body for USB role calls passes submode zero, so it follows the main mode-selection branch. Nonzero submode cases 1–6 have now been mapped from the callback's jump table and are implemented in the reconstruction copy:

| Submode | Stock register effect |
|---:|---|
| 1 | set ACR6 bit 23 (`com+0x18`) |
| 2 | clear ACR6 bit 23 |
| 3 | set DTM0 bits 7:6 (`com+0x68`); clear ACR6 bits 25 and 23 |
| 4 | clear DTM0 bits 7:6; set ACR6 bits 25 and 23 |
| 5 | set ACR3 bits 12 and 9 (`com+0x1c`) |
| 6 | clear ACR3 bits 12 and 9 |

These cases match the direct stock RMW sequences at `0x607480..0x6076d4`; enum names are local reconstruction labels, while the numeric submode values and register effects are binary evidence. Probe/init/config parity remains open.

### Main mode table (`submode == 0`)

The halfword jump table at Image `0x19d1140`, relative to dispatch base `0x6074fc`, gives this complete mode map. `mtk_phy_set_mode` returns zero even for table entries that have no register case.

| `mode` | 4.19 enum | Target | Observed effect |
|---:|---|---:|---|
| 0 | `PHY_MODE_INVALID` | `0x6074fc` | `U2PHYDTM1 = (old & 0xffffffc1) \| 0x211` |
| 1 | `PHY_MODE_USB_HOST` | `0x6076d8` | Read host tuning properties, apply common U2 properties, set `FORCE_IDDIG` and clear `RG_IDDIG` in `U2PHYDTM1` |
| 2–5 | USB host LS/FS/HS/SS | `0x607b00` | no register operation; return 0 |
| 6 | `PHY_MODE_USB_DEVICE` | `0x607750` | Read generic eye properties, apply common U2 properties, set `FORCE_IDDIG` and `RG_IDDIG` in `U2PHYDTM1` |
| 7–10 | USB device LS/FS/HS/SS | `0x607b00` | no register operation; return 0 |
| 11 | `PHY_MODE_USB_OTG` | `0x60783c` | Clear `FORCE_IDDIG`/`RG_IDDIG` in `U2PHYDTM1`; clear DTM0 with mask `0x3bffffff` (UART mode and force-UART are among cleared bits) |
| 12 | `PHY_MODE_UART` | `0x60788c` | Clear ACR6 bit 23; set DTM0 bit 3 and bit 18; set DTM0[31:30]=1; clear bit 29; set bits 28, 27, 26, 17, 16; set ACR4 bit 17; clear DTM0 bits 7:6 |

The mode jump table and each target are direct binary evidence. For UART, several fields lack a recovered BL8000 symbolic name; the reconstruction intentionally labels those fields by register and bit number rather than borrowing names from another SoC. The operation order follows the repeated RMWs in `mtk-tphy-mode-callbacks.s`. In particular the prior source helper did not implement mode 0 or UART and did not clear DTM0's UART state on OTG; the reconstruction copy now includes those effects.

## Source reconstruction state

In `sources/linux-4.19.191-stock-reconstruction` the generic helper declarations/implementations, `phy_ops` field order, callback signatures, enum `PHY_MODE_UART`, T-PHY mode getter, main mode dispatch, submode 1–6 register operations, USB2 tuning-property fields, and HOST/DEVICE property reload/apply path have been updated from exact Image observations. Existing `set_mode` callback signatures across PHY drivers were widened to accept the stock third argument; drivers that do not use it retain their prior mode behavior. The T-PHY mode patch instruction-by-instruction source review is now closed by the 2026-12-11 continuation and no build has been run.

Remaining gaps: finish the instruction-by-instruction review of the reconstructed mode callback, finish stock MTK T-PHY probe/init/config parity, then establish the USB/T-PHY resource and initcall closure. The three trim helper callees are now exact kallsyms matches (`of_property_match_string`, `of_property_read_u32_index`, `nvmem_cell_read_u32`); see `mtk-tphy-nvmem-trim-analysis-20261201.md`. This note records static evidence only. No build/boot/flash was performed.

### T-PHY `set_mode` nonzero-submode diagnostic restored — 2026-12-05

Final pass over `mtk_phy_set_mode` entry instructions found one source-level
diagnostic omission that was not listed in the mode/register tables above.
For USB2 type (`instance->type == 3`), every nonzero `submode` first calls
`_dev_info` at Image `0x607438..0x607458`, with `x0=phy->dev`, format at
`0x174003c` (`"%s submode(%d)"`), `x2` string at `0x179ff5b`
(`"u2_phy_instance_set_mode_ext"`), and `w3=submode`; only then does the
range check dispatch values 1–6 or return successfully for out-of-range
values. Primary source previously called `u2_phy_instance_set_mode_ext()`
without this message. Added the matching `dev_info()` immediately before the
helper in `phy-mtk-tphy.c`; it does not change MMIO or error behavior. The
bounded listing SHA-256 is `9895b207ec3448d8361228805bbce78ad4a902537ab2792e4b92b46a511bc987`.
This closes that diagnostic edge only; full probe/provider/clock/resource and
compiler parity, and exact #103 handoff DT, remain open. No build/test/device/
flash/reboot was performed.

### Full `mtk_phy_set_mode` source-to-Image pass — 2026-12-11

Rechecked the complete mode callback against the factory instruction export,
including the separately retained full `u2_phy_props_set` tail. Factory Image
SHA-256 is `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`;
the callback/getter listing is `mtk-tphy-mode-callbacks.s` (SHA-256
`9895b207ec3448d8361228805bbce78ad4a902537ab2792e4b92b46a511bc987`), and
the complete common-property helper is `mtk-tphy-u2-props-set-full.s` (SHA-256
`f74721f42141cce3075be3fdbf44246b8dbd4bad1773a96f5af6f40acfa42949`).
Compared active `drivers/phy/mediatek/phy-mtk-tphy.c` SHA-256
`45dbe6ba85d5c1615b7c64019eb9b7a95e0e3d263e8e8c91b4c9d0672e3fc34d`.

The callback at Image `0x607410` receives `(struct phy *phy, enum phy_mode
mode, int submode)` in `x0/w1/w2`. It resolves `instance=phy_get_drvdata(phy)`
and `tphy=dev_get_drvdata(phy->dev.parent)`. The initial type check is exactly
`instance->type == 3` (USB2); all other T-PHY types return zero without writes.
For USB2, nonzero `submode` logs the exact diagnostic, dispatches values 1–6
to the six binary-identified D+/D− pull-up/down and BC1.2 operations, and
returns success for unsupported values. This matches the source switch and
the `MTK_PHY_MODE_*` values.

For `submode == 0`, the 13-value mode dispatch (0 through 12) matches source behavior:
INVALID applies `(DTM1 & 0xffffffc1) | 0x211`; HOST reads the nine
host-specific tuning properties in source order, applies the common property
helper, then sets `FORCE_IDDIG` and clears `RG_IDDIG`; DEVICE reads the five
generic eye properties, applies the same helper, then sets both ID bits;
USB OTG clears both ID bits and clears DTM0 with mask `0x3bffffff`; UART
performs the ACR6/DTM0/ACR4 sequence and returns without writing DTM1; speed-
qualified host/device modes and unrecognized table values have no register
effect and return zero. Image offsets and register formulas agree with the
source helpers. The common helper's nine conditional field writes and order
are independently covered by the complete listing noted above.

The getter at `0x607b14` takes `phy`, returns zero for non-USB2 types, and for
USB2 reads DTM0 `[31:30]`: zero yields mode 11 (`USB_OTG`), nonzero yields
mode 12 (`UART`). This matches `mtk_phy_get_mode_ext()` and the generic PHY
wrapper's nonzero-mode return path. No source semantic mismatch was found in
the complete mode callback/getter slice. This supersedes the earlier note
that the mode callback still required a full instruction-by-instruction
review; compiler-level identity, other T-PHY init/power callbacks, probe and
provider runtime success, exact #103 handoff FDT, and overall loading closure
remain open. No source edit, build, test, config generation, device action or
flash was performed.

### Audit boundary correction — `u2_phy_props_set` listing truncation — 2026-12-05

The retained `mtk-tphy-mode-callbacks.s` file has 522 lines and ends at
Image `0x607c1c`, in the middle of the `eye-term` register update in
`u2_phy_props_set` (`0x607b58`). It therefore does **not** contain the helper
epilogue or the `eye-rev6`, `eye-disc`, `rx-sqth`, `rev4`, or `fsrxlvl`
operations. Their register mapping is still supported by the reconstruction
source and earlier analysis notes, but this particular listing cannot be cited
as complete instruction-level confirmation of their order or exact masks.
Those claims remain provisional until the remaining factory instructions are
recovered. A focused REA analysis was started against the factory Image with
SHA-256 above; no result had returned when this correction was recorded.
Do not treat Xiaomi or the same-device candidate source as a substitute for
the missing factory instructions. No build, test, or device operation.

### Superseding closure — complete factory `u2_phy_props_set` body — 2026-12-05

Recovered the omitted tail directly from the same factory Image, without using
donor source: wrapped the unchanged raw Image as a temporary ARM64 ELF object
for disassembly, then emitted `mtk-tphy-u2-props-set-full.s`. The Image
SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; the
complete function listing SHA-256 is
`f74721f42141cce3075be3fdbf44246b8dbd4bad1773a96f5af6f40acfa42949`.
The function spans `0x607b58..0x607d54`; its diagnostic call at `0x607b98`
passes the instance device, format/name pointers, and property values from
instance offsets `+0x64`, `+0x40..+0x50`.

The full Image sequence now confirms the nine conditional updates and their
order: `bc12_en +0x64` → COM `+0x80` bit 0; `eye_src +0x40` → `+0x14[14:12]`;
`eye_vrt +0x44` → `+0x04[14:12]`; `eye_term +0x48` → `+0x04[10:8]`;
`eye_rev6 +0x4c` → `+0x18[31:30]`; `eye_disc +0x50` → `+0x18[7:4]`;
`rx_sqth +0x58` → `+0x18[3:0]`; `rev4 +0x60` → `+0x18[28]`; and
`fsrxlvl +0x54` → `+0x08[3]`. Each field is tested for zero before its RMW.
Register, field width, ordering, and zero-gate behavior match the active
`u2_phy_props_set()` source. The previously noted truncation was in the old
bounded listing only; this supplemental full body closes the instruction-level
uncertainty for this helper. It does not close T-PHY probe/init/config parity,
the rest of USB bring-up, or exact #103 handoff DT. No build/test/device/
flash/reboot was performed.
