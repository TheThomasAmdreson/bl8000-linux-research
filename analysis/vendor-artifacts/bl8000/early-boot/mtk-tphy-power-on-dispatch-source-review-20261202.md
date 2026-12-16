# T-PHY `mtk_phy_power_on()` dispatch and USB3 path

## Evidence and exact span

- Factory `vendor-4.19.Image` SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Image base: `0xffffff8008080000`; KALLSYMS offset `0x606a1c` (VA
  `0xffffff8008686a1c`).
- The complete power-on body is in
  `mtk-tphy-init-power.s`; it is bounded by the KALLSYMS `mtk_phy_power_off`
  entry at offset `0x60709c`.
- Candidate: `drivers/phy/mediatek/phy-mtk-tphy.c::mtk_phy_power_on()`.

## Input objects and type dispatch

At entry, the Image obtains the PHY instance from the `phy` object at
`phy+0xb8` and the parent T-PHY driver's data pointer from the parent device
at `parent+0xb8`. The type byte is read at `instance+0x3c`. Branches are:

| Type byte | Image branch | Candidate operation |
|---:|---|---|
| 2 | `0x606e40` | PCIe reset-on sequence; no USB3 log; shared return |
| 3 | `0x606a5c` | USB2 power-on, slew calibration, then USB2 property application |
| 4 | `0x606ea8` | USB3 reset-on sequence, info log, optional PHYD field update |
| Other | `0x607058` | No operation; shared zero return |

The USB3 path reuses the same two reset masks as PCIe but has a separate
compiled path. It clears bits 31/29 in chip register `instance+0x18+0x0c`,
then bits 25:24 in `instance+0x18+0x10`. It then calls the `_dev_info`
implementation at Image offset `0x7fe1d8` with `x0=parent device`,
`x1="%s(%d)\n"`, `x2="u3_phy_instance_power_on"`, and `x3=instance index`
(`0x606f20..0x606f24`). Next it reads `instance+0x5c`; zero
branches to the common return, while nonzero reads PHYD at `instance+0x20`,
register `+0xdc`, and replaces bits 26:24 with the low three bits of
`instance+0x5c` (`0x606f28..0x606f64`). This matches the candidate's shared
`u3_phy_instance_power_on()` helper plus USB3-only log/conditional field
handling. Prior property/xlate analysis shows the audited normal USB3 setup
does not populate `+0x5c`; the register update therefore remains present but
is not shown to execute for the normal type-4 construction path.

All dispatch arms converge on the same epilogue at `0x607058..0x607070`,
which returns integer zero. The candidate likewise returns zero after all
recognized types and for the default type branch. This closes the previously
open generic-PHY power-on callback return/dispatch contract for the bounded
Image body, in addition to the register-level USB2/USB3/PCIe sequences already
recorded in `mtk-tphy-power-on-off-analysis-20261201.md`.

## Limits

The Image proves the callback's static branches and effects, not which PHY
instance took which branch in attempt #103. It does not close T-PHY probe,
resource/defer behavior, role-mode sequencing, or whole-driver instruction
parity. No build, test, boot, flash, or device operation was performed.
