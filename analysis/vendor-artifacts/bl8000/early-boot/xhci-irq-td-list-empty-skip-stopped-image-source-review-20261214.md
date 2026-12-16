# Factory transfer-event TD-list empty/skip and stopped-event branch review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active `drivers/usb/host/xhci-ring.c` SHA-256: `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`

## Scope and evidence

This follows the now-checked common completion-code switch into the shared TD
handling path in factory `xhci_irq` (`0xffffff8008cbe1d4`), covering
`handle_tx_event()` source lines 2461–2517: empty TD list, skip-state cleanup,
first TD selection, skipped-TD count decrement, `trb_in_td()` arguments, and
the stopped/invalid-length event exception when the DMA pointer is not inside
the current TD.

The preceding exact-Image disassembly retains `0xffffff8008cbf698–f6cc` in
`xhci-irq-completion-common-target-objdump-20261214.s`; the newly exported
continuation `0xffffff8008cbf6d0–f7bc` is
`xhci-irq-td-list-skip-first-td-objdump-20261214.s`. Both are GNU AArch64
objdump from the SHA-256-verified factory Image, not Ghidra Listing output.
Factory strings decoded directly at their Image VAs are in
`xhci-irq-td-list-strings-image-data-20261214.txt`. The `trb_in_td` call target
`0xffffff8008cbdfa8` resolves to the exact KALLSYMS symbol in
`xhci-trb-math-kallsyms-lookup-20261214.txt`.

## Checked branches

- At `0xffffff8008cbf698`, the Image compares the TD-list head with the first
  link and branches to `f6fc` when empty. This matches `list_empty()` at source
  2465.
- The empty-list path suppresses the warning for completion codes 26 and 27
  (`COMP_STOPPED`, `COMP_STOPPED_LENGTH_INVALID`) and when
  `last_td_was_short` is set; otherwise it passes the slot/endpoint values to
  `_dev_warn` with the exact “WARN Event TRB … with no TDs queued?” string.
  It then checks `ep->skip`, clears it, and conditionally emits the exact
  “td_list is empty while skip flag set…” debug string before joining cleanup.
  This matches source 2467–2486.
- For a nonempty list, the Image tests `ep->skip` and the saved `td_num`.
  `skip == true && td_num == 0` clears the flag, emits the exact
  “All tds on the ep_ring skipped…” debug string, and goes to cleanup;
  otherwise it continues. This matches source 2489–2495.
- The next branch passes the xHCI object, endpoint-ring dequeue segment and
  dequeue pointer, first TD's `last_trb`, event TRB DMA address, and `false` to
  `trb_in_td()` at `0xffffff8008cbdfa8`. It decrements `td_num` only when
  `ep->skip` is set. This matches source 2497–2505.
- If `trb_in_td()` returns NULL and completion code is 26 or 27, factory code
  returns to cleanup; other NULL results continue into the separately open
  `!ep_seg` handling at source 2519 onward. This matches source 2506–2517.

## Finding and limits

These TD-list empty/skip and force-stopped-event branches match active source
at the checked scope. No source discrepancy or patch. This does not close
`trb_in_td()`'s internal range arithmetic, other `!ep_seg` outcomes, skipped
isochronous TD recovery, normal TRB/TD processing, URB completion, or runtime
event occurrence. Checklist row 66 remains Partial.
