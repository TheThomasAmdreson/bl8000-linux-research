# Log-capture init, ACM, pstore and watchdog path — 2026-12-08

## Scope

This closes a bounded audit of the intended earliest userspace log path and
the two independent retention/uptime mechanisms. Factory `vendor-4.19.Image`
and active `stock-reconstruction` source/config remain authority for the
reconstructed target. Attempt #103/#108 runtime records prove only their own
candidate artifacts.

## `/init` to interactive ACM shell

The preserved test init script is
`tools/alpine-acm-rndis-init-usb103-force-vbus` (SHA-256
`2177b084ff4e289230d54fa0084f9c6145a53cfaccab34cecbb0f5eeeb810cb1`). Its
ordered path is:

1. `kernel_init_freeable()` opens `/dev/console` **before** invoking `/init`.
   The current package recipe calls `prepare-delayed-acm-initramfs.py`, which
   creates the node as character device 5:1 and validates its header, and also
   checks `/bin/sh -> /bin/busybox`, BusyBox's little-endian AArch64 ELF
   header, and its interpreter. However, that helper is dated Nov 28 while
   the retained #103 CPIO is dated Nov 26; the retained archive listing has no
   `dev/console` entry, and #103 pstore directly records
   `Warning: unable to open an initial console.` Thus the correction is in the
   current recipe but was not present in the retained/tested CPIO. `/init`
   still ran because the script writes markers directly to `/dev/kmsg` and
   later establishes its own ACM shell, but initial PID 1 stdout/stderr were
   not connected to a console. Regenerate the CPIO with the current helper for
   the next candidate package.
2. Emit a marker to stdout and `/dev/kmsg`, mount proc/sysfs/devtmpfs-style
   nodes/devpts, create `/dev/console`, `/dev/tty`, `/dev/null`, and run mdev.
3. Mount ConfigFS; create ACM and RNDIS functions, set gadget IDs/strings,
   link both functions into one configuration, then wait one second before
   binding a discovered UDC.
4. After bind, rescan devices, wait for the `ttyGS0` sysfs node, and start an
   interactive shell on `/dev/ttyGS0`; emit one-second heartbeat records to
   `/dev/kmsg` throughout.

The #103 retained console records this sequence: UDC bind and `/dev/ttyGS0`
around 1.81 s, host configuration at high speed at 2.201799 s, interactive
host shell traffic at 25.52 s, and heartbeat through 28.921430 s. Thus the
shell is an established way to read `dmesg` once ACM is up. This script belongs
to the historical #103 package; the exact flashed image/ramdisk bytes are not
retained, and the active reconstruction has not been built with it.

## Pstore path independent of UART

The active resolved config selects `PSTORE=y`, `PSTORE_RAM=y`, and
`PSTORE_CONSOLE=y`. It also preserves bootloader cmdline because
`CMDLINE_FROM_BOOTLOADER=y` while FORCE/EXTEND are unset. Same-capture stock
bootargs and the #103 pstore show the ramoops parameters
`mem_address=0x48090000`, `mem_size=0xe0000`, `console_size=0x40000`, and
`pmsg_size=0x10000`. In #103, ramoops registered at 0.020962 s and attached
`0xe0000@0x48090000`; its persistent console was later recovered after reboot.
This supports the intended pstore route without depending on UART output.

The saved #103 `mkbootimg --cmdline` does not contain ramoops address/size
parameters, while Linux's runtime command line does. Preserve the bootloader's
chosen/command-line handoff so those runtime values arrive; do not transplant a
fixed ramoops address from a different boot into the kernel's forced command
line. The exact LK/FDT writer and any duplicate-argument merge are not
identified here.

For a reconstructed candidate, enabled config alone is insufficient: LK must
preserve the ramoops command-line/FDT reservation and the physical range must
be valid and not overwritten. The exact candidate handoff FDT and RAM
reservation map remain unavailable. A live ACM shell does not require mounting
pstore during the same boot; pstore can be read on a recovery boot, as #103
demonstrated.

## Watchdog service before userspace

The active resolved config enables `WATCHDOG`,
`WATCHDOG_HANDLE_BOOT_ENABLED`, and `MEDIATEK_WATCHDOG`. Existing exact Image
and source reviews close the static path from MTK probe detecting `WDT_MODE.EN`,
marking `WDOG_HW_RUNNING`, and registering the device, through the watchdog
core's zero-delay worker to periodic MTK ping. The worker nominal interval is
about half the 31-second hardware limit. This is necessary because the factory
command line disables UART console writes and the LK may leave a 30-second
watchdog running.

Do not use `tools/build-independent-usb103-force-vbus.sh` unchanged for the
final reconstruction: its config edits explicitly disable all three watchdog
selectors. It is the historical #103 build recipe and intentionally
reproduces the watchdog-off condition; the active BL8000 initramfs defconfig
and its resolved config enable watchdog service.

Runtime controls: #103 explicitly disabled Linux watchdog and stopped logging
near 29 seconds; this is consistent with, but does not prove, inherited WDT
expiry. Separate #108 evidence records periodic Linux kicks at about 15.5 s
intervals through 109 s. The exact current candidate still needs the MTK WDT
node to probe, `WDT_MODE.EN` to be set, and core/driver registration to succeed;
its final LK state and device runtime are not captured.

## Disposition

The intended route is technically coherent and historically demonstrated:
external initramfs `/init` → ConfigFS ACM/UDC → `ttyGS0` shell for live logs;
ramoops console for post-reset logs; watchdog core/MTK driver to keep the
inherited timer serviced. Pstore is the fallback if ACM never binds; ACM gives
live access when UART output is suppressed. These are complementary paths.

The source/config and historical-run portions are closed at the stated bounds.
Candidate-specific closure still requires the exact packaged kernel/ramdisk,
final LK FDT including ramoops and watchdog nodes, actual WDT mode at probe,
and successful probe/bind. Those facts cannot be recovered from the current
workspace because the exact #103 flashed image and its final FDT/register
capture are absent. No build, test, boot, reboot, flash, or device operation
was performed.

## Active target defconfig and DT binding cross-check — 2026-12-08

The active `bl8000_initramfs_defconfig` explicitly enables `ARCH_MEDIATEK`, `WATCHDOG`, `WATCHDOG_HANDLE_BOOT_ENABLED`, `MEDIATEK_WATCHDOG`, `EXTCON`, `EXTCON_MTK_USB`, `USB`, `USB_GADGET`, `USB_MTU3`, `USB_MTU3_DUAL_ROLE`, `USB_CONFIGFS_ACM`, `USB_CONFIGFS_RNDIS`, `PHY_MTK_TPHY`, `USB_ROLE_SWITCH`, and `PSTORE`/`PSTORE_RAM`/`PSTORE_CONSOLE`. The MTU3 Kconfig choice requires USB, gadget, and extcon dependencies for dual-role; all are present. This closes the visible defconfig/Kconfig selection gate, while generated `.config` and object inclusion remain unverified because no build was run.

The retained LK-final factory FDT exposes enabled `/usb0@11201000` (`compatible="mediatek,mtu3"`, `dr_mode="otg"`), enabled `/usb-phy0@11e40000` (`mediatek,generic-tphy-v2`), `/extcon_usb` (`mediatek,extcon-usb`), and `/toprgu@10007000` whose compatible list includes `mediatek,mt6589-wdt`. The active MTK watchdog driver's OF table matches that fallback compatible. The same FDT has the enabled 12-GiB memory map, initrd bounds, and pstore mblock documented in `arm64-memory-handoff-review-20261201.md`. Thus board DT binding strings and active source tables have a coherent static path to MTU3/PHY/extcon and watchdog; this is not candidate runtime proof.
