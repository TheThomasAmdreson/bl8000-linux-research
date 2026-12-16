# Kernel log-path config and command-line review — 2026-12-08

## Active candidate config

The freshly resolved active BL8000 initramfs config
(`/tmp/bl8000-audit-config-20261208/.config`, SHA-256
`eb99a4ad488f17649f53bd1e722f3763ea757d9d26c5e742aa8773e17cac3e87`) has:

- `PRINTK=y`, `LOG_BUF_SHIFT=19` (512 KiB), `PRINTK_MTK_UART_CONSOLE=y`;
- `SERIAL_EARLYCON=y`, `SERIAL_8250_CONSOLE=y`,
  `SERIAL_8250_MT6577=y`;
- `BLK_DEV_INITRD=y`, `RD_GZIP=y` for the initramfs;
- `CMDLINE_FROM_BOOTLOADER=y`, with neither `CMDLINE_FORCE` nor
  `CMDLINE_EXTEND` set.

Thus the active config contains a printk buffer, the MTK 8250 console driver,
and the generic earlycon support. This establishes config selection only; it
does not establish that the driver probes or that a serial console is
registered on a candidate boot.

For the intended log-capture endpoint, the same resolved config also selects
`PSTORE=y`, `PSTORE_RAM=y`, and `PSTORE_CONSOLE=y`, plus
`WATCHDOG=y`, `WATCHDOG_HANDLE_BOOT_ENABLED=y`, and `MEDIATEK_WATCHDOG=y`.
The USB log route selects `USB_MTU3_DUAL_ROLE=y`, `USB_ROLE_SWITCH=y`,
`USB_CONFIGFS=y`, `USB_CONFIGFS_ACM=y`, `USB_CONFIGFS_F_FS=y`, and
`USB_CONFIGFS_RNDIS=y`. These selectors make pstore, inherited-watchdog, and
ConfigFS ACM paths available in this resolved config; they do not prove active
DT nodes, successful probes, object parity, or a running service. Detailed
USB and watchdog source audits remain the authority for probe/runtime status.

## Command line and console timing boundary

The active fallback `CONFIG_CMDLINE` names `ttyMT3`, but the reviewed factory
Image's FDT chosen-node callback preserves nonempty bootloader `bootargs`
because FORCE and EXTEND are unset. The ordinary 2026-11-30 stock capture's
`/proc/cmdline` instead begins `console=tty0 console=ttyS0,921600n1`; LK logs
the assembled command line. The fallback name therefore must not be used to
override the bootloader-provided `ttyS0` evidence. See
`early-init-dt-scan-callbacks-review-20261202.md`.

The stock command line contains no `earlycon`, so enabled earlycon support is
not proof that early UART output was active. Existing retained pstore timing
places ordinary `ttyS0` registration/enabling after kernel entry, but the
specific archived pstore record is not conclusively tied to the 2026-11-30
capture; see `stock-mtk-printk-control-review-20261201.md`. Do not promise
UART output before console registration.

The factory command line's `mtk_printk_ctrl.disable_uart=1` is resolved by
the exact factory MediaTek printk-control slice:
`module_param_named(disable_uart, printk_ctrl, int, 0644)` binds that
parameter to the `printk_ctrl` state word; `mt_get_uartlog_status()` returns
false for state 1, and `call_console_drivers()` skips the `CON_CONSDEV`
console in that state. The non-engineering default is already 1, matching
the boot argument. This suppresses UART console writes while leaving the
printk ring buffer enabled. It does not suppress USB ACM `dmesg` or pstore
capture. The distinct parameter `printk.disable_uart` uses BSS variable
`printk_disable_uart`; its consumer remains unresolved and must not be
conflated with the MediaTek control. Detailed Image evidence:
`stock-mtk-printk-control-review-20261201.md` and
`stock-printk-disable-uart-reference-sweep-20261201.md`.

## User-space log path and audit boundary

Independent-kernel attempt #103 reached Alpine PID 1 and had bidirectional
USB ACM shell I/O; its retained kernel console includes heartbeats to 28.92 s.
That proves the #103 candidate could deliver logs after userspace started,
not that the active reconstructed tree has matching objects or will boot.
The inherited watchdog path is configured in the active target, but source,
object, FDT/probe, and runtime verification remain open. No build, test, boot,
reboot, flash, or device operation was performed.
