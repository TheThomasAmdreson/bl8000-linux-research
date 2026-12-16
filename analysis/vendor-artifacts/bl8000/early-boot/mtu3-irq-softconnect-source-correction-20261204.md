# MTU3 parent IRQ: softconnect-disabled acknowledgement correction

Date: 2026-12-04  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image listing: `mtu3-irq-stock-disassembly-20261202.s`, SHA-256 `088ff92143f9268330cfca8a9b6257a2c2dea81ffe8cc874f1b9d60f43e086a3`  
Active source after correction: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_core.c`, SHA-256 `32c3a7910342f12375fe8095f4cc0e6eb77da3f0d579dac02b7ddb51404ded70`.

## IRQ wrapper evidence

`mtu3_irq(int irq, void *data)` begins at Image VA `0xffffff8008ca70b8`; `x1` is the `struct mtu3 *`, while `irq` in `x0` is not used by the body. It takes the `mtu->lock` with IRQ save, reads level-1 status from `mac_base+0x0` and enable from `mac_base+0x4`, then intersects them. The level-1 status is read-only in this path.

Before normal dispatch the Image reads packed flags at `mtu+0x5ac`, tests bit 4 (`softconnect`), and has two early-ack branches:

| Condition | Image action | Active source correction |
|---|---|---|
| `level1 & MAC2_INTR` and `softconnect == 0` | Log `"%s !softconnect MAC2_INTR"`; read U2 common status/enable at `mac+0x241c/+0x2418`; write `status & enable` to status (W1C); skip all remaining handlers and unlock/return. | Same inline acknowledgement and early exit. |
| `level1 & BMU_INTR` and `softconnect == 0`, when the MAC2 branch did not take precedence | Log `"%s !softconnect BMU_INTR"`; read endpoint status/enable at `mac+0x80/+0x84`; write `status & enable` to status (W1C); skip remaining handlers and unlock/return. | Same inline acknowledgement and early exit. |

The log strings are at Image file offsets `0x1831061` and `0x1725362`; `__func__` is `mtu3_irq`. The packed `softconnect` bit assignment is supported by the struct field order and independent Image comparisons at `mtu+0x5ac` in the start/pullup reviews.

When neither early exit applies, the Image dispatch order is EP_CTRL (bit 5), MAC2 (bit 4), MAC3 (bit 2), BMU/EP0 (bit 0), QMU (bit 1). DMA interrupt bit 3 has no action in this handler. It releases the same lock with saved flags and returns `IRQ_HANDLED`. The active source preserves this order and now includes the two pre-dispatch branches.

## Source gap and scope

The old active `mtu3_irq()` dispatched MAC2 and BMU unconditionally. That meant a pending common/EP0 interrupt with `softconnect` false could run stateful suspend/resume/reset or EP0 handling where the exact factory Image only acknowledges the enabled pending bits and exits. Added Image-shaped conditional acknowledgement to the active source. No build, test, device operation, or flash was performed.

This closes the bounded wrapper logic for these early gates and its main dispatch order, not all inlined IRQ callee bodies, trace/compiler parity, interrupt delivery in #103, or the USB/ACM end-to-end runtime path. The separate MAC2, MAC3, EP0, QMU and link-path reports remain the callee evidence.
