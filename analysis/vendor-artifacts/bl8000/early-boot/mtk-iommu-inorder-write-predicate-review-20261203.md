# MTK IOMMU in-order-write predicate review (2026-12-03)

## Factory Image evidence

- Artifact SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Enclosing function: `mtk_iommu_probe`, entry
  `0xffffff8008739d24`, ABI `x0 = struct platform_device *pdev`
- Inlined hardware-init sequence: `0xffffff800873a590..0xffffff800873a5e0`
- Full listing: `mtk-iommu-probe-stock-disassembly-20261203.s`, SHA-256
  `f905a7f299cbf8e1c81eec759eba57df8403852438a5bb77670c7bffa83bc5bb`

At `0xffffff800873a594`, the Image loads `data->m4uid` (`data + 0x318`),
compares it with zero and forms a boolean. It inserts that boolean into bits 1
and 17 of the register at `data->base + 0x48` for the two MMU lanes. The loop
and register effects are Image-observed; “in-order write enable” is the
candidate source's semantic label for this field.

## Source include-chain correction

The first review incorrectly concluded that `APU_IOMMU_INDEX` was undefined
because it searched the selected platform header without following its
includes. The active provider includes `mach/mt_iommu.h`, which includes
`<dt-bindings/memory/mt6877-larb-port.h>`; that header defines
`APU_IOMMU_INDEX` as `1`. Both the active MT6853 platform header and the MT6877
comparison header reach that binding header.

The existing source condition in
`drivers/iommu/mtk_iommu_v2.c::mtk_iommu_hw_init()` is:

```c
if (m4u_id < APU_IOMMU_INDEX)
	wr_en = 0;
else
	wr_en = F_MMU_MISC_CTRL_IN_ORDER_WR_EN(i);
```

For the factory probe's accepted controller IDs `0` and `1`, with
`APU_IOMMU_INDEX == 1`, this is equivalent to the Image's `m4uid != 0`
predicate. The brief replacement with a ternary was therefore unnecessary
and has been reverted; there is no source correction to claim here. The ID
range comes from the Image probe bound (`id < 2`) and the source's
`MTK_IOMMU_M4U_COUNT` configuration.

## Remaining bounds

This resolves only the apparent discrepancy in this predicate. It does not
close the full hardware-init sequence, macro expansion under every target
configuration, or MTK IOMMU provider parity. No build, test, boot, or flash
was run.
