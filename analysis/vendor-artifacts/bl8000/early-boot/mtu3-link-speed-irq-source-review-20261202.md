# MTU3 link-speed interrupt source review

## Evidence and boundary

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- The handler is inlined into `mtu3_irq` at Image VA `0xffffff8008ca70b8`; bounded instructions below are in `mtu3-irq-stock-disassembly-20261202.s`.
- Candidate source: `drivers/usb/mtu3/mtu3_core.c::mtu3_link_isr()` and `mtu3_irq()`.
- Link branch begins at `0x8ca7134`; its ordinary path rejoins the shared IRQ body at `0x8ca7488`. This is a semantic/source comparison, not a claim of compiler-byte identity.

## Interrupt gate and speed decode

The branch reads the link interrupt enable/status words from `mac_base+0x850/+0x854`, masks status with enable, then W1C-writes the masked value back to `+0x854`. If `SSUSB_DEV_SPEED_CHG_INTR` (bit 0) is absent, it skips speed handling. This matches `mtu3_link_isr()`.

The speed value is read from `U3D_DEVICE_CONF` (`mac_base+0x800`) and masked to three bits. Stock's five-entry byte jump table is at VA `0xffffff8009b146ad`; bytes are `00 12 15 29 27`. Index is `(speed & 7)-1`, with range check before dispatch. Relative to table base `0x8ca71d4`, this gives:

| Raw device-conf speed | Branch/effect | Reconstructed source meaning |
|---:|---|---|
| 1 | set LPM timing/stall bits; `udev_speed=2`, `maxpacket=64` | `MTU3_SPEED_FULL` → `USB_SPEED_FULL` |
| 2 | unknown default | `USB_SPEED_UNKNOWN`, `maxpacket=64` |
| 3 | set LPM timing/stall bits; `udev_speed=3`, `maxpacket=64` | `MTU3_SPEED_HIGH` → `USB_SPEED_HIGH` |
| 4 | initialized default; `udev_speed=5`, `maxpacket=512` | `MTU3_SPEED_SUPER` → `USB_SPEED_SUPER` |
| 5 | override to `udev_speed=6`, `maxpacket=512` | `MTU3_SPEED_SUPER_PLUS` → `USB_SPEED_SUPER_PLUS` |

The default initialized before dispatch is `USB_SPEED_UNKNOWN` and 64 bytes; invalid values take the default after the range guard. For FULL/HIGH, the Image writes `0xa4f0` to LPM parameter register `mac+0x2444` and sets bits 14:13 (`0x6000`) in power management at `mac+0x2404`. SUPER/SUPER_PLUS use 512-byte EP0 packets and do not take that LPM write branch. The source uses `LPM_BESLDCK(15) | LPM_BESLCK(4) | LPM_BESLCK_U3(10)` and `LPM_BESL_STALL | LPM_BESLD_STALL`, which evaluate to the observed constants.

### Factory-byte cross-check (2026-12-11)

Read the exact table bytes from the authenticated file
`analysis/vendor-artifacts/bl8000/vendor-4.19.Image` (SHA-256 above): the
unique byte sequence `00 12 15 29 27` occurs at file offset `0x1a946ad`.
This offset is independently corroborated by the PC-relative distance from
the `ADR` at Image VA `0xffffff8008ca71bc`: the table VA
`0xffffff8009b146ad` and file offset `0x1a946ad` are both `0xe6d4f1` bytes
after their respective code coordinates (the instruction's raw file offset is
`0xc271bc`). The table's index-3 target is the shared continuation with the
preinitialized SUPER value (`USB_SPEED_SUPER=5`, 512-byte maxpacket); index 4
targets the explicit SUPER_PLUS assignment (`6`). The byte sequence therefore
supports the existing dispatch table and source enum mapping.

Do not derive this table's raw file offset by applying the code-entry
VA-to-offset delta uniformly: that gives `0x19346ad`, which contains different
bytes. The successful check here uses the PC-relative displacement and direct
bytes from the authenticated Image. The reason for the differing linear
coordinate delta has not been established, so this note does not assign a
section-layout explanation.

## State transition and follow-up calls

After the speed dispatch, the code stores the selected USB speed in `mtu->g.speed`, EP0 `maxpacket` in `mtu->g.ep0->maxpacket`, and `MU3D_EP0_STATE_SETUP` in `mtu->ep0_state`; then, for speed >= SUPER, calls `ssusb_phy_dp_pullup(mtu->ssusb)`. The remainder chooses `mtu3_gadget_disconnect(mtu)` for UNKNOWN and `mtu3_ep0_setup(mtu)` for recognized speeds. These branches are in the same bounded IRQ listing; the helper addresses are also identified in `vendor-kallsyms-usb-20261130.txt`. Source sequencing agrees with `mtu3_link_isr()`.

The IRQ itself runs this work while holding `mtu->lock`, as verified in `mtu3-irq-dispatch-source-review-20261202.md`. Dynamic-debug and tracepoint compiler expansions surround the ordinary branch; this review does not claim a complete audit of those tracing internals or every inlined sibling IRQ handler. Runtime proof that the #103 attempt traversed this link-speed interrupt is still absent. No build, boot, or device operation was performed.
