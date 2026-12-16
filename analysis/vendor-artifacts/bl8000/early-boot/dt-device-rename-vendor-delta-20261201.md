# DT device rename in the stock MTU3 and T-PHY probes

## Finding

The exact factory Image performs an extra device rename in both MediaTek probe
functions. The reconstructed 4.19.191 sources had omitted it.

| Probe | Image callsite | `x0` | `x1` | Error path |
|---|---:|---|---|---|
| `mtu3_probe` | `0xc22cc8` | `&pdev->dev` (`pdev + 0x10`) | `((struct device_node *)pdev[0x308])->name` (`node->name`, first pointer in node) | On nonzero return, call `_dev_info` with Image string `failed to rename`; continue probe |
| `mtk_tphy_probe` | `0x605854` | `&pdev->dev` (`pdev + 0x10`) | `np->name` (`np` loaded from `pdev + 0x308`) | Same `_dev_info` message and nonfatal continuation |

Both sites call the same Image target, raw offset `0x8018f4`. Exact factory
KALLSYMS resolves VA `0xffffff80088818f4` to `device_rename`; the next symbol
is `device_move` at `0xffffff80088819f8`. Both success branches skip logging,
and both failure branches pass the same `failed to rename` string to the device
info logger `_dev_info` at `0x7fe1d8` (exact factory KALLSYMS VA
`0xffffff800887e1d8`).

The failure is explicitly nonfatal: execution resumes in the probe after the
log call. The reconstructed code therefore logs but does not return `retval`.
After the call/log, both probes load the new kobject name from `pdev + 0x20`
and store it into the first pointer of `struct platform_device` (`pdev->name`):
MTU3 `0xc22ce0..0xc22cf0`, T-PHY `0x60586c..0x60587c`. This preserves the
renamed name pointer because `device_rename` replaces the kobject name.

## Source reconstruction applied

- `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_plat.c`:
  rename after the 32-bit DMA mask succeeds and before `platform_set_drvdata`.
- `sources/linux-4.19.191-stock-reconstruction/drivers/phy/mediatek/phy-mtk-tphy.c`:
  rename after the zeroed PHY pointer array allocation and before assigning
  `tphy->dev` / setting driver data. Both source paths log with `dev_info()`
  only on rename failure, then set `pdev->name = pdev->dev.kobj.name`.

The T-PHY ordering is directly visible at `0x605780..0x605888`. In MTU3 the
rename at `0xc22cc0..0xc22cdc` precedes setup of the `ssusb` object and resource
acquisition beginning at `0xc22cf8`; its position after DMA validation follows
the source-level probe ordering and should be rechecked against the complete
call/field map before treating source-to-Image parity as closed.

## Remaining verification

1. Finish the full `mtu3_probe` CFG and field mapping to prove the exact source
   ordering around DMA setup, rename, driver data, and `ssusb->dev` assignment.
2. Continue the wider boot audit; this local finding does not complete it.

No kernel was built and no device operation or flashing was performed.
