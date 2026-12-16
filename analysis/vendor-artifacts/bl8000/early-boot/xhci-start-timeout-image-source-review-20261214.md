# Factory `xhci_start()` timeout — Image/source review

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Image
`xhci_start` is at `0xffffff8008cae384..0xffffff8008cae4df` (next symbol
`xhci_reset` at `0xffffff8008cae4e0`). The focused read-only Ghidra export is
in the adjacent raw listing, pseudocode and reference files; it was batched
with the `xhci_reset` export from the saved project.

Factory polls the HC halt bit after setting CMD_RUN. Its deadline is
`32,000,000` ns = 32,000 us; on timeout it logs `32000` and returns
`-ETIMEDOUT`. If status is all ones it returns `-ENODEV`; if the halt bit
clears before the deadline it clears controller state and returns zero. This
matches active `xhci_start()` in `drivers/usb/host/xhci.c:130-153` and its
`XHCI_MAX_HALT_USEC` value `(32 * 1000)` in `xhci-ext-caps.h`.

This finding bounds the shared 32 ms macro and establishes why the separate
64 ms timeout for `xhci_halt()` must not change `XHCI_MAX_HALT_USEC`. See
`xhci-halt-timeout-image-source-correction-20261214.md`. No source patch was
needed for `xhci_start`; no runtime start outcome is inferred.
