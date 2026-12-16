# MTK watchdog `start` callback: stock Image to reconstruction

Date: 2026-12-01  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Function and ABI

KALLSYMS names `mtk_wdt_start` at runtime `0xffffff8008140048` (Image offset `0x000c0048`). It is the `.start` callback in `mtk_wdt_ops`; AArch64 ABI input `x0` is `struct watchdog_device *wdt_dev`. The full surrounding function bytes are preserved in `analysis/vendor-artifacts/bl8000/watchdog-driver.s`.

The body performs these operations in order:

1. Load the driver-private pointer from `wdt_dev + 0x80`, then the mapped WDT base from private data `+0xa8`.
2. Load `wdt_dev->timeout` from `+0x34`; construct `0x8 | (timeout << 11)` and write it to WDT `base + 0x04` (`WDT_LENGTH`).
3. Write reload key `0x1971` to `base + 0x08` (`WDT_RST`).
4. Read `WDT_MODE` at `base + 0x00`, OR `0x22000001` (`WDT_MODE_KEY | WDT_MODE_EN`), and write it back. The instruction sequence does **not** clear the IRQ or DUAL bits.
5. Call the atomic OR helper at Image offset `0x5ce840` with `x0=8`, `x1=wdt_dev + 0x90` (`&wdt_dev->status`). The helper body at `0x5ce840` uses `ldxr`, `orr`, `stxr`; this sets mask `8`, i.e. `1 << WDOG_HW_RUNNING` where `WDOG_HW_RUNNING` is bit index 3 in this tree's `include/linux/watchdog.h`.
6. Return zero.

The relevant raw instructions in `watchdog-driver.s` are `0xc0048..0xc00d8`. The separate atomic helper is at `0x5ce840..0x5ce854`; its observed arguments disambiguate its mask-based ABI from the bit-index form of the generic Linux `set_bit()` API.

## Reconstruction correction

`sources/linux-4.19.191-stock-reconstruction/drivers/watchdog/mtk_wdt.c` previously cleared `WDT_MODE_IRQ_EN | WDT_MODE_DUAL_EN` and omitted the status update. Both differences contradicted this stock callback. It now preserves the read MODE value except for ORing EN/key, then calls `set_bit(WDOG_HW_RUNNING, &wdt_dev->status)`. The timeout/reload sequence remains expressed through `mtk_wdt_set_timeout(wdt_dev, wdt_dev->timeout)`, whose body matches the observed LENGTH/RST writes and returns zero.

The exact instruction listing can contain additional compiler barriers and inlining not represented by source-level spelling. This review establishes the observed register/status semantics and argument mapping; no compilation was run, so object-level parity remains unverified.

## Scope boundary

This closes the `start` callback's MODE/status mismatch only. It does not establish that `mtk_wdt_start` ran during attempt #103, attribute the #103 reset, prove LK's last watchdog kick time, or close the rest of the boot path. The corrected BL8000 defconfig selects `CONFIG_WATCHDOG=y`, `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y`, and `CONFIG_MEDIATEK_WATCHDOG=y`, matching the extracted stock config; that is configuration evidence, not a build/runtime result.


## Primary kernel6 defconfig follow-up — 2026-12-03

The primary `sources/linux-4.19.191-kernel6/arch/arm64/configs/bl8000_initramfs_defconfig` did not contain watchdog selections even though the separate stock-reconstruction defconfig and extracted factory config do. Added `CONFIG_WATCHDOG=y`, `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y`, `CONFIG_MEDIATEK_WATCHDOG=y`, and `CONFIG_RESET_CONTROLLER=y` to the primary defconfig. Kconfig inspection confirms `WATCHDOG_HANDLE_BOOT_ENABLED` is a boolean under the watchdog menu, `MEDIATEK_WATCHDOG` depends on the already selected `ARCH_MEDIATEK` and selects `WATCHDOG_CORE`, and `drivers/watchdog/Makefile` links `mtk_wdt.o` for that symbol. This closes the source-config omission for the inherited watchdog service path; generated `.config`, candidate object parity and successful probe remain unverified. No build or device operation was performed.
