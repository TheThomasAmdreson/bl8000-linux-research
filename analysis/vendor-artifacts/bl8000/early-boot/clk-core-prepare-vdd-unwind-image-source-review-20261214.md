# Factory `clk_core_prepare()` VDD-vote failure unwind — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory KALLSYMS: `clk_core_prepare` at `0xffffff80086b6bdc`; caller parameter is `struct clk_core *core` in `x0`.  
Related exact target: `clk_vote_rate_vdd` at `0xffffff80086b08ec`; parent unwind target `clk_core_unprepare` at `0xffffff80086b6894`.

## Evidence

The full retained raw listing is `clk-core-prepare-unprepare-stock-disassembly-20261202.s` (SHA-256 `5ee605fe6a3d809acdb0bc4f96849a1c3e751d89dbfdd9b407d15fa2fd816c1a`). The focused derivative `clk-core-prepare-vdd-unwind-image-instructions-20261214.s` covers the factory function entry through the VDD-vote return branch; SHA-256 `9c692386e17a8a308306ec2560745acd58cba1f81ea2ee0d84a1f834246ad983`. No new Ghidra export was needed: the raw instructions already existed. Xrefs, pseudocode and data-table bytes are not needed for this bounded direct-call/error-unwind question.

## Checked Image branch

The first-prepare path reaches `clk_vote_rate_vdd(core, core->rate)` at call VA `0xffffff80086b6d98`, with `x0=core`, `x1=core->rate`. The exact KALLSYMS target is `0xffffff80086b08ec`. At `0xffffff80086b6d9c`, `cbz w0` selects the successful path; a nonzero result falls through, saves the original status, calls `clk_core_unprepare(core->parent)` at `0xffffff80086b6da8`, then returns that original status via the common return at `0xffffff80086b6c20`. This branch does not execute the `clk_pm_runtime_put()` path. The earlier parent-prepare failure branch does select the runtime-PM release path when `rpm_enabled` is set.

## Active-source comparison

Active `drivers/clk/clk.c` SHA-256: `984476566ec133fb7aac3ace37609a4a9bcb1530d1763fd9fc687d0703c1d5bb`. In `clk_core_prepare()` around lines 924–950, the source first handles parent-prepare failure with `goto runtime_put`; then calls `clk_vote_rate_vdd(core, core->rate)`. On a nonzero vote result it calls `clk_core_unprepare(core->parent)` and returns `ret` directly, before the later `runtime_put` label. That matches the factory branch order, preserved errno, parent unwind and absence of runtime-PM put. The callback-failure route is separate: it unvotes the rate, clears VDD vote fields and goes through parent/runtime-PM unwind. No source discrepancy or patch is indicated for this branch.

## Limits

This closes only the function-local VDD-vote error edge at Image/source semantic scope. `clk_vote_rate_vdd()` returns an error when the VDD class/level update fails, but this report does not establish that any USB clock core has a VDD class or that this edge executes for the factory USB clocks. It proves neither runtime PM state nor provider registration/clock enable on a particular boot. No runtime, #103, build, test, config generation, device access, boot or flash result is claimed.

## Current active-tree hash update — 2026-12-14

After this function-level review, the adjacent `clk_update_vdd()` correction changed only its `restore_current` guard in `drivers/clk/clk.c`. The current whole-file SHA-256 is `a0ad9404dd6fcd1a3639f0f29bc3cd2f1b703ac1c3b65916b59961524f7d0c75`; the reviewed `clk_core_prepare()` VDD-vote branch remains textually unchanged. The focused changed branch and its Image basis are documented in `clk-update-vdd-image-source-correction-20261214.md`.
