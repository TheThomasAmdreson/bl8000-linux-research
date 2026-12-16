# MTU3 device block disable review

Factory Image SHA-256 is `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. The Image symbol `mtu3_device_disable` spans VA `0xffffff8008ca5590..0xffffff8008ca5668`; raw bytes are listed in `mtu3-device-disable-stock-disassembly-20261202.s`.

The Image conditionally sets U3 port DIS|PDN when `is_u3_ip` is true, always sets U2 DIS|PDN, and in OTG mode clears U2 OTG_SEL plus U3 DUAL_MODE when the U3 IP exists. It finally sets IP_PW_CTRL2 device-PDN. These match `mtu3_device_disable()` in `drivers/usb/mtu3/mtu3_core.c`. This agrees with the OTG setup path: the controller is registered, then device hardware is parked; role transition must clear the appropriate power-down/disable state and reestablish the mode before gadget traffic can run. The helper returns void and performs no polling/rollback. This bounded comparison does not prove the later transition executes at runtime. No build/device operation was performed.
