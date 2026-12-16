# MT6877 PWRAP table identity cross-check — 2026-12-10

## Result

The Xiaomi Ruby donor source assigns symbolic enum names to the same MT6877 PWRAP register-index arrays extracted from the Blackview factory Image. Comparing every 32-bit word (including implicit zero-filled entries) gives exact equality across the full factory extents: `mt6877_regs` indices 0–294 (295 words), and `mt6877_regs1` indices 0–295 (296 words). Both arrays have zero differing entries. This establishes a strong symbol mapping for these two factory arrays; the factory Image remains the authority, and donor code outside these arrays is not assumed to be identical.

Comparison inputs:

- Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Raw extraction: `analysis/vendor-artifacts/bl8000/early-boot/pwrap-mt6877-register-tables-20261208.csv`, SHA-256 `1d4069eac669dcff52b6dcea40baabc64dd45da19d65bd832b41faea9ea7ce83`.
- Donor: `sources/xiaomi-kernel-ruby/drivers/soc/mediatek/mtk-pmic-wrap_v1.c`, SHA-256 `82e2fa7e571ec38d29ce9870df1876b4a6705e69183c0670652ced0929f6d134`.

## Probe initialization gate mapping

Factory `pwrap_probe` tests feature bit 9, then reads `mt6877_regs[227]` at `0xffffff80086d8598`. The exact table word is `0`, and the donor enum index 227 is `PMIF_SPI_PMIF_INIT_DONE`; the donor table initializer assigns it offset `0x0`. Thus the factory read is PMIF SPI INIT_DONE at primary base + 0. A zero value takes the reset/reinitialization path at `0xffffff80086d862c`; a nonzero value is followed by a read of table index 35 (`0x8a8`, `PWRAP_WACS2_RDATA`) and a mask test using descriptor word `+0x34`.

Donor descriptor initializer names `+0x30` as capability bits and `+0x34` as `init_done`. Its MT6877 values are `PWRAP_CAP_ARB_V3 | PWRAP_CAP_ULPOSC_CLK` = bits 9 and 11 (`0xa00`), and `PWRAP_STATE_INIT_DONE0_V3` = bit 15 (`0x8000`). The factory raw descriptor has the same words at those offsets. Together with the exact full register-array equality and factory code use, this strongly identifies the second condition as `(PWRAP_WACS2_RDATA & PWRAP_STATE_INIT_DONE0_V3) != 0`. In the factory CFG, a false mask test produces `-ENODEV`; a true test skips reset and continues configuration.

The donor descriptor's field sequence also matches the factory object's offsets: `type +0x10`, `arb_en_all +0x14`, `int_en_all +0x18`, `int1_en_all +0x1c`, `spi_w +0x20`, `wdt_src +0x24`, `wdt_src1 +0x28`, `has_bridge +0x2c`, `caps +0x30`, `init_done +0x34`, callbacks `+0x38/+0x40`. Factory `pwrap_probe` loads descriptor `+0x24` and writes it through table index 54, which the donor enum names `PWRAP_WDT_SRC_EN`; the factory value is `0xffffffff`, matching the donor `PWRAP_WDT_SRC_MASK_ALL` role. This resolves the active reconstruction's previous word labels at `+0x24`, `+0x28`, and `+0x34`; `+0x2c` is the separate `has_bridge` storage field, while the feature/capability flags remain at `+0x30`.

## MMIO alias anomaly in reset and already-initialized paths

The first 35 factory master-table words are all zero. In the reset/reinitialization CFG, probe writes through low enum indices including index 1 (`PWRAP_WRAP_EN`), 15 (`PWRAP_HIPRIO_ARB_EN`), 0 (`PWRAP_MUX_SEL`), 18 (`PWRAP_MAN_EN`), and 2 (`PWRAP_DIO_EN`). Each target table entry is zero, so all of these accesses address primary base+0, which the donor table identifies as `PMIF_SPI_PMIF_INIT_DONE`.

This alias is not confined to the reset branch. After the already-initialized checks pass, factory code loads master `+0x24` (`wdt_src`, raw target value `0xffffffff`) and writes it through master table index 54 at `0xffffff80086d8944..0x86d8960`. The factory table value at index 54 is also zero, so this no-reset-path write likewise targets primary base+0 / PMIF INIT_DONE. Later target-specific setup does use nonzero PMIF offsets, for example table index 228 (`PMIF_SPI_PMIF_TIMER_CTRL`, `0x3e4`).

Thus the factory PWRAP probe writes base+0 on both branches. The status/INIT_DONE register's write semantics and effect of `0xffffffff` are not established by the available source or Image instructions. Do not infer the write is harmless, remove it, or copy donor semantics without resolving that register behavior. The factory has already verified the status value before the no-reset write, but that ordering alone does not prove the subsequent write preserves the state. The target DT confirms primary base `0x10026000`; see the FDT hashes below. This is now a specific unresolved MMIO-semantic question, rather than a claim that the no-reset path avoids the alias.

The target DT confirms the MMIO base used by this branch. The embedded LK factory DTB and the retained #103 base-plus-DTBO candidate both contain the same node: `pwrap@10026000`, `reg = <0 0x10026000 0 0x1000>, <0 0x10028000 0 0x1000>`, names `pwrap`, `spi_mst`. Their SHA-256 values are respectively `f98edb3ae5b5d973550e7736da13ade7b8dbbaa841d84e51dbd89c49f3b85882` and `f2b49f548f5e9bc904424f0378d08cd54cee071f5fd80e0079468d321d3eaeb1`. The factory probe stores the first `devm_ioremap_resource` result at wrapper `+8`, and reads/writes through that pointer; no extra offset is added. Thus index-zero accesses are physically based at the start of the `pwrap` resource (`0x10026000`), not the `spi_mst` resource.

## Independent kernel-source corroboration

A Linux-kernel mailing-list patch dated 2026-12-04 describes the same defect class for PMIF arbiter SoCs: `PWRAP_WDT_SRC_EN` is absent from the per-SoC table, so its zero default makes an unconditional probe write land at offset `0x0` (`PWRAP_INIT_DONE2`); it also warns that entering legacy `pwrap_init()` uses legacy register offsets that default to zero. The patch proposes gating both the legacy cold-init fallback and watchdog-source writes for arbiter-capability SoCs. Source: [LKML patch v7, “Skip WDT source and init on arbiter SoCs”](https://lkml.rescloud.iu.edu/2612.0/13874.html).

This is independent corroboration of the exact factory instruction/table pattern, not proof the same fix is correct for BL8000. BL8000's factory descriptor uses bit 9 (donor name `PWRAP_CAP_ARB_V3`), the `wdt_src` raw word is `0xffffffff`, and table[54] is zero. Factory code nevertheless performs the write. Keep source fidelity and any safety correction as separate decisions; do not silently copy the newer patch into the 4.19 reconstruction. The factory hardware's write semantics and whether the write is ignored, tolerated, or harmful still need exact-target evidence.

## Historical LK handoff state

An existing BL8000 LK log provides exact-device evidence for the path expected on a normal boot. In `diagnostics/acm-before-usb121-clockfix-20261129/lk.log` (SHA-256 `d21f6dde6f2c0212b79d9f09be5c7fd0a56f85c972b32fdd38f575da4e7bf4b3`), the preloader-side PWRAP check reports `is_pwrap_init_done 0`, then LK starts `pwrap_init`; later the same boot reports `pwrap_init_lk`, `is_pwrap_init_done 1`, and `wrap_init already init, do nothing`. The GZ handoff log identifies WACS1 INIT_DONE at physical `0x10026868`, init-done shift 15, and `is_pmif_support: 0x1`; LK then reaches the ARM64 kernel jump. This strongly supports that the factory kernel normally sees LK-initialized PMIF and takes the no-reset branch. It does not show the raw register value at the exact Linux entry or prove every boot path.

Combined with factory Linux's gate, the expected path is: PMIF INIT_DONE nonzero, WACS2 RDATA bit 15 set, skip cold `pwrap_init()`, continue probe. The post-check `wdt_src` write to table[54]/base+0 remains an observed factory action and a known arbiter-SoC defect pattern; its exact BL8000 runtime effect is unresolved.

## Nonzero register words

For each nonzero table entry below, `index` is the C enum ordinal and `offset` is the exact factory value. The symbolic names come from donor designated initializers; aliases are retained where present.

### `mt6877_regs`

| Index | Donor register name | Factory offset |
|---:|---|---:|
| 35 | `PWRAP_WACS2_RDATA` | `0x8a8` |
| 228 | `PMIF_SPI_PMIF_TIMER_CTRL` | `0x3e4` |
| 229 | `PMIF_SPI_PMIF_CRC_CTRL` | `0x39c` |
| 230 | `PMIF_SPI_PMIF_STAUPD_CTRL` | `0x4c` |
| 231 | `PMIF_SPI_PMIF_IRQ_EVENT_EN_3` | `0x450` |
| 232 | `PMIF_SPI_PMIF_IRQ_FLAG_3` | `0x458` |
| 233 | `PMIF_SPI_PMIF_IRQ_CLR_3` | `0x45c` |
| 234 | `PMIF_SPI_PMIF_IRQ_EVENT_EN_4` | `0x460` |
| 235 | `PMIF_SPI_PMIF_IRQ_FLAG_4` | `0x468` |
| 236 | `PMIF_SPI_PMIF_IRQ_CLR_4` | `0x46c` |
| 237 | `PMIF_SPI_PMIF_SWINF_2_STA` | `0x8a8` |
| 238 | `PMIF_SPI_PMIF_SWINF_2_ACC` | `0x880` |
| 239 | `PMIF_SPI_PMIF_SWINF_2_RDATA_31_0` | `0x894` |
| 240 | `PMIF_SPI_PMIF_SWINF_2_RDATA_63_32` | `0x898` |
| 241 | `PMIF_SPI_PMIF_SWINF_2_RDATA_95_64` | `0x89c` |
| 242 | `PMIF_SPI_PMIF_SWINF_2_RDATA_127_96` | `0x8a0` |
| 243 | `PMIF_SPI_PMIF_SWINF_2_WDATA_31_0` | `0x884` |
| 244 | `PMIF_SPI_PMIF_SWINF_2_WDATA_63_32` | `0x888` |
| 245 | `PMIF_SPI_PMIF_SWINF_2_WDATA_95_64` | `0x88c` |
| 246 | `PMIF_SPI_PMIF_SWINF_2_WDATA_127_96` | `0x890` |
| 247 | `PMIF_SPI_PMIF_SWINF_2_VLD_CLR` | `0x8a4` |
| 248 | `PMIF_SPI_PMIF_MONITOR_CTRL` | `0x484` |
| 249 | `PMIF_SPI_PMIF_MONITOR_TARGET_CHAN_0` | `0x488` |
| 250 | `PMIF_SPI_PMIF_MONITOR_TARGET_CHAN_1` | `0x48c` |
| 251 | `PMIF_SPI_PMIF_MONITOR_TARGET_CHAN_2` | `0x490` |
| 252 | `PMIF_SPI_PMIF_MONITOR_TARGET_CHAN_3` | `0x494` |
| 253 | `PMIF_SPI_PMIF_MONITOR_TARGET_CHAN_4` | `0x498` |
| 254 | `PMIF_SPI_PMIF_MONITOR_TARGET_CHAN_5` | `0x49c` |
| 255 | `PMIF_SPI_PMIF_MONITOR_TARGET_CHAN_6` | `0x4a0` |
| 256 | `PMIF_SPI_PMIF_MONITOR_TARGET_CHAN_7` | `0x4a4` |
| 257 | `PMIF_SPI_PMIF_MONITOR_TARGET_WRITE` | `0x4a8` |
| 258 | `PMIF_SPI_PMIF_MONITOR_TARGET_ADDR_0` | `0x4b4` |
| 259 | `PMIF_SPI_PMIF_MONITOR_TARGET_ADDR_1` | `0x4b8` |
| 260 | `PMIF_SPI_PMIF_MONITOR_TARGET_ADDR_2` | `0x4bc` |
| 261 | `PMIF_SPI_PMIF_MONITOR_TARGET_ADDR_3` | `0x4c0` |
| 262 | `PMIF_SPI_PMIF_MONITOR_TARGET_ADDR_4` | `0x4c4` |
| 263 | `PMIF_SPI_PMIF_MONITOR_TARGET_ADDR_5` | `0x4c8` |
| 264 | `PMIF_SPI_PMIF_MONITOR_TARGET_ADDR_6` | `0x4cc` |
| 265 | `PMIF_SPI_PMIF_MONITOR_TARGET_ADDR_7` | `0x4d0` |
| 266 | `PMIF_SPI_PMIF_MONITOR_TARGET_WDATA_0` | `0x4d4` |
| 267 | `PMIF_SPI_PMIF_MONITOR_TARGET_WDATA_1` | `0x4d8` |
| 268 | `PMIF_SPI_PMIF_MONITOR_TARGET_WDATA_2` | `0x4dc` |
| 269 | `PMIF_SPI_PMIF_MONITOR_TARGET_WDATA_3` | `0x4e0` |
| 270 | `PMIF_SPI_PMIF_MONITOR_TARGET_WDATA_4` | `0x4e4` |
| 271 | `PMIF_SPI_PMIF_MONITOR_TARGET_WDATA_5` | `0x4e8` |
| 272 | `PMIF_SPI_PMIF_MONITOR_TARGET_WDATA_6` | `0x4ec` |
| 273 | `PMIF_SPI_PMIF_MONITOR_TARGET_WDATA_7` | `0x4f0` |
| 274 | `PMIF_SPI_PMIF_MONITOR_STA` | `0x4f4` |
| 275 | `PMIF_SPI_PMIF_MONITOR_RECORD_0_0` | `0x4f8` |
| 276 | `PMIF_SPI_PMIF_MONITOR_RECORD_0_1` | `0x4fc` |
| 277 | `PMIF_SPI_PMIF_PMIC_ACC_VIO_INFO_0` | `0x950` |
| 278 | `PMIF_SPI_PMIF_PMIC_ACC_VIO_INFO_1` | `0x954` |
| 279 | `PMIF_SPI_PMIF_PMIC_ACC_VIO_INFO_2` | `0x958` |
| 280 | `PMIF_SPI_PMIF_PMIC_ACC_VIO_INFO_3` | `0x95c` |
| 281 | `PMIF_SPI_PMIF_PMIC_ACC_VIO_INFO_4` | `0x960` |
| 282 | `PMIF_SPI_PMIF_PMIC_ACC_VIO_INFO_5` | `0x964` |
| 283 | `PMIF_SPI_PMIF_PMIC_ACC_SCP_VIO_INFO_0` | `0x968` |
| 284 | `PMIF_SPI_PMIF_PMIC_ACC_SCP_VIO_INFO_1` | `0x96c` |
| 285 | `PMIF_SPI_PMIF_PMIC_ACC_SCP_VIO_INFO_2` | `0x970` |
| 286 | `PMIF_SPI_PMIF_PMIC_ACC_SCP_VIO_INFO_3` | `0x974` |
| 287 | `PMIF_SPI_PMIF_PMIC_ACC_SCP_VIO_INFO_4` | `0x978` |
| 288 | `PMIF_SPI_PMIF_PMIC_ACC_SCP_VIO_INFO_5` | `0x97c` |
| 289 | `PMIF_SPI_PMIF_PMIF_ACC_VIO_INFO_0` | `0x980` |
| 290 | `PMIF_SPI_PMIF_PMIF_ACC_VIO_INFO_1` | `0x984` |
| 291 | `PMIF_SPI_PMIF_PMIF_ACC_VIO_INFO_2` | `0x988` |
| 292 | `PMIF_SPI_PMIF_PMIC_ALL_ACC_VIO_INFO_0` | `0x9a4` |
| 293 | `PMIF_SPI_PMIF_PMIC_ALL_ACC_VIO_INFO_1` | `0x9a8` |
| 294 | `PMIF_SPI_PMIF_PMIC_ALL_ACC_VIO_INFO_2` | `0x9ac` |

### `mt6877_regs1`

| Index | Donor register name | Factory offset |
|---:|---|---:|
| 295 | `PMICSPI_MST_SPIWRAP_EN` | `0x14` |

## Limits and next step

The names are adopted as high-confidence cross-reference labels because all raw table words match exactly, not because the Xiaomi device is identical. The driver body, DT wiring, PMIC data, clock provider assumptions, and runtime state still require factory-first verification. Next PWRAP work should use these confirmed table names to trace the entire `pwrap_probe` reset/init and no-reset branches, the corresponding register writes, and error cleanup, then update the active reconstructed driver only where the factory instruction evidence is closed. The active master-structure field order has now been corrected to the recovered descriptor sequence; source SHA-256 is recorded in the reconstruction status. No build, test, or device/flash operation was run.

## Factory probe table-index audit continuation — 2026-12-10

Parsed all `ldrsw [table, #offset]` references in the saved complete
`pwrap_probe` disassembly, then checked the exact donor enum/MT6877 arrays.
Only three references use indices >=200:

| Factory VA | Table index | Exact MT6877 name | Target offset | Factory action |
|---|---:|---|---:|---|
| `0xffffff80086d8598` | 227 | `PMIF_SPI_PMIF_INIT_DONE` | `0x0` | read the initialization gate |
| `0xffffff80086d89f4` | 228 | `PMIF_SPI_PMIF_TIMER_CTRL` | `0x3e4` | write `3` when capability bit 9 is set |
| `0xffffff80086d8a40` | 231 | `PMIF_SPI_PMIF_IRQ_EVENT_EN_3` | `0x450` | read, OR descriptor `int_en_all`, write back when capability bit 9 is set |

The target descriptor has capability word `0xa00` and `int_en_all=0`, so the
bit-9 branches select the PMIF timer and IRQ-event paths; the latter writes
back the value it just read. The alternate branches use legacy table indices
51 (`PWRAP_TIMER_EN`) and 42 (`PWRAP_INT_EN`). Evidence is the instruction
sequence at `0xffffff80086d89a4..0xffffff80086d8a88` and the target descriptor
words documented above. This corrects the earlier broad phrasing that implied
many distinct high table indices are used directly by `pwrap_probe`.

The zero-INIT_DONE cold branch is visibly inlined into the factory
`pwrap_probe`; no separate `pwrap_init` symbol appears in the validated
PWRAP KALLSYMS range. Its legacy configuration sequence writes through table
indices 15 (`HIPRIO_ARB_EN`), 1 (`WRAP_EN`), 0 (`MUX_SEL`), 18 (`MAN_EN`),
2 (`DIO_EN`), and repeatedly 19 (`MAN_CMD`) at
`0xffffff80086d8718..0xffffff80086d88a4`; the factory table values at all
these indices are zero. Further cold-branch writes after the wait are visible
at `0xffffff80086d8b84..0xffffff80086d8c1c`, including indices 18, 0, 1, 15,
and 32. The factory table's indices 0..34 are zero, so these accesses alias
primary base + 0, while index 35 is the nonzero WACS2_RDATA alias at `0x8a8`.
This statically confirms the cold path's base+0 write hazard; it does not
establish the hardware effect of each write or make that branch safe to copy.

The following continuation refines those type/child conditions and the
post-wait success/error path. The upstream donor is used only to label
identical register tables and cross-check architecture; the factory Image
remains authoritative. No kernel source change, build/test, or device/flash
action was performed.

## Factory descriptor-conditioned branch refinement — 2026-12-10

The saved factory descriptor and the previously recovered OF match data give
the values used by the conditionals in `pwrap_probe`: master `type=10`,
`caps=0xa00`, `init_done=0x8000`, and null `init_soc_specific`; the matched
MT6359 child has `type=3` and `caps=0`. The exact child record is documented in
the boot audit and active source's MT6359 entry agrees on those raw values.

For a cold PMIF INIT_DONE result, factory code first resets the primary
wrapper reset control (and the optional bridge reset only if present). The
master-type conditional excludes MT6877 from the type-15 DCM branch; the
slave-type comparison against 4 excludes MT6359 from the MT6397 OP_TYPE /`MSB_FIRST` branch. Since the MT6359 slave caps word is zero, the conditional
at `0xffffff80086d86ec` skips the optional SPI-slave reset body and joins the
common legacy wrapper init. The common path sets WRAP_EN, HIPRIO_ARB_EN, and
WACS2_EN, then calls the descriptor callback at `+0x38`. That callback is the
exact factory `pwrap_common_init_reg_clock`; its disassembly compares type 10
and returns success without MMIO writes. The slave-cap tests then skip
serial-delay, dual-I/O and security setup; master type 10 skips the MT8135
RRARB branch. Factory code proceeds to enable WACS0/1/2, configure STAUPD,
skip the null SoC-specific callback, set INIT_DONE0/1/2, skip WACS3 and bridge
handling, and rejoin the probe's WACS2_RDATA/init_done check. Those legacy
register table entries all have zero offsets on the factory MT6877 primary
table except WACS2_RDATA (index 35 = `0x8a8`), so the write-alias hazard
extends through this common init sequence.

The normal LK-initialized branch is separately closed at this level: cap bit 9
selects PMIF INIT_DONE index 227; zero enters the cold branch, while nonzero
reads WACS2_RDATA via index 35 and requires `(RDATA & 0x8000) != 0`. Failure
sets `-ENODEV` at `0xffffff80086d8918` and enters cleanup. Success bypasses
cold init and proceeds to the same post-check configuration. For target
`caps=0xa00`, the code skips the legacy WDT-unit write, then writes descriptor
`wdt_src=0xffffffff` through index 54 (table offset zero), sets PMIF timer
index 228 to 3, and read/OR/writes PMIF IRQ event index 231 with
`int_en_all=0`. Cap bit 8 is clear, so the legacy timer branch and WDT_SRC_1
branch are not selected; INT1 and bridge paths are also skipped. The exact
MMIO semantics of writing all ones to PMIF INIT_DONE and the final hardware
effects of the cold aliases remain unverified.

Disassembly anchors: cold entry `0xffffff80086d862c`; target MT6359-cap skip
`0xffffff80086d86ec`; common setup begins at `0xffffff80086d8bc0`; callback
indirect call `0xffffff80086d8c44`; WACS2/INIT_DONE setup
`0xffffff80086d8eec..0xffffff80086d8f78`; post-check target continuation
`0xffffff80086d8598..0xffffff80086d8a88`. Callback extent and behavior are
saved in `pwrap-common-init-reg-clock-disassembly-20261208.s`. These claims
are direct instruction/descriptor observations plus high-confidence register
labels from exactly matching donor arrays; they are not runtime observations.

The `-ENODEV` result from the WACS2_RDATA/init_done failure at
`0xffffff80086d8918` enters the probe error-unwind path at
`0xffffff80086d8c50`. For MT6877, capability bit 12 is clear, so the
`clk_wrap_sys` and `clk_wrap_tmr` unwind blocks are skipped. Bit 11 is set, so
the path disables and unprepares `clk_ulposc_osc` and then `clk_ulposc`; it
then disables/unprepares `clk_wrap` and `clk_spi`, returning the original
error. The recovered wrapper offsets map these slots to `+0x48`, `+0x40`,
`+0x38`, and `+0x30` respectively. This confirms cleanup for the target
feature mask; it does not resolve effects of preceding zero-offset MMIO
writes.

## PMIF INIT_DONE bit behavior cross-check — 2026-12-10

The exact embedded LK main DTB has an enabled-by-default `/spmi@10027000`
node with compatible `mediatek,mt6877-pmif-m`; `fdtget` reports its `reg`
resources beginning at `0x10027000`, `0x10027900`, and `0x10029000`. The FDT
SHA-256 is `f98edb3ae5b5d973550e7736da13ade7b8dbbaa841d84e51dbd89c49f3b85882`.

The Xiaomi Ruby PMIF driver (SHA-256
`ff8a915479d490c7854a04aa40a8b1e2b188a6a0ed365124d75d923013dbb1c8`) maps
that exact compatible to `mt6xxx_pmif_m_arb_v2`, uses a table where
`PMIF_INIT_DONE` is offset `0`, writes `0x1` to that register in
`pmif_spmi_enable_m_v1()`, and tests `(readl(PMIF_INIT_DONE) & 1)` in
`is_pmif_spmi_init_done()`. The factory LK's own `pwrap_init_lk` helper
independently reads `0x10026000` and tests bit 0, as detailed in
`lk-pwrap-and-watchdog-reset-trace-20261210.md`. These independent, same-
compatible observations strongly identify bit 0 as the PMIF initialization
latch used by the software.

This raises confidence that the factory kernel's `wdt_src=0xffffffff` write
through `mt6877_regs[54] == 0` targets the same software-visible PMIF init
register and includes its bit 0. It still does **not** prove MT6877's behavior
for bits 31..1, whether writes are ordinary RW or have other side effects, or
whether every relevant clock/power condition is met. Do not silently change
`wdt_src` yet: retain the exact Image write as fact and the hardware effect as
partially unresolved. The Xiaomi driver is an architecture/compatible
cross-check, not BL8000 factory source.

## Historical factory runtime correlation — 2026-12-10

The paired successful factory-kernel run is retained under
`diagnostics/alpine-stock-20261125/`. Its LK log (SHA-256
`bc4f479a36ee20829f42cd6516a27b06c5cedf20c214f7e2fd8264db65fe27c1`)
records preloader `is_pwrap_init_done 0`, completes `pwrap_init` with
`init pass, ret=0`, then later records Linux handoff support with WACS1
INIT_DONE shift 15 and LK's `pwrap_init_lk` observing bit 0 already set and
doing nothing. This supports that Linux enters the already-initialized path
for this run.

The paired dmesg (SHA-256
`8ac427399c35f66e1b8b3850e1046182c8765c6eb97d6007148cbff240b742ae`)
records the MTK watchdog's successful probe and first two kicks at about
0.962 s. Later, at 8.758713 s, an RTC interrupt is handled through the
`10026000.pwrap:mt6359-pmic` child; earlier `mt6359p-misc` and `mt6359-rtc`
child probes also complete successfully. This is runtime evidence that the
factory PWRAP path remains functional in that capture after reaching its
post-check setup. It makes the `wdt_src` alias write unlikely to be a fatal
init failure in that run, but it does not reveal the register's exact bit
write semantics or establish that every boot takes the same branch. Do not
remove or alter the factory write based on this evidence alone.

## 2026-12-11 LK PMIF callback boundary clarification

The indirect callback recovered from LK `FUN_4601ec3c` is at static LK-core
entry `0x4601eb04` (runtime Thumb pointer `0x4821eb05`). Its instruction body
reads the first configured register-table offset through the controller
context, reads `base + offset`, tests bit 0, and returns success or `-ENODEV`;
it does not store. The controller base observed in the descriptor is
`0x10027000`, which belongs to the SPMI PMIF controller. This is physically
distinct from the PWRAP primary resource at `0x10026000` used by Linux's
MT6877 register-index-54 alias. Therefore this LK callback confirms a status
check on its own controller, not the effect of Linux's `wdt_src=0xffffffff`
write to the PWRAP base. Do not combine the two base+0 observations as one
register or infer the Linux write's semantics from this callback. The raw
callback listing and LK trace details are in
`lk-pmif-init-state-callback-stock-disassembly-20261211.s` and
`lk-pwrap-and-watchdog-reset-trace-20261210.md`.
