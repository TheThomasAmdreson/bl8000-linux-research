# Factory MTU3 `mtu3_nuke_all_ep()` — Image/source review

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS symbol `mtu3_nuke_all_ep` at VA `0xffffff8008ca9398`, Image
  offset `0x00c29398` using the corrected Ghidra RAM mapping.
- Saved Ghidra program: `vendor-4.19.Image` in
  `bl8000-vendor-4.19-corrected`; queried with Ghidra 12.2
  `-readOnly -noanalysis`, without Image import/reanalysis/project writes.
- Function object `FUN_ffffff8008ca9398`, body
  `0xffffff8008ca9398..0xffffff8008ca959b`, 129 instructions, pseudocode
  present, four recorded incoming entry refs.
- Complete Ghidra JSON SHA-256:
  `835769f46e783364cecf13906a816fcfb4e086956cfdfeebe58b52afcfffa692`.
- Split raw SHA-256:
  `aa23029dc8bf37b1c2a5526cda2540bf80f6fd736fea11f5dce6b2de85e5ea4d`;
  pseudocode SHA-256:
  `8d7ea08409eeaccdea8f7da451916dcfac2bcc1bd96a30122cec8ae37985e164`;
  xrefs SHA-256:
  `0b3f2a09992daacacedddbee71b0ab7fae5a0626f545af5455d938d3d74fc1ad`.
- Active `drivers/usb/mtu3/mtu3_gadget.c` SHA-256:
  `75c5b0229e438d30ecd45a336954fe7a3d778a85728bd7b45087596b46dfd087`.
- Related active `mtu3.h` SHA-256:
  `a9c4796b2c580c3da8de534aebcf713c8b8347c33a78fee958d69c4cc5a6560b`;
  `mtu3_qmu.c` SHA-256:
  `18c08f0fee1779161dcf961f4b5d3d3e27d3bb2c8f6a89f933817fce75179eb5`.

## Factory branches

The entry takes an endpoint/controller pointer. The Image marks EP0 busy, then
checks its request-list head. If the list is nonempty, it conditionally emits
the abort diagnostic, flushes QMU only if this endpoint has a nonzero endpoint
number, and repeatedly calls `mtu3_req_complete(mep, request, -ESHUTDOWN)`
until the list is empty. The direct completion call is at
`0xffffff8008ca9408`.

If `num_eps > 1`, the Image loops from endpoint index 1 up to (but excluding)
`num_eps`. For each index it processes `in_eps[i]` first and `out_eps[i]`
second. Each endpoint is marked busy even when its request list is empty. For
nonempty lists, each follows the same optional diagnostic, non-EP0 QMU flush,
and repeated `-ESHUTDOWN` giveback. The endpoint stride observed in the Image
is `0xd8`. There is no busy-state restore in this helper.

The complete incoming refs recorded by Ghidra are:

- `0xffffff8008ca9f24` — gadget pullup/off path;
- `0xffffff8008caa174` — gadget stop callback;
- `0xffffff8008cace50` — SSUSB mailbox path;
- `0xffffff80092cdf78` — data/CFI reference.

The stop callback now calls this exact helper; its focused caller comparison
is `mtu3-gadget-stop-image-source-review-20261214.md`. The helper's other
callers correspond to the existing pullup and mailbox reviews.

## Active source comparison

Active `drivers/usb/mtu3/mtu3_gadget.c:49–80` has `nuke()` set `mep->busy=1`
before its empty-list return, emit the abort diagnostic only for a nonempty
list, flush only non-EP0 endpoints, and complete the list head with
`-ESHUTDOWN` until empty. `mtu3_nuke_all_ep()` invokes EP0 first, then loops
from 1 to `num_eps-1`, processing IN before OUT. The branch order and
completion arguments match the Image.

The direct factory callees are `mtu3_req_complete` at
`0xffffff8008ca91b4`, `mtu3_qmu_flush` at `0xffffff8008cabb34`, and the debug
helper at `0xffffff800867405c`. The request-completion and QMU ISR/flush
semantics have their own bounded reports; this report does not re-audit those
callee bodies. Factory field offsets/stride are recorded as observed machine
layout; this comparison does not establish a compiler-measured ABI for every
enclosing structure.

## Disposition and limits

The helper's busy stores, EP0 handling, empty/nonempty behavior, flush gate,
endpoint iteration order, request-list drain and `-ESHUTDOWN` argument match
active source at bounded scope. No source correction is indicated. The result
does not prove a stop/pullup/mailbox path ran at runtime or that the callback
chain reached ACM in a particular boot. No build, test, config generation,
device access, boot, or flash was performed.
