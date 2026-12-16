# Factory LK PWRAP status and watchdog reset trace — 2026-12-10

## Scope and artifact identity

This is a static trace of the retained BL8000 LK core, not a Linux kernel trace
and not proof that a particular watchdog reset occurred during the earlier
Linux boots. The binary is `analysis/lk-a-core.bin`, SHA-256
`be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`. It was
opened with REA/Ghidra 12.1.4 as a little-endian ARM raw image at entry
`0x46000000`, matching the retained snapshot's identity and analysis profile.
Ghidra reports 1,618 procedures and 4,871 defined strings. Static analysis does
not emulate MMIO.

## `pwrap_init_lk` is a read-only status helper

The string `pwrap_init_lk` at `0x4607ed04` has an xref from
`0x4601db16`, inside `FUN_4601db10` (body `0x4601db10..0x4601db41`). The
function's relevant actions are:

1. Log `pwrap_init_lk` through the format string `[PWRAP] %s\n` at
   `0x4607ed68`.
2. Load physical address `0x10026000` and read one 32-bit word there.
3. Log it with `[PWRAP] is_pwrap_init_done %d\n` at `0x4607ed74`.
4. Test bit 0 (`lsls ..., #31`; the sign/negative flag comes from original bit
   0). If set, log `wrap_init already init, do nothing` at `0x4607ed94`.
5. Return zero.

Its complete xref inventory for `0x10026000` consists of the address material
and the load at `0x4601db24`/`0x4601db28`; there is no store in this function.
The function is called from `FUN_460042b4` at `0x460043b2`. That platform
initialization function orders the `pmif spmi init` operation (`FUN_4601ec3c`)
before `FUN_4601db10`, then calls the next PMIC initialization helper
`FUN_4601df00`. This matches the retained LK log: after the earlier preloader
reports INIT_DONE=0 and LK runs `pwrap_init`, LK later prints `pwrap_init_lk`,
`is_pwrap_init_done 1`, and `wrap_init already init, do nothing`.

The helper confirms that LK reads bit 0 of PMIF INIT_DONE at `0x10026000` and
observes it set on the logged handoff path. It does **not** show LK writing this
register. Therefore it cannot establish the effect of Linux's later write of
`0xffffffff` through factory `mt6877_regs[54] == 0` to that same address.

### Adjacent PMIF/SPMI routine (identity still partial)

`FUN_4601ec3c` is the `pmif spmi init` call. It obtains a per-controller
context from `FUN_4601e9b0` (context stride `0x4c`), calls a callback at context
offset `+0x48`, and on the initialization branch installs an operations
pointer via `FUN_4601eecc` and runs `FUN_4601edb4`. The latter contains
`spmi_read_check` strings and dispatches through the SPMI object at
`param + 0x1c` / callback offset `+0x2c`. The callback/table contents and the
full semantic names of this context are unresolved. No direct reference to
`0x10026000` was observed from this path, so it is not evidence that the SPMI
routine sets PMIF INIT_DONE.

## LK watchdog reset explicitly disables the SPI wrapper

String `[WDT] %s disable pwrap before wdt` at `0x460ae8e4` is referenced at
`0x4605a3ec` inside `FUN_4605a33c` (body `0x4605a33c..0x4605a405`). The same
function references `mtk_wdt_reset` at `0x460ae658` and logs the WDT reset
mode and software-reset message. Its terminal sequence in ARM instructions is:

| Address | Instruction/effect |
|---|---|
| `0x4605a3c0..0x4605a3c4` | delay call with argument `100` |
| `0x4605a3f2` | call `FUN_4601db54` |
| `0x4605a3f6..0x4605a402` | load `0x10007014`, store `0x1209` (WDT software-reset register) |
| `0x4605a404` | infinite branch |

`FUN_4601db54` (body `0x4601db54..0x4601db73`) logs
`[PWRAP] pmic wrap disable` at `0x4607eeac`, stores zero to `0x10028014`
at `0x4601db6a`, then delays 10 ms. The exact factory MT6877 secondary
register-table mapping independently identifies `PMICSPI_MST_SPIWRAP_EN` at
offset `0x14` (`mt6877_regs1[295]`), so the LK store is to the SPI wrapper
enable register in the `spi_mst` resource. This is a separate `0x10028000`
resource; it is not the primary PMIF INIT_DONE register at `0x10026000`.

This proves the LK software-reset routine's static ordering: wait, disable the
SPI wrapper, wait, write the WDT SW reset key, then spin. It does not show that
this LK reset routine ran in the earlier kernel tests; nor does it mean Linux
should duplicate the LK sequence during normal boot. It gives a concrete
bootloader-side behavior to compare against observed reset logs.

## Evidence and retained REA analysis

Key REA operations on this target: `binary_overview`, `search_strings`,
`xrefs`, `resolve_containing_procedure`, `analyze_function`,
`procedure_pseudo_code`, `procedure_assembly`, and `read_bytes`. The complete
function dossiers are provider-derived pseudocode, not recovered source.

To retain this additional work without replacing the earlier snapshot, export
the active REA session to
`analysis/vendor-artifacts/bl8000/lk-a-core-analysis-resume-20261210.rea-snapshot.json`.

## Next audit actions

1. Persist the current REA Evidence bundle to the new snapshot path above.
2. Continue factory Linux `pwrap_disable` trigger/call-path audit and exact
   register-write semantics; keep LK reset behavior distinct from Linux probe.
3. Return to the wider static boot audit only after the factory paths and
   remaining unknowns have evidence-backed dispositions. Do not flash.

## 2026-12-11 PMIF initialization callback recovered

Followed the indirect callback in `FUN_4601ec3c` instead of treating it as an
unresolved PMIF initializer. The PMIF controller descriptor at static address
`0x460bd0e0` stores its callback pointer at `+0x48` as `0x4821eb05` (Thumb).
The shipped LK relocation delta is `+0x02200000`, so this maps to function
entry `0x4601eb04` in `analysis/lk-a-core.bin`. The routine calls
`FUN_4601e9b0(0, controller)` to recover the PMIF context, loads the PMIF base
and first register-table offset, reads that register, tests bit 0, and returns
zero if set or `-ENODEV` if clear. The first table offset in the static image
is zero, so this is a read of `0x10027000 + 0` (`PMIF_INIT_DONE` on the
controller selected by the LK DT). The exact instructions are saved in
`lk-pmif-init-state-callback-stock-disassembly-20261211.s`.

This target is a status callback, not a setter: it contains no store. It is
invoked before `FUN_4601ec3c` installs the SPMI operation and runs its initial
SPMI reads. Thus the examined LK PMIF path confirms a status gate on bit 0 but
does not show a write establishing it. It also does not determine the effect
of Linux's later factory `wdt_src = 0xffffffff` write through MT6877 register
table index 54 to PWRAP primary base+0. The boot log identifies the successful
`pwrap_init_preloader` sequence as preloader work; this LK callback is a later
check. Keep the hardware write semantics unresolved.

Evidence basis: the exact retained LK core hash above; raw pointer data at
`0x460bd0e0`; callback instructions at `0x4601eb04..0x4601eb22`; and the
relocation mapping in `lk-handoff-function-map-20261130.md`. Function names
`FUN_4601ec3c`, `FUN_4601e9b0` and `FUN_4601eb04` are analyst address labels,
not asserted source symbols. No runtime emulation or MMIO write was performed.
