# MTK T-PHY `mtk_phy_set_mode` Image/source review — 2026-12-05

## Scope and evidence

Compared the active reconstruction callback and its two USB2 helpers in
`sources/linux-4.19.191-stock-reconstruction/drivers/phy/mediatek/phy-mtk-tphy.c`
with factory Image listing `mtk-tphy-mode-callbacks.s` (factory Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`, bounded
listing SHA-256
`9895b207ec3448d8361228805bbce78ad4a902537ab2792e4b92b46a511bc987`). Also
checked the complete `u2_phy_props_set` listing
`mtk-tphy-u2-props-set-full.s` (SHA-256
`f74721f42141cce3075be3fdbf44246b8dbd4bad1773a96f5af6f40acfa42949`). This
is a static Image-to-source review, not compiler or runtime equivalence.

## Callback control flow

- Image `0x607420..0x60742c` checks instance type 3 (USB2); other types reach
  the common zero return at `0x607b00..0x607b10`. Active source uses
  `PHY_TYPE_USB2` and likewise returns 0 for other types.
- For nonzero `submode`, Image logs `"%s submode(%d)"` with helper name
  `u2_phy_instance_set_mode_ext` before validating the 1–6 range. Active source
  has the matching `dev_info()` followed by the helper. The Image jump table
  at `0x19d1134`, dispatched from `0x607468`, yields the six direct RMW cases
  tabulated in `phy-mode-api-analysis-20261201.md`; source helper cases have
  matching register/bit effects. Values outside 1–6 still log and return 0
  without a register update.
- With `submode == 0`, Image bounds `mode` to 0–12 at `0x6074bc..0x6074dc`
  and dispatches through the table at `0x19d1140`. Source covers INVALID,
  HOST, DEVICE, OTG, and UART; other in-range speed modes and out-of-range
  values perform no mode write and return 0, as does the Image.

## HOST and DEVICE paths

For HOST (mode 1), Image loads properties into instance offsets `+0x40`,
`+0x44`, `+0x48`, `+0x4c`, `+0x50`, `+0x58`, `+0x54`, `+0x5c`, `+0x60`
in that order (`0x6076d8..0x60774c`), calls the common property helper, then
commits U2PHYDTM1. Active source issues the corresponding reads in the same
order, then calls `u2_phy_props_set()` and the mode helper. The common helper
Image body at `0x607b58..0x607d54` confirms the zero-gated register updates
and order recorded in the complete-properties closure note.

For DEVICE (mode 6), Image loads the five generic `eye-*` properties to
`+0x40..+0x50` in order, then calls the same property helper before committing
U2PHYDTM1 (`0x607750..0x607838`). Active source matches. The final DTM1 values
are HOST `(old & ~BIT(1)) | BIT(9)` and DEVICE `old | BIT(9) | BIT(1)`;
the declared masks are `P2C_RG_IDDIG=BIT(1)` and
`P2C_FORCE_IDDIG=BIT(9)`, matching Image `0x6076d8..0x607878` and
`0x607750..0x607878` respectively.

## INVALID, OTG, and UART register sequences

- INVALID (mode 0): Image computes `(old_DTM1 & 0xffffffc1) | 0x211` and
  stores to `com+0x6c` (`0x6074fc..0x607508`, store at `0x607878`). Source
  uses the same mask/value and register.
- OTG (mode 11): Image clears DTM1 bits 9 and 1, then clears DTM0 with mask
  `0x3bffffff`, and commits DTM1 (`0x60783c..0x607888`). Source applies the
  same masks and ordering: it reads DTM1 before the switch, writes DTM0 in the
  OTG case, then writes DTM1 at the common switch tail.
- UART (mode 12): Image operation order is ACR6 `com+0x18` clear bit 23;
  DTM0 `com+0x68` set bit 3; set bit 18; replace bits 31:30 with value 1;
  clear bit 29; set bits 28, 27, 26, 18, 17, and 16; ACR4 `com+0x20` set
  bit 17; then DTM0 clear bits 7:6 (`0x60788c..0x607afc`). Active source
  preserves this order and masks, using explicit stock bit labels where no
  device-specific symbolic name was established.

## Finding and remaining boundary

No semantic or register-order discrepancy was found in the reviewed
`mtk_phy_set_mode` USB2 callback, its mode helper, submode helper, or the
common U2 property helper. No source change was needed in this pass. This
closes this callback slice at the Image/source semantic level only; it does
not establish compiler parity, full MTK T-PHY probe/init/config parity, USB
resource/initcall closure, exact #103 handoff DT/runtime behavior, or the
overall stock boot audit. No build, test, device operation, boot, reboot, or
flash was performed.
