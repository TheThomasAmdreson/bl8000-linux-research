# `gadget-ready` charger handshake review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Captured LK embedded FDT: `lk-main-dtb-embedded-20261130.fdt`, SHA-256 `f98edb3ae5b5d973550e7736da13ade7b8dbbaa841d84e51dbd89c49f3b85882`.
- Image `is_usb_rdy`: `0xffffff80088ec99c..0xffffff80088eca18`; listing `mt6360-is-usb-ready-stock-disassembly-20261202.s`.
- Image `__mt6360_enable_usbchgen`: `0xffffff80088edf6c..0xffffff80088ee1a0`; listing `mt6360-enable-usbchgen-stock-disassembly-20261202.s`.
- KALLSYMS and helper identities: `mt6360-gadget-ready-kallsyms-20261202.txt`.
- Candidate source: `drivers/misc/mediatek/pmic/mt6360/v1/pmu/mt6360_pmu_chg.c`.

## Device-tree relationship

The captured initial FDT has no `gadget-ready` property. Its MT6360 charger node has `usb = <0xcc>` and the SSUSB gadget node `/usb0@11201000` has `phandle = <0xcc>`. The pullup code therefore adds the property to the exact node that the charger follows through the `usb` phandle.

## Consumer behavior

The Image's `is_usb_rdy(dev)` receives a charger `struct device *` in `x0`. At Image `0x86c9ac` it loads `dev->of_node` (`dev+0x2f8`), calls `of_parse_phandle(node, "usb", 0)` (`0xdef0d94`), then calls `of_find_property(referenced_node, "gadget-ready", NULL)` (`0xdef444`). It returns that result as a boolean and reports `gadget-ready=%d` via `_dev_info` at `0x887e1d8`. If the phandle is absent it logs `usb node missing or invalid` and returns false. These effects match the current `is_usb_rdy()` source at `mt6360_pmu_chg.c`.

`__mt6360_enable_usbchgen()` calls this predicate while `en` is true in a loop with a 200-iteration limit and 100-ms sleeps. A true property exits the loop and emits `CDP free`; otherwise it logs `CDP block` and checks the attached Type-C state before retrying. The source path is compiled under `CONFIG_MACH_MT6877`; the active defconfig selects `MACH_MT6877=y` and `TCPC_CLASS=y`. The bounded caller listing confirms the 200 counter, direct phandle/property reads, `tcpc_attach` abort, 100-ms delay, and ready/free edge. In stock Image the predicate body is inlined into the loop, although standalone `is_usb_rdy` remains in KALLSYMS.

## Runtime corroboration and meaning

The factory-kernel capture `diagnostics/alpine-stock-20261125/dmesg.txt` shows `mtu3 usb0: update gadget-ready property` and `no gadget-ready node` at 2.137337/2.137345, followed by the charger reporting `gadget-ready=1` and `CDP free` at 2.203905/2.203911. The later `after-usb124-hang-20261130` and `acm-current-dmesg-20261129` captures show the same producer→consumer ordering. This is direct evidence that the runtime Device Tree property is a kernel MTU3-to-MT6360 charger/BC1.2 synchronization marker.

No LK code path consuming this property was identified in the available LK/FDT audit artifacts. The evidence supports the Linux charger handshake; it does not establish that LK reads the property or that this handshake is the LK watchdog cause. It also does not by itself prove ACM enumeration or attribute the exact route to historical attempt #103.

No build, boot, flash, or device operation was performed.
