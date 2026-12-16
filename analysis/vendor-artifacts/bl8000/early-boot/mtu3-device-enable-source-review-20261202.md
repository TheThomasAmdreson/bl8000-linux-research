# MTU3 device block enable review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `mtu3_device_enable`: Image VA `0xffffff8008ca5494`, exclusive end at `mtu3_device_disable` `0xffffff8008ca5590`.
- Raw listing: `mtu3-device-enable-stock-disassembly-20261202.s`.
- Candidate source: `drivers/usb/mtu3/mtu3_core.c`.

## Instruction/source mapping

- `x0` is `struct mtu3 *`; `[x0+0x20]` supplies `ippc_base`, `[x0+0x08]` supplies `ssusb`, `[x0+0x5ac]` contains `is_u3_ip` at the tested bit 7.
- First clear `IP_PW_CTRL2[0]` (device power-down). If `is_u3_ip` is set, clear `U3_CTRL0` bits 0–2 (port disable, power-down, host-select) and request a clock check using `SSUSB_U3_MAC_RST_B_STS` (`0x10000`).
- Always clear U2 port bits 0–2. In OTG mode set U2 `OTG_SEL` (bit 7); if the U3 IP exists, also set U3 `DUAL_MODE` (bit 7).
- Tail calls `ssusb_check_clocks(ssusb, check_clk)` and returns its result.

These operations match `mtu3_device_enable()` source and the stock register definitions. For BL8000 OTG the U2 OTG select is unconditional; U3 dual-role selection and the U3 clock poll are conditional on the detected IP capability. This helper itself has no local timeout/error cleanup; it propagates the clock-check return to `mtu3_hw_init()` and then to the probe path.

The caller's initial OTG path and later role-switch calls are distinct: gadget initialization invokes this helper while creating the gadget, later stops the device block in OTG mode, and role transitions can invoke it again. This review does not establish any particular runtime role event or probe success on attempt #103. No build/device operation was performed.
