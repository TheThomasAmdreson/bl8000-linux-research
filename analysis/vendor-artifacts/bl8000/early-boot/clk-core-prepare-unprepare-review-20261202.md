# `clk_core_prepare` and `clk_core_unprepare` VDD review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `clk-core-prepare-unprepare-stock-disassembly-20261202.s`

## Function bounds and fields

Image KALLSYMS gives `clk_core_unprepare` at
`0xffffff80086b6894..0xffffff80086b6bdc` and `clk_core_prepare` at
`0xffffff80086b6bdc..0xffffff80086b6fac`. Both take `x0=struct clk_core *`.
The code uses `prepare_count=+0x80`, `flags=+0x70`, `rpm_enabled=+0x79`,
`parent=+0x28`, class pointer `+0xe0`, committed vote `+0xe8`, pending vote
`+0xec`, current rate `+0x48`, and the rate table/count at `+0x100/+0x108`.

## First prepare

If already prepared, the Image increments `prepare_count` and applies the
rate-protection path when `CLK_SET_RATE_GATE` is set, then returns success.
For the first prepare it conditionally gets runtime PM, recursively prepares
the parent, emits the prepare trace, and calls `clk_vote_rate_vdd(core,
core->rate)`. This helper returns status, not a VDD level. If a class is
present after a successful vote, the Image separately selects the rate level
and stores it in both committed and pending fields. It then invokes the
provider `.prepare` callback. Callback failure unvotes the current rate,
zeros both vote fields, unprepares the parent, and conditionally releases
runtime PM. Success increments the prepare count and applies rate protection.

The rate-vote helper failure path unprepares the parent and returns the error.
In the retained instructions this branch does not reach the local runtime-PM
put block. This unusual error-path behavior is recorded from the Image and
needs a focused caller/runtime-PM review before deciding whether a source
reconstruction should preserve it or correct it.

## Last unprepare

The Image preserves the normal zero-count and critical-clock guards. On the
last reference it removes rate protection, warns if still enabled, calls the
provider `.unprepare`, drops runtime PM, emits the completion trace, then
unvotes `vdd_class_vote` through `clk_unvote_vdd_level` when a class exists.
It stores zero to the adjacent committed/pending vote fields and recursively
unprepares the parent. This VDD release and state clear are now present in the
primary reconstruction after the port.

## Remaining checks

The primary source includes first-prepare rate voting, level recording,
callback-failure rollback, and last-unprepare unvoting. It has not been
compiled. Confirm the unusual helper-error/runtime-PM path, exact rate-level
lookup failure behavior, callback CFI path, and `CLK_SET_RATE_GATE` handling
against the Image before treating this lifecycle as closed. No device action
or flash was performed.
