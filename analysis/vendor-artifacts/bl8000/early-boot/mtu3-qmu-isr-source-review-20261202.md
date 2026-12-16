# MTU3 QMU interrupt source review

## Evidence and boundary

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Symbol `mtu3_qmu_isr`: Image VA `0xffffff8008cabbc8`, ends at `mtu3_qmu_init` `0xffffff8008cac91c`.
- Full bounded listing: `mtu3-qmu-isr-stock-disassembly-20261202.s`.
- Candidate: `drivers/usb/mtu3/mtu3_qmu.c::{mtu3_qmu_isr,qmu_done_isr,qmu_exception_isr,qmu_done_tx,qmu_done_rx}`.

## QMU status wrapper

The Image uses `mtu->mac_base` at `mtu+0x18` and recovers these register operations:

1. Read exception status `QISAR1` at `mac+0x710`, read enable `QIER1` at `mac+0x714`, and compute `qmu_status = status & enable`. No write to `QISAR1` is present in this path, consistent with the source's read-update comment.
2. Read completion status `QISAR0` at `mac+0x700`, read `QIER0` at `mac+0x704`, and compute `qmu_done_status = status & enable`.
3. W1C-write only `qmu_done_status` back to `QISAR0`.
4. The dynamic debug/trace expansion receives the two masked values. If completion bits are set, the Image processes endpoints from index 1 while `i < mtu->num_eps` (`mtu+0x80`), checking RX done (`BIT(16+i)`) before TX done (`BIT(i)`). It calls the completion path before processing nonzero exception status.
5. Exception status is split into RX checksum/length (`qmu_status & 0x60000`), RX ZLP (bit 20), and TX checksum/length (`qmu_status & 0x6`). The stock code reads `RQERRIR0` at `mac+0x7c0`, `RQERRIR1` at `mac+0x7d0`, and `TQERRIR0` at `mac+0x780`, respectively. In each branch it scans endpoint indices `1..num_eps-1`; per-endpoint RX/TX checksum and length bits are `i` and `16+i`, while RX ZLP is `16+i`. It writes the observed error-register value back to acknowledge the per-endpoint errors and routes TX length errors to the intentional-ZLP handler. The function returns `IRQ_HANDLED`.

Register addresses, masks, W1C scope, endpoint-loop bounds/order, and completion-before-exception order match the candidate. The stock call from the parent IRQ targets this symbol at `0xc2bbc8`; the QMU IRQ body executes under the lock taken by `mtu3_irq()`.

## Data-completion path relevant to ACM TX

The inlined TX/RX completion loops compare the ring dequeue GPD with the hardware current-GPD address, stop at the current GPD or a descriptor still owned by hardware, match the outstanding request against the dequeued GPD, copy completed length into `request.actual`, signal `mtu3_complete_gpd` trace, complete the request with status 0, and advance the dequeue pointer. For TX, the selected endpoint array is `mtu->in_eps`; RX uses `mtu->out_eps`. This agrees with `qmu_done_tx()`/`qmu_done_rx()` at the control-flow level and establishes the IRQ-to-request-completion route for queued USB data. The called `mtu3_req_complete()` ABI, field offsets, list/status effects, conditional DMA-unmap path, lock release/giveback/reacquire sequence, and request callback handoff are now separately documented in `mtu3-request-completion-source-review-20261202.md` (Image `0xffffff8008ca91b4`).

## TX zero-length packet exception and source correction

The stock TX length-error path is compiler-inlined into this symbol. It checks the endpoint's outstanding request and current GPD, clears `TX_DMAREQEN` at the endpoint TXCSR, waits for `TX_FIFOFULL` to clear with a 1-µs polling interval and a 1000-µs timeout, sets `TX_TXPKTRDY`, then ORs `GPD_FLAGS_BPS | GPD_FLAGS_HWO` (`0x5`) into the first GPD word. It subsequently enables DMA requests and writes QMU resume to the endpoint's TXQ CSR. On timeout the Image logs `wait for fifo empty fail` and does not continue the bypass/resume sequence. The captured pseudocode in `mtu3-trace-callsites-stock-20261201.c` around lines 1538–1600 corroborates the exact 1,000,000-ns deadline and register/descriptor sequence.

This exposed a reconstruction mismatch: the candidate recalculated and rewrote `gpd_current->chksum` after setting BPS. The stock instruction sequence instead updates the low flag bits together (`word |= 0x5`), preserving the adjacent checksum byte; no checksum calculation or checksum-field store occurs in this handler. Removed the extra checksum recomputation and expressed the stock combined flag update in `drivers/usb/mtu3/mtu3_qmu.c::qmu_tx_zlp_error_handler()`. **Correction after the 2026-12-02 queue-to-QMU review:** ordinary TX/RX descriptor preparation also does not calculate checksums. `mtu3_insert_gpd()` zeroes each descriptor and leaves the checksum byte zero, matching the Image. The earlier statement that ordinary descriptor preparation calculates checksums was stale and incorrect. No build or runtime validation was performed.

## Limits

This closes the QMU ISR wrapper and broad descriptor-completion control flow, not every MMIO field, CFI thunk, or error diagnostic. QMU start/stop/flush and queue/descriptor publication have separate reviews. It does not prove that #103 reached this path at runtime. Full helper/compiler parity and the request-completion callee remain part of the wider audit. No build, boot, or device operation was performed.

## Error-status diagnostics and acknowledgement follow-up — 2026-12-05

Rechecked the exception tail directly in `mtu3-qmu-isr-stock-disassembly-20261202.s`
against `qmu_exception_isr()` and the active `mtu3_hw_regs.h` definitions:

- RX checksum/length enters when `qmu_status & 0x60000` is nonzero, reads
  `mac+0x7c0`, scans endpoint `i=1..num_eps-1`, tests bits `i` and `16+i`,
  then writes the sampled word back to the same status register. The Image
  format strings resolve from embedded bytes to `"Rx %d CS error!\n"` at
  Image offset `0x187dcf0` and `"RX %d Length error\n"` at `0x18576b9`;
  these match the active `dev_err()` calls.
- RX ZLP enters on `qmu_status` bit 20, reads `mac+0x7d0`, scans bit `16+i`
  for the same endpoint range, and writes the sampled word back. The gated
  debug format is `"RX EP%d Recv ZLP\n"` at Image offset `0x17d0bc1`, matching
  active `dev_dbg()`.
- TX checksum/length enters when `qmu_status & 0x6` is nonzero, reads
  `mac+0x780`, scans bits `i` and `16+i`, invokes the TX-length/ZLP handler
  before acknowledging the sampled word, then writes it back. The diagnostic
  string `"Tx %d checksum error!\n"` at Image offset `0x1770d5e` matches
  active `dev_err()`.

The register offsets, interrupt masks, endpoint bounds, per-endpoint bit
positions, log levels/text, and read/scan/write order agree in the reviewed
paths. Source defines the same interrupt and endpoint masks in
`mtu3_hw_regs.h`; no source correction was required. This closes these
exception-diagnostic/MMIO details, not remaining inline completion helper,
compiler parity, or #103 runtime attribution. No build/test/device/boot/flash
was performed.
