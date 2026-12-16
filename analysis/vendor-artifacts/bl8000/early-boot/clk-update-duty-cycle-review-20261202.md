# `clk_core_update_duty_cycle_nolock` Image-to-source review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `clk-update-duty-cycle-stock-disassembly-20261202.s`

## Entry, ABI, and fields

Exact KALLSYMS bounds are `clk_core_update_duty_cycle_nolock` at
`0xffffff80086ba194` and `__clk_core_update_orphan_hold_state` at
`0xffffff80086ba244`. ABI: `x0=struct clk_core *core`; returns `int`. The
callback pointer is `core->ops->get_duty_cycle` (`ops+0x90`), callback args
are `core->hw` (`core+0x10`) and `&core->duty` (`core+0xac`). Duty numerator
and denominator are at `core+0xac` and `core+0xb0` respectively.

## Image control flow

When `get_duty_cycle` exists, the Image CFI-checks it and calls it. A nonzero
callback result or invalid result (`den==0` or `num>den`) resets duty to the
default 1/2; invalid values return `-EINVAL`, while a provider error is
preserved. Successful callback data is retained. With no callback, the Image
checks parent at `core+0x28` and `CLK_DUTY_CYCLE_PARENT` (flags bit 13, byte
`core+0x71`, bit 5). If both are present it recursively refreshes the parent
and copies its 64-bit duty pair; otherwise it resets to 1/2 and returns zero.
CFI target is exact KALLSYMS `__cfi_slowpath` at
`0xffffff8008372bc8`.

## Source comparison

Active `clk_core_update_duty_cycle_nolock()` and
`clk_core_update_duty_cycle_parent_nolock()` match the bounded Image flow:
callback dispatch and validation, provider error preservation, default reset,
parent recursion and copied duty ratio. No source change was required. This
does not establish that a provider implements duty-cycle callbacks or that
this path runs in early boot/#103. Static only; no build, test, device
operation, or flash.
