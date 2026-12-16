# Factory `pwrap_interrupt`: MT6877 register-index audit — 2026-12-10

## Binary and scope

This report decodes the factory `Image` handler at VA `0xffffff80086d992c` using AArch64 instructions and the exact-match MT6877 register arrays recorded in `pwrap-mt6877-table-cross-check-20261210.md`. The factory Image SHA-256 is `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. The complete bounded disassembly and read-only Ghidra export are saved beside this report.

For `ldrsw Xt,[Xn,#imm]` on the pointer to the 32-bit register-index array, `imm / 4` is the enum/table index. The signed value loaded from the table is then added to the MMIO base. That index is distinct from the register offset stored in that entry.

## Factory MT6877 dispatch and register map

The handler arguments follow the platform IRQ callback ABI: `irqno` in `x0`, `dev_id` in `x1`. The `dev_id` object is held in `x19`; observed fields include device pointer at object `+0x00`, primary MMIO base at `+0x08`, and master descriptor pointer at `+0x20`. The factory master capability word at descriptor `+0x30` is `0xa00`: bit 4 (`PWRAP_CAP_INT1_EN`) is clear and bit 9 (`PWRAP_CAP_ARB_V3`) is set. Therefore the handler takes the PMIF IRQ3 branch at `0xffffff80086d9d80`, not the legacy INT1 branch beginning at `0xffffff80086d99b0`.

| Factory instruction VA | Table displacement | Index | Symbolic entry | Factory MMIO offset | Operation |
|---|---:|---:|---|---:|---|
| `0xffffff80086d9d80` | `0x3a0` | 232 | `PMIF_SPI_PMIF_IRQ_FLAG_3` | `0x458` | Read flags; zero skips to return. |
| CRC branch | `0x39c` | 231 | `PMIF_SPI_PMIF_IRQ_EVENT_EN_3` | `0x450` | Write master `int_en_all` from descriptor `+0x18`. |
| CRC branch | `0x394` | 229 | `PMIF_SPI_PMIF_CRC_CTRL` | `0x39c` | Write zero after slave CRC reset/disable operations. |
| CRC branch | `0x398` | 230 | `PMIF_SPI_PMIF_STAUPD_CTRL` | `0x04c` | Read, AND `0x1fe`, write back. |
| Violation branch, `0xffffff80086d9de0` | `0x454` | 277 | `PMIF_SPI_PMIF_PMIC_ACC_VIO_INFO_0` | `0x950` | Read; if bit 31 is set, write value with bit 31 set. |
| Violation branch, `0xffffff80086d9e2c` | `0x46c` | 283 | `PMIF_SPI_PMIF_PMIC_ACC_SCP_VIO_INFO_0` | `0x968` | Same valid-bit read/ack pattern. |
| Violation branch, `0xffffff80086d9e78` | `0x484` | 289 | `PMIF_SPI_PMIF_PMIF_ACC_VIO_INFO_0` | `0x980` | Same valid-bit read/ack pattern. |
| Common PMIF exit | `0x3a4` | 233 | `PMIF_SPI_PMIF_IRQ_CLR_3` | `0x45c` | Write original IRQ3 flags to clear observed bits. |

The event-enable table index is 231 (`0x39c / 4`); do not confuse it with the entry's MMIO offset `0x450`. The final clear uses index 233 (`0x3a4 / 4`), MMIO offset `0x45c`. This resolves the prior table-index ambiguity for the MT6877 path.

## Branch conditions and helpers

The exact factory flag tests are:

- `flag & BIT(2)`: CRC error. Calls `pwrap_reenable_pmic_logging` (`0xffffff80086d6ec8`), `pwrap_swinf_info` (`0xffffff80086dda14`), `pwrap_monitor_info` (`0xffffff80086d77ac`), and `pwrap_sw_monitor_clr` (`0xffffff80086d7b74`). Then enables PMIF IRQ events from master descriptor `+0x18`, resets/disables PMIC CRC through the slave write callback, disables PMIF CRC, masks STAUPD control with `0x1fe`, and reaches common IRQ3 clearing.
- `flag & 0x30`: PMU/MPU access violation. Calls `pwrap_mpu_info` (`0xffffff80086df4d4`), reads and acknowledges the valid-bit records at indices 277, 283, and 289, invokes the AEE warning path, then reaches common IRQ3 clearing.
- Otherwise `BIT(27)`: optional dynamic-debug message, followed by waking the PWRAP worker/thread. This sequence is inlined in the factory body; donor `wake_up_pwrap()` is only a naming/architecture cross-check.
- Otherwise `BIT(28)`: optional dynamic-debug WDT-timeout log.
- Any other nonzero IRQ3 flag reaches common clearing with the observed flags.

The CRC slave write callback is indirect: Ghidra shows a function pointer loaded from the slave descriptor at `+0x28`; it is called with the wrapper, a 32-bit DEW register address loaded from the slave table at `+0x58`, and `1`, then called again with `0`. A further callback writes zero to the slave CRC enable register. This supports CRC SW reset set/clear and CRC disable. Verify the exact target callback prototype/name and DEW values from the slave descriptor before source reconstruction.

## Other-chip branch must remain separate

The leading `INT1_EN` path is not the factory MT6877 route. For chips with capability bit 4 set, it reads legacy INT0 at index 44 (`0xb0/4`) and clears with index 45 (`0xb4/4`); it reads INT1 at index 107 (`0x1ac/4`) and clears at index 108 (`0x1b0/4`). These early small indices explain the legacy path; index 107 is not the MT6877 PMIF IRQ flag.

## Reconstruction consequence and next action

At the time this report was first written, the active handler was a generic fallback. That state is superseded by the later MT6877 implementation in `drivers/soc/mediatek/mtk-pmic-wrap.c`; see the probe reconstruction report and the continuation below. The original open questions about complete helper/handler parity and safe probe registration still apply.

## AEE MPU warning call comparison — 2026-12-10

Factory `pwrap_interrupt` at `0xffffff80086d9eb8..0xffffff80086d9ef0` first
calls `___ratelimit` (`0xffffff80092315ac`) with the handler's static
ratelimit-state and function label, then on admission calls the AEE warning
function (`0xffffff8008a446b4`) with:

- `x0`: factory file string `drivers/soc/mediatek/mtk-pmic-wrap.c`;
- `w1`: source line `0xf0c` (3852);
- `w2`: `0` (`DB_OPT_DEFAULT`);
- `x3`: `PWRAP:MPU Violation` module/tag;
- `x4`: the same literal as message.

The active tree's `drivers/misc/mediatek/include/mt-plat/aee.h` defines
`aee_kernel_warning(module, msg...)` as a static `DEFINE_RATELIMIT_STATE`
followed by `aee_kernel_warning_api_func(__FILE__, __LINE__, DB_OPT_DEFAULT,
module, msg...)`. Its limiter and API argument order match the factory pattern;
current C source uses the exact factory tag/message. The unavoidable source
line differs (`mtk-pmic-wrap.c` is a shorter reconstruction). The 4.19
reconstruction Makefile enables `-fmacro-prefix-map=$(srctree)/=` when accepted
by the selected compiler (`Makefile:860`), which should yield a relative
`drivers/soc/mediatek/mtk-pmic-wrap.c` spelling when built from the tree root.
The exact compile command for this active source has not been captured, and
factory Ghidra's rendered string label truncates the string; byte-for-byte
filename equality therefore remains unproven. This is diagnostic metadata only; no evidence
shows it changes IRQ3 register behavior. The reconstruction retains the normal
macro rather than hardcoding a presumed build path or original line number.

Factory raw evidence: `pwrap-interrupt-stock-disassembly-20261210.s` lines
366–380 and `pwrap-interrupt-ghidra-export-20261210.txt` around the
`0xffffff80086d9eb8` block. Source definition is in the noted `aee.h` lines
167–176. The IRQ MPU branch's read/valid-bit-ack ordering and warning argument
values otherwise match the active C reconstruction at source level. This does
not establish compiler-object parity, exact build-time `__FILE__`, or original
line-number parity.

No kernel source edit, build/test, device command, reboot, or flashing was performed.
