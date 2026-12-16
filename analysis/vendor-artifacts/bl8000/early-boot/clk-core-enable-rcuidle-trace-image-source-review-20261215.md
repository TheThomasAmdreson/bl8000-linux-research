# Factory `clk_core_enable()` rcuidle trace-hook comparison

## Evidence identity and saved facets

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS symbol `clk_core_enable`, VA `0xffffff80086b72b0`.
- Existing export `clk-core-enable-image-export-20261211.txt`, SHA-256
  `20e2f0fe5f0de41025e984c37ec18df56565f4decf87d134903bfdb73fed101f`, has
  the bounded raw instructions and Ghidra pseudocode. No table is used for
  this edge. Xrefs are not needed to compare this function body; its USB
  consumer call chain is separately recorded in
  `mtu3-usb-ccf-enable-chain-review-20261211.md`. Therefore no Ghidra request
  or project change was needed.
- Exact embedded factory config SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`, with
  `CONFIG_TRACEPOINTS=y`.
- Active hashes: `drivers/clk/clk.c`
  `7a3699dda6d9a6dba34844ff8179055a7612cae51ba76b4281aee2171d87ec12`,
  `include/trace/events/clk.h`
  `52cccf8ce485b81453c281a652e11931a477e8e88d567f6b7f9924869ba6bf3f`, and
  `include/linux/tracepoint.h`
  `95908bf8b5fe3a563b718f3c2737b041f401653ddc0b2cb9746640b83cfa8cc9`.

## Checked branch

In `clk_core_enable()`, after recursively enabling the parent and before the
provider `.enable` callback, the factory body checks the enable tracepoint's
static key. When active, the emitted path disables preemption, enters the
SRCU read-side section for the rcuidle tracepoint, brackets callback
iteration with RCU IRQ enter/exit, validates and calls registered callbacks,
then releases SRCU and reenables preemption. The second tracepoint block
performs the same sequence for `clk_enable_complete` after the provider
callback. When each static key is false, its block is skipped. The Image's
CFI failure branches and WARN-on-invalid-context continuations are retained
in the raw listing; they are not treated as provider callback results.

Active `clk_core_enable()` calls `trace_clk_enable_rcuidle(core)` before
`core->ops->enable` and `trace_clk_enable_complete_rcuidle(core)` afterward.
`include/trace/events/clk.h` declares both events with the same `clk` event
class and core argument. Active `include/linux/tracepoint.h::__DO_TRACE()`
implements the same conditional static-key gate, preemption control,
rcuidle SRCU lock, RCU IRQ bracketing, callback iteration, and reverse
cleanup. The order surrounding the provider callback matches the Image and
source. No discrepancy was found.

## Limits

This closes the trace-hook source-semantic gap for the two bounded
`clk_core_enable()` instrumentation blocks. It does not show that either
tracepoint was enabled, that callbacks were registered, or that a clock
provider callback ran on a boot. It does not close other CCF parent/rate
algorithms or provider/runtime state. No source patch, build, test, config
generation, device access, boot, or flash was performed.
