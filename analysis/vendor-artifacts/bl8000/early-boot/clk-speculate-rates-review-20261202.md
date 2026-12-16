# `__clk_speculate_rates` Image-to-source review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `clk-speculate-rates-stock-disassembly-20261202.s`

## Entry, ABI, and bounds

KALLSYMS maps the function entry to `0xffffff80086b9f84` (Image offset
`0x639f84`); the next function starts at `0xffffff80086ba194`. Inputs are
`x0=struct clk_core *core` and `x1=unsigned long parent_rate`; result is an
integer notifier status in `w0`. The reviewed range is the stock Image
function, not a claim of instruction-for-instruction compiler parity.

## Image evidence

The body computes a speculative rate without storing it in `core->rate`.
When `core->ops->recalc_rate` at `core+0x08 -> ops+0x40` exists, the Image
checks `rpm_enabled` at `core+0x79`, performs runtime-PM get on `core->dev`
(`core+0x20`), CFI-validates and calls the callback with
`(core->hw at +0x10, parent_rate)`, then releases runtime PM. A failed runtime
get leaves the speculative rate equal to `parent_rate`. The callback result is
kept in a callee-saved register for notifier and child traversal.

If `notifier_count` at `core+0xd8` is nonzero, the Image walks the global clock
notifier list at Image VA `0xffffff8009e05690`. It filters entries by their
associated `clk_core *`, calls the per-clock notifier chain with
`PRE_RATE_CHANGE`, old `core->rate`, and the speculative rate, and stops on
`NOTIFY_STOP_MASK`. Otherwise, or after successful notification, it walks
`children` at `core+0xb8` using embedded `child_node` at `+0xc0`, recursively
passing the speculative rate. It returns the last child/notifier result (or
`NOTIFY_DONE` when none ran). The function has stack-canary and debug-log
branches; those do not change the rate propagation contract.

Confirmed layout fields in this slice: `hw=+0x10`, `dev=+0x20`,
`rpm_enabled=+0x79`, `children=+0xb8`, `child_node=+0xc0`,
`notifier_count=+0xd8`. The indirect recalc callback is CFI checked; the
notifier dispatch is exact KALLSYMS `srcu_notifier_call_chain` at
`0xffffff800825a9b8` (Image offset `0x1da9b8`). The list is exact KALLSYMS
`clk_notifier_list` at `0xffffff8009e05690` (Image offset `0x1d85690`).

## Source comparison and open work

The separate `kernel6` `clk.c` expresses the same traversal across `clk_recalc()`,
`__clk_notify()`, and `__clk_speculate_rates()`: calculate a temporary rate,
issue PRE notification when subscribers exist, abort on STOP, recurse through
children, and return status. A concrete runtime-PM source gap was fixed after
reviewing stock `clk_register` (`0xffffff80086b3c48`): stock always stores a
provided `dev` in `core->dev`, and separately sets `rpm_enabled` only when
`pm_runtime_enabled(dev)` is true. The Image's `dev->power.disable_depth:3`
check is a byte load at `dev+0x210` masked with `7`; clear means enabled. The
primary source had stored `dev` only in that case, and its get/put helpers
ignored `rpm_enabled`. The primary source is now corrected to preserve the
device pointer, initialize the boolean independently, and gate both runtime-
PM helpers by it. Its `num_parents` and `new_parent_index` fields are also
widened to the Image's 32-bit slots at `+0x40/+0x44`; this does not move the
following rate field at `+0x48`. The
registration slice is retained in
`clk-register-rpm-enabled-stock-disassembly-20261202.s`; KALLSYMS mappings are
in `clk-speculate-rates-kallsyms-20261202.txt`. The Image inlines the
runtime-PM/recalc helper and notifier iteration into this function, so source
line boundaries differ. Whether any notifier-bearing clock reaches this path
during BL8000 early boot or attempt #103 remains unknown. Static only; no
build, test, device operation, or flash.
