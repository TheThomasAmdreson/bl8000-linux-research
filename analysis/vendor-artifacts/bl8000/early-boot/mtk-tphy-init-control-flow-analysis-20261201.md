# MTK T-PHY init control flow

Stock Image: analysis/vendor-artifacts/bl8000/vendor-4.19.Image  
SHA-256: d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35  
Symbol: mtk_phy_init, Image offsets 0x605e38..0x606944  
Listing: mtk-tphy-init-power.s  
Reconstruction: sources/linux-4.19.191-stock-reconstruction/drivers/phy/mediatek/phy-mtk-tphy.c

## ABI and control flow

- x0 is struct phy *. At entry, the function resolves the T-PHY instance through phy driver data and the parent controller through the PHY's parent device.
- It first enables the shared u3phya_ref clock. An error is logged and returned unchanged.
- It next enables instance ref_clk. If this fails, stock disables the shared u3phya_ref clock, logs the failure and returns the original error. The earlier reconstruction omitted this unwind; the separate source copy now includes it.
- Before dispatching on instance type, stock reads the register at instance+0x20+0x68 and tests mask 0xc0000000. If either bit is set, it returns success without applying the default PHY init sequence. This is the already-selected UART-mode preservation path. The source copy now implements the same early return, using the instance's union bank pointer at +0x20.
- Otherwise it dispatches on the byte at instance+0x3c. The jump table at 0x19d112c has base 0x605f34 and maps type 1 (SATA) to 0x605f34, type 2 (PCIe) to 0x606124, type 3 (USB2) to 0x6063c4, and type 4 (USB3) to 0x6064c4. Other values emit an incompatible-type error and return -EINVAL.
- The function returns zero after the selected instance init path. For USB2, the stock path performs the register sequence through the trim helper slot 0, then calls u2_phy_props_set at 0x6067d8. For USB3 it calls trim slots 1–3 at 0x6066ac, 0x6066b8 and 0x6066c4 in the init path. See mtk-tphy-nvmem-trim-analysis-20261201.md for exact fields.

## UART preservation significance

The early return precedes the type jump table and every default mode-specific register write. It is therefore not equivalent to setting UART mode after initialization: on detection, it keeps the existing register configuration and simply reports init success after both clocks have been enabled. Later PHY exit still disables both clocks. The read uses the instance bank pointer at +0x20 for any type; this is a direct machine-code fact, while the relationship of this test to non-USB2 bank contents is not yet explained by source-level structure names.

## Remaining source-to-binary work

The control-flow guards and clock unwind have been added. SATA and PCIe init register sequences have been compared against the Image; the SATA `PHYD+0x1c` operation was corrected. USB3 init helper register writes, its inlined `dev_dbg` expansion and trim-call order have now been re-read against the Image; no mismatch was found. The bit-2 dynamic-debug branch logs `%s(%d)` with `u3_phy_instance_init` and the instance index, then rejoins before trims (it does not skip them). USB2 init register effects, index/pdata branch order, trim slot 0, property setter and procfs transition were re-compared with current C; no difference was found in that path (`mtk-tphy-usb-init-register-map-20261201.md`). The separate USB2 power-on/off audit maps register operations, branch conditions, delay intervals and the frequency-meter path to the current C helpers (`mtk-tphy-power-on-off-analysis-20261201.md`); the earlier statement that USB2 power-on materially differed is superseded. USB3 power-on/off reset control has been added; the shared `instance+0x5c` slot's USB2-only writers and zero-valued normal type-4 path are now documented in `mtk-tphy-power-on-off-analysis-20261201.md`. Probe/xlate bank mapping, resource acquisition, SSUSB integration and initcall/config closure remain open. No build, test, boot or flash was performed.

### Semantic closure of `mtk_phy_init` callback — 2026-12-05

Reconciled the complete callback span `0x605e38..0x606944` in
`mtk-tphy-init-power.s` (SHA-256
`c6ad9c0a2f5077b086f47301db4b6c1d597dbe79701322a90d255936722359a6`)
against the current `phy-mtk-tphy.c` (SHA-256
`45dbe6ba85d5c1615b7c64019eb9b7a95e0e3d263e8e8c91b4c9d0672e3fc34d`) and
the linked branch/helper reviews. The reviewed behavior now covers shared and
instance clock enable/error unwind, pre-dispatch UART-preservation test,
types 1–4 and default error path, each type's register initialization,
dynamic-debug branch placement, trim slots, USB2 property application, and
USB2/USB3 procfs transitions. No remaining source-semantic mismatch was found
inside this callback. This is semantic source-to-Image closure, not proof of
compiler-byte parity or #103 runtime execution. NVMEM trim helper error/log
details, T-PHY probe/xlate/resource/provider closure, USB role/runtime state,
and the overall boot audit remain separate open scopes. No build/test/device/
flash/reboot was performed.
