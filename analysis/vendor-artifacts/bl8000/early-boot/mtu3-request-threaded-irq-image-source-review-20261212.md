# MTU3 `request_threaded_irq()` core request — Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Function VA: `0xffffff80082afde4` (Image offset `0x22fde4`), body end
`0xffffff80082aff54`; KALLSYMS identity `request_threaded_irq` is independently
cross-referenced by retained call-target evidence.  
Active source: `kernel/irq/manage.c`, `request_threaded_irq()` lines 1876 ff.
Source SHA-256: `120c215b9e715ce87c10c290881a9ce9a104a0449cc3b35e99d888b92547b703`.

## Evidence availability and export

The immediately preceding managed wrapper at `0xffffff80082b4760` had already
been exported. There was no retained raw listing, pseudocode or indexed xref
record for its direct callee. A focused read-only/no-analysis query against the
saved Ghidra 12.2 project exported all three missing facets:

- `request-threaded-irq-image-export-20261212.txt`
- `request-threaded-irq-xrefs-20261212.txt`

Ghidra reports 69 incoming references to this exact entry. The MTU3 call is
at `0xffffff8008ca6cc4` inside `ssusb_gadget_init`; this is the same caller
whose seven-argument forwarding was checked in
`mtu3-managed-irq-request-image-source-review-20261212.md`. No Image import or
reanalysis was performed.

## Checked Image branches against active source

The Image branch order and corresponding source checks are:

1. `irq == IRQ_NOTCONNECTED` returns `-ENOTCONN`.
2. Invalid flag combinations return `-EINVAL`: all required bits in the
   `0x44000` validation mask, `IRQF_COND_SUSPEND` without `IRQF_SHARED`, and
   `IRQF_NO_SUSPEND` together with `IRQF_COND_SUSPEND`. These correspond to
   the active source's three boolean validation clauses.
3. Missing `irq_desc`, a descriptor marked no-request, or a
   per-CPU-devid descriptor returns `-EINVAL`; the latter uses the Image's
   warning path before rejection, matching source `WARN_ON(...)` semantics.
4. A NULL primary handler and NULL thread handler returns `-EINVAL`; a NULL
   primary with a non-NULL thread handler is replaced by the default primary
   handler.
5. It zero-allocates an `irqaction` of `0x80` bytes with `GFP_KERNEL`, stores
   handler, `dev_id`, thread function, flags and name at fields matching the
   active `struct irqaction` layout in `include/linux/interrupt.h`.
6. It calls `irq_chip_pm_get()`. A negative result frees the action and
   returns the error. It then calls `__setup_irq()`; on error it balances the
   PM reference and frees `secondary` and the action, while success returns
   zero. This matches the active `manage.c` control flow.

The factory MTU3 call supplies a non-NULL `mtu3_irq` handler, NULL thread,
`flags=0`, non-NULL device name and non-NULL `dev_id=mtu`; therefore the
Image's handler-default and invalid-flag paths are not selected for this call.
After the separate GIC/domain lookup, MTU3's `request_threaded_irq()` can
still fail if no descriptor exists, the descriptor is not requestable,
allocation fails, PM acquisition fails, or `__setup_irq()` fails. No such
runtime outcome is inferred.

## Scope limits

This closes `request_threaded_irq()`'s validation, action allocation, PM
acquisition and dispatch/error cleanup against the active source at bounded
source-semantic scope. At the time this note was first written,
`__setup_irq()` internals remained unreviewed. That gap is now addressed at
bounded scope in `mtu3-irq-setup-image-source-review-20261212.md`: descriptor
admission, default trigger inheritance, non-shared initial-action setup,
activation/startup, installation and the main cleanup branches match active
source. Runtime descriptor/chip state, Linux virq allocation and successful
MTU3 IRQ request remain unknown. No source edit, build, test, config generation,
device operation, boot or flash was performed.
