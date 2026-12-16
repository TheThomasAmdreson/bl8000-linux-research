# MT6360 TCPC early-init factory/source comparison — 2026-12-10

## Evidence and address mapping

Authoritative target: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved KALLSYMS decoder validates all 168,096 symbols and recomputed marker
offsets (`mt6360-tcpc-factory-symbol-boundaries-20261210.txt`). It places:

| Factory function | Entry VA | Image file offset | Body range from next symbol |
|---|---:|---:|---:|
| `mt6360_tcpc_init` | `0xffffff8008baef9c` | `0xb2ef9c` | `[0x8baef9c, 0x8bafc5c)`; 0xcc0 bytes |
| `mt6360_init_alert_mask` | `0xffffff8008bafc5c` | `0xb2fc5c` | `[0x8bafc5c, 0x8bafed4)`; 0x278 bytes |

The Image's file-backed code address base is `0xffffff8008080000`; subtract
that value to obtain file offsets. Raw disassembly was made from the exact
Image using LLVM objdump after wrapping it as an AArch64 ELF object. It is
instruction evidence, not Ghidra pseudocode and not recovered original C.
Saved listings:

- `mt6360-tcpc-init-factory-disassembly-20261210.s` (SHA-256
  `4d940389dfef6bf657d3e2302dd9ef015024fd25e5d51f6386206b73620b7583`)
- `mt6360-init-alert-mask-factory-disassembly-20261210.s` (SHA-256
  `9874c1314ad4fcae0159f63ab571e67f0c5b98bcf8102dde554e28c3d13ddae8`)
- `mt6360-tcpc-factory-symbol-boundaries-20261210.txt` (SHA-256
  `fbf40275524af68819a3e38043acee2079d0fa0d400eae568f0c8cc679868d1b`)

## `mt6360_tcpc_init` comparison

Active source is `sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/typec/tcpc/tcpc_mt6360.c`, lines 1972–2052; relevant register
constants are in `drivers/misc/mediatek/typec/tcpc/inc/mt6360.h` and
`inc/std_tcpci_v10.h`. The active target defconfig selects `TCPC_MT6360` and
`USB_POWER_DELIVERY`; `inc/tcpci_config.h` defines `CONFIG_TCPC_I2CRST_EN`,
`CONFIG_TCPC_VSAFE0V_DETECT_IC`, and
`CONFIG_TYPEC_CAP_LPM_WAKEUP_WATCHDOG`. The resolved stock config disables
`CONFIG_MTK_TYPEC_WATER_DETECT`, and cable-type detection is commented out in
`tcpci_config.h`; therefore those source-only branches are not selected here.

Factory instructions establish the following:

1. The entry uses `x0=tcpc`, `w1=sw_reset`; a stack protector is present.
   With `sw_reset` set, the path writes `MT6360_REG_SWRESET` (`0xa0`) with 1,
   reloads the RT Regmap cache, waits in the 1–2 ms interval, and propagates a
   negative reset-write result. With the flag clear, it bypasses that sequence.
   The compiler duplicates portions of the subsequent init sequence across
   these branches; this is code-generation shape, not a source-level fork.
2. Both paths write I2C reset register `0xbf` with `0x8f` (factory instructions
   at `0x8baf080` and `0x8baf2cc`), then role control `0x1a` with `0x0a` and
   debounce register `0xa1` with `10`. This agrees with source lines
   1993–2008 and the register definitions. The reset-register write is enabled
   by the active `CONFIG_TCPC_I2CRST_EN`.
3. Subsequent factory register writes align with active C ordering: power
   control `0x1c = 0x70`; RX/TX clock gating is in the `!sw_reset` branch; PHY
   controls follow; VCONN control `0x8c = 0x41`; VBUS control `0xda = 0x0a`;
   RX control `0xcf` and TCPC control `0x19` are read/modify/write operations;
   one-shot Rp connect is enabled; then alert masks are initialized. The DRP
   helper path writes registers `0xa2`/`0xa3` with the values represented in
   `mt6360-tcpc-init-factory-disassembly-20261210.s` and the matching active
   `mt6360_init_drp_duty()` helper. These operation groups match source lines
   2000–2033 at control-flow/order level.
4. The factory calls `mt6360_init_alert_mask` directly at
   `0x8bafa90`, then conditionally writes watchdog register `0xbe = 7` and
   enables the watchdog according to the TCPC flag. It finally writes mode
   control `0x8f` and delays 1 ms. This matches source lines 2039–2050.
5. Apart from the software-reset error path, per-register write failures take
   diagnostic paths and execution continues; the active source likewise
   ignores those helper return values in this init function. The early reset
   helper result is checked and returned, matching the source's early error
   exit. Exact logging file/line strings and compiler equivalence are not
   claimed.

The historical non-stock oops at `mt6360_tcpc_init+0xe4` is not used as factory
evidence. The previous i2c5 audit's independent comparison of the `0xbf=0x8f`
operation is retained in `analysis/vendor-artifacts/bl8000/i2c-evidence/i2c5-audit-20261129.md`.

## `mt6360_init_alert_mask` comparison

Active source lines 642–712 define the alert, power, fault, extended and vendor
masks and call them in that order. Factory disassembly independently exposes
the corresponding register operations in the same order:

| Factory register operation | Factory evidence | Active source mapping |
|---|---|---|
| 16-bit alert mask `0x12 = 0x867f` | `0x8bafc5c` onward | `__mt6360_init_alert_mask`; PD options and fault bit included |
| power-status mask `0x14 = 0x04` | `0x8bafd08` onward | `mt6360_init_power_status_mask`; VBUS-present bit |
| fault-status mask `0x15 = 0x02` | `0x8bafd64` onward | `mt6360_init_fault_mask`; VCONN-OC bit |
| extended-status mask `0x16 = 0` | `0x8bafdd0` onward | `mt6360_init_ext_mask` |
| five-byte vendor mask, starting `0x91` | `0x8bafe4c` onward | `mt6360_init_vend_mask`; length matches `MT6360_VEND_INT_MAX == 5` |

Factory code returns 0 after these operations and does not propagate individual
mask-write failures, as does the active callback. The alert mask constant
`0x867f` is consistent with the active configuration: core CC/power/vendor
alerts, USB-PD alert bits, and fault alert. The vendor-mask bytes are assembled
from fixed VCONN/VSAFE0V bits and runtime TCPC flags; the active source defines
the same conditional bits. The machine instructions show the five-byte write
but this comparison does not claim that every dynamic flag combination has
been exhaustively proven.

## Tool/project constraint and remaining work

The saved analysis snapshot for 2026-12-05 has no function entries. A bounded
read-only attempt to inspect the saved Ghidra project failed before opening its
program: the installed Ghidra 12.1.4 reports the project database was created
by a newer Ghidra version. No project data was modified. Do not retry that
unchanged open. The limited objdump listings above use the raw Image and
validated KALLSYMS bounds, and do not require whole-image auto-analysis.

This closes a source/control-flow/register-value comparison for these two
selected MT6360 callbacks. It does not establish generated-object identity,
all helper semantics, complete active source provenance, all runtime flag
states, or full boot-chain equivalence. Continue the static boot audit; no
build, test, flash or phone operation was performed.
