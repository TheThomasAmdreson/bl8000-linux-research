# Factory `xhci_halt()` timeout — Image/source correction

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image symbol: `xhci_halt`, VA `0xffffff8008cae108`, body
`0xffffff8008cae108..0xffffff8008cae27f` inclusive. Next symbol at
`0xffffff8008cae280` is the tracepoint helper.  
Active source: `drivers/usb/host/xhci.c::xhci_halt()` and
`drivers/usb/host/xhci-ext-caps.h::XHCI_MAX_HALT_USEC`.

## Evidence and checked branch

The saved raw body, Ghidra pseudocode and references are indexed by factory
Image SHA and address. The Ghidra 12.2 DEV read-only export contains 94
instructions; no re-import or analysis pass was run. The recorded caller set
includes `xhci_gen_setup` at `0xffffff8008cb09a4`; other recorded callers and
the outgoing reference list are in the adjacent files. No data table is used.

Image clears the HC interrupt/run bits, reads the status register, and polls
the halt bit. When the halt bit remains clear, the inlined loop compares
`ktime_get()` against start time plus `0x03d09000` nanoseconds, exactly
64,000,000 ns = 64,000 us. It returns `-ETIMEDOUT` if the deadline expires,
`-ENODEV` if the read is all ones, and on success stores stopped command-ring
state and ORs the halted state flag. These branches match active
`xhci_halt()`/`xhci_handshake()` and `readx_poll_timeout_atomic()` in
`drivers/usb/host/xhci.c` and `include/linux/iopoll.h`, except for the timeout
constant.

Before correction, `xhci-ext-caps.h` defined
`XHCI_MAX_HALT_USEC` as `(32 * 1000)` (32,000 us), and `xhci_halt()` passed
that value directly to `xhci_handshake()`. The active atomic polling macro
uses `ktime_add_us(start, timeout_us)`, so the prior source deadline was 32 ms,
which conflicts with the Image's 64 ms deadline. A separate export of factory
`xhci_start()` at `0xffffff8008cae384` confirms that the start operation has a
32 ms deadline (`+32,000,000` ns) and logs `32000` on timeout, matching the
existing `XHCI_MAX_HALT_USEC`. That confirms the timeout cannot be corrected
by changing the shared 32 ms macro.

## Source correction

Kept `XHCI_MAX_HALT_USEC` at 32,000 us for the factory-matching start and
other existing paths; added `XHCI_HALT_TIMEOUT_USEC` as `(64 * 1000)` and
changed only `xhci_halt()` to use it. Current `xhci-ext-caps.h` SHA-256 is
`5ccf5f7aff02f997389e20448f6ede5bc4caf45c3bf7d8d3a4ad50bc0552392d` and
`xhci.c` SHA-256 is
`4312e211dafc4c4566f029576243261e7e69d4467b35d2b7c499a17874c3dbb8`.
Pre-edit hashes were `d59f113b6dfce1cbde1e3817f8e4a8b8652f25aa9af24168591bd0b8921c70df`
for the header and
`b25f765b19d8212722af2d15d1f97287dddc47ec676f26ed3af75546d34d94da` for
`xhci.c`. No build or test was run.

## Limits

This is a static per-operation timeout correction based on factory `xhci_halt`
and `xhci_start` branches. The reset call's timeout is separately recorded in
`xhci-reset-timeout-image-source-correction-20261214.md`. It does not establish
that a controller took any timeout path at runtime; no runtime behavior, #103
attribution, device access, boot, or flash is claimed.
