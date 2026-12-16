# T-PHY `mtk_phy_exit()` cleanup callback

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `mtk_phy_exit`: Image offset `0x606944` (VA `0xffffff8008686944`), bounded
  by `mtk_phy_power_on` at `0x606a1c`.
- Raw instructions: `mtk-tphy-init-power.s`.
- Candidate: `drivers/phy/mediatek/phy-mtk-tphy.c::mtk_phy_exit()` and
  `u2_phy_instance_exit()`.

## Recovered behavior and source comparison

Entry resolves the PHY instance from `phy` driver data (`instance+0xb8`) and
the T-PHY controller data through `phy->dev.parent` (`parent+0xb8`), then reads
the instance type at `+0x3c`.

- For type 3 (USB2), the Image tests the instance index at `+0x38` and the
  controller `avoid_rx_sen_degradation` byte at `tphy->pdata+0x18`. Only when
  both are nonzero does it clear DCR0 bit 24 and DTM0 bits 18 and 3. It then
  removes the instance proc directory at `instance+0x68`.
- For type 4 (USB3), it removes the same per-instance proc directory. Other
  types do not call `proc_remove` in this callback.
- For all types, it disables and unprepares `instance->ref_clk`, then
  `tphy->u3phya_ref`, and returns zero. The Image expands each
  `clk_disable_unprepare()` to `clk_disable()` followed by `clk_unprepare()`;
  KALLSYMS resolves the two callees at Image offsets `0x630fb0` and `0x630dc0`.

This matches the active source ordering: USB2-only conditional PHY cleanup,
USB2/USB3 per-instance proc removal, then both clock releases and success.
The `proc_remove` call at `0x6069cc` resolves exactly to Image offset
`0x425788`; the second USB3 call is the same target at `0x6069e0`. The
generic-PHY core's separate `phy_exit()` count gate and PM put remain described
in `generic-phy-core-callback-review-20261201.md`.

## Limits

This closes the bounded T-PHY exit callback's branch/effect sequence. It does
not prove that a particular `phy_exit()` occurred in #103 or close the full
T-PHY probe/resource dependency tree. No build, test, boot, flash, or device
operation was performed.
