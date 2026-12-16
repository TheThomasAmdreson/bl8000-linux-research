# Current stock-config remap after source recovery — 2026-12-08

## Inputs and method

Compared the saved runtime stock config
`build/stock-config-audit/.config` (SHA-256
`cddf37c99e29385c9186e38fc2abf67c157d33f4444f2dc3437f8da58d296a35`) with the
current active reconstruction Kconfig. The stock config was copied to
`/tmp/bl8000-stock-remap-20261208/.config` and normalized with `olddefconfig`;
the resulting file SHA-256 is
`4acca67a120468849d84ad2cf859c658611c9da66291ae8e43df37ff8ece82b8`.
Only Kconfig resolution was performed. No object or Image was built.

The comparison counts selected `y`/`m` separately from numeric/string values.
It finds 1,638 selected stock symbols and 1,435 selected symbols after remap.
There are 211 stock-selected symbols that are absent or not selected in the
remapped config, 28 non-boolean stock values whose symbols are absent, and 8
symbols selected by the remap but not selected in the stock config. The
row-level inventory is
`stock-config-kconfig-remap-current-20261208.tsv`.

This name-based remap is a gap index, not a feature-completeness verdict.
Several vendor names differ from the active tree's generic or renamed Kconfig
symbols; every boot-relevant row still needs source/Kbuild and Image evidence
before it can be called absent or intentionally excluded.

## Boot/log path selectors confirmed in the current active defconfig

The active BL8000 initramfs config now resolves these related selectors:

- ARM64 GPIO range `ARCH_NR_GPIO=256`; ARM64 DMA/IOMMU and the 2-MiB IOVA
  alignment cap.
- MTK scheduler extension, CPU preference, big-task migration and idle-balance
  enhancement.
- Watchdog core, inherited-boot handling and MediaTek watchdog driver.
- MTK UFS host and audited UFS feature/crypto selectors.
- USB MTU3 dual-role, USB role switch, ConfigFS ACM, and MTK Type-C/U3 mux.

The active defconfig's resolved `.config` SHA-256 is
`eb99a4ad488f17649f53bd1e722f3763ea757d9d26c5e742aa8773e17cac3e87`.
This confirms Kconfig visibility/dependency resolution for those names; it
does not prove source compilation, selected-object parity, probe success, or
the final LK FDT.

## Concrete ARM64 GPIO option correction

The captured stock config and same-device BL8000 source candidate define
`ARCH_NR_GPIO=256` under ARM64. The active reconstruction defined it only in
`arch/arm/Kconfig`, which ARM64 does not source. Consequently the prior active
Kconfig output omitted the option and `asm-generic/gpio.h` used its fallback
of 512. Added the matching integer option to active `arch/arm64/Kconfig` and
selected 256 in `bl8000_initramfs_defconfig`. Both fresh config resolutions
now emit `CONFIG_ARCH_NR_GPIO=256`.

This restores the legacy GPIO number-space constant for source/config parity;
it does not itself establish a GPIO-related boot failure. No build, test,
boot, reboot, flash, or device operation was performed.
