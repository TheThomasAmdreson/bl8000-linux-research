# Boot-critical configuration source closure — 2026-12-11

## Evidence and scope

Factory config: `diagnostics/android-stock-boot-20261130/kernel-config.txt`,
SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
Active target: `sources/linux-4.19.191-stock-reconstruction/arch/arm64/configs/bl8000_initramfs_defconfig`,
SHA-256 after this review `4cb575edae8b75d7521fde19c3f1820f9cf5c7e1071070348c72431e2457ea37`.

This is a static comparison of the source defconfig and Kconfig defaults/selects
for the early log, external initramfs, USB role/ACM, and inherited watchdog
path. It does not use a freshly resolved candidate `.config`, generated object,
or runtime result.

## Symbol closure

| Function | Factory config | Active defconfig | Source/Kconfig result |
|---|---|---|---|
| ARM64/MT6877/OF | `ARCH_MEDIATEK=y`, `MACH_MT6877=y`, `OF=y` | MTK architecture and machine are explicit; OF omitted | ARM64 Kconfig selects `OF` and `OF_EARLY_FLATTREE`; MT6877 clock and pinctrl dependencies are satisfied at Kconfig source level. |
| External compressed initramfs | `BLK_DEV_INITRD=y`, `RD_GZIP=y`, `INITRAMFS_SOURCE=""` | `BLK_DEV_INITRD=y`; the other two omitted | `RD_GZIP` defaults to y when initrd is enabled and selects `DECOMPRESS_GZIP`; `INITRAMFS_SOURCE` defaults to the empty string. Prior `populate_rootfs()` review establishes that external gzip CPIO does not require `BLK_DEV_RAM`. |
| Persistent kernel logs | `PSTORE=y`, deflate, console, pmsg, RAM backend all y | PSTORE, deflate, console and RAM backend explicit; pmsg previously absent | Added `CONFIG_PSTORE_PMSG=y`; Kconfig requires PSTORE and `fs/pstore/Makefile` includes `pmsg.o` under this symbol. Deflate default/compress options follow the selected deflate option. |
| USB ACM role path | USB, gadget, ConfigFS ACM, ACM function, MTU3 dual-role, role switch, MTK extcon and T-PHY built in | Main route symbols explicit; `USB_F_ACM` omitted | `USB_CONFIGFS_ACM` selects `USB_U_SERIAL` and `USB_F_ACM`. ARM64/OF plus selected MTK symbols satisfy the route's source dependencies. Exact symbol values remain subject to fresh Kconfig resolution. |
| Inherited watchdog | `WATCHDOG=y`, `WATCHDOG_HANDLE_BOOT_ENABLED=y`, `MEDIATEK_WATCHDOG=y` | All three explicit | `MEDIATEK_WATCHDOG` depends on `ARCH_MEDIATEK` and selects watchdog core; source initcall/handoff review is separately documented. |

The candidate selects `DEVTMPFS=y`, while factory config has it disabled. The
target defconfig is for an external initramfs and its `/dev` setup; preserve
this as an explicit candidate customization rather than silently treating it
as factory config parity. Factory also enables `BLK_DEV_RAM=y`, which the
candidate omits; it is not required for the reviewed external CPIO unpack
path. These deltas are not shown to block the audited init-to-ACM route.

## Correction and boundary

The missing `PSTORE_PMSG` selector is restored in the active target defconfig
to preserve factory pstore userspace-message support alongside the console and
ramoops backend. This is a source-config correction, not proof of `/dev/pmsg0`
runtime registration.

No missing direct selector was found in the reviewed initramfs, ACM, watchdog,
or kernel-pstore route after accounting for Kconfig `select`/`default` rules.
The static source audit does not prove a generated post-edit `.config`,
link-time inclusion/order, driver probe success, final #103 FDT, ACM bind, or
watchdog refresh on a rebuilt candidate. Full config delta and overall loading
audit remain open. No build, test, phone operation, boot, reboot, or flash was
performed.

## Factory ZRAM and ZSMALLOC follow-up (2026-12-12)

Factory Image/source review of `__mod_zone_page_state()` confirmed that its
allocator callers pass `NR_FREE_CMA_PAGES` as enum index 12. The captured
factory config has `ZSMALLOC=y` and `ZRAM=y`, which places that enum entry at
12. The active Kconfig defaults ZSMALLOC and ZRAM to off, with ZRAM depending
on ZSMALLOC; no Kconfig selects ZSMALLOC. Since the active defconfig lacked
both selectors, restored `CONFIG_ZSMALLOC=y` and `CONFIG_ZRAM=y` beside
`CONFIG_BLOCK=y`. The audit records this source-config correction in
`mod-zone-page-state-image-source-review-20261212.md`. This does not resolve or
validate a generated `.config`, and no config generation/build/test was run.
