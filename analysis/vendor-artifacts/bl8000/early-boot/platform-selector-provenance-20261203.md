# MediaTek platform selector provenance (2026-12-03)

Do not collapse `CONFIG_MACH_MT6877` and `CONFIG_MTK_PLATFORM` into one SoC
label. The captured stock-config audit records the pair
`MACH_MT6877=y`, `MTK_PLATFORM="mt6853"`; the project audit notes that they
serve different architecture and vendor include/Kbuild paths. Factory Image
and DT evidence independently identifies MT6877 clock/watchdog compatibles,
but that alone does not prove the string selector must also be `mt6877`.

An attempted change to `CONFIG_MTK_PLATFORM="mt6877"` was immediately
reverted after checking the captured stock config. The active defconfig
therefore remains at the captured value `mt6853`. The prior Kconfig resolution
is not invalidated by this attempted edit because no Kconfig resolution was
run during the attempt and the selector has been restored.

The MTK IOMMU in-order-write predicate is independently explained by its
transitive includes: `mach/mt_iommu.h` reaches
`dt-bindings/memory/mt6877-larb-port.h`, which defines
`APU_IOMMU_INDEX=1`. The selected MT6853 path also reaches that shared
binding. For the Image's accepted IDs 0/1, the source condition is equivalent
to the Image's `m4uid != 0` predicate. Continue to treat the platform-selector
provenance as open until the captured config's provenance and both selector
roles are separately established.
