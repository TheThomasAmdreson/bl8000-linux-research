# Factory `xhci_run()` primary/shared HCD branch comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.  
Saved Ghidra export: `xhci-callback-chain-ghidra-evidence-20261214.json`, SHA-256 `1d555880537c58e2b33bacb72f39c7dd2447ab5693457c0fc7797c4aec92a71d`.  
Active sources: `drivers/usb/host/xhci.c`, SHA-256 `f6550aa168f4c17d780be6e64ed3b8cde41cc6d046272c755855627eb4687d49`; `drivers/usb/core/hcd.c`, SHA-256 `70513370e94785e09fde53ee0952d267a463d1083ed8c1286c5d3c31963d320d`.

## Branch mapping

Factory KALLSYMS identifies `xhci_run` at VA `0xffffff8008cae6d8`. The saved pseudocode first calls the primary-HCD predicate. A zero result selects the shared-HCD pointer at `xhci+0x238`. The later predicate controls the main startup body. The factory body ending with `Finished xhci_run for USB2 roothub` performs ERST dequeue read, interrupt moderation update, command interrupt enable and event-ring interrupt enable. Its alternate path emits `Finished xhci_run for USB3 roothub` and skips these primary-only operations.

Active `usb_hcd_is_primary_hcd()` in `drivers/usb/core/hcd.c` returns 1 when `hcd->primary_hcd` is NULL or points to this HCD, and 0 for the shared HCD. The active `xhci_run()` returns through `xhci_run_finished()` for the non-primary HCD. The primary path enables MSI, reads ERST dequeue, sets interrupt modulation, enables command/event-ring interrupts and runs optional NEC-host work. The predicate polarity, selected HCD pointer, and primary/shared work split agree with the factory export.

## Predicate body and identity correction (2026-12-15)

The saved `xhci_run()` pseudocode calls VA `0xffffff8008c8a710` at both
`0xffffff8008cae6ec` and `0xffffff8008cae710`. The retained exact-KALLSYMS
lookup `xhci-sec-event-ring-cleanup-kallsyms-targets-20261214.txt` identifies
that VA as `usb_hcd_is_primary_hcd`; therefore the prior inference-only
identity note below is superseded.

The missing body facets were exported in one Ghidra 12.2 DEV
`-readOnly -noanalysis` pass against the saved `bl8000-vendor-4.19-corrected`
project. `usb-hcd-is-primary-image-ghidra-export-20261215.txt` (SHA-256
`634345207c15698089c3344095cb5bb4c078fadc00a1e106f9fcfc791b36dc11`)
contains raw instructions and pseudocode. Its xrefs are in
`usb-hcd-is-primary-image-ghidra-readonly-20261215.log` (SHA-256
`21ecb96396ef1e05182b2f3c5a944047be0efef14d53a0b9487ea94c6098e642`). The
Image body loads the pointer at HCD `+0x238` and returns true exactly when it
is NULL or equals the input HCD, matching active `hcd.c:2729–2734`. The
recorded xrefs include both direct `xhci_run()` calls above. The factory body
and source agree on the primary/shared predicate; no source patch.

## Limits

This establishes bounded function-body and branch correspondence from the factory Image and active source. It does not prove either `xhci_run()` call returned success, that interrupts arrived, or that a root hub enumerated. Static audit only.
