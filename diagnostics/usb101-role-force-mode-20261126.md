# USB #101: restore MTU3 IPPC force role

## Finding

The stock BL8000 `ssusb_role_sw_set()` sets the MTU3 IPPC force-ID mode during role changes (`MTU3_DR_FORCE_DEVICE` or `MTU3_DR_FORCE_HOST`). The Xiaomi MT6877 analog also uses `ssusb_set_force_mode()` in `mtu3_dr.c`. The independent kernel's role-switch path had no equivalent. Test #100 reached gadget bind, asserted D+ pull-up, and started `ttyGS0`, but no USB device appeared at the host. Those messages showed the software gadget was alive; they did not establish that the MTU3 IPPC was forced into device mode.

## Change in #101

The build-time MTU3 patch now calls `ssusb_set_force_mode(ssusb, MTU3_DR_FORCE_DEVICE)` before the device-role mailbox transition. Other #100 behavior is retained, including the PHY role reinitialization, FUSB340 orientation bridge, High-Speed ACM/RNDIS gadget, and pstore console. The kernel watchdog remains disabled.

## Artifact

- Image: `build/independent-kernel101-role-force-mode/boot/bl8000-independent-usb101-role-force-mode.img`
- Size: 5,900,288 bytes
- SHA-256: `b7e0c152fd42dd1678ad16ef5c3d714cafe0549ffaad8b1b5c754e555eb8a78f`
- Build config confirms `# CONFIG_WATCHDOG is not set`.

## Device test result

#101 was flashed to `boot_a`. It did not enumerate on the host. The phone remained alive long enough for the recovery ACM shell to read pstore after the known recovery image was restored to `boot_a`.

Pstore shows Type-C `Attached.SNK`, extcon selecting USB device role, FUSB340 selecting `sel_down`, MTU3 applying DEVICE role, high-speed D+ pull-up, gadget bind, `/dev/ttyGS0`, interactive shell, and heartbeat through 28.92 seconds. There is no panic or watchdog reset. Therefore the role-force change did not fix enumeration; gadget setup and userspace are alive, while the failure remains at or below the electrical PHY/MTU3-to-host connection. The first MTU3 probe logs `failed to get phy-0`, then deferred probing succeeds on the subsequent probe before role activation.

The `fastboot oem dump_pllk_log` attempt only produced `< waiting for any device >` and was interrupted. Recovery was then restored successfully to `boot_a` from `build/alpine-stock-screenoff/alpine-stock-screenoff.img`.

- Clean capture: `diagnostics/pstore-after-usb101-role-force-mode.txt`
- Raw ACM session: `diagnostics/pstore-after-usb101-role-force-mode.raw.txt`
- PLLK command output: `diagnostics/fastboot-pllk-after-usb101-role-force-mode.txt`
