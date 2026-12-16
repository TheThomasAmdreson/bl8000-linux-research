# MTK T-PHY power_on/power_off callback

Stock Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Symbols: `mtk_phy_power_on` at `0x606a1c`; `mtk_phy_power_off` at `0x60709c`  
Listing: `early-boot/mtk-tphy-init-power.s`  
Reconstruction: `sources/linux-4.19.191-stock-reconstruction/drivers/phy/mediatek/phy-mtk-tphy.c`

## Dispatch and instance fields

Both callbacks load the type byte from `instance+0x3c`: type 2 is PCIe, type 3 USB2, type 4 USB3. `instance+0x20` is PHYD for U3 and COM for U2; `instance+0x18` is the chip bank for U3. The type-4 power-on path reads a 32-bit field at `instance+0x5c`; if nonzero it replaces PHYD `+0xdc[26:24]` with the field's low three bits. The Image xlate property sequence at `0x605d7c..0x605dc0` reads `mediatek,eq-leq-shift` into `instance+0x5c`, but that parser is gated to type 3 (USB2). The USB2 host-mode setter has a second read of the same property into the same field at `0x607800..0x607814`, also behind the type-3 dispatch. The instance allocation is zeroed (`devm_kzalloc`, size `0x70`); xlate assigns type before entering the USB2-only property parser. USB3 mode dispatch does not execute the host-property branch. Therefore, along the audited stock T-PHY creation/xlate/mode paths, the type-4 instance's `+0x5c` remains zero and the conditional PHYD `+0xdc[26:24]` update is not reached. This resolves the prior question about how stock USB3 receives a nonzero value: the inspected stock path does not supply one. We retain the raw slot as `stock_field_5c` in C to avoid asserting a broader semantic name than the Image proves. This is static path reasoning, not a claim that no external writer could ever mutate the private allocation. After resets, type 4 calls `_dev_info` with format `%s(%d)\n`, function-name string `u3_phy_instance_power_on`, and instance index; PCIe type 2 does not log. The reconstruction now matches that call.

## PCIe and USB3 reset controls

Both type 2 and type 4 deassert the same reset controls during power-on:

| Bank/register | Stock power-on | Stock power-off |
|---|---|---|
| chip `+0x0c` | `old & 0x5fffffff` (clear bits 31 and 29) | `old | 0xa0000000` (set bits 31 and 29) |
| chip `+0x10` | `old & 0xfcffffff` (clear bits 25:24) | `old | 0x03000000` (set bits 25:24) |

The separate reconstruction helpers now use the neutral names `u3_phy_instance_power_on/off()` and encode those formulas. PCIe has no further work in these callbacks. USB3 additionally contains the conditional `instance+0x5c` write described above; the C preserves it, while the audited stock initialization path leaves the field zero for type 4.

## USB2 path

USB2 power-on starts at `0x606a5c`; power-off starts at `0x6070d8`. Delay helper arguments are recovered from their multipliers: `0x00106256` is 1 µs, `0x01eb8614` is 30 µs, `0x33334cc0` is 800 µs, and `0x80003fe0` is 2000 µs (the multipliers are exact integer multiples of the 1-µs constant). Power-on begins with COM `+0x68[18]=1`, clears bit 3, waits 30 µs, restores bit 3, then clears bits 18, 3, and 26 in separate steps, then clears DTM1 bit 16 and COM `+0x20[9:8]`. It continues with COM `+0x68 & 0xff41c30b`, ACR6 bit 23 clear/bit 20 set, DTM1 bits 5:4 cleared and value `0x24` inserted, and ACR6 rev6 bits 31:30 from the instance field at `+0x4c` (or default 1 if zero). The `avoid_rx_sen_degradation` branch for nonzero index sets COM `+0x60[24]` and DTM0 bits 18/3. The path later invokes the frequency meter using FMCR0/FM value/FMMONR1, computes the slew value, updates ACR5, and finally applies USB2 properties. Power-off clears DTM0 bit 26 and DTM1 bit 16, clears ACR4 GPIO mode bits and ACR6 bits 23/20, sets DTM1 to `(old & ~0x34) | 0x10`, and sets DTM0 bits 18/3. It then waits 2000 µs, writes DTM0 `(old & 0xffffc3ff) | 0x00be00d4`, sets ACR6 bit 30, waits 800 µs, clears DTM0 bit 3, waits 1 µs, then applies the nonzero-index RX workaround cleanup (clear DTM0 bits 18/3 and COM `+0x60[24]`). These power-off steps are now reflected in the C helper.

### Power-on instruction-to-C map

| Image offsets | Stock access | Reconstruction expression |
|---|---|---|
| `0x606a6c..0x606a88` | COM `+0x68 |= 0x00040000` | `P2C_FORCE_SUSPENDM` |
| `0x606a8c..0x606aa8` | COM `+0x68 &= ~8` | clear `P2C_RG_SUSPENDM` |
| `0x606aac..0x606ac8` | COM `+0x68 |= 8` | set `P2C_RG_SUSPENDM` |
| `0x606acc..0x606ae0` | delay | `udelay(30)` |
| `0x606ae4..0x606b00` | COM `+0x68 &= ~0x40000` | clear `P2C_FORCE_SUSPENDM` |
| `0x606b04..0x606b20` | COM `+0x68 &= ~8` | clear `P2C_RG_SUSPENDM` |
| `0x606b24..0x606b44` | COM `+0x68 &= ~0x04000000` | clear `P2C_FORCE_UART_EN` |
| `0x606b48..0x606b68` | COM `+0x6c &= ~0x10000` | clear `P2C_RG_UART_EN` |
| `0x606b6c..0x606b88` | COM `+0x20 &= ~0x300` | clear `P2C_U2_GPIO_CTR_MSK` |
| `0x606b8c..0x606bb0` | COM `+0x68 &= ~0x40000`, then `&=0xff41c30b` | both RMWs retained in C |
| `0x606bb4..0x606c14` | COM `+0x18 &= ~BIT(23)`, then `|= BIT(20)` | clear BC11 enable, then set OTG comparator |
| `0x606c18..0x606c3c` | COM `+0x6c = (old & ~0x30) | 0x24` | same literal RMW |
| `0x606c40..0x606c70` | COM `+0x18[31:30] = instance+0x4c`, or 1 if zero | `FIELD_PREP(PA6_RG_U2_PHY_REV6, eye_rev6 ?: 1)` |
| `0x606c74..0x606c88` | delay | `udelay(800)` |
| `0x606c8c..0x606ce4` | if index and pdata byte: COM `+0x60 |= BIT(24)`, COM `+0x68 |= 0x40008` | `avoid_rx_sen_degradation && index` block |
| `0x606d08..0x606d30` | if `instance+0x40 != 0`, bypass calibration; else ACR5 `+0x14 |= BIT(15)` | `if (eye_src) return`, otherwise enable source calibration |
| `0x606d34..0x606d48` | delay | `udelay(1)` |
| `0x606d4c..0x606dd4` | configure FM free-run, cycle count 1024, optional v1 channel, enable meter | FM setup in `hs_slew_rate_calibrate()` |
| `0x606dd8..0x606e3c` | poll FMMONR1 bit 0, 10-µs step, 200-µs deadline | `readl_poll_timeout_atomic(..., 10, 200)` |
| `0x606f68..0x60700c` | read FM value; disable meter/free-run; unsigned calibration, fallback 4 | `u32 fm_out`; unsigned 32-bit expression and `DIV_ROUND_CLOSEST` |
| `0x607010..0x60704c` | ACR5 `+0x14[14:12] = calibration`; clear bit 15 | SRCTRL update, then oscillator disable |
| `0x607050..0x607054` | call `u2_phy_props_set(instance)` | common USB2 power-on tail |

### Power-off instruction-to-C map

| Image offsets | Stock access | Reconstruction expression |
|---|---|---|
| `0x6070e8..0x607108` | COM `+0x68 &= ~BIT(26)` | clear force-UART |
| `0x60710c..0x60712c` | COM `+0x6c &= ~BIT(16)` | clear UART enable |
| `0x607130..0x607150` | COM `+0x20 &= ~0x300` | clear GPIO control/mode |
| `0x607154..0x607170` | COM `+0x18 &= ~BIT(23)` | clear BC11 enable |
| `0x607174..0x607194` | COM `+0x18 &= ~BIT(20)` | clear OTG comparator |
| `0x607198..0x6071c0` | COM `+0x6c = (old & ~0x34) | 0x10` | same literal RMW |
| `0x6071c4..0x6071e0` | COM `+0x68 |= 0x00040008` | set force-suspend and suspend |
| `0x6071e4..0x6071fc` | delay | `udelay(2000)` |
| `0x607200..0x607224` | COM `+0x68 = (old & 0xffffc3ff) | 0x00be00d4` | same literal RMW |
| `0x607228..0x607244` | COM `+0x18 |= BIT(30)` | set rev6 high bit |
| `0x607248..0x607260` | delay | `udelay(800)` |
| `0x607260..0x60727c` | COM `+0x68 &= ~BIT(3)` | clear suspend |
| `0x607280..0x607298` | delay | `udelay(1)` |
| `0x60729c..0x6072f0` | if index and pdata byte: COM `+0x68 &= ~0x40008`, COM `+0x60 &= ~BIT(24)` | workaround cleanup block |

The register operations, branch conditions, and ordering in both C helpers have been checked against these instruction ranges. Type-4 power-off likewise calls `_dev_info` with `%s(%d)\n`, `u3_phy_instance_power_off`, and the instance index after reset assertion; type 2 returns without that message. The reconstruction's prior `dev_dbg` outer-callback log was replaced with the matching type-4 `dev_info` call. The stock power-on body at `0x606a5c..0x606e3c` is retained in `mtk-tphy-init-power.s`; the bounded power-off listing `0x60709c..0x607410` is `mtk-tphy-power-off.s`.

## Audit state

### Power callback log parity (2026-12-01)

The bounded stock listing shows _dev_info("%s(%d)\n", function_name, index) at the end of USB2 type-3 power-on/off helpers, with function strings u2_phy_instance_power_on and u2_phy_instance_power_off. USB3 type-4 power-on/off likewise logs u3_phy_instance_power_on/off after reset writes. PCIe type 2 performs the reset writes without these log calls. The reconstruction had dev_dbg for the USB2 power helper logs and for the outer USB3 callbacks; it is now corrected to dev_info with the stock function-name strings and type conditions. The USB2 init helper's separate debug message remains dev_dbg. This supersedes the prior audit-state sentence that asked for the USB2 callback comparison: the register path and logs are now mapped. The `instance+0x5c` writer/read relation is now reconciled in the preceding section; full generic-PHY callback closure remains open.

The stock USB3 reset control and optional PHYD write were missing from the reconstruction's `mtk_phy_power_on/off`; these have now been added. Direct callback log comparison found and corrected the `_dev_info` level/function-name mismatch for USB3 power-on/off, without adding logs to PCIe. The field provenance is now traced to the USB2-only `mediatek,eq-leq-shift` reads; the audited type-4 path leaves it zero, so its optional PHYD update is statically unreachable during normal stock setup. Exact #103 DT/runtime value remains unattributed. Register operations, reset branches, condition and delay ordering are mapped to C, but full parity (including surrounding generic-PHY call contract) remains open. No build, tests, phone operation, boot, or flash was performed.
