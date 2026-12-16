# MT6877 frequency meter source candidate

Restored missing clk-fmeter-mt6877.c from the available MediaTek comparator and a narrow clk-fmeter-types.h containing fmeter_clk/FMETER_TYPE, avoiding introducing unrelated clock-debug code. Existing clk-mt6877-fmeter.h is reused.

Factory entries get_fmeter_clks 0xffffff80086cb110, mt_get_ckgen_freq 0xffffff80086cb11c, init 0xffffff8009c5b308; factory initcall symbol identifies source line694 matching comparator. Bounded CKGEN entry disassembly confirms lock and clock table scan. Full arithmetic/register sequence/table parity remains unverified.

Includes CKGEN/ABIST/ABIST2/subsystem PLL measurement, DT mappings and subsys_initcall. Added missing allocation element-size correction for fm_sub_clks, repeated/uninitialized registration bounds and public measurement mapping guards, balanced DT references. These defensive changes are not asserted stock behavior. Partial-init ioremap unwind remains unresolved. Integration obj-$(CONFIG_COMMON_CLK_MT6877) += clk-fmeter-mt6877.o. No build/compile/device operations.

## Completion of data and init unwind

Parsed all 152 clock entries from C and the existing MT6877 numeric ID definitions. Compared type/id, dereferenced name, register offset, power-down bit and PLL group against factory fclks at Image offset 0x19dd720 with 32-byte stride: zero mismatches. Machine-readable result: mt6877-fmeter-table-20261216.json. The terminator and all arithmetic callback behavior are outside that table comparison.

All init mapping/allocation failures now join a cleanup path, unmapping the acquired SPM/APMIXED/TOPCK mappings and clearing published pointers. Source functions still guard unavailable mappings. No build was run.
