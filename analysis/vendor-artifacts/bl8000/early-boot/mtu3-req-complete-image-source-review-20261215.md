# Factory `mtu3_req_complete()` — MTU3 request handoff to gadget core

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Exact factory KALLSYMS identifies `mtu3_req_complete` at
`0xffffff8008ca91b4..0xffffff8008ca9397` (Image offset `0x00c291b4`). Active
`drivers/usb/mtu3/mtu3_gadget.c` SHA-256 is
`75c5b0229e438d30ecd45a336954fe7a3d778a85728bd7b45087596b46dfd087`.

## Evidence

The saved Ghidra 12.2 DEV project was opened with `analyzeHeadless
-readOnly -noanalysis` for one function. No Image import, reanalysis, or
project write was requested. The export has 121 instructions, pseudocode and
11 recorded incoming refs (ten direct calls and one DATA pointer). Companion
files are `mtu3-req-complete-ghidra-evidence-20261215.json`, `.s`, `.c`, and
`-xrefs-20261215.tsv`. Ghidra's generic name is
`FUN_ffffff8008ca91b4`; exact identity is from factory KALLSYMS. Target
symbols are in `mtu3-req-complete-kallsyms-targets-20261215.txt`.

The incoming refs include inline QMU TX and RX completion calls at
`0xffffff8008cabfb4` and `0xffffff8008cac224` respectively; both branch to
this function at `0xffffff8008ca91b4`. Other refs include cancellation/nuke
callers and a DATA reference. This improves the older bounded review in
`mtu3-request-completion-source-review-20261202.md`; the refs remain Ghidra's
recorded entries, not a proof of complete caller coverage.

## Compared behavior

- Arguments map to `(mep, req, status)`. The Image saves `mep->busy`, checks
  `req->list` at `+0x60`, calls exact `__list_del_entry_valid` when linked,
  removes the node, and writes the list poison values. This matches active
  `list_del(&mreq->list)`.
- The request status at `req + 0x50` is changed only when its old value is
  `-EINPROGRESS` (`-115`). The Image reads the MTU3 pointer from the request
  wrapper, sets `mep->busy = 1`, then enters the `mtu3_req_complete` tracepoint
  path. Active source has the same ordering. Exact embedded config has
  `CONFIG_TRACEPOINTS=y`; static-key value and runtime callback-list contents
  are not inferred.
- For nonzero `mep->epnum`, the factory CFI thunk
  `usb_gadget_unmap_request.cfi_jt` at `0xffffff8009253cec` is called with
  `(gadget, req, mep->is_in)`. EP0 skips this DMA-unmap call. This matches
  active `mtu3_gadget.c`.
- The guarded debug call uses the request status/actual/length fields and
  endpoint name, then the Image unlocks `mtu->lock`, calls exact
  `usb_gadget_giveback_request` at `0xffffff8008cdc764` with
  `(&mep->ep, req)`, reacquires the lock, and restores the saved `mep->busy`
  byte. This matches the active caller and the separately reviewed generic
  giveback body.

No confirmed source discrepancy or patch was found. Joined with the retained
QMU TX/RX chain reports, this closes the bounded MTU3 request-completion
handoff into generic gadget giveback at static source/control-flow scope. It
does not prove an IRQ, request completion, ACM host connection or response
occurred at runtime. No build, test, config generation, device operation,
boot, or flash was performed.
