# Factory `clk_core_disable_unprepare()` against the active reconstruction

## Evidence identity and facets

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS symbol `clk_core_disable_unprepare`: VA
  `0xffffff80086b8204`, Image offset `0x00638204`; next symbol at
  `0xffffff80086b83c4`.
- Existing exact-Image raw listing:
  `clk-core-disable-unprepare-stock-disassembly-20261202.s`, SHA-256
  `ed230d8e736307cc60b0960ace74e65129bd4404cb11917bbe77cc0da61142a5`.
- Evidence facet inventory: raw instructions present; no standalone
  pseudocode or function-entry xref export is retained; no data table is
  needed for this wrapper. No new Ghidra request was needed because the raw
  body contains both lock/callee sequences.
- Active source:
  `sources/linux-4.19.191-stock-reconstruction/drivers/clk/clk.c`, SHA-256
  `7a3699dda6d9a6dba34844ff8179055a7612cae51ba76b4281aee2171d87ec12`.

## Checked control flow and active-source comparison

The Image receives `x0 = struct clk_core *core`. Its first lock sequence
acquires the enable lock, calls `clk_core_disable(core)` at
`0xffffff80086b6fac`, and releases the lock. It then acquires the prepare
mutex, calls `clk_core_unprepare(core)` at `0xffffff80086b6894`, and releases
the mutex. Raw instructions also show the recursive same-task ownership/depth
paths and `BRK #0x800` invariant checks.

Active `drivers/clk/clk.c:1148–1152` implements the wrapper as
`clk_core_disable_lock(core)` followed by `clk_core_unprepare_lock(core)`.
Those wrappers at lines 1033–1041 and 883–891 acquire/release the matching
enable spinlock and prepare mutex around `clk_core_disable()` and
`clk_core_unprepare()`. Argument and operation order match the Image. The
lower core bodies are separately represented in
`clk-consumer-prepare-enable-image-source-review-20261211.md`; this report
closes the wrapper against the active tree, not every descendant or lock
implementation detail.

An earlier report, `clk-core-disable-unprepare-review-20261202.md`, named
`sources/linux-4.19.191-kernel6/drivers/clk/clk.c` as its source. That was a
different tree. This addendum verifies the same wrapper in the active
reconstruction path and supersedes that source-path attribution for this
comparison.

## Limits

The factory body is called from a clock sync-state path; no claim is made that
this wrapper ran for a selected USB clock during boot. It does not establish
MT6877 provider success, clock register state, generated-object parity, or
runtime USB behavior. No source discrepancy or patch was found. Static audit
only; no build, test, config generation, device access, boot, or flash.
