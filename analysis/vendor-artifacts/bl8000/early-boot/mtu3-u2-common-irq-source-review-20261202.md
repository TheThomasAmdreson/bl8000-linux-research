# MTU3 U2 common interrupt source review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `mtu3_irq` full bounded listing: `mtu3-irq-stock-disassembly-20261202.s`; function VA `0xffffff8008ca70b8`.
- Candidate source: `drivers/usb/mtu3/mtu3_core.c::mtu3_u2_common_isr()` and `mtu3_intr_enable()`.
- The MAC2/U2 branch is inlined in the IRQ body at `0x8ca7340..0x8ca7488`, with out-of-line CFG blocks at `0x8ca789c..0x8ca78b4`.

## Stock behavior recovered

The Image reads common USB interrupt status at `mac_base+0x241c` and enable at `mac_base+0x2418`, computes their intersection, then writes that intersection back to the status register (W1C). This matches the source's status/enable mask and acknowledgement. Stock then tests only these status bits:

| Bit | Image target | KALLSYMS/source action |
|---:|---:|---|
| 0 | `0x8ca789c` | `mtu3_gadget_suspend(mtu)` at `0xc29b24` |
| 1 | `0x8ca78a8` | `mtu3_gadget_resume(mtu)` at `0xc29a6c` |
| 2 | `0x8ca7480` | `mtu3_gadget_reset(mtu)` at `0xc29cbc` |

The order is suspend, resume, reset. All are called from the IRQ handler while the outer `mtu->lock` is held, consistent with the candidate's `mtu3_irq()` call contract. These calls and masks agree with `mtu3_u2_common_isr()`.

## Confirmed candidate mismatch and correction

Before this review, the reconstruction also handled `LPM_RESUME_INTR` (bit 9) by reading `U3D_POWER_MANAGEMENT` and setting `LPM_U3_ACK_EN` in `U3D_USB20_MISC_CONTROL`. No bit-9 test or access to the corresponding `mac+0x244c` register exists in the complete stock `mtu3_irq` symbol. The observed U2 handler acknowledges the whole enabled status mask and only dispatches bits 0, 1, and 2. This is especially clear because `mtu3_intr_enable()` writes `0x207` to `U3D_COMMON_USB_INTR_ENABLE`: bit 9 is enabled in stock, but has no follow-up action in this IRQ body.

Removed the extra LPM-resume action from the reconstruction's `mtu3_u2_common_isr()` so this branch follows the factory Image. The interrupt-enable mask remains unchanged and still includes `LPM_RESUME_INTR`, matching the stock `0x207` write. This is a source correction based on the factory binary; no build/runtime validation was performed. LPM behavior outside this IRQ remains outside this review.

## Remaining boundary

The U2 common branch is now semantically compared, including the bit-9 discrepancy. Dynamic-debug/tracepoint expansion and full parity of the suspend/resume/reset callees remain separate work. This does not close the full IRQ handler, USB enumeration, or #103 runtime path. No build, boot, or device operation was performed.
