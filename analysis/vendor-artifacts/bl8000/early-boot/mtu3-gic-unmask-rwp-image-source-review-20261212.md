# MTU3 GIC unmask and distributor RWP path — 2026-12-12

## Artifact identity and selected entry

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The selected chip-table callback is the CFI branch at
`0xffffff8009265630`, targeting ordinary `gic_unmask_irq` at
`0xffffff80080baec4`. The normal and EOImode1 chip tables share this callback.
Raw bounded bodies for the callback and its wait helpers are in
`gic-unmask-rwp-stock-disassembly-20261212.s`.

## Checked MTU3 SPI path

The active `irq-gic-v3.c` source has `gic_unmask_irq(d)` call
`gic_poke_irq(d, GICD_ISENABLER)`. The Image body implements that operation
inline. It reads `irq_data.hwirq`, constructs `1 << (hwirq % 32)`, and selects
redistributor state for `hwirq < 32`; otherwise it selects the distributor
base and distributor RWP callback. For the FDT-derived SPI INTID 160, the
checked branch is the latter: `160 >> 3 = 20`, masked register offset `20`,
plus `GICD_ISENABLER` offset `0x100`, giving distributor-relative write
offset `0x114`; the written bit is bit 0. This is equivalent to the active
source's `base + offset + (hwirq / 32) * 4` calculation.

After the MMIO write, the selected CFI wait thunk at
`0xffffff8009269c5c` branches to `gic_dist_wait_for_rwp` at
`0xffffff80080ba930`. The wrapper loads `gic_data.dist_base` and follows the
same RWP wait loop as active `gic_dist_wait_for_rwp()` /
`gic_do_wait_for_rwp()`: test GICD_CTLR.RWP, bounded one-million iteration
count, `cpu_relax()`/`udelay(1)`, and rate-limited timeout diagnostic. Image
helper `gic_do_wait_for_rwp` starts at `0xffffff80080ba8bc`. These bounded
branches and operations match active source; no discrepancy or source patch
was found.

## Limits

The report establishes selected static callback and compiled control flow,
not the runtime static-key value, actual IRQ descriptor, mapped MMIO address,
successful write, wait completion, or delivered MTU3 interrupt. The
redistributor branch is present in the function but is not the FDT SPI 160
branch. The exact final LK FDT and #103 runtime are not used. Static only; no
build, test, config generation, device access, boot, or flash occurred.

Next: return to the boot-critical checklist's remaining open source-closure
item rather than expanding into unrelated GIC runtime state.
