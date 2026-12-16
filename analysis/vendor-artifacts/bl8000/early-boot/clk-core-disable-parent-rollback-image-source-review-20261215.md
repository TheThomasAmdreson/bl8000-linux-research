# Factory `clk_core_disable()` parent rollback

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS symbol `clk_core_disable`, VA `0xffffff80086b6fac`.
- Existing `clk-core-disable-image-export-20261211.txt`, SHA-256
  `9dd0aed0eca997c5c0764dc467328160ff3c5b20b79275745f1f18dde89e042b`,
  contains raw instructions and Ghidra pseudocode. No table is required;
  function-entry xrefs are not needed for this bounded control-flow
  comparison. The relevant caller behavior is in
  `mtu3-usb-ccf-enable-chain-review-20261211.md`. No Ghidra request was made.
- Active `drivers/clk/clk.c` SHA-256:
  `7a3699dda6d9a6dba34844ff8179055a7612cae51ba76b4281aee2171d87ec12`.

## Error rollback branch

In `clk_core_enable()`, a failed provider `.enable` callback causes
`clk_core_disable(parent)` to undo the successful recursive parent enable.
The disable helper's Image body at `0xffffff80086b6fac` and active source
`drivers/clk/clk.c:1006–1029` agree on the bounded path:

- NULL core returns; zero `enable_count` and a last reference on a critical
  core take their warning/return paths.
- A non-last disable decrements only this core's count and returns.
- On the last reference, it emits `clk_disable`, calls optional
  `ops->disable(hw)`, emits `clk_disable_complete`, and recursively disables
  the parent in that order.

The Image uses `enable_count` at core `+0x7c`, critical flag bit 11, parent at
`+0x28`, ops at `+0x08`, and hardware pointer at `+0x10`, consistent with the
active structure accesses. The rcuidle trace dispatch implementation has a
separate focused comparison in
`clk-core-enable-rcuidle-trace-image-source-review-20261215.md`; this report
compares the disable event placement/order around the provider callback.

## Limits

This verifies the static parent-cleanup mechanism when a child enable callback
returns an error. It does not show that a selected USB clock callback failed
or that this rollback ran on a boot. No source discrepancy or patch was
found. No build, test, config generation, device access, boot, or flash was
performed.
