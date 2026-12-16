# PWRAP interrupt audit checkpoint — 2026-12-10

## Factory binary artifacts saved

- `pwrap-interrupt-stock-disassembly-20261210.s` — exact factory `Image` disassembly for `pwrap_interrupt`, VA `0xffffff80086d992c` through the next KALLSYMS function at `0xffffff80086dc6e0`; SHA-256 `e7d684da2de3f2e0926fce1357cc8ba9c965203d721a545afde5d537f39e7fc7`.
- `pwrap-interrupt-ghidra-export-20261210.txt` — read-only Ghidra export of the same function; SHA-256 `f234ad48a59586007810b1efb892cb4cc9200e902918222046bf5b12c0364e0d`.

Ghidra was run with the existing project using `-readOnly -noanalysis`; no full reanalysis or project mutation was requested. The temporary export was copied here so it survives a workstation restart.

## Preliminary interpretation — verify on resume

Factory handler has signature consistent with `irqreturn_t pwrap_interrupt(int irqno, void *dev_id)`. It unwraps driver data and dispatches according to the master feature bits. The MT6877 master enables the PMIF IRQ3 route: the handler reads the PMIF IRQ flag 3 entry, handles CRC error, PMU/MPU violation, hardware-monitor match, and WDT-timeout cases, then writes the observed flags to IRQ clear 3 and returns `IRQ_HANDLED`.

The current reconstruction has only the generic fallback handler, which reports `PWRAP_INT_FLG`, clears `PWRAP_INT_CLR` with all ones, and returns handled. It lacks the target PMIF branches and several helpers seen in the factory function. This is a material source gap. Do not wire the MT6877 OF match or implement guessed helpers until the exact target control flow, table indices, callback signatures, and register semantics are checked against the disassembly.

Important arithmetic caution: factory register-table accesses use a scaled table index (four bytes per entry), while the table's register offsets are separate values. Resolve each access from the raw AArch64 load/scale sequence and the exact `mt6877_regs`/`regs1` data before recording an index. Earlier scratch interpretation may have mixed table displacement with MMIO register offset; treat the PMIF branch mapping above as a working outline pending that reconciliation.

## Resume steps

1. Read the saved disassembly around the CRC and violation branches and decode every table index from the `ldrsw`/address arithmetic.
2. Compare those indices with the factory `mt6877_regs` and `mt6877_regs1` arrays already recorded in `pwrap-mt6877-table-cross-check-20261210.md`.
3. Use Xiaomi Ruby / BL8000 donor code only to map architecture and helper intent; factory `Image` remains authoritative.
4. Record the verified handler control flow, helper names/signatures, flags, and uncertainty in a durable report before editing reconstruction source.
5. Continue the static boot audit; no flashing or device operation before it is complete.

No source edits, builds, tests, device commands, reboot, or flashing occurred in this checkpoint.
