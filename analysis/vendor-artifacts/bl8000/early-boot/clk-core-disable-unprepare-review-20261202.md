# `clk_core_disable_unprepare` Image-to-source review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `clk-core-disable-unprepare-stock-disassembly-20261202.s`

## Entry and arguments

Exact KALLSYMS symbol `clk_core_disable_unprepare` starts at Image VA
`0xffffff80086b8204` (offset `0x00638204`) and ends at the next symbol
`__clk_recalc_accuracies` (`0xffffff80086b83c4`). AArch64 input is
`x0 = struct clk_core *core`; the function returns `void`. It is called from
the previously reviewed `clk_unprepare_disable_dev_subtree` when the core's
provider device matches the `sync_state` callback device and its `need_sync`
byte is set (`core+0x7a`).

## Observed call and lock sequence

The function first protects the enable-state update with the clock enable
spinlock. It calls `_raw_spin_trylock` at `0xffffff8009242a90`; on contention
it compares the owner with `SP_EL0` (current task), increments the recursive
reference count for same-task entry, or calls `_raw_spin_lock_irqsave` at
`0xffffff8009242ba8`. It then calls exact `clk_core_disable` at
`0xffffff80086b6fac` with the original `core` argument. Exit decrements the
owner reference count and calls `_raw_spin_unlock_irqrestore` at
`0xffffff8009242cec` only when the count reaches zero. The paths include
`BRK #0x800` checks for owner/count invariant violations.

Next it acquires the prepare mutex using `mutex_trylock` at
`0xffffff800923e870`; same-task recursion increments the tracked reference
count, while contention from another task calls `mutex_lock` at
`0xffffff800923e594`. It then calls exact `clk_core_unprepare` at
`0xffffff80086b6894` with `core`. On exit it decrements the recursion count,
clears the owner and calls `mutex_unlock` at `0xffffff800923e5e0` at zero; the
same invariant checks trap on impossible ownership/count states.

## Source comparison and limits

Active `sources/linux-4.19.191-kernel6/drivers/clk/clk.c` implements
`clk_core_disable_unprepare(core)` as `clk_core_disable_lock(core)` followed
by `clk_core_unprepare_lock(core)`. Those helpers implement the spinlock and
recursive prepare-lock protocols represented by the Image paths above. No
ordering or argument mismatch was found for this wrapper. This closes only
the `sync_state` worker's disable/unprepare callee boundary; it does not prove
the complete `clk_core` layout, every clock provider callback, the wider
Common Clock Framework parity, or which BL8000 provider runs this path during
attempt #103. Static only; no build, test, device operation, or flash.
