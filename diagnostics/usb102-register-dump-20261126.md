# USB #102 register capture

## Result

#102 boots and stays alive through 28.9 seconds of initramfs heartbeat, but the host does not enumerate it. After restoring the known Alpine recovery image to `boot_a`, the ACM shell read the pstore.

## Values at USB2 PHY power-on

At boot, PHY0 reports `ACR1=00946600 ACR5=40804000 ACR6=40100472 DTM0=02000000 DTM1=00000024 BC12=45009100`. On DEVICE role, DTM1 becomes `00000226`:

- `DTM1` has FORCE_IDDIG, VBUSVALID, AVALID and IDDIG set; SESSEND is clear.
- `ACR6` bit 23 (BC11 switch) is clear; BC12 detector enable in `BC12` bit 0 is also clear.
- `ACR1` has the intr_cal field `0x12`, matching the stock PHY efuse log; VRT and TERM fields are both 6, matching the device-tree tuning.

## MTU3 IPPC

After role activation: `U2_CTRL=000018c8 PW_STS1=00013d0f PW_STS2=00000001`.

- U2_CTRL has FORCE_IDDIG and RG_IDDIG set, while port PDN and DIS are clear.
- `PW_STS1` has the U3 MAC, XHCI, SYS125, reference reset and SYSPLL stable bits set; `PW_STS2` has the U2 MAC reset bit set.
- Crucially, `U2_CTRL` still has `SSUSB_U2_PORT_OTG_SEL` (bit 7) set. Vendor MTU3 handles `MTU3_VBUS_VALID` by calling `ssusb_set_force_vbus(true)`, which clears OTG_SEL and sets `VBUS_FRC_EN | VBUS_ON` in `U3D_MISC_CTRL`. Kernel70 lacked this implementation even though the BL8000 DT carries `mediatek,force-vbus`.

This is the first concrete MTU3 role/VBUS mismatch found that is consistent with a live software D+ pull-up but no host enumeration. #103 ports the vendor behavior. It remains a hardware hypothesis until tested.

## Files

- Clean pstore: `diagnostics/pstore-after-usb102-register-dump.txt`
- Raw ACM capture: `diagnostics/pstore-after-usb102-register-dump.raw.txt`
- #102 image: `build/independent-kernel102-usb-register-dump/boot/bl8000-independent-usb102-usb-register-dump.img`
- #103 image: `build/independent-kernel103-force-vbus/boot/bl8000-independent-usb103-force-vbus.img`
- #103 SHA-256: `ec21899ae9b148ab6a5f365d941ba94d8353db0f90f1f43354d12a419696e4bb`
