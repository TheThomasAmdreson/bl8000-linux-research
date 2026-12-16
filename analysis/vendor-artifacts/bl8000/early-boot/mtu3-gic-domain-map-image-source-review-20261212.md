# MTU3 factory GIC domain allocation and chip-data path — 2026-12-12

## Scope and artifact identity

Static comparison of the factory IRQ-domain path for the BL8000 MTU3 SPI. The
factory Image SHA-256 is
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
VA mapping used by the retained raw Image import is
`VA = 0xffffff8008080000 + file_offset`.

The earlier conclusion in this report's predecessor was wrong: it followed a
same-named CFI clone at `0xffffff800867deb0` rather than the ordinary symbol
selected by the active GICv3 ops table. The selected table at
`0xffffff80099d5600` has a CFI thunk whose branch target is
`gic_irq_domain_alloc` at `0xffffff80080ba9a8` (Image offset `0x3a9a8`).
KALLSYMS confirms that symbol and its boundary at `gic_irq_domain_free`,
`0xffffff80080babd4`. The saved Ghidra export requested the right address but
returned `name=null, body=null`; therefore the function body below was
disassembled directly from the hashed Image bytes, not inferred from that
empty export. Raw bounded listing: `gic-selected-domain-alloc-stock-20261212.s`.

Other retained evidence: `gic-v3-base-and-hierarchy-table-image-export-20261212.txt`,
`gic-kallsyms-focused-20261212.txt`, `irq-domain-set-info-image-export-20261212.txt`,
and `mtu3-of-irq-domain-selection-image-export-20261212.txt`. The Ghidra
`irq_domain_set_info` body at `0xffffff80082b6ca4` stores arg4 at
`irq_data+0x18` (`chip`) and arg5 at `irq_data+0x30` (`chip_data`).

## Selected Image path and checked branch

1. The GICv3 `gic_init_bases` at `0xffffff8009c22d40` passes ops table
   `0xffffff80099d5600` and the `gic_data` state pointer as domain `host_data`.
   The table's alloc CFI thunk resolves to the ordinary alloc body at
   `0xffffff80080ba9a8`. The separate `0xffffff800867...` functions are
   clones and are not the callback selected by this table.
2. At `0x80ba9f4`, alloc calls `gic_irq_domain_translate` at `0x80bac3c`;
   it then iterates the requested IRQ count. For the authenticated MTU3 FDT
   tuple `<0 0x80 4>`, translation gives SPI hardware INTID 160 and type 4.
3. The checked SPI branch is the path from `0x80baac4` through
   `0x80baaf4`: 160 is `>=32`, below the Image's `gic_data.irq_nr`, and below
   the distributor-derived `GIC_ID_NR`. The runtime values of those bounds
   are not asserted here. A static-key test selects one of the two GIC chip
   objects; the chosen pointer is passed as arg4 to
   `irq_domain_set_info` at `0x82b6ca4`. Arg5 is loaded from
   `[domain+0x20]`, i.e. `domain->host_data`. The handler argument is the
   CFI entry for `handle_fasteoi_irq`. The SPI tail sets probe and
   single-target state.
4. The active reconstruction in
   `sources/linux-4.19.191-stock-reconstruction/drivers/irqchip/irq-gic-v3.c`
   has the same semantic structure in `gic_irq_domain_map()` (chip selection
   by `supports_deactivate_key`, SPI bounds, `irq_domain_set_info(chip,
   d->host_data, handle_fasteoi_irq, ...)`, then probe and single-target
   state) and `gic_irq_domain_alloc()` (translate, iterate/map). The helper
   field stores also agree. **No Image/source discrepancy is established on
   this edge; no source patch is warranted.**

## Evidence limits and corrected disposition

The inspected body is the raw instruction range from KALLSYMS entry through
the next symbol, with the selected call targets cross-checked against the
retained Image exports. Branch selection for SPI INTID 160 follows the FDT
specifier and compiled comparisons; actual runtime static-key value, IRQ
allocation success, virq, descriptor contents, and interrupt delivery are
not known. The other GIC clone at `0xffffff800867deb0` remains useful as a
separate compiled copy, but cannot be substituted for the selected callback.
No pstore or #103 runtime observation was used. No source was changed; no
build, test, config generation, device access, boot, or flash occurred.

Next: continue from the MTU3 `platform_get_irq()`/domain mapping route only
where static evidence is still missing, then select the next boot-critical
source edge. The GIC chip-vs-host-data conflict is closed as a false alarm.
