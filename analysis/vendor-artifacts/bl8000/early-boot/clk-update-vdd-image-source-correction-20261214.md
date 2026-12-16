# Factory `clk_update_vdd()` current-regulator rollback — Image/source correction

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory KALLSYMS: `clk_update_vdd` at `0xffffff80086b05f0` (body ends at `0xffffff80086b083b`); input `x0 = struct clk_vdd_class *`.  
Raw listing: `clk-update-vdd-stock-disassembly-20261202.s`, SHA-256 `225da4a19a069374a42f768074e757737ac1bb30f9f632f2835f6181c6bb98a8`.

## Checked Image branch

At call VA `0xffffff80086b0708` the Image calls `regulator_disable()` for one regulator while transitioning to level 0. If it returns nonzero, the branch at `0xffffff80086b0710` enters the shared rollback at Image VA `0xffffff80086b0794`. That rollback first calls `regulator_set_voltage()` for the *current* regulator using the old-level value at `vdd_uv[old_base + i]` and `INT_MAX`, then walks only earlier successfully processed regulators in reverse order. Thus the current voltage restoration is attempted even when the target level is zero. The same shared rollback is reached after `regulator_enable()` failure.

The other failure edge is distinct: if `regulator_set_voltage()` itself fails at `0xffffff80086b06d8`, Image branches to `0xffffff80086b0788` and rolls back only earlier completed regulators; it does not call `regulator_set_voltage()` again for the failing current regulator. The active source already had this separate `goto restore_previous`, so that branch was not changed.

## Confirmed source delta and correction

Before correction, active `drivers/clk/clk.c` (`clk_update_vdd()`, `restore_current`, around line 296) guarded the current-regulator voltage restore with `if (level && i < num_regulators)`. This skipped the Image's restore attempt on `regulator_disable()` failure at target level 0. Removed only the `level` condition; the existing `i < num_regulators` guard remains. Current source SHA-256: `a0ad9404dd6fcd1a3639f0f29bc3cd2f1b703ac1c3b65916b59961524f7d0c75`. The subsequent reverse loop still restores the earlier regulator prefix in Image order. This is a confirmed behavior correction grounded in the exact factory instruction branch; no broader table/class-layout claim is added.

## Limits

The report establishes function-local error/unwind order only. It does not show that a BL8000 USB clock owns a VDD class, that a regulator operation failed, or what voltage/regulator state occurred on any boot. The class initializer and optional `set_vdd` callback remain separate open questions. No Ghidra export was needed because the complete raw function listing was already saved. No build, test, config generation, device access, boot or flash was performed.
