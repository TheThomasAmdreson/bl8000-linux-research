# BL8000 stock-kernel USB initialization and negotiated speed

Source log: `alpine-stock-20261125/dmesg.txt` (captured from the stock Android kernel during the known-good Alpine control boot). Driver and tree references below are from the locally saved 4.19.191 vendor sources and live DT.

## Timeline

| Time | Event |
| --- | --- |
| 0.760 s | Type-C mux and FUSB304 switch drivers initialize. |
| 0.789 s | MTU3 dual-role controller probe starts. It reports `dr_mode: 3` (`otg` from DT), `is_u3_dr: 1`, `u3p_dis_msk: 0`, `drd: auto`. |
| 0.789–0.791 s | Controller enables its supply/clocks and initializes both TPHY instances. Logs show U2 efuse/properties, U3 efuse settings, then `u2_phy_instance_power_on(0)` and `u3_phy_instance_power_on(1)`. MTU3 reports IP `0x1005 (U3 IP)` and `max_speed: super-speed`. |
| 0.792–0.796 s | xHCI child is registered. Initial role is idle/no VBUS (`mailbox ID_FLOAT`); the driver powers off both U2 and U3 PHY instances. The `ssusb_smc_request not support mode` message appears during this transition. |
| 1.014 s | MT6360 TCPC registers `type_c_port0` (PD revision 3.0). |
| 2.082–2.227 s | Type-C CC detection reports attach; Type-C state becomes `Attached.SNK` / `Attached->SINK`. |
| 2.134–2.161 s | Android creates the `bl8000` configfs gadget and binds ACM and RNDIS to UDC `usb0`. The bind messages describe SuperSpeed-capable endpoint descriptors. This describes gadget capability, not yet the negotiated bus speed. |
| 2.454–2.458 s | Device role is selected (`role_sw_set role 2`, `USB_ROLE_DEVICE`); U2 and U3 PHYs are powered again, mailbox becomes `VBUS_VALID`, controller still reports its configured maximum as SuperSpeed, and it pulls up D+. |
| 2.848–2.956 s | USB state briefly changes CONNECTED/DISCONNECTED/CONNECTED; host configures the gadget. The decisive line is `configfs-gadget gadget: high-speed config #1: c`. Bulk endpoints use `maxp:512`, consistent with High-Speed operation. ACM line coding later shows 115200 baud; that is the serial-port setting and not the USB link rate. |

## Speed and device constraint

BL8000 is being treated as a USB 2.0-only device. The vendor DT and kernel nevertheless configure the MTU3 controller/gadget for SuperSpeed (`maximum-speed = "super-speed"`, `mediatek,usb3-drd`, U3 PHY listed; kernel says `max_speed: super-speed`). Those lines describe what the software stack tries to enable; they do not override the device's USB 2.0 hardware limit. The captured connection completed as **USB High-Speed**, i.e. USB 2.0 at 480 Mbit/s signaling rate, matching the device constraint.

The important mismatch is that the stock stack asks for SuperSpeed/U3 even though BL8000 is USB 2.0-only. The actual High-Speed configuration confirms that the live data link used USB 2.0; the `super-speed` messages are not evidence of a working USB 3.x link.

## Relevance to early-boot failures

Actual link negotiation occurs around 2.95 s, but the stock stack initializes and briefly powers both PHYs during the MTU3 probe at about 0.79 s—before TCPC attach and gadget configuration. It then powers both off, and powers both on again when VBUS/device role arrives at 2.45 s. Since the device is USB 2.0-only, the early U3 PHY init/power-on is the suspect mismatch. Merely capping `maximum-speed` can restrict the later link mode; it does not guarantee that the driver skipped U3 PHY initialization. The relevant comparison is a USB2-only DT/kernel that omits the U3 PHY reference and `mediatek,usb3-drd`, with a fresh early boot marker.

## Evidence locations

- `alpine-stock-20261125/dmesg.txt`: controller probe at 0.789–0.796 s; TCPC attach at 2.082–2.227 s; device role/PHY power-up at 2.454–2.458 s; negotiated High-Speed configuration at 2.954 s.
- `sources/bl8000-linux-4.19/device/blackview/bl8000/reference/vendor-live.dts`: SSUSB DT node at `usb0@11201000`, `phys = <...U2... ...U3...>`, `dr_mode = "otg"`, `maximum-speed = "super-speed"`, and `mediatek,usb3-drd`.
- `sources/linux-4.19.191-kernel73-usb/drivers/usb/mtu3/mtu3_plat.c`: `mtu3_probe()` calls `ssusb_rscs_init()` (which initializes and powers all listed PHYs) before setting up gadget/host/OTG role handling.
- `sources/linux-4.19.191-kernel73-usb/drivers/usb/mtu3/mtu3_core.c`: max-speed selection disables the USB3 MAC function only when the configured cap is High-Speed; a SuperSpeed cap leaves the SS function available.
- `sources/linux-4.19.191-kernel73-usb/drivers/usb/mtu3/mtu3_dr.c`: `ID_FLOAT` and `VBUS_VALID` state transitions; `USB_ROLE_DEVICE` maps to ID_FLOAT then VBUS_VALID.
