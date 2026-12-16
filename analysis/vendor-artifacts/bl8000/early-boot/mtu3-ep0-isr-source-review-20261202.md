# MTU3 EP0 interrupt state-machine review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `mtu3_ep0_isr`: Image VA `0xffffff8008ca790c`, bounded by `mtu3_ep0_enable` at `0xffffff8008ca8900`.
- Full raw listing: `mtu3-ep0-isr-stock-disassembly-20261202.s`.
- Candidate source: `drivers/usb/mtu3/mtu3_gadget_ep0.c`, `mtu3_ep0_isr()`.

## Recovered high-level behavior

1. Reads EP0 status `EPISR`, masks it with `EPIER`, and writes the enabled status bits back for W1C acknowledgement.
2. If EP0's bit is absent, returns `IRQ_NONE`; otherwise reads EP0CSR.
3. If the controller reports SENTSTALL, clears the EP0 stall and rereads CSR, recording the interrupt as handled.
4. Dispatches using the current EP0 state: TX runs `ep0_tx_state()` when FIFO is no longer full; RX runs `ep0_rx_state()` when RXPKTRDY is set; TX_END writes DATAEND, completes any queued EP0 request, and returns the state to SETUP; SETUP requires SETUPPKTRDY and exactly an 8-byte RXCOUNT0 before calling `ep0_handle_setup()`.
5. A setup packet with a non-eight-byte count logs and leaves the return as previously determined. An invalid EP0 state stalls and executes `WARN_ON(1)`. This produces the ARM64 warning BRK (`0x800`) with `BUGFLAG_WARNING`; Linux 4.19's bug handler skips that trap and continues unless `panic_on_warn` panics first. The retained #103 command line does not request `panic_on_warn`, but this is candidate-run context, not proof of factory final bootargs. The normal return is the accumulated `IRQ_NONE`/`IRQ_HANDLED` result.

This control-flow/state table matches the active source. The ISR is entered by the bounded top-level dispatcher only when BMU interrupt bit 0 is pending; it does not replace the separate QMU data interrupt. The full 1027-line Image function includes the setup parser, endpoint/request helpers, logging and CFI paths; this review does not claim full instruction-level parity for those transitive helpers or the full ACM control-request path. No build/device operation was performed.

## Setup callback lock/ABI edge (additional bounded finding)

The inlined `forward_to_driver()` region at Image `0xffffff8008ca8094..0x8ca80e8` loads the installed gadget driver from `mtu+0x508`, then its `setup` pointer from `driver+0x20`. It releases the controller spinlock (`_raw_spin_unlock`, helper VA `0xffffff8009242cac`), calls the callback as `(gadget=mtu+0xa0, setup=&stack_usb_ctrlrequest)` through a CFI-checked target, then reacquires the lock (`_raw_spin_lock`, `0xffffff8009242b58`) before consuming the returned status. The CFI membership test uses a three-entry 4-byte jump-table interval beginning at VA `0xffffff80092614b4`. Exact branch decoding plus KALLSYMS resolves the three permitted targets: `android_setup` ConfigFS at `0xffffff8008cd76e4`, `composite_setup` at `0xffffff8008cd16fc`, and `android_setup` FASTMETA at `0xffffff8008cd8b28`. The active `forward_to_driver()` source has the same callback signature and unlock/call/relock contract. This resolves the three-entry CFI set; full compiler/source parity remains open.
