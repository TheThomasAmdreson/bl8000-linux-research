# Factory MT6359 DEW table reconstruction — 2026-12-10

## Factory evidence

The saved extraction `pwrap-mt6877-register-tables-20261208.csv` contains the exact 43-word `mt6359_regs` object at factory Image VA `0xffffff8009a6041c`; its bounded extent is documented in `pwrap-pmic-initcall-review-20261208.md`. The active kernel's matched PMIC child is MT6359 (`type=3`). The target slave descriptor layout is `dew_regs +0x00`, type `+0x08`, regmap config `+0x10`, caps `+0x18`, read callback `+0x20`, write callback `+0x28`; target callback pointers resolve to `pwrap_read16` / `pwrap_write16` per the same review.

The factory IRQ/helper instructions provide semantic anchors beyond the raw table:

- CRC branch loads slave register-table word at byte displacement `0x58` = index 22, and the write callback is invoked with values 1 and 0. Target word 22 is `0x0412`; the donor names this `PWRAP_DEW_CRC_SWRST`.
- CRC branch loads table word index 4 (`+0x10`), target value `0x0414`, and writes zero: `PWRAP_DEW_CRC_EN`.
- `pwrap_reenable_pmic_logging` reads command/data entries 24–35, then writes table index 23 (`0x040a`) with 1; the target strings identify this as enable SPI debug/recording. It writes index 40 (`0x0448`) with 1 then 0 to clear recorded commands.
- Ghidra pseudocode and saved strings identify command-history, WDATA-history, and monitor/register target roles for the other consumed entries. Xiaomi/BL8000 donor enum names corroborate these labels, while the 43 values below come from the Blackview factory extraction.

Correction to the helper audit: the common helper gate at `0xffffff80092315ac` is `___ratelimit(struct ratelimit_state *, const char *func)`, confirmed by its factory body and two-argument callsites. PWRAP helper logging gates are therefore rate-limit decisions, not regmap cache checks. See `ratelimit-implementation-ghidra-20261210.txt`.

## Recovered full table

| Index | Source symbol | Factory value |
|---:|---|---:|
| 0 | `PWRAP_DEW_BASE` | `0x0000` |
| 1 | `PWRAP_DEW_DIO_EN` | `0x040c` |
| 2 | `PWRAP_DEW_READ_TEST` | `0x040e` |
| 3 | `PWRAP_DEW_WRITE_TEST` | `0x0410` |
| 4 | `PWRAP_DEW_CRC_EN` | `0x0414` |
| 5 | `PWRAP_DEW_CRC_VAL` | `0x0416` |
| 6 | `PWRAP_DEW_MON_GRP_SEL` | `0x0000` |
| 7 | `PWRAP_DEW_CIPHER_KEY_SEL` | `0x0418` |
| 8 | `PWRAP_DEW_CIPHER_IV_SEL` | `0x041a` |
| 9 | `PWRAP_DEW_CIPHER_RDY` | `0x041e` |
| 10 | `PWRAP_DEW_CIPHER_MODE` | `0x0420` |
| 11 | `PWRAP_DEW_CIPHER_SWRST` | `0x0422` |
| 12–19 | MT6397-only DEW slots | all zero |
| 20 | `PWRAP_DEW_CIPHER_EN` | `0x041c` |
| 21 | `PWRAP_DEW_RDDMY_NO` | `0x0424` |
| 22 | `PWRAP_DEW_CRC_SWRST` | `0x0412` |
| 23 | `PWRAP_DEW_RG_EN_RECORD` | `0x040a` |
| 24–29 | `PWRAP_DEW_RECORD_CMD0`…`CMD5` | `0x0428`…`0x0432`, step 2 |
| 30–35 | `PWRAP_DEW_RECORD_WDATA0`…`WDATA5` | `0x0434`…`0x043e`, step 2 |
| 36 | `PWRAP_DEW_RG_ADDR_TARGET` | `0x0440` |
| 37 | `PWRAP_DEW_RG_ADDR_MASK` | `0x0442` |
| 38 | `PWRAP_DEW_RG_WDATA_TARGET` | `0x0444` |
| 39 | `PWRAP_DEW_RG_WDATA_MASK` | `0x0446` |
| 40 | `PWRAP_DEW_RG_SPI_RECORD_CLR` | `0x0448` |
| 41 | `PWRAP_DEW_RG_CMD_ALERT_CLR` | `0x0448` |
| 42 | `PWRAP_DEW_SPISLV_KEY` | `0x044a` |

## Reconstruction edit

`sources/linux-4.19.191-stock-reconstruction/drivers/soc/mediatek/mtk-pmic-wrap.c` now declares DEW symbols 22–42 and replaces raw mt6359 slots 24–42 with named initializers. It also corrects the formerly misplaced values at indices 20 and 21: CIPHER_EN is `0x041c`, RDDMY is `0x0424`; the prior source had `0x0412` and `0x040a`, which belong at indices 22 and 23. The active source edit is limited to this enum/table. Handler implementation, helper restoration, and MT6877 OF match remain separate unresolved work. No build/test/device operation was performed.
