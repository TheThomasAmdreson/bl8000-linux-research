# Factory `xhci_td_cleanup()` — transfer completion cleanup

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Exact factory KALLSYMS identifies `xhci_td_cleanup` at
`0xffffff8008cc46d4..0xffffff8008cc483f` (Image offset `0x00c446d4`). The
active comparison file `drivers/usb/host/xhci-ring.c` has SHA-256
`b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`.

## Evidence

The saved Ghidra 12.2 DEV project was opened with `analyzeHeadless
-readOnly -noanalysis`, selecting the existing `vendor-4.19.Image` program.
No import, reanalysis, or project write was requested. The single-address
export contains 91 instructions, pseudocode, body range, and two incoming
references; exports are `xhci-td-cleanup-ghidra-evidence-20261215.json`,
`.s`, `.c`, and `-xrefs-20261215.tsv`. Ghidra's generic name is
`FUN_ffffff8008cc46d4`; the exact name comes from Image KALLSYMS. The KALLSYMS
call-target lookup is retained in `xhci-td-cleanup-kallsyms-targets-20261215.txt`.

The two recorded incoming references are the direct call from
`finish_td()` at `0xffffff8008cc49f8` and a data reference at
`0xffffff80092ce5f0`. The latter belongs to the previously observed nearby
function-pointer data, whose consumer is unknown. The direct inline
`xhci_irq` call is visible in the exact Image listing at
`0xffffff8008cbf93c` but is not present in the Ghidra entry xrefs; this
matches the known gap in Listing coverage for that caller block. Do not treat
the two Ghidra xrefs as a complete caller inventory.

## Compared behavior

- AArch64 argument registers map to `(xhci, td, ep_ring, status)`. `td->urb`
  is loaded from `td + 0x20`; the call at `0xffffff8008cc4700` resolves by
  KALLSYMS to `xhci_unmap_td_bounce_buffer` and passes `(xhci, ep_ring, td)`.
  This matches the first cleanup operation at active `xhci-ring.c:1875–1878`.
- Factory compares the URB's 32-bit fields at `+0x8c` and `+0x88`; active
  `include/linux/usb.h` layout identifies them as `actual_length` and
  `transfer_buffer_length`. If actual exceeds requested, it calls `_dev_warn`
  at `0xffffff80088827e8`, then zeroes `actual_length` and `*status`. This
  matches the overlength guard and recovery at `xhci-ring.c:1879–1888`.
- The first `__list_del_entry_valid` call at `0xffffff8008cc4730` plus link
  stores and self-linking match `list_del_init(&td->td_list)`. A separate
  empty check for the list at `td + 0x10`, then the same validated unlink and
  self-linking, match conditional cleanup of `cancelled_td_list` at
  `xhci-ring.c:1889–1892`.
- The increment through `td->urb->hcpriv` at `0xffffff8008cc477c..4788`
  increments `urb_priv->num_tds_done`, matching `inc_td_cnt()` at
  `xhci-ring.c:113` and its call at line 1894. The following equality of
  `num_tds_done` and `num_tds` matches `last_td_in_urb()` at line 106 and the
  final-TD gate at line 1896.
- Only for the final TD, the factory condition combines short transfer plus
  `URB_SHORT_NOT_OK`, or nonzero status plus a non-isochronous endpoint. The
  static-key-gated debug call uses the exact format string at
  `0xffffff8009817a97`. This matches `xhci-ring.c:1897–1902` and
  `xhci_dbg` routing in `xhci.h`. For isochronous `urb->pipe`, the factory
  zeros `*status`; otherwise it preserves the status, then calls the exact
  KALLSYMS target `xhci_giveback_urb_in_irq` at `0xffffff8008cc2738` with
  `(xhci, td, status)`. This matches `xhci-ring.c:1904–1909`.

No confirmed source discrepancy was found in the compared function body; no
kernel source change was made. Ghidra models the function as `void` while
active C returns `int`. The examined Image callers ignore the value; this
report does not assert return-register equivalence or exclude unrecorded
callers. It establishes static function-path correspondence only, not a
runtime transfer, URB giveback, USB enumeration, or ACM response. Broader
checklist row 66 remains Partial. No build, test, config generation, device
operation, boot, or flash was performed.
