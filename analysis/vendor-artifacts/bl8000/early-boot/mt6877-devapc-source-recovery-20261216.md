# MT6877 DEVAPC recovery

Restored drivers/soc/mediatek/devapc/{devapc-mt6877.c,.h,devapc-mtk-multi-ao.c,.h}, public API header, and local Kconfig/Makefile. This is the factory ARCH_V2 implementation; DEVAPC_LEGACY is also enabled in embedded config but the donor Makefile selects multi-AO when the legacy platform subdirectory is absent. No legacy duplicate driver is invented.

Factory platform probe 0xffffff80086e5578 passes mt6877_data at 0xffffff8009e174f8 to common probe 0xffffff80086e2a20. Bounded raw common probe maps each slave type index using of_iomap. Factory mt6877_devapc_pds at Image offset 0x19e4e10 decodes to 0,1024,2304,2308,2312,3840,3872,3888,3856. Device table validation compared every scalar, name string and enable flag against Image, stride32: infra473 entries @0x1d8fe50, peri172 @0x1d93970, peri2 229 @0x1d94ef0, peri_par68 @0x1d96b90; zero mismatches.

Xiaomi Ruby source used as comparator. Master-decode and violation-handler control flow is restored as source candidate, not claimed fully instruction matched. Added explicit slab/delay includes and NULL device-node check. No compilation or device action.

Parent linkage: drivers/soc/mediatek/Kconfig source drivers/soc/mediatek/devapc/Kconfig; drivers/soc/mediatek/Makefile obj-$(CONFIG_MTK_DEVAPC) += devapc/. Defconfig MTK_DEVAPC=y DEVAPC_LEGACY=y DEVAPC_ARCH_V2=y DEVAPC_MMAP_DEBUG=y DEVAPC_MT6877=y (all factory).
