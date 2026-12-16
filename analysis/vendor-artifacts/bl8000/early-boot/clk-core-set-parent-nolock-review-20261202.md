# `clk_core_set_parent_nolock` Image-to-source review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `clk-core-set-parent-nolock-stock-disassembly-20261202.s`

## Entry and ABI

Exact KALLSYMS bounds are `clk_core_set_parent_nolock` at
`0xffffff80086b2920` through `clk_set_phase` at `0xffffff80086b2f5c`.
Arguments are `x0=struct clk_core *core`, `x1=struct clk_core *parent`; return
is `int`. The function requires the prepare mutex to be held. It directly
reads `core->parent` at `+0x28`, `flags` at `+0x70`, `num_parents` at `+0x40`,
`ops` at `+0x08`, `prepare_count` at `+0x84`, cached parent pointers at
`+0x38`, parent names at `+0x30`, parent rate at `parent+0x48`, and provider
device at `+0x20`.

## Exact same-parent condition and correction

The Image first compares the current parent with the requested parent. If they
are equal, it reads the byte at `core+0x72` and continues only when bit 0 is
set; otherwise it returns 0. Since the 64-bit flags word begins at `+0x70`,
this is flags bit 16. The BL8000 donor header names bit 16 `CLK_IS_MEASURE`,
but the active kernel6 header/source lacked both the definition and this
exception. The active function previously returned 0 for all same-parent
requests.

Restored `CLK_IS_MEASURE` as `BIT(16)` in `include/linux/clk-provider.h` and
changed the early return to:

```c
if (core->parent == parent && !(core->flags & CLK_IS_MEASURE))
	return 0;
```

The vendor Image and donor `clk_flags[]` table contain no literal
`CLK_IS_MEASURE`; the active debugfs flag table was therefore left without a
new string entry, preserving the Image's numeric unknown-flag display.

## Main branch and callee map

After the no-op check, the Image rejects multi-parent clocks with no
`ops->set_parent` (`core->ops->set_parent` is loaded at `ops+0x58`) with
`-EPERM`. It returns `-EBUSY` when `CLK_SET_PARENT_GATE` and nonzero
`prepare_count` apply, or when the core's rate is protected. For a non-null
parent it resolves the index against the cached `parents[]` / `parent_names[]`
paths, returning the lookup error if the parent is not valid, and loads its
cached rate at `parent+0x48`.

The remainder keeps the active source's framework order: provider runtime-PM
get; speculative rate calculation and PRE_RATE_CHANGE notifier dispatch;
early abort on notifier stop; `__clk_set_parent_before` at
`0xffffff80086b9b3c`; driver `.set_parent` callback (when required); topology
and parent-cache update; `__clk_set_parent_after` at
`0xffffff80086b9df4`; POST_RATE_CHANGE or ABORT_RATE_CHANGE recalculation;
accuracy recalculation on success; and balanced runtime-PM put. The Image
callback is reached through the ops slot after the CFI validation path. The
active source follows these checks and ordering after the same-parent
correction.

## Result and limits

This review found and fixed one real source mismatch in the active clock core.
The raw listing spans the KALLSYMS function boundary and retains the complete
Image CFG. The review does not establish all `clk_core` fields, every clock
registration/provider callback, complete compiler/object parity, or whether
any BL8000 clock with `CLK_IS_MEASURE` is exercised on the early boot path or
attempt #103. Static only; no build, test, device operation, or flash.
