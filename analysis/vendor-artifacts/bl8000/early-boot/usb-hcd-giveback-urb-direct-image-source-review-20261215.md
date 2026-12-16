# Factory `__usb_hcd_giveback_urb()` — direct completion callback

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Exact factory KALLSYMS identifies `__usb_hcd_giveback_urb` at
`0xffffff8008c890b4..0xffffff8008c8921f` (Image offset `0x00c090b4`). Active
`drivers/usb/core/hcd.c` SHA-256 is
`70513370e94785e09fde53ee0952d267a463d1083ed8c1286c5d3c31963d320d`; active
`include/linux/usb.h` SHA-256 is
`b2d999df84b9dcc9dcf54affda231b919ec156e054cc65cc152f01daabca240f`; active
`include/linux/usb/hcd.h` SHA-256 is
`38f3769b4cca9c3a2d0122124dc1ac14f8ae0a7452674ebf837ec88584f456bf`.

## Evidence

One Ghidra 12.2 DEV saved-project export used
`analyzeHeadless -readOnly -noanalysis` on existing `vendor-4.19.Image`.
It contains 91 instructions, pseudocode and three recorded incoming refs.
Companion files are `usb-hcd-giveback-urb-direct-ghidra-evidence-20261215.json`,
`.s`, `.c`, and `-xrefs-20261215.tsv`. Ghidra uses the generic name
`FUN_ffffff8008c890b4`; exact identity is from factory KALLSYMS. The called
symbol lookup is retained in `usb-hcd-giveback-urb-direct-kallsyms-20261215.txt`.

The recorded refs are two direct calls and one DATA pointer; the latter's
consumer is unknown. This is not a complete caller inventory. The caller at
`usb_hcd_giveback_urb()` `0xffffff8008c8768c` is present.

## Compared behavior

- The function saves `urb->anchor`, reads `urb->unlinked`, resolves the HCD
  through `urb->dev->bus`, and clears `urb->hcpriv` before unmapping. This
  matches active `hcd.c:1736–1748`.
- When `URB_SHORT_NOT_OK` is set, `actual_length < transfer_buffer_length`,
  and the prior unlinked status is zero, the factory selects `-EREMOTEIO`
  (`-121`); otherwise it preserves the prior status. Factory offsets
  `transfer_flags +0x64`, `transfer_buffer_length +0x88`, and
  `actual_length +0x8c` correspond to active `include/linux/usb.h` layout and
  match `hcd.c:1740–1745`.
- Factory checks the HCD driver's `unmap_urb_for_dma` callback, performs a CFI
  check before an indirect call when present, and falls back to exact
  `usb_hcd_unmap_urb_for_dma` at `0xffffff8008c87bcc` when absent. This
  matches active `unmap_urb_for_dma()` at `hcd.c:1445–1451`.
- The next factory sequence matches `usb_anchor_suspend_wakeups(anchor)`,
  `usb_unanchor_urb(urb)`, and storing the selected value in `urb->status`
  (`hcd.c:1749–1762`). The exact Image IKCONFIG has `CONFIG_USB_MON` unset;
  active `usb/hcd.h` therefore supplies an empty `usbmon_urb_complete()` stub.
  The Image also has USB LED triggers disabled; active `usb.h` supplies an
  empty `usb_led_activity()` stub. These exact-config stubs account for both
  calls absent from the factory body.
- Factory disables local IRQs, CFI-checks and calls the function pointer at
  `urb->complete`, then restores the saved IRQ state. This matches the
  `local_irq_save(); urb->complete(urb); local_irq_restore();` sequence at
  `hcd.c:1764–1770`. The actual callback address and its effects depend on the
  submitted URB and are not statically fixed here.
- Finally the Image resumes anchor wakeups, decrements `urb->use_count`, wakes
  `usb_kill_urb_queue` if `urb->reject` is nonzero, and calls exact
  `usb_free_urb` at `0xffffff8008c8ba78`. These correspond to
  `usb_anchor_resume_wakeups`, atomic decrement, conditional `wake_up`, and
  `usb_put_urb` at `hcd.c:1772–1777`; the final free callback depends on the
  URB reference count.

No confirmed source discrepancy or patch was found. This closes the direct
completion-callback path at bounded static source-semantic scope, including
the exact factory config explanations for the USB monitor and LED helper
omissions. It does not prove a particular URB was completed, identify the
runtime completion callback, establish its return or side effects, or prove
USB enumeration/ACM response. No build, test, config generation, device
operation, boot, or flash was performed.
