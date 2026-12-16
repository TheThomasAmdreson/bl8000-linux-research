# Factory `usb_hcd_giveback_urb()` — direct giveback and tasklet routing

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Exact factory KALLSYMS identifies `usb_hcd_giveback_urb` at
`0xffffff8008c87648..0xffffff8008c87763` (Image offset `0x00c07648`). Active
`drivers/usb/core/hcd.c` SHA-256 is
`70513370e94785e09fde53ee0952d267a463d1083ed8c1286c5d3c31963d320d`; active
`include/linux/usb/hcd.h` SHA-256 is
`38f3769b4cca9c3a2d0122124dc1ac14f8ae0a7452674ebf837ec88584f456bf`.

## Evidence

One Ghidra 12.2 DEV saved-project export used
`analyzeHeadless -readOnly -noanalysis` on existing `vendor-4.19.Image`.
It contains 71 instructions, pseudocode and seven incoming refs. Companion
files are `usb-hcd-giveback-urb-ghidra-evidence-20261215.json`, `.s`, `.c`,
and `-xrefs-20261215.tsv`. Ghidra's generic function name is
`FUN_ffffff8008c87648`; exact identity is from factory KALLSYMS. The called
function names are resolved in
`usb-hcd-giveback-urb-kallsyms-targets-20261215.txt`.

Recorded incoming refs contain six direct calls and one DATA pointer. The
pointer consumer is unknown; the list is not treated as a complete caller
inventory. The selected xHCI caller is exact at
`0xffffff8008cc288c`.

## Compared behavior

- If `urb->unlinked` at offset `+0x18` is zero, the factory stores the
  supplied completion status there. A nonzero unlink status is preserved.
  This matches the `likely(!urb->unlinked)` gate at active `hcd.c:1831–1832`.
- Factory inlines `hcd_giveback_urb_in_bh(hcd)` and `is_root_hub(urb->dev)`.
  The source helpers are `hcd->driver->flags & HCD_BH` and
  `udev->parent == NULL`. When BH mode is off and the device is not a root
  hub, the Image calls exact `__usb_hcd_giveback_urb` at
  `0xffffff8008c890b4` and returns. This matches lines 1835–1837.
- Otherwise pipe type `PIPE_ISOCHRONOUS` or `PIPE_INTERRUPT` selects the
  high-priority BH; control/bulk selects the low-priority BH. The factory
  appends `urb->urb_list` to the chosen BH queue under its spinlock, reads
  `bh->running`, and unlocks. This matches `hcd.c:1840–1851`.
- If the BH is not already running, the high-priority path calls exact
  `__tasklet_hi_schedule` at `0xffffff8008234620`; the low-priority path calls
  `__tasklet_schedule` at `0xffffff80082345a4`. If it is running, no tasklet
  schedule call is made. This matches `hcd.c:1853–1857`.

No source discrepancy or patch was found. This review stops at the
`__usb_hcd_giveback_urb()`/tasklet dispatch boundary and does not compare the
full URB completion callback body. The factory xHCI driver table proves
`HCD_BH` is clear, so a non-root URB selects the direct path; whether a
particular runtime URB belongs to a root hub or non-root device is not known. No URB completion, device-driver callback, enumeration, or
ACM response is inferred. No build, test, config generation, device
operation, boot, or flash was performed.

## Factory xHCI driver flags — direct-route selection

The active driver table has `.flags = HCD_MEMORY | HCD_USB3 | HCD_SHARED` (`drivers/usb/host/xhci.c:5352`). The matching exact factory `xhci_hc_driver` field at VA `0xffffff8009b149d0` is four bytes `45 00 00 00` (`0x45`), and factory `xhci_init_driver()` copies the generic table into the MTK destination. `HCD_BH` is `0x0100`, so it is clear in this factory table. Retained evidence: `usb-hcd-giveback-xhci-driver-flags-image-data-20261215.txt`. Therefore the `HCD_BH` predicate in `usb_hcd_giveback_urb()` is statically false for this factory xHCI driver. For a non-root URB, the function takes its direct `__usb_hcd_giveback_urb()` arm; root-hub URBs still take the other path. This determines source control flow from exact Image data, while probe execution and presence of an enumerated device remain runtime questions.
