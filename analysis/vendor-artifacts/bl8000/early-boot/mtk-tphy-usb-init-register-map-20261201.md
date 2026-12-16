# MTK T-PHY USB2/USB3 init register map

Stock Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Function: `mtk_phy_init`, Image offsets `0x605e38..0x606944`  
Listing: `early-boot/mtk-tphy-init-power.s`

## ABI / instance bank pointers

`x19` is the T-PHY instance, `x22` is the controller. The instance bank-pointer slots used by the init body are `+0x10` SPLLC, `+0x18` chip, `+0x20` PHYD (also unioned with USB2 COM), and `+0x28` PHYA. These match the field order in the reconstruction's `u3phy_banks`/`u2phy_banks` structures, but do not imply matching register programming.

## USB2 branch (`0x6063c4`)

Observed register read-modify-writes before the property/trim calls:

| Image offset | Address | Effect |
|---|---|---|
| `0x6063d8..0x6063fc` | COM `+0x68` | `(old & 0xfbfbffef) | 0x10` |
| `0x606400..0x60641c` | COM `+0x6c` | clear bit 16 |
| `0x606420..0x606440` | COM `+0x00` | set bit 5 |
| `0x606444..0x606460` | COM `+0x14` | clear bit 11 |
| conditional `0x606464..0x6064c0` | index nonzero and pdata byte true | set COM `+0x60` bit 24; set COM `+0x68` bits 18 and 3 |
| index-zero path `0x606714..0x606788` | COM `+0x20`, `+0x08`, `+0x60` | clear `+0x20[9:8]`; if pdata byte true, set `+0x08[18]` and clear `+0x60[24]` |
| common `0x60678c..0x6067bc` | COM `+0x18` | `(old & 0xff7ffff0) | 2` (clear bit 23 and low nibble, set bit 1) |

The nonzero-index conditional checks the boolean at controller `+0x18`; the index is instance `+0x38`. The pdata-controlled conditional only performs the shown workaround for index zero/nonzero respectively. The call at `0x606388` is reached by the PCIe branch, not this USB2 branch. USB2 falls through its distinct path at `0x6063c4`; it does not execute this wait.

After the sequence, stock applies trim slot 0 (`0x607d58`) then calls property setter `0x607b58`. Dynamic-debug enabled branches log and rejoin immediately before the trim call.

### Source-order audit update (2026-12-01)

The USB2 branch was re-compared against `u2_phy_instance_init()` and the
`PHY_TYPE_USB2` arm of `mtk_phy_init()` in the reconstruction:

1. COM `+0x68`, `+0x6c`, `+0x00`, and `+0x14` writes occur in the same order
   as the C body. The first mask `(old & 0xfbfbffef) | 0x10` is equivalent to
   clearing FORCE_UART_EN/FORCE_SUSPENDM then setting XCVRSEL=1; DATAIN=0 is
   an OR of zero in C and changes no bits.
2. The `index != 0 && avoid_rx_sen_degradation` workaround sets COM `+0x60`
   bit 24 then COM `+0x68` bits 18/3. The `index == 0` arm clears COM `+0x20`
   bits 9:8; if the same pdata byte is true, it sets COM `+0x08` bit 18 and
   clears COM `+0x60` bit 24. The current `u2_phy_instance_init()` preserves
   these branch conditions and write order.
3. Both paths converge on COM `+0x18` `(old & 0xff7ffff0) | 2`. Stock then
   calls trim slot 0 (`x0=instance`, `w1=0`) at `0x6067c8..0x6067d0`, the
   property setter at `0x6067d4..0x6067d8` (`x0=instance`), then USB2 procfs
   setup. The current C switch branch uses the same order.

No difference was found in the register effects, conditional ordering, trim
slot, property-setter order, or transition into procfs setup. Exact dynamic
debug expansion and every downstream callee are separately tracked; this
review does not close T-PHY probe/resource/config or full USB boot closure.
No build or runtime check was performed.

## USB3 branch (`0x6064c4`)

Stock's complete pre-trim register sequence was compared with the rewritten reconstruction `u3_phy_instance_init()`. All offsets below are relative to the relevant bank pointer:

| Image offset | Bank + register | Effect |
|---|---|---|
| `0x6064c4..0x6064f4` | PHYA `+0x04` | set bit 29 |
| `0x6064f8..0x606524` | SPLLC `+0x18` | set bits 9 and 8 |
| `0x606528..0x606558` | PHYA `+0x100` | clear bits 11:10, set bit 11 |
| `0x60655c..0x60658c` | PHYA `+0x24` | clear bits 5:1, set bit 3 |
| `0x606590..0x6065bc` | read SPLLC `+0x18`, write PHYA `+0x18` | read value has bits 11:10 cleared, then is truncated to low 28 bits; that value is written to PHYA `+0x18` |
| `0x6065c0..0x6065fc` | PHYD `+0x5c` | `(old & 0xe0ffe0ff) | 0x03000c00`; mask clears bits 28:24 and 12:8, inserted bits are 25:24 and 11:10 |
| `0x606600..0x60662c` | PHYD `+0x0c` | set bits 21:16 to `0x34` |
| `0x606630..0x606660` | PHYD `+0x128` | `(old & 0xfffc01ff) | 0x2000` |
| `0x606664..0x606694` | PHYD `+0x12c` | `(old & 0xfffffe00) | 0x10` |

Then stock checks dynamic-debug flag bit 2. If set, it logs through `0x6068f8..0x606918`, branches back to `0x6066a4`, and still applies trim slots 1–3 (`0x6066a4..0x6066c4`). This is the compiler expansion of the `dev_dbg(tphy->dev, "%s(%d)\n", __func__, instance->index)` at the end of reconstructed `u3_phy_instance_init()`, which the compiler inlines into `mtk_phy_init`; it is not a trim-enable gate. Each register formula is transcribed from machine instructions, not assigned semantic field names where the register definition is uncertain.

### Source-to-instruction review (2026-12-01)

Re-read the USB3 helper and caller against `mtk-tphy-init-power.s` at `0x6064c4..0x6066c4`. The four initial RMWs, SPLLC-to-PHYA value transfer, PHYD `+0x5c/+0x0c/+0x128/+0x12c` formulas, and write order match. The apparent `old & 0xffffffc1` in the source is the same as stock's logical-immediate AND. `readl()`/`writel()` provide the MMIO access semantics; stock's repeated `dsb ld`/`dsb st` instructions are consistent with the ARM64 I/O accessor implementation, not extra source-level branches. The three trim calls use `(instance, 1..3)` exactly.

The trace establishes that flag byte `0x1eed066a`, bit 2, gates the inlined `u3_phy_instance_init()` `dev_dbg` expansion. It logs format `%s(%d)` with function string `u3_phy_instance_init` and instance index, then rejoins before the three trim calls. This matches the current C helper's debug statement and means trims remain unconditional. Inside the trim helper, the nonzero efuse success message is a distinct `_dev_info` call at `0x7fe1d8`, matching `dev_info` in C. No register, debug-semantic, or trim-call order mismatch was found in the reviewed USB3 slice. Probe/xlate, trim callee contract, procfs setup, and full T-PHY/USB boot closure remain open; no build or runtime check was performed.

## Audit state

## PCIe branch (`0x606124`)

The branch runs only when the controller pdata version at `controller+0x18` is 1; otherwise it returns success without PCIe register writes. The stock register operations map to the current `pcie_phy_instance_init()` source:

| Image offsets | Bank + register | Stock effect | Reconstruction source |
|---|---|---|---|
| `0x606144..0x606178` | PHYA `+0x100` | clear PE1H/PE2H fields, set each to 2 | `PE1H/PE2H_VAL(2)` |
| `0x606180..0x6061b0` | PHYA `+0x04` | set bit 31, clear bits 30:29 | `CLKDRV_AMP_VAL(4)` |
| `0x6061b4..0x6061dc` | PHYA `+0x00` | clear bits 3:2, set bit 2 | `CLKDRV_OFF_VAL(1)` |
| `0x6061e0..0x606210` | PHYA `+0x13c` | preserve low 16 bits, set bits 31:16 to `0x003c` | `PLL_DELTA1_PE2H_VAL(0x3c)` |
| `0x606214..0x60624c` | PHYA `+0x148` | replace low 16 bits with `0x36` | `PLL_DELTA_PE2H_VAL(0x36)` |
| `0x606250..0x606284` | PHYA `+0x10c` | set bits 28 and 12 to 1 | `PLL_BR_PE2H_VAL(1) | PLL_IC_PE2H_VAL(1)` |
| `0x606288..0x6062b8` | PHYA `+0x108` | clear bits 21:19 and set bits 7:6 to 3 | clear DIVEN/BC; set BC to 3 |
| `0x6062bc..0x6062ec` | PHYA `+0x110` | set bits 17:16 to 2 | `PLL_IR_PE2H_VAL(2)` |
| `0x6062f0..0x60631c` | PHYA `+0x114` | set bits 19:16 to `0xa` | `PLL_BP_PE2H_VAL(0xa)` |
| `0x606320..0x606350` | PHYD `+0x128` | `(old & 0xfffc01ff) | 0x2000` | `RXDET_STB2_SET_VAL(0x10)` |
| `0x606354..0x606384` | PHYD `+0x12c` | `(old & 0xfffffe00) | 0x10` | `RXDET_STB2_SET_P3_VAL(0x10)` |

At `0x606140` and `0x606184`, stock supplies `2500` and `3000` to `0x11c1574`. The callee converts microseconds to nanoseconds and schedules a high-resolution timeout via `0x11c1830`, consistent with `usleep_range_state`. The source `usleep_range(2500, 3000)` matches. PCIe init's register RMW sequence and delay are therefore matched at the instruction level. PCIe power-on/off, reset, and resource paths remain separate audit work.

## SATA branch (`0x605f34`)

This branch directly uses the PHYD pointer in `instance+0x20`. Comparing stock RMWs with `sata_phy_instance_init()` found that its `PHYD+0x1c` write had been copied from the Xiaomi CDR tuning sequence and was wrong for BL8000. It is now the stock-observed timing update. The full register-level map is:

| Image offsets | PHYD register | Stock effect | Reconstruction source |
|---|---|---|---|
| `0x605f44..0x605f70` | `+0x60` | `(old & 0xe0ffffe0) | 0x1a000006` | `BC_GEN1(0x1a) \| BIRLTR_GEN1(6)` |
| `0x605f74..0x605f98` | `+0xd8` | `(old & 0xffe0ffff) | 0x00180000` | `BIRLTD0_GEN1(0x18)` |
| `0x605f9c..0x605fc8` | `+0xdc` | `(old & 0xffffffe0) | 6` | `BIRLTD0_GEN3(6)` |
| `0x605fcc..0x605ff8` | `+0x58` | `(old & 0xff0ff8ff) | 0x00c00700` | `BICLTR_GEN1(0xc) \| BR_GEN2(7)` |
| `0x605ffc..0x60602c` | `+0x1c` | `(old & 0xff0ff8ff) | 0x00200800` | literal stock timing mask/value; semantic names remain unconfirmed |
| `0x606030..0x606058` | `+0x24` | `(old & 0xffffffcf) | 0x20` | `LOCK_CNT_SEL(2)` |
| `0x60605c..0x60608c` | `+0x40` | `(old & 0xffe0c000) | 0x000e3192` | `TG/T2 min/max` fields `(0xe,0x31,4,0x12)` |
| `0x606090..0x6060b4` | `+0x4c` | `(old & 0xffffc0ff) | 0x2000` | `IDRV_0DB_GEN1(0x20)` |
| `0x6060b8..0x6060dc` | `+0x6c` | `(old & 0xfffff0ff) | 0x300` | `DLEQ_LFI_GEN1(3)` |

The source's prior CDR-field write at `+0x1c` was unsupported for this Image and has been removed. The other eight RMW results align with the current C formulas. The property-controlled version path is not present for SATA: the jump table dispatches directly into this sequence.

## Audit state

This is a partial register map, not closure of `mtk_phy_init`. USB3 register fields are intentionally left literal where semantics are unproven. Probe/xlate/resource paths, exact debug expansion, full trim helper error behavior, procfs setup and overall T-PHY/USB closure remain open. No build, tests, device operation, boot, or flash was performed.
