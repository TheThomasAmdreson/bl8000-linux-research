# MTU3 LTSSM interrupt source review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `mtu3_irq` full bounded disassembly: `mtu3-irq-stock-disassembly-20261202.s`.
- Candidate: `drivers/usb/mtu3/mtu3_core.c::mtu3_u3_ltssm_isr()`.
- The inlined MAC3/LTSSM branch occupies `0x8ca7488..0x8ca7664`; its conditional suspend/resume/reset actions are interleaved with nearby CFG blocks.

## Register and interrupt dispatch

The branch reads LTSSM status from `mac_base+0x1540` and enable from `mac_base+0x153c`, intersects the two, and writes the result back to status (W1C). This matches `U3D_LTSSM_INTR` and `U3D_LTSSM_INTR_ENABLE` in the reconstruction.

Decoded status-bit behavior from the stock instructions:

| LTSSM status | Image effect | Source action |
|---|---|---|
| `HOT_RST_INTR` bit 4 or `WARM_RST_INTR` bit 5 | combined `tst` mask `0x30`; if either set, call Image `mtu3_gadget_reset` at `0xc29cbc` | `mtu3_gadget_reset(mtu)` |
| `VBUS_FALL_INTR` bit 16 | clear bit 0 in `mac_base+0x141c` (`U3D_USB3_CONFIG` / `USB3_EN`), then call `mtu3_gadget_reset` | inline `mtu3_ss_func_set(mtu, false)`, then reset |
| `VBUS_RISE_INTR` bit 15 | set bit 0 in `mac_base+0x141c` | inline `mtu3_ss_func_set(mtu, true)` |
| `EXIT_U3_INTR` bit 13 | call Image `mtu3_gadget_resume` at `0xc29a6c` | `mtu3_gadget_resume(mtu)` |
| `ENTER_U3_INTR` bit 10 | call Image `mtu3_gadget_suspend` at `0xc29b24` | `mtu3_gadget_suspend(mtu)` |

The actions are independent tests in source order. Thus simultaneous hot/warm reset and VBUS fall can call reset twice, as the candidate source specifies; VBUS rise follows fall; EXIT_U3 precedes ENTER_U3. The raw sequence includes separate `_dev_dbg`/tracepoint expansions, but those do not change the confirmed register and state transitions above.

## Comparison result and limits

Status/enable addresses, W1C semantics, masks, `USB3_EN` RMWs, helper targets, and suspend/resume/reset ordering agree with `mtu3_u3_ltssm_isr()` and the current source reconstruction. The callback bodies themselves and full tracepoint/debug internals are separate audit items. The Image evidence proves code presence, not that a particular #103 boot asserted these causes. No build, boot, or device operation was performed.
