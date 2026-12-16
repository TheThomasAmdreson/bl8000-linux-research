# Factory helpers called by the MT6877 PWRAP IRQ — 2026-12-10

## Evidence

Five functions were exported from the existing Ghidra database using `-readOnly -noanalysis`; this did not trigger a full Image analysis or mutate the project. Exports and hashes:

| Factory symbol | VA | Saved export | SHA-256 |
|---|---:|---|---|
| `pwrap_reenable_pmic_logging` | `0xffffff80086d6ec8` | `pwrap-reenable-pmic-logging-ghidra-20261210.txt` | `b594a54412da07f11102b9534b8d2114ea135241902f307631a247efa4514ecc` |
| `pwrap_swinf_info` | `0xffffff80086dda14` | `pwrap-swinf-info-ghidra-20261210.txt` | `8eab4b23b502431ebcef8cb95d4d927fa264216d11b70ac0060c4620e9c7f4f6` |
| `pwrap_monitor_info` | `0xffffff80086d77ac` | `pwrap-monitor-info-ghidra-20261210.txt` | `8bf735d0192758c4297037873a4d45c761e5df8d11876a081272e506e09e67f5` |
| `pwrap_sw_monitor_clr` | `0xffffff80086d7b74` | `pwrap-sw-monitor-clr-ghidra-20261210.txt` | `eed7032b6a3494d3debf9c794fecf1c01d3b201237a8b8a57f8ffd6a24d304dd` |
| `pwrap_mpu_info` | `0xffffff80086df4d4` | `pwrap-mpu-info-ghidra-20261210.txt` | `f905db7e48cb3b0023efaeeea8b63065e9a787e6b4b03577a20a7b4b0b69dd15` |

Factory function boundaries and names are cross-checked against `pwrap-kallsyms-address-table-validation-20261210.txt`. Donor source names and intent are secondary cross-checks only.

## Recovered behavior relevant to the factory MT6877 descriptor

- **`pwrap_swinf_info`:** conditionally emits debug values for PMIF SWINF2 access, WDATA low word, RDATA low word, and SWINF2 status. The function itself has no observed MMIO write. Its branch is gated by Linux `___ratelimit()`.
- **`pwrap_monitor_info`:** rate-limited with Linux `___ratelimit()`. When admitted, it reports monitor control, target-write, monitor status, target channel/address/data, then walks `0x280 / 0x14 = 32` monitor records. Per record it decodes write bit 24, channel from bit 27 upward, command bits 25–26, low 16-bit address, and logs write-data. This is a diagnostic read path.
- **`pwrap_sw_monitor_clr`:** reads `mt6877_regs[231]` (`IRQ_EVENT_EN_3`, MMIO `0x450`) and captures the saved hardware-monitor-match bit 27. It writes `0x800` to index 248 (`MONITOR_CTRL`, MMIO `0x484`). If no match bit was captured, it writes `5` to the same control register. If matched, it writes `3` to index 257 (`MONITOR_TARGET_WRITE`, MMIO `0x4a8`), then writes `0x405` to monitor control and logs target-write/control state. This side effect is not represented by the current fallback handler.
- **`pwrap_mpu_info`:** rate-limited with Linux `___ratelimit()`. It tests master capability bit 9 (`caps` byte `+0x31`, bit 1) and selects the PMIF-specific diagnostic set for this target rather than older generic MPU registers. It reads/logs PMIC violation records 0–5, SCP records 0–5, and PMIF records 0–2. The helper is separate from the IRQ handler's valid-bit acknowledgement writes to PMIF entries 0 at indices 277, 283, and 289.
- **`pwrap_reenable_pmic_logging`:** reads/logs the last six PMIC command and write-data records through the slave read callback. For target caps `0xa00`, the `caps & 0x240` condition is true, so record slots 3–5 are included. It then uses the slave write callback to set the DEW SPI-debug/record-enable command and toggles the record-clear command `1`, then `0`. It may affect PMIC-side logging state, so it is not merely diagnostic.

The exact factory slave descriptor layout is corroborated by the MT6359 object and its data pointers: `dew_regs` `+0x00`, type `+0x08`, regmap config `+0x10`, caps `+0x18`, read callback `+0x20`, write callback `+0x28`. The active reconstruction's callback prototypes match target behavior: `int pwrap_read(struct pmic_wrapper *, u32, u32 *)` and `int pwrap_write(struct pmic_wrapper *, u32, u32)`. Target IRQ CRC calls use `dew_regs[22] = 0x0412` with values 1 and 0, then `dew_regs[4] = 0x0414` with value 0. `pwrap_reenable_pmic_logging` reads command/data entries 24–35, writes entry 23 (`0x040a`) with 1, then entry 40 (`0x0448`) with 1 and 0.

The common helper gate at `0xffffff80092315ac` is Linux `___ratelimit(struct ratelimit_state *, const char *func)`: target pseudocode has exactly two arguments, and its body accesses ratelimit-state fields and time/interval values. The saved target export is `ratelimit-implementation-ghidra-20261210.txt` (SHA-256 `5fce6229139cc91d6dfabfe4708b25e326de55759d8368ef35602dae3c363829`). This corrects the preliminary notes' mistaken “cache” wording. The helper gates are rate-limit decisions, not regmap cache tests.

The monitor helper entries use indices 248 and 257 by dividing the observed `ldrsw` table displacements `0x3e0` and `0x404` by four. The target array maps them to MMIO offsets `0x484` and `0x4a8`. Likewise, monitor-record index 275 (`0x44c / 4`) is the start of the target record bank; the helper advances by five 32-bit words for 32 records.

## Source reconstruction status

The active 4.19 reconstruction still does not implement these helper bodies or the MT6877 interrupt route. During this audit, its MT6359 DEW enum/table was corrected using exact target table words, helper accesses, target string labels, and donor names as a secondary cross-check. The helper bodies, gate conditions, and monitor record-bank spacing still need full factory-first recovery before wiring the handler. No build/test or device action was run.
