# Factory MediaTek printk control and UART-console audit

Date: 2026-12-01  
Factory Image: analysis/vendor-artifacts/bl8000/vendor-4.19.Image  
Image SHA-256: d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35

## Findings from exact stock Image

The stock Image contains the MediaTek UART printk state machine and its proc interface. The saved factory config enables PRINTK_MTK=y, PRINTK_MTK_UART_CONSOLE=y, and PRINTK_PREFIX_ENHANCE=y; MTK_ENG_BUILD is unset. This is a relevant source-reconstruction gap: the reconstruction previously had no mtprintk implementation and no printk identity-prefix path, despite its MediaTek Makefile/config being incomplete for this feature.

| Symbol / object | Image offset | Runtime VA | Static role and ABI |
|---|---:|---:|---|
| mt_get_uartlog_status | 0x00a55e44 | 0xffffff8008ad5e44 | bool mt_get_uartlog_status(void); reads printk_ctrl, returns false only for state 1. |
| mt_disable_uart | 0x00a55e58 | 0xffffff8008ad5e58 | void mt_disable_uart(void); changes state to 1 unless state is 2 (forced always-on). CFI entry 0xffffff800926a674. |
| mt_enable_uart | 0x00a55e74 | 0xffffff8008ad5e74 | void mt_enable_uart(void); sets state to 0. CFI entry 0xffffff800926a81c. |
| mt_printk_ctrl_write | 0x00a55e80 | 0xffffff8008ad5e80 | ssize_t (struct file *, const char __user *, size_t, loff_t *); count must be <64, copies and NUL-terminates user input, parses base-10 unsigned long; 0 disables UART printk, 1 enables, other values do nothing in the stock non-engineering configuration. CFI entry 0xffffff800926b8dc. |
| mt_printk_ctrl_open | 0x00a55fcc | 0xffffff8008ad5fcc | int (struct inode *, struct file *); opens the seq-file show callback. CFI entry 0xffffff800926fe54. |
| mt_printk_ctrl_show | 0x00a55ff0 | 0xffffff8008ad5ff0 | int (struct seq_file *, void *); prints controller help, log-buffer size and UART status. CFI entry 0xffffff80092707d4. |
| init_mt_printk_ctrl | 0x01bf3cac | 0xffffff8009c73cac | int init_mt_printk_ctrl(void); initcall-level-6 callback, CFI entry 0xffffff800927226c. |
| __initcall_66_190_init_mt_printk_ctrl6 | 0x01cb9190 | 0xffffff8009d39190 | Device initcall descriptor for the proc-interface initializer. |
| mt_printk_ctrl_fops | 0x01a63290 | 0xffffff8009ae3290 | Pointer slots: llseek +0x08 → seq_lseek.cfi_jt 0xffffff8009260bc8; read +0x10 → seq_read.cfi_jt 0xffffff800926c87c; write +0x18 → mt_printk_ctrl_write.cfi_jt 0xffffff800926b8dc; open +0x68 → mt_printk_ctrl_open.cfi_jt 0xffffff800926fe54; release +0x78 → single_release.cfi_jt 0xffffff800926f7d8. |
| printk_ctrl | 0x01df7f50 | 0xffffff8009e77f50 | Four-byte state word; exact Image initial value is 1. |
| printk_disable_uart | BSS symbol | 0xffffff800a0e7c20 | Separate global for the distinct printk.disable_uart parameter; it is not the printk_ctrl word. |

init_mt_printk_ctrl passes the name mtprintk, mode 0664, a null parent and &mt_printk_ctrl_fops to proc_create, then returns -ENOMEM if creation fails. The resulting interface is /proc/mtprintk. The two parameter-name strings are separately present: printk.disable_uart and mtk_printk_ctrl.disable_uart; their kernel_param descriptors point to different storage (printk_disable_uart versus printk_ctrl).

The recovered control flow in kernel/printk/printk.c is also material to boot logs: mt_get_uartlog_status() causes the CON_CONSDEV console to be skipped when state is 1; the printk ring buffer remains active. PRINTK_PREFIX_ENHANCE adds the CPU/IRQ-state/PID/task-name prefix to each record. The independent UART-console status may add the CPU number to formatted output when enabled.

## Boot-parameter consequence

The stock command line contains `mtk_printk_ctrl.disable_uart=1`. In the
reconstruction, `module_param_named(disable_uart, printk_ctrl, int, 0644)` in
`drivers/misc/mediatek/mtprintk/mtk_printk_ctrl.c` binds that exact parameter
name to `printk_ctrl`; the non-engineering initial value is already 1. The
`call_console_drivers()` gate in `kernel/printk/printk.c` then skips the
`CON_CONSDEV` console while `mt_get_uartlog_status()` reports false. This
suppresses UART console writes but retains records in the printk ring buffer;
it does not disable printk or the USB gadget/ACM path. Keep this parameter
distinct from `printk.disable_uart`, which uses the separate
`printk_disable_uart` storage whose consumer remains unresolved. Therefore
missing UART output in a candidate run is not by itself evidence that the
kernel stopped before the USB ACM console path.

## Capture attribution

The matching 2026-11-30 stock capture's current cmdline.txt contains mtk_printk_ctrl.disable_uart=1. Its current bootprof.txt records two platform_drv_probe intervals for mt6577-uart(mtk8250_platform_driver) at 909.305 ms and 929.683 ms. The stock DT has two matching mediatek,mt6577-uart devices at 0x11002000 and 0x11003000; exact stock config has SERIAL_EARLYCON=y, SERIAL_8250=y, SERIAL_8250_CONSOLE=y, SERIAL_8250_MT6577=y, and SERIAL_OF_PLATFORM unset. The generic OF-serial selector being unset is therefore not evidence that the MTK driver was disabled.

The archived pstore.txt also contains ttyS0/ttyS1 registration and console [ttyS0] enabled at 0.545–0.566 s, but that pstore record may be from a previous boot. Do not attribute those timestamps to the current 2026-11-30 run. The current capture's bootprof probe records are the run-attributed evidence; they do not by themselves prove a successful ttyS0 console registration. Also, earlycon is not present in the captured command line, so the earlycon implementation in the Image is not proof it was activated.

## Reconstruction changes

Restored the MediaTek controller source, its header and Kconfig/Kbuild wiring in sources/linux-4.19.191-stock-reconstruction. Restored PRINTK_PREFIX_ENHANCE and the UART-state gate in kernel/printk/printk.c, based on the factory Image's symbols/data, the stock config and the MT6877 Xiaomi source as an implementation guide. The Xiaomi source is not treated as device evidence; Image addresses, CFI callback slots, strings and current stock config are the authority for this reconstruction slice.

**Target defconfig correction (2026-12-05):** the active
`arch/arm64/configs/bl8000_initramfs_defconfig` had not explicitly selected
the three factory-enabled options: `PRINTK_MTK`, `PRINTK_MTK_UART_CONSOLE`,
and `PRINTK_PREFIX_ENHANCE`. Added all three to the active defconfig. This keeps
the controller/proc interface, UART console state gate, and identity prefix
available after a fresh defconfig resolution. `MTK_ENG_BUILD` remains
unselected, matching the captured factory config. No Kconfig regeneration or
build was run, so final resolved target `.config` is not claimed. Current
defconfig SHA-256 after this edit:
`836997a88b4fed6aec679c055b0c003eda8736345744fd8343ae4ee3ec0008a2`.

**Fresh Kconfig resolution (2026-12-05):** resolved the active defconfig in
the isolated output directory `/tmp/bl8000-stock-printk-defconfig-audit` with
`make ARCH=arm64 O=... bl8000_initramfs_defconfig`. The generated `.config`
retains all three options as `y`; `MTK_ENG_BUILD` is absent, equivalent to
unset. `.config` SHA-256:
`f1c0c55507bb74afc290da46a6a558ce7d5c22f782f4c1aca58b320ea54307f0`.
This verifies Kconfig resolution only; no kernel object or Image was built.

Bounded exact instruction listing: early-boot/stock-uart-control-disassembly-20261201.s. Exact Image KALLSYMS: early-boot/stock-uart-control-kallsyms-20261201.txt. No build, test, device write, flash or reboot was performed.

## Remaining limits

- The current bootprof interval identifies the driver-probe wrapper and duration, not the probe return code or the registered console state.
- The separate `printk.disable_uart` parameter's consumers are not yet fully traced. It must remain distinct from the `mtk_printk_ctrl.disable_uart`/`printk_ctrl` state. In the reconstruction, its variable and `module_param_named()` descriptor are present, but no restored C code reads `printk_disable_uart`; do not invent behavior for it.
- A global REA xref query against the exact Image timed out after 450 seconds. A follow-up LLVM disassembly sweep found no direct ADRP-derived load/store to the variable in the bounded access patterns; this is negative supporting evidence, not a proof of no indirect consumer. Method and limitations are recorded in `early-boot/stock-printk-disable-uart-reference-sweep-20261201.md`.
- Xiaomi's `mtk_uart_internal.h` only provides a donor declaration for `printk_disable_uart`, guarded by `CONFIG_MTK_PRINTK_UART_CONSOLE`; the BL8000 config uses `CONFIG_PRINTK_MTK_UART_CONSOLE`. This name mismatch is further reason not to transfer a Xiaomi UART consumer/config conclusion to BL8000 without exact Image evidence.
- This closes only the printk/UART-control slice; it does not close all UART, boot-console, initcall or boot-critical source/config/DT paths.
