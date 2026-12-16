# Factory USB DT resources and #103 candidate delta — 2026-12-11

## Artifact identity and authority

The official BL8000 boot package provenance review authenticates the boot-base
DTB and factory DTBO entry. Its merged FDT is retained as
`../lk-main-dtb-overlay0-20261130.fdt`, SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
The boot-base FDT is
`../lk-main-dtb-embedded-20261130.fdt`, SHA-256
`f98edb3ae5b5d973550e7736da13ade7b8dbbaa841d84e51dbd89c49f3b85882`.
The official boot/DTBO/package linkage and merge provenance are documented in
`boot-dtb-dtbo-provenance-review-20261203.md`. This is the authenticated
stock base-plus-overlay input; it is not asserted to include every dynamic LK
fixup present in Linux's final runtime FDT.

The archived #103 rebuild candidate is
`../lk-kernel103-base-plus-factory-dtbo0-candidate-20261203.fdt`, SHA-256
`f2b49f548f5e9bc904424f0378d08cd54cee071f5fd80e0079468d321d3eaeb1`. Its
provenance report records that it is derived from a custom USB2-only rebuild
base, not the exact flashed #103 image/FDT. The flashed boot hash remains
`ec21899ae9b148ab6a5f365d941ba94b8353db0f90f1f43354d12a419696e4bb`, which
does not match the retained rebuilt image. Treat the candidate as a test-DT
comparison only.

## Authenticated stock MTU3 node

Direct `fdtget` reads from the authenticated stock merged FDT at
`/usb0@11201000` show:

| Property | Stock value | Meaning for the reconstructed source |
|---|---|---|
| `compatible` | `mediatek,mtu3` | Selects MTU3 platform driver. |
| `reg` | `<0 0x11201000 0 0x2e00>, <0 0x11203e00 0 0x100>` (`mac`, `ippc`) | The two resource mappings used by SSUSB and IPPC helpers. |
| `interrupts` | `<0 0x80 4>`; `interrupt-names="ssusb_mac"` | Stock MTU3 MAC interrupt route. |
| `phys` | `<0xcb 3 0xd0 4>` | Two PHY lookups: U2 child phandle `0xcb`, type 3; U3 child phandle `0xd0`, type 4. |
| `clocks` | `<0x45 0x24 0x7a 0x0c 0x45 0x2d 0x45 0x33>` | Four clock specifiers, matching the names below. |
| `clock-names` | `sys_ck`, `ref_ck`, `dma_ck`, `host_ck` | `mcu_ck` is not present in the stock clock-name list. |
| `dr_mode` | `otg` | Selects OTG probe setup. |
| `maximum-speed` | `super-speed` | Source must retain the superspeed setup/check path. |
| vendor/role flags | `force-vbus`, `clk-mgr`, `spm-mgr`, `usb3-drd`, `noise-still-tr`, `usb-role-switch` | Enables the corresponding recovered vendor paths. |
| `vusb33-supply` | absent | The stock DT does not provide this consumer supply property; the driver's optional/dummy-regulator path is relevant. |
| `vbus-supply` | absent | The stock DT does not provide the MTU3 OTG VBUS consumer mapping; the normal-get dummy-regulator path is relevant. |

### Clock supplier mapping

The provider phandles resolve through the same authenticated FDT's
`/__symbols__` and `#clock-cells` records:

| Consumer name | FDT specifier | Provider node / clock ID | Factory table identity |
|---|---|---|---|
| `sys_ck` | `<0x45 0x24>` | `infracfg_ao_clk`, one clock cell, ID 36 | `ifrao_ssusb` |
| `ref_ck` | `<0x7a 0x0c>` | `apmixedsys_clk`, one clock cell, ID 12 | `usbpll` |
| `dma_ck` | `<0x45 0x2d>` | `infracfg_ao_clk`, one clock cell, ID 45 | `ifrao_apdma` |
| `host_ck` | `<0x45 0x33>` | `infracfg_ao_clk`, one clock cell, ID 51 | `ifrao_ssusb_xhci` |
| T-PHY `u3phya_ref` | `<0x38>` | `/clocks/clk26m`, zero clock cells | fixed `clock-frequency=0x18cba80` (26 MHz) |

These indices are directly cross-checked against the saved factory clock
tables; see `clock-evidence/selected-tables.txt`,
`clock-evidence/tables.json`, and
`mt6877-usb-mux-image-source-review-20261211.md`. The active tree's bounded
MT6877 provider/USB mux source reviews cover the selected gates and the USB
PLL/parent route. This resolves the static DT phandle-to-provider/index chain,
not whether runtime provider registration and each clock operation succeeded.

The T-PHY node `/usb-phy0@11e40000` is `mediatek,generic-tphy-v2`, has
`clocks=<0x38>` and `clock-names="u3phya_ref"`, and is enabled. Its direct
children are enabled and both declare `#phy-cells=<1>`:

- U2 PHY: phandle `0xcb`, `reg=<0 0x11e40000 0 0x700>`.
- U3 PHY: phandle `0xd0`, `reg=<0 0x11e40700 0 0x900>`.

Thus the stock tree's two MTU3 PHY arguments point to enabled direct children
of the enabled T-PHY provider. Generic OF-PHY direct-child matching, MTU3
indexed acquisition, and T-PHY child creation/translation are the relevant
source paths. The bounded source reviews already cover the provider lookup
helpers and T-PHY probe/translator; this DT fact does not prove runtime probe
success or final LK handoff identity.

## Difference from the archived #103 candidate

The #103 candidate MTU3 node retains only `phys=<0xcb 3>`, sets
`maximum-speed="high-speed"`, and omits `mediatek,usb3-drd`. It retains the
other selected vendor flags and `usb-role-switch`. The stock boot-base-plus-
overlay instead uses both PHYs, `maximum-speed="super-speed"`, and
`mediatek,usb3-drd`.

This establishes that the successful #103 USB2 ACM result does not verify the
factory two-PHY/superspeed route. It also must not be used to explain the stock
FDT's `phys` list. Conversely, the candidate's valid one-cell U2 phandle
relationship remains only a candidate fact and still does not resolve why
the retained #103 first PHY lookup deferred.

## Audit disposition

Closed at bounded static scope: official base/overlay identity; USB and T-PHY
resource/property values in that merged input; direct U2/U3 child phandle
relationships; the test-candidate versus stock DT differences. Still open:
the exact final FDT passed by LK in #103, LK dynamic fixups/reserved-memory
state, whether the stock runtime selected precisely this overlay, runtime
clock/provider success, and full source/DT/defer closure. No source, config,
image, device or partition was changed. No build, test, phone operation, or
flash was performed.
