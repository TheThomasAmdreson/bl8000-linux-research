# USB role/Type-C path test: kernel #66

## Build

- Independent source: `sources/linux-4.19.191-kernel66-usb`, copied from the saved #6 tree before adding the MTK Type-C/TCPC and extcon stack.
- Kernel release/banner: `4.19.191-bl8000-usb66`, `#66`.
- Enabled: `I2C`, `I2C_MT65XX`, `TCPC_CLASS`, `TCPC_MT6360`, `EXTCON_MTK_USB`, `TYPEC`, `USB_ROLE_SWITCH`, and `EXTCON`.
- The MTK extcon retry path removes its device connection before returning probe errors; TCPC-not-ready defers probe so it can retry safely. Xiaomi SKU/charger hooks and boost-only calls were omitted.
- Packaged image: `build/independent-kernel66-usb/boot/bl8000-independent-usb66.img` (5,457,920 bytes; SHA-256 `d517873618c8abc29688ff84dd951c569cc4769c4c894fdccec6bde450f22460`). Package verification confirmed the kernel, known-good #6 Alpine ramdisk, and DTB match their input files. The DTB retains stock `dr_mode = "otg"`, `usb-role-switch`, MT6360 Type-C data, and the MTK extcon node.

## Device attempt

1. Saved the pre-flash LK/PLLK dump at `diagnostics/fastboot-pllk-before-usb66.txt`.
2. Flashed #66 to `boot_a`; fastboot reported `Writing OKAY`, then `fastboot reboot` was issued.
3. At the next host check the phone appeared in fastboot rather than as ACM. The user then confirmed returning it to fastboot.
4. Saved `diagnostics/fastboot-pllk-after-usb66.txt`. It shows LK startup and `fastboot_init`; it contains no explicit #66 kernel handoff marker. Its `wdt_status=0x6`, `fiq_step=0x44`, `exp_type=0x6` block also appears in pre-existing PLLK dumps, so it is not fresh evidence that #66 hit the watchdog.
5. The temporary `fastboot boot` of the preserved #6 image did not provide a stable shell. I should have used the saved stock-kernel recovery immediately; after restoring that image to `boot_a`, ACM became available and pstore was captured.

## Pstore findings

Fresh `console-ramoops-0` contains `Linux version 4.19.191-bl8000-usb66 ... #66`, Alpine PID 1, and ACM bound to MTU3. This proves #66 reached Linux and its initramfs; the fastboot PLLK dump alone could not show that. The complete capture is `diagnostics/pstore-after-usb66-stockrecovery.txt` (raw serial capture: `diagnostics/pstore-after-usb66-stockrecovery-raw.txt`).

The stock Type-C path did not complete:

- `mt6360_init usb_type_c node found` appears, but there is no `mt6360_i2c_probe successfully!` or `usb_type_c 5-004e` probe; the TCPC device was not instantiated.
- `rt_pd_manager_probe get tcpc dev fail` confirms the PD manager cannot find `type_c_port0`.
- `mtk-extcon-usb extcon_usb: failed to get usb role` means MTU3 did not register the role-switch provider expected by extcon.
- MTU3 reports OTG in the DT (`dr_mode: 3`) and subsequently binds Alpine ACM through the gadget path at 0.168 s. The current independent MTU3 source lacks the vendor role-switch implementation; the config resolves to gadget-only (`CONFIG_USB_MTU3_GADGET=y`, with dual-role unset), so the static OTG property does not reproduce stock role control.
- The log contains repeated reserved-memory capacity warnings, but no panic, Oops, or new watchdog marker.

Next iteration should first add a board-specific MT6360 I2C client for bus 5/address 0x4e using the existing `type_c_port0` DT node, then port the MTU3 role-switch path from the Xiaomi reference into this independent tree and enable dual-role mode. Preserve this #66 image and report as the baseline; a corrected rebuild is a new iteration.

## Recovery and next action

The exact known Alpine recovery using the stock kernel is `build/alpine-stock-screenoff/alpine-stock-screenoff.img` (SHA-256 `7f77a4f6a2a194fab842f53ef8ca7b24e25e5a86121783f20c776a6b80329216`). It has been restored to `boot_a`; the phone is back in Alpine recovery over ACM. The tested #66 binary remains at its saved build path. Do not treat the old PLLK exp_type block as proof that #66 hit the watchdog.
