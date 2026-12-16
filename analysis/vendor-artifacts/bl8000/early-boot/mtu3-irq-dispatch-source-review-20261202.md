# MTU3 IRQ entry and dispatch review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `mtu3_irq` KALLSYMS VA `0xffffff8008ca70b8`, bounded by `ssusb_gadget_exit` at `0xffffff8008ca78c0`.
- Complete bounded listing: `mtu3-irq-stock-disassembly-20261202.s` (520 lines).
- Candidate: `drivers/usb/mtu3/mtu3_core.c`, `mtu3_irq()` and its ISR callees.

## Confirmed entry and dispatch facts

- Linux IRQ ABI: `x0=irq`, `x1=data`; Image immediately uses `x1` as `struct mtu3 *`.
- The first call is `_raw_spin_lock_irqsave` at Image VA `0xffffff8009242ba8`, with the lock at `mtu+0`; returned flags are retained and later restored with the exact `_raw_spin_unlock_irqrestore` helper at `0xffffff800923d4c8`.
- The active source's MAC base is `mtu+0x18`. Image reads `LV1ISR` at `mac+0`, reads `LV1IER` at `mac+4`, and masks the status with enabled bits before dispatch. This corresponds to the source's `level1 = ISR; level1 &= IER`.
- The source's top-level reason order is EP_CTRL (bit 5) → MAC2/U2 common (bit 4) → MAC3/U3 LTSSM (bit 2) → BMU/EP0 (bit 0) → QMU (bit 1), all under the IRQ-safe lock; unlock precedes `IRQ_HANDLED`. The Image's compiled body includes the handler bodies, so many source-level helper boundaries become inline CFG blocks rather than BL instructions. The retained prior partial listing had stopped near the USB2 PHY pull-up path; the new listing covers the entire symbol to its exact next-symbol boundary.

## Audit boundary

This comparison closes the IRQ entry contract, lock/status setup, top-level cause mask/order and symbol extent. It does **not** establish instruction-level parity of every inlined EP0, link, U2, U3, QMU, trace, endpoint or request callback path. Those are the actual data/control paths needed for successful USB enumeration and remain open for separate bounded reviews. No build or device operation was performed.

## Full-symbol control-flow map — 2026-12-11 continuation

The saved complete listing was re-walked against `mtu3_irq()` and its four
static ISR callees in `mtu3_core.c`. This adds a branch map for the previously
unmapped half of the handler; it does not claim that every inlined endpoint or
QMU helper has byte-level/source closure.

| Factory Image VA interval | Source-level operation | Evidence / interpretation |
|---|---|---|
| `0xffffff8008ca70d4..0xffffff8008ca7120` | IRQ argument `data` becomes `mtu`; acquire `mtu->lock` with IRQ save; read `LV1ISR`/`LV1IER`; mask pending causes | Lock offset `+0`; MAC base pointer offset `+0x18`; compiler emits ordered MMIO access sequences. |
| `0xffffff8008ca7124..0xffffff8008ca712c` | If `MAC2_INTR` is pending while `softconnect` (`mtu+0x5ac`, bit 4) is clear, branch to MAC2 acknowledge-only path | This early guard has priority over the BMU guard and over all dispatch callbacks. |
| `0xffffff8008ca712c..0xffffff8008ca7134` | If `BMU_INTR` is pending while `softconnect` is clear, branch to BMU acknowledge-only path | Also exits without running the remaining pending-source handlers. |
| `0xffffff8008ca7138..0xffffff8008ca7340` | `EP_CTRL_INTR` → link-speed ISR | Includes link-cause read/enable mask/W1C, speed decode, gadget speed/EP0-maxpacket update, SuperSpeed PHY pull-up, then unknown-speed disconnect or EP0 setup. Source entry `mtu3_link_isr()`. |
| `0xffffff8008ca7340..0xffffff8008ca7488` | `MAC2_INTR` → U2 common ISR | Includes common-cause read/enable mask/W1C and suspend → resume → reset tests in source order. |
| `0xffffff8008ca7488..0xffffff8008ca7664` | `MAC3_INTR` → U3 LTSSM ISR | Includes LTSSM read/enable mask/W1C, reset, VBUS fall/rise, exit-U3 resume and enter-U3 suspend handling. |
| `0xffffff8008ca7664..0xffffff8008ca7670` | `BMU_INTR` → EP0 ISR | Branch calls the EP0 handler only when bit 0 is set. Its detailed EP0 subpaths remain separately open. |
| `0xffffff8008ca7670..0xffffff8008ca767c` | `QMU_INTR` → QMU ISR | Bit 1 gates the call; detailed QMU subpaths remain separately open. |
| `0xffffff8008ca76b4..0xffffff8008ca7724` | MAC2 not-connected acknowledge path | Reads common USB status and enable, writes only their intersection back (W1C), then joins common unlock/return. |
| `0xffffff8008ca7724..0xffffff8008ca778c` | BMU not-connected acknowledge path | Reads EP status and enable, writes only their intersection back (W1C), then joins common unlock/return. |
| `0xffffff8008ca767c..0xffffff8008ca76a4` | Restore IRQ flags and return handled | Both early exits and normal dispatch converge here. |

The register-cause bit values are checked against active
`drivers/usb/mtu3/mtu3_hw_regs.h`: EP control bit 5, MAC2 bit 4, MAC3 bit 2,
QMU bit 1 and BMU bit 0. The Image/source agree on the two `!softconnect`
acknowledge-only gates, normal callback order and unconditional
`IRQ_HANDLED` result. In normal dispatch, all selected handlers run while the
outer IRQ-safe lock remains held; the two early paths acknowledge just one
cause and skip the other handlers.

Snapshot hashes for this mapping: Image disassembly
`088ff92143f9268330cfca8a9b6257a2c2dea81ffe8cc874f1b9d60f43e086a3`;
active `mtu3_core.c`
`32c3a7910342f12375fe8095f4cc0e6eb77da3f0d579dac02b7ddb51404ded70`.
The more detailed IRQ-to-endpoint/QMU callback and transfer-programming work
is still open, as are compiler-byte parity and #103 runtime attribution. No
build, test, config generation, or device operation was performed.
