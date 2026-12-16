# T-PHY `mtk_phy_power_off()` dispatch review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `mtk_phy_power_off`: Image offset `0x60709c` (VA
  `0xffffff800868709c`), bounded by `mtk_phy_set_mode` at `0x607410`.
- Listing: `mtk-tphy-power-off.s`; candidate:
  `drivers/phy/mediatek/phy-mtk-tphy.c::mtk_phy_power_off()`.

## ABI, branch map, and effects

The Image reads the instance from `phy+0xb8`, the T-PHY device data from
`phy->dev.parent+0xb8`, and type from `instance+0x3c`, matching inline
`phy_get_drvdata()` and `dev_get_drvdata(phy->dev.parent)` in the candidate.

| Type | Image branch | Candidate / observed result |
|---:|---|---|
| 2 (PCIe) | `0x607310..0x607374` | Sets reset bits 31/29 at chip `+0x0c`, bits 25:24 at chip `+0x10`; no log |
| 3 (USB2) | `0x6070d8..0x60730c` | Runs USB2 shutdown register sequence and conditional RX workaround cleanup; logs USB2 power-off function/index |
| 4 (USB3) | `0x607378..0x6073f4` | Sets the same reset bits and logs USB3 power-off function/index |
| Other | `0x6073f8..0x60740c` | No operation; returns 0 |

Both USB2 and USB3 use `_dev_info` at offset `0x7fe1d8`, with `x0=parent
device`, `x1="%s(%d)\n"`, their matching function-name string in `x2`, and the
instance index in `x3`. The C wrapper has the same type-specific log placement:
the USB2 helper logs within its sequence; the outer USB3 branch logs after the
reset helper; PCIe is silent. Every branch converges on a zero return. This
matches `mtk_phy_power_off()` and the previously recorded USB2/USB3 register
sequence map.

This closes the generic power-off type dispatch, logging, and return contract
for this Image span. It does not close full-driver parity, T-PHY probe/resource
dependencies, or identify which branch #103 used. No build, test, boot, flash,
or device operation was performed.
