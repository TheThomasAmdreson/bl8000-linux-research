# MTU3 QMU start/stop/flush lifecycle review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Entries and ABI

| Symbol | Image VA / offset | ABI |
|---|---|---|
| `mtu3_qmu_start` | `0xffffff8008cab788` / `0x00c2b788` | `x0=mtu3_ep *` |
| `mtu3_qmu_stop` | `0xffffff8008cab9d0` / `0x00c2b9d0` | `x0=mtu3_ep *` |
| `mtu3_qmu_flush` | `0xffffff8008cabb34` / `0x00c2bb34` | `x0=mtu3_ep *` |

Exact listings: `mtu3-qmu-start-stock-disassembly-20261202.s`,
`mtu3-qmu-stop-stock-disassembly-20261202.s`, and
`mtu3-qmu-flush-stock-disassembly-20261202.s`. Candidate functions are in
`drivers/usb/mtu3/mtu3_qmu.c`.

## Start

The Image loads the controller MAC base through `mep->mtu->mac_base`, reads
`epnum` and `is_in`, and selects a direction-specific register path. The TX
branch writes the ring DMA address to the TX queue start registers, sets the
endpoint DMA request bit and TX checksum-error reporting, enables TX ZLP
handling, and writes TX length/checksum error masks. If TX QMU is already
active it logs and returns 0; otherwise it writes QMU START. The RX branch
similarly sets its ring address and DMA request bit, enables RX checksum
reporting, clears the RX-ZLP behavior bit, sets continue-on-ZLP, enables RX
length/checksum/ZLP errors, checks ACTIVE, then writes START. Both active
branches return success, matching the candidate source behavior and register
operation order.

## Stop

`mtu3_qmu_stop()` selects TXQCSR or RXQCSR from direction and endpoint number.
If ACTIVE is clear it emits the inactive debug path and returns. Otherwise it
writes STOP and polls the same CSR until ACTIVE clears, using the atomic
1-microsecond interval and 1000-microsecond timeout in the source macro. A
timeout logs an error and returns; success reaches the stop debug path. The
Image's CFI/resolved polling helper path and loop condition agree with
`readl_poll_timeout_atomic()` in the active source.

## Flush

`mtu3_qmu_flush()` emits the direction-tagged flush debug message, calls
`mtu3_qmu_stop()`, then resets the software GPD ring. The Image checks for a
non-null ring start, clears only HWO on the first GPD, and resets the ring
start/enqueue/dequeue/end pointers. This matches `reset_gpd_list()` and the
active flush order.

No semantic mismatch was found in these bounded lifecycle functions. This
does not close every register helper/CFI edge, MTU3 IRQ/QMU source/compiler
parity, or the exact #103 runtime path. The separate queue review shows the
bit-9 alternative GPD format is explicitly disabled during factory gadget
initialization. No build, test, boot, flash, or device operation was performed.
