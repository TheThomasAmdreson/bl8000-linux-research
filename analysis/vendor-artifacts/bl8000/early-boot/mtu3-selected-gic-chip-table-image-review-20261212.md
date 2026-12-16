# MTU3 selected GIC chip table and startup callback — 2026-12-12

## Artifact identity and selected objects

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The selected alloc body at VA `0xffffff80080ba9a8` materializes the two chip
addresses by ADRP+ADD:

- `0xffffff8009d85560` → `gic_chip` (KALLSYMS)
- `0xffffff8009d85670` → `gic_eoimode1_chip` (KALLSYMS)

The static-key branch chooses the second object when
`supports_deactivate_key` is true and the first otherwise. This does not
establish the runtime key value. Both 0x110-byte objects were extracted from
the hashed Image to `gic-selected-chip-table-bytes-20261212.hex`.

## Field and callback check

Interpreting the raw words against active `include/linux/irq.h::struct irq_chip`
and the initializers in `drivers/irqchip/irq-gic-v3.c` gives the same layout:

- Both objects have null `irq_startup` and `irq_enable` slots, a non-null
  `irq_unmask`, and the same set-type, affinity, state-get/state-set callbacks
  and flags (`0x15`).
- The normal object has `gic_mask_irq` and `gic_eoi_irq`; EOImode1 has
  `gic_eoimode1_mask_irq`, `gic_eoimode1_eoi_irq`, and the additional
  `gic_irq_set_vcpu_affinity` slot.
- In the normal object, its `irq_unmask` CFI branch at
  `0xffffff8009265630` targets `gic_unmask_irq` at
  `0xffffff80080baec4`. The EOImode1 object uses the same unmask thunk.
  This matches the active source initializers.

The already reviewed generic `irq_startup()` fallback (`mtu3-irq-startup-image-source-review-20261212.md`)
uses chip enable if present and otherwise chip unmask. Since these two chip
objects have neither startup nor enable callback, the static callback route
continues to `gic_unmask_irq`. This closes the table selection and callback
binding, not execution on a particular boot.

## Limits and next step

The body at `gic_unmask_irq` VA `0xffffff80080baec4` and its distributor /
redistributor write-pending helper behavior have not yet been compared to the
active source. The raw body includes both the `<32` redistributor and SPI
distributor branches; MTU3's FDT specifier translates to SPI INTID 160, but
runtime register mapping and wait completion are not asserted. Next compare
the selected Image body and the `gic_poke_irq`/RWP path to active source.
No source discrepancy is established by this table check; no source patch,
build, test, config generation, device operation, boot, or flash occurred.
