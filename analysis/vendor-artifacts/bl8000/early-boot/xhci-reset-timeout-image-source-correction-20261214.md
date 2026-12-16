# Factory `xhci_reset()` timeout — Image/source correction

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image symbol: `xhci_reset`, VA `0xffffff8008cae4e0`, body
`0xffffff8008cae4e0..0xffffff8008cae6d7` inclusive. The next symbol is
`xhci_run` at `0xffffff8008cae6d8`.  
Active implementation: `drivers/usb/host/xhci.c::xhci_reset()`.

## Evidence and branches checked

Read-only Ghidra 12.2 DEV queried the existing `bl8000-vendor-4.19-corrected`
project in one batch for `xhci_start()` and `xhci_reset()`. No re-import or
analysis pass was run. The reset body export has 126 instructions and retained
pseudocode and reference lists; see adjacent artifacts. KALLSYMS resolves
`0xffffff8008cadf74` to `xhci_handshake`.

In `xhci_reset()`, the factory Image:

- rejects an all-ones status as `-ENODEV` and returns zero if the controller
  is not halted;
- sets `CMD_RESET`, preserving the 1 ms Intel quirk delay;
- calls factory `xhci_handshake(status-command, CMD_RESET, 0, 1000000)` at
  `0xffffff8008cae5d4` (one million microseconds, one second); and
- after that succeeds, polls `STS_CNR` with a deadline of
  `1,000,000,000` ns (also one second), then performs the reset-state cleanup
  and returns the status.

Active source previously passed `10 * 1000 * 1000` microseconds (10 seconds)
to both corresponding `xhci_handshake()` checks at `xhci.c:199-200` and
`xhci.c:213-214`. The factory's first argument is resolved to the real
`xhci_handshake` symbol, and the second timeout is independently visible as a
one-second `ktime_get()` deadline in the emitted body. Active
`readx_poll_timeout_atomic()` converts `timeout_us` through `ktime_add_us`, so
the old source allowed ten times the factory wait in both branches.

## Source correction

Changed both reset handshakes to `1000 * 1000` microseconds. `xhci.c` now has
SHA-256 `4312e211dafc4c4566f029576243261e7e69d4467b35d2b7c499a17874c3dbb8`;
its pre-edit SHA-256 was
`b25f765b19d8212722af2d15d1f97287dddc47ec676f26ed3af75546d34d94da`.
No build or test was run.

The same batch confirms factory `xhci_start()` uses a 32 ms deadline and
logs `32000` on timeout, matching `XHCI_MAX_HALT_USEC` at 32,000 us. This is
why the separate 64 ms correction for `xhci_halt()` uses
`XHCI_HALT_TIMEOUT_USEC` instead of changing the shared 32 ms macro; see
`xhci-halt-timeout-image-source-correction-20261214.md`.

## Limits

This corrects the two timeout arguments within `xhci_reset()` and does not
close the internals of `xhci_handshake`, `xhci_reset` callers beyond the
bounded setup edge, or runtime reset results. No attempt #103 attribution,
build, test, config generation, device access, boot, or flash is claimed.
