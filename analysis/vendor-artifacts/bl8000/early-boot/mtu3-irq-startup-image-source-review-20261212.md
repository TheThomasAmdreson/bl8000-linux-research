# IRQ startup Image/source review — 2026-12-12

## Identity and evidence

- Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Image entry: `irq_startup`, VA `0xffffff80082b1ae4` (Ghidra labels it `FUN_ffffff80082b1ae4`)
- Retained export: `irq-startup-image-export-20261212.txt`
  - SHA-256 `d7cb58ef695a4a2d2fc9d0684480a2d16e5cf0dce84d1c671a8b668b42bd4d10`
  - Includes pseudocode and raw instructions; function body has several short discontiguous ranges, all included.
- Incoming references: `irq-startup-xrefs-20261212.txt`
  - SHA-256 `4b91f77db29f3f50a955778f4274c56bc32a76d7c475ebcf4cf015ee7c5ddf10`
  - 8 references: calls from `__setup_irq` at `0xffffff80082af56c` and `0xffffff80082af5dc` are the two request-setup startup paths; other call sites and one data reference are retained in the xref file.
- Active source: `sources/linux-4.19.191-stock-reconstruction/kernel/irq/chip.c`
  - SHA-256 `c50dc95adf17fec28085e8b7e6c10cd69e2bf925a877f5cebd59374f8bb98ae6`

The existing read-only Ghidra project was queried for this function's missing body and xrefs. No Image re-import or analysis was performed.

## Checked Image control flow and source mapping

The Image function's three inputs map to `irq_startup(desc, resend, force)`. It first resets `desc->depth`, then follows these statically checked cases against active `kernel/irq/chip.c::irq_startup()` and its adjacent `__irq_startup_managed()` / `__irq_startup()` helpers:

1. **Already started:** call the enable helper and proceed to optional resend. This corresponds to `if (irqd_is_started(d)) irq_enable(desc)`.
2. **Not managed / normal startup:** the Image asserts the activated state, calls the chip `irq_startup` callback if present (otherwise the enable helper), clears disabled/masked state after callback startup, marks started, and performs the normal affinity setup. This maps to `__irq_startup_managed() == IRQ_STARTUP_NORMAL`, `__irq_startup(desc)`, then `irq_setup_affinity(desc)`.
3. **Managed affinity startup:** clear managed-shutdown state, compare the affinity mask with online CPUs, and either mark managed shutdown and return success when there is no eligible CPU, or continue through affinity setup and chip startup. The forced/no-online-CPU path reaches the Image's warning trap. This maps to the managed branch and `IRQ_STARTUP_ABORT`/`IRQ_STARTUP_MANAGED` handling in `__irq_startup_managed()` and `irq_startup()`.
4. **Resend:** when the `resend` argument is true, call the resend helper after the non-abort path, matching `if (resend) check_irq_resend(desc)`.

The source contains the equivalent helper boundaries and ordering. The two `__setup_irq()` call sites pass `(desc, 1, 0)` and `(desc, 1, 1)`; the second is the managed-affinity route. This report does not infer which one a real MTU3 IRQ descriptor takes. Factory config capture says SMP and forced-threading are enabled, but that does not establish a runtime descriptor's managed affinity or startup branch.

## Finding and limits

No confirmed source discrepancy was found; no kernel source edit is warranted. The bounded `irq_startup()` control-flow slice is closed against the active source. This does not establish the runtime IRQ descriptor state, selected CPU affinity branch, GIC callback identity/success, Linux virq, or successful MTU3 interrupt delivery. Those require the descriptor/chip/domain state or the concrete callback path; they are separate edges.

Factory KALLSYMS inventory `diagnostics/vendor-cpu-start-clock-symbols-20261126.txt` is tied to the same Image SHA and names `gic_chip`, `gic_eoimode1_chip`, `gic_unmask_irq`, and `gic_irq_domain_map` (some entries are CFI/COMDAT aliases). This establishes candidate Image symbols, not that MTU3's INTID 160 descriptor points to a particular chip object or which chip variant is selected. The active `drivers/irqchip/irq-gic-v3.c` has `gic_chip`/`gic_eoimode1_chip` initializers without an `.irq_startup` callback, so the GIC enable path is likely reached through generic enable/unmask fallback; that remains a source-side hypothesis until exact Image table bytes/references or a factory Image export confirms the callback fields.

Next static edge: recover the factory Image's `gic_irq_domain_map` and chip table evidence from the saved read-only Ghidra project, then compare SPI INTID 160 mapping and callback fields with active GIC source. If that project cannot resolve the mapped factory symbols, record the missing mapped body/table bytes and stop short of claiming a callback. Do not infer it from FDT tuple or generic IRQ source alone.
