# `ssusb_clks_enable()` Image/source review (2026-12-11)

## Evidence

- Factory program: `vendor-4.19.Image`; VA `0xffffff8008ca2880`.
- Raw decompiler and instruction export: `ssusb-clks-enable-image-export-20261211.txt`.
- SHA-256: `bd2e8ad8e3d82ce2e29c49eb810222cb17150c61ff53df19a8e7b4d45857d2c4`.
- Candidate source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_plat.c`, `ssusb_clks_enable()`; structure declaration in `drivers/usb/mtu3/mtu3.h`.

## Image reconstruction

The function takes the `struct ssusb_mtk *` in `x0`. Image field offsets identify:

| Image offset | `ssusb_mtk` member | Clock operation |
|---:|---|---|
| `+0x38` | `sys_clk` | prepare, then enable |
| `+0x40` | `ref_clk` | prepare, then enable |
| `+0x48` | `mcu_clk` | prepare, then enable |
| `+0x50` | `dma_clk` | prepare, then enable |
| `+0x58` | `host_clk` | prepare, then enable |
| `+0x160` | `clk_on` | if already set, log and return 0; set only after every clock succeeds |

The helper calls at `0xffffff80086b0eb4` and `0xffffff80086b10c0` are the prepare and enable stages respectively; `0xffffff80086b0dc0` is the prepare rollback used when enable fails. The paired disable/unprepare path uses `0xffffff80086b0fb0` then `0xffffff80086b0dc0`. The function enables sys, ref, MCU, DMA and host in that order. On a failure, it unwinds already-enabled clocks in reverse order and returns the original nonzero error. If prepare fails for the current clock, it does not attempt to enable or unwind that clock. If enable fails, it unprepares the current clock before unwinding prior clocks. The diagnostic strings distinguish each clock failure. `clk_on` is set only at the all-success exit; the already-on fast path returns success without repeating operations.

## Source comparison and scope

This control flow agrees with the active candidate `ssusb_clks_enable()` implementation: same five-clock order, failure labels, reverse unwind, and success return. The Image stores `clk_on` at byte offset `0x160`, consistent with the member's position after the preceding clock/wakeup state in this build's `struct ssusb_mtk`; the clock pointer offsets agree with the structure declaration. This is bounded function-level parity, not proof that the exact #103 handoff FDT acquired every clock or that any clock provider succeeded at runtime. The invoked CCF prepare/enable internals and MT6877 provider/parent/rate runtime state remain separate audit items.

## Audit status

Closes the exact Image body/source comparison for this helper only. It does not close the USB supplier chain, MTU3 probe/defer route, #103 final-FDT identity, LK watchdog cause, or overall loading audit. No config generation, build, test, device boot, or flash was performed.

## Active-tree revalidation (2026-12-15)

Rechecked the saved Image pseudocode against the current active
`drivers/usb/mtu3/mtu3_plat.c` (SHA-256
`b91e0a04ad13b4e4a34c59d2acbc172b92cc58f6a014134f9fbecd96419c9f8d`). The
Image and source both gate the repeated-enable fast path on `clk_on`, prepare
and enable `sys`, `ref`, `mcu`, `dma`, then `host`, set `clk_on` only after
all five succeed, and reverse-unwind the prior clocks on failure. The Image's
already-enabled and host-clock diagnostics resolve to the informational
logging helper, matching the current `dev_info()` calls; the other failed
clock messages use the error logger. No difference found in this helper.

This verifies the first consumer enable edge after the mandatory `sys_ck`
lookup, but does not establish that the handle is non-NULL, that provider
callbacks ran, or that hardware changed state. Selected clock parent/mux/gate
dispatch and the IFRAO error-return distinction remain in
`mtu3-ccf-enable-gate-dispatch-image-source-review-20261214.md`. No new
Ghidra evidence or source patch was needed.
