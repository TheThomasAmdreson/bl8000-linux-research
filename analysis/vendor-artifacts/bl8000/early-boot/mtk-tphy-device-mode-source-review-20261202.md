# MTK T-PHY USB DEVICE mode source review

Factory artifact: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Bounded disassembly: `mtk-tphy-mode-callbacks.s`  
Image callback: `mtk_phy_set_mode`, offset `0x607410` (VA `0xffffff8008687410`).

## Callback ABI and dispatch

The callback receives `(struct phy *phy, enum phy_mode mode, int submode)` in `x0`, `w1`, and `w2`. It loads the instance pointer from `phy+0xb8`, then the instance type byte at `instance+0x3c`. Types other than 3 (USB2) branch to the common zero return without mode-specific property reads or register writes. For USB2, nonzero `submode` takes the separate submode jump table. The role-switch caller uses submode zero for both DEVICE and HOST (see `phy-mode-api-analysis-20261201.md`).

## DEVICE branch (`mode == 6`, `submode == 0`)

At `0x607750..0x607838`, stock code:

1. Reads five device properties using `device_property_read_u32(dev, property, &instance_field)`. The property strings are `mediatek,eye-src`, `mediatek,eye-vrt`, `mediatek,eye-term`, `mediatek,eye-rev6`, and `mediatek,eye-disc`; destination fields are instance offsets `+0x40`, `+0x44`, `+0x48`, `+0x4c`, and `+0x50`.
2. The callback's `dev` is `&phy->dev` (`phy+0`); the parent controller data is loaded from `phy->dev.parent+0xb8`.
3. Calls the common U2 property applier (`u2_phy_props_set`) with the controller and instance. Its register effects are mapped in `phy-mode-api-analysis-20261201.md`.
4. Calls the U2 mode helper with `PHY_MODE_USB_DEVICE`. Its DEVICE case sets both `P2C_FORCE_IDDIG` and `P2C_RG_IDDIG`, producing `U2PHYDTM1 = old | 0x202` before the stock write at `com+0x6c` (`0x60787c..0x607888`). The surrounding read/write sequences include `dsb ld`/`dsb st` and the dependency-read loop present in the Image.
5. Reaches the common return with value zero.

The reconstruction at `drivers/phy/mediatek/phy-mtk-tphy.c::mtk_phy_set_mode()` matches this branch's property names, field destinations, helper order, and DEVICE mode selection. The helper's `u2_phy_instance_set_mode()` DEVICE case matches the observed `0x202` OR mask. This report is a branch-level source comparison; it does not assert compiler-byte parity.

## Adjacent HOST branch cross-check

The same callback's HOST branch begins at `0x6076d8`. It loads the host-specific values into the same five eye fields, then `rx-sqth` (`+0x58`), `fsrxlvl` (`+0x54`), `eq-leq-shift` (`+0x5c`), and `rev4` (`+0x60`). It calls `u2_phy_props_set()` before the mode helper. The HOST helper clears DTM1 bit 1 and sets bit 9, yielding `(old & ~0x2) | 0x200` at `com+0x6c`. These names, destinations, order, and mode effect agree with the candidate source at `mtk_phy_set_mode()` and `u2_phy_instance_set_mode()`. This is an adjacent bounded cross-check; it does not close the remaining branches of the callback.

## Scope and remaining work

This closes the USB2 DEVICE (`6, 0`) callback path only. It does not close the HOST branch, INVALID/OTG/UART cases, submode helper, generic PHY mode wrapper, property-read failure semantics, complete T-PHY driver, or attribution of this callback to the exact #103 attempt. A failed property read's ignored return means the field retains its prior value; the C reconstruction should preserve that behavior. No build, boot, or device operation was performed.
