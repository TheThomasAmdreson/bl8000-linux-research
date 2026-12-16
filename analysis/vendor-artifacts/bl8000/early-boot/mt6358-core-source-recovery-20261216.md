# MT6358-family core recovery candidate

Restored drivers/mfd/mt6358-core.c with its embedded nested IRQ domain driver, core headers for mt6358/mt6359, mt6359p IRQ definitions, Kconfig and Kbuild linkage. Xiaomi Ruby source is the comparator; whole-function parity is not established.

Factory sp_top_ints at Image offset 0x1e0a930 has eight 28-byte entries. IRQ top offsets are 0,1,2,3,4,5,7,8, initial hwirq bases -1, one status word each. Register tuples (en,mask,status,raw): (5144,5150,5156,5158), (6932,6940,6952,6956), (2320,2326,2332,2334), (1320,1326,1332,1334), (3122,3134,3146,3150), (3986,3992,3998,4000), (9000,9006,9012,9014), (392,398,404,406). Factory mt6359_devs at 0x1a8a2b8 contains the mt6359p-regulator child and matching compatible strings. Factory embedded config selects MFD_MT6358 and MTK_PMIC_CHIP_MT6359P.

Added allocation and hwirq index checks for IRQ descriptor setup. Android wakeup-reason tracing is conditional on CONFIG_SUSPEND_WAKEUP_REASON because that framework is absent in this tree; interrupt dispatch remains functional without the optional accounting. This is a declared integration difference, not exact factory parity. No builds or device operations.
