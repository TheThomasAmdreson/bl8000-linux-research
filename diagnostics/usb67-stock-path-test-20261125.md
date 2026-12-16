# USB role/Type-C path test: kernel #67

## Changes from #66

- New tree: `sources/linux-4.19.191-kernel67-usb`; #66 tree and image remain unchanged.
- Ported MediaTek MT6877 I2C controller and Paris pinctrl/GPIO/EINT files, including the MT6877 pinmux tables and SIP header dependency.
- Registered an MT6360 TCPC client on I2C bus 5 at address 0x4e against the stock top-level `type_c_port0` node. Registration retries while bus 5 is not yet available.
- Added the MTU3 USB role-switch provider for the stock `usb-role-switch` DT property and enabled MTU3 dual-role mode.
- Build script: `tools/build-independent-usb67.sh`.

## Build and package

- Kernel release/banner: `4.19.191-bl8000-usb67`, `#67`.
- Enabled and verified: `I2C_MTK`, `PINCTRL_MT6877`, `USB_MTU3_DUAL_ROLE`, `USB_ROLE_SWITCH`, `TCPC_MT6360`, and `USB_XHCI_HCD`.
- Image: `build/independent-kernel67-usb/boot/bl8000-independent-usb67.img` (5,654,528 bytes; SHA-256 `e9a338cc8e8f05dcb7830cd5423b25ba899b0d6fb662abb69582d58364ec7143`).
- Package check confirmed byte-identical ramdisk and DTB inputs; DTB SHA-256 `f77e9bf3991b1ce7e807b73a755fdfc22ef381b2442eee1a1c2ef56561e58b10`, Alpine ramdisk SHA-256 `4636a52260d3f79da68309bfa7e5d7054da5a566850275a90ef35b76e6dc5c29`.
- Build completed. Kconfig emitted the existing choice override warning for forcing MTU3 dual-role; after correcting the EINT dependency, no unmet-dependency warning remains.

## Device attempt

- Before flashing, captured the prior #66 pstore to `diagnostics/pstore-current-before-usb67.txt` and PLLK to `diagnostics/fastboot-pllk-before-usb67.txt`.
- Flashed #67 to `boot_a` and issued `fastboot reboot`; both fastboot operations returned OKAY.
- Initially neither ACM nor fastboot appeared; after the Orange State reboot, fastboot returned. Post-#67 PLLK was saved to `diagnostics/fastboot-pllk-after-usb67.txt` (SHA-256 `84a628d7733134a3ccc1856f06484cf98f5e8c500f5de5e7d293e3e3ec5feead`).
- The stock-kernel recovery image was restored to `boot_a`; the phone is now running its stock-kernel initramfs recovery and exposes ACM.
- Pstore was collected to `diagnostics/pstore-after-usb67-stockrecovery.txt` (SHA-256 `0d629f3ebcf02d9b4a919356a85158d4091cbfef502230ce1b57a8fa092dfcfa`).

## Pstore and LK findings

- Pstore proves #67 reached Linux and Alpine PID 1: `Linux version 4.19.191-bl8000-usb67 ... #67`, followed by `BL8000 Alpine 3.24.3 ... PID 1`. The ACM gadget bound to MTU3 at 0.175 s, but that does not prove a physical USB link came up.
- I2C5 and all other MediaTek I2C buses fail probe with `cannot get main clock`. Consequently there is no I2C adapter 5; the MT6360 client registration retries but never creates `5-004e`. The PD manager reports no TCPC, and MTK extcon defers its probe. This is the direct blocker for the stock Type-C path in #67.
- MTU3 reports `dr_mode: 3` and registers its xHCI platform device. The initial probe also logs `failed to get phy-0`; after deferred probe it gets as far as MTU3 IP initialization and ACM binding. Physical USB detection still failed.
- Other kernel warnings include duplicate platform sysfs names for VDEC/VENC and `hwirq 0xd9 is too large for :pinctrl`; the latter is relevant to the failed USB ID GPIO path. These are warnings, not a panic/Oops.
- The captured console stops at about 28.8 seconds, consistent with the observed reboot after the Orange State screen, but the pstore itself does not contain a watchdog stack. In the LK dump, the first `wdt_status`/`fiq_step`/`exp_type` tuple is `0/0/0`; a later `0x6/0x44/0x6` tuple is also present as retained abnormal-boot data. Treat the dump as inconclusive about whether this specific reboot was watchdog-triggered.
- The complete LK/PLLK capture is retained at `diagnostics/fastboot-pllk-after-usb67.txt`; the pre-flash capture is `diagnostics/fastboot-pllk-before-usb67.txt`. The complete pstore from the #66 control boot is `diagnostics/pstore-current-before-usb67.txt`.
