# MTU3 IRQ descriptor setup — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Image function: `0xffffff80082aeff0..0xffffff80082af86b`, called by
`request_threaded_irq()` at `0xffffff80082afee8`; this is the static IRQ
descriptor setup edge corresponding to active `__setup_irq()` in
`kernel/irq/manage.c`.  
Active source SHA-256: `120c215b9e715ce87c10c290881a9ce9a104a0449cc3b35e99d888b92547b703`.

## Evidence facets

The saved address census had isolated accesses but no function-level
pseudocode/raw listing or incoming-reference export. A bounded read-only,
no-analysis query against the saved Ghidra 12.2 project exported:

- `irq-setup-image-export-20261212.txt` — function pseudocode and raw
  instructions, including the two Ghidra body ranges;
- `irq-setup-xrefs-20261212.txt` — five incoming references, including the
  direct `request_threaded_irq()` call.

Export SHA-256: instructions/pseudocode
`9563c6f39d255aeef020461c8ac54f17673fdbb19cf6202efba4e9af2765ffec`;
xrefs `5848c1b1a9de62a7e5d0d077ea1f5562440dc112b9cfda566ebc63900a8f69ad`.

No Image import or reanalysis was performed. The active source's corresponding
function is `__setup_irq()` at `kernel/irq/manage.c:1250–1624`.

## Compared control flow

At bounded control-flow scope, the Image and active 4.19 source agree on the
following stages:

1. Reject a null descriptor with `-EINVAL`, a descriptor using `no_irq_chip`
   with `-ENOSYS`, and failure to acquire the chip owner's module reference
   with `-ENODEV`; record the IRQ in the action.
2. If the caller supplied no trigger bits, inherit the descriptor's current
   trigger type. For the MTU3 call, flags are zero, so the Image does not call
   the trigger-programming branch; it preserves the descriptor type already
   supplied by earlier IRQ-domain setup.
3. Check nested-thread constraints, apply forced-threading policy when the
   descriptor requests it, start a thread only if the action has a thread
   handler, and apply the chip's oneshot-safe adjustment.
4. Take the descriptor request mutex and chip bus lock, request chip resources
   for the first action, then enter the descriptor lock and distinguish a
   fresh action from shared-action compatibility checks.
5. On the non-shared first-action path, initialize the thread wait queue,
   activate the IRQ, clear stale state, apply action flags, and start/unmask
   according to descriptor auto-enable state. It then installs the action,
   updates IRQ PM/action bookkeeping and handler registration, releases locks,
   and returns zero.
6. On failures, release the descriptor/chip locks and any first-action
   resources, tear down any started handler threads, drop the module reference,
   and return the error. This corresponds to the active source's
   `out_unlock`/`out_bus_unlock`/`out_thread`/`out_mput` paths.

For MTU3, the upstream `request_threaded_irq()` call provides
`mtu3_irq` as a non-NULL primary handler, no thread handler, flags zero, and
the `mtu` cookie. It is not a shared request. With a fresh requestable
descriptor, the normal static control path therefore skips trigger setting and
sharing checks and proceeds through resource request, activation/startup and
action installation. If the action is already occupied or a descriptor/chip
prerequisite fails, the Image has corresponding error paths.

## Scope limits

This compares the IRQ setup control-flow and source semantics; it does not
prove which runtime descriptor flags/chip callbacks were present, whether the
IRQ resource callback or activation succeeded, which Linux virq was allocated,
or whether the device delivered an interrupt. The captured factory DT's
GICv3 tuple describes hardware INTID 160, not a Linux virq. No source edit,
build, test, config generation, device operation, boot, or flash was done.
