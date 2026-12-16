# USB ACM/configfs Kconfig and Kbuild source gates

Authority for stock selectors: `diagnostics/android-stock-boot-20261130/kernel-config.txt`.
The BL8000 factory Image SHA-256 is
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
This note checks source reachability, not the active generated `.config` or a
runtime gadget bind.

## Recovered source gate chain

| Layer | Source/Kconfig condition | Factory evidence | Reconstruction state |
|---|---|---|---|
| Android staging directory | `drivers/Makefile`: `obj-$(CONFIG_STAGING) += staging/`; `drivers/staging/Kconfig` sources Android Kconfig | `CONFIG_STAGING=y` | Added `CONFIG_STAGING=y`; without it, the `drivers/staging/android/` Kbuild is not reached. |
| Android configfs framework | `drivers/staging/android/Kconfig` is inside `if ANDROID`; `USB_CONFIGFS` selects `USB_LIBCOMPOSITE`; `USB_LIBCOMPOSITE` selects `CONFIGFS_FS` | `ANDROID=y`, `USB_CONFIGFS=y`, `CONFIGFS_FS=y` | Defconfig now includes `ANDROID=y`, `USB_CONFIGFS=y`, `CONFIGFS_FS=y`. |
| ACM | `USB_CONFIGFS_ACM` depends on `USB_CONFIGFS` and `TTY`; selects `USB_U_SERIAL` and `USB_F_ACM`. Function Kbuild compiles `usb_f_acm.o` under `USB_F_ACM` and `u_serial.o` under `USB_U_SERIAL`. | `TTY=y`, `USB_CONFIGFS_ACM=y`, with selected `USB_F_ACM=y`, `USB_U_SERIAL=y` in the stock config | Defconfig now includes `TTY=y`; the existing ACM config selector supplies the two function prerequisites through Kconfig. |
| FASTMETA wrapper | `USB_CONFIGFS_MTK_FASTMETA` depends on `USB_CONFIGFS`, `BLOCK`, `USB_CONFIGFS_MASS_STORAGE`, and `USB_CONFIGFS_ACM`; selects `USB_F_MTK_FASTMETA`. `drivers/usb/gadget/Makefile` includes `meta.o` in `libcomposite` under this config. | Stock enables `BLOCK`, ACM, mass storage, `USB_CONFIGFS_MTK_FASTMETA`, and `USB_F_MTK_FASTMETA`. | Defconfig now enables `BLOCK`, ACM, mass storage and FASTMETA; Kconfig selects the FASTMETA function object. |
| Other stock configfs functions | Individual `USB_CONFIGFS_*` options select function objects; RNDIS requires `NET`, AUDIO_SRC/MIDI require `SND`, and ACC requires `HID=y`. | Stock enables SERIAL, RNDIS, FS, ACC, AUDIO_SRC, MIDI and HID configfs options, plus UEVENT; `NET`, `SND`, and `HID` are also enabled. | These factory selectors and their direct prerequisites have been added to `bl8000_initramfs_defconfig`. |
| MediaTek ION | `CONFIG_MTK_ION` is declared inside `if ANDROID`; staging Android Makefile chooses `mtk_ion/` when enabled, else upstream `ion/`. Vendor Makefiles descend into `mtk/` and compile `ion_drv.o`. | `STAGING=y`, `ANDROID=y`, `ION=y`, `MTK_ION=y` | All four outer/inner selectors are now present in defconfig. `ion_drv.c` callback source matches the BL8000 donor by SHA-256. |
| Type-C attach/role path | Mediatek `TCPC_CLASS` selects `MTK_USB_TYPEC` and generic `TYPEC`; `TCPC_MT6360` enters its controller object. MTU3 dual-role provides the role switch; factory config explicitly enables `USB_ROLE_SWITCH`. Generic OTG config requires `PM`; `USB_PHY` provides the legacy PHY framework and selects extcon. Type-C USB3 lane switching uses `MTK_USB_TYPEC_U3_MUX[_V2]`. | Stock enables `I2C`, `I2C_MTK`, `MFD_MT6360_PMU`, `TCPC_CLASS`, `TCPC_MT6360`, `TYPEC`, `USB_POWER_DELIVERY`, `USB_ROLE_SWITCH`, both U3 mux selectors, `PM`, `USB_OTG`, `USB_PHY` and `USB_SUPPORT`, alongside MTU3 dual-role and extcon USB. | These factory selectors and direct I²C/power-supply prerequisites are now present in defconfig. |
| MT6360 PMU/PMIC providers | Mediatek root Kconfig must source `pmic/Kconfig`; root Makefile must descend into `pmic/`. For `MACH_MT6877`, the PMIC Makefile selects `mt6360/v1/`; its PMU Kconfig selects `MFD_CORE` and `RT_REGMAP`, and the factory also enables MT6360 PMIC/LDO and MT6359P main PMIC sources. | Stock enables `MTK_PMIC_NEW_ARCH`, `MTK_PMIC_COMMON`, `MTK_PMIC_CHIP_MT6359P`, `MFD_MT6360_PMU`, MT6360 charger/FLED/RGBLED/PMIC/LDO, `MFD_CORE`, and `RT_REGMAP`. | Root Kconfig/Makefile now reach the recovered donor PMIC and RT_REGMAP trees. `MTK_EXTERNAL_CHARGER_TYPE_DETECT`, `LEDS_CLASS`, and `LEDS_CLASS_FLASH` are included for the MT6360 subfeatures. These selectors were added to defconfig; effective resolution and transitive provider closure remain unverified. |
| MT6360 flashlight child | Root Kconfig sources both flashlight Kconfig files; root Makefile enters generic and Richtek flashlight subtrees. `MTK_FLASHLIGHT_MT6360` depends on `MTK_FLASHLIGHT && RT_FLASHLIGHT`; MT6360 PMU FLED selects `RT_FLASHLIGHT`. | Stock enables `MTK_FLASHLIGHT`, `MTK_FLASHLIGHT_MT6360`, and `RT_FLASHLIGHT`. | Donor flashlight subtree restored byte-for-byte and Kconfig/Kbuild hooks plus stock selectors added. Full flashlight dependency closure is not established. |
| SoC power/PMIC providers | `MTK_SCPSYS` supplies SoC power domains and selects `MTK_INFRACFG`; `MTK_PMIC_WRAP` depends on `RESET_CONTROLLER`. Both are built by `drivers/soc/mediatek/Makefile`. | Factory config enables both `MTK_SCPSYS` and `MTK_PMIC_WRAP`; `RESET_CONTROLLER` is also enabled. | Both stock selectors are now explicit in the reconstruction defconfig; source-to-Image parity of these providers remains open. |
| Kconfig-implied leaf objects | arm64 Kconfig selects `OF_RESERVED_MEM`; `PHY_MTK_TPHY` selects `GENERIC_PHY`; `USB` selects `USB_COMMON`; `USB_CONFIGFS` selects `USB_LIBCOMPOSITE`, whose function selectors pull ACM/serial, RNDIS/ethernet, mass-storage, FASTMETA, FS, MIDI, HID, ACC and audio function objects. | Factory `.config` records the resolved leaf symbols as `y`. | A focused stock-vs-defconfig scan found these leaves omitted textually but each has a source-visible select path from the enabled architecture/controller/configfs symbols. This is static Kconfig reachability only; no generated `.config` was produced. |

## Findings and limits

The previous defconfig explicitly disabled `BLOCK` and did not enable `TTY`.
Those settings prevented `USB_CONFIGFS_MTK_FASTMETA` and
`USB_CONFIGFS_ACM` from satisfying their declared dependencies, even though
their leaf config symbols were written as `y`. `STAGING` was also absent, so
the Android staging Makefile was unreachable and MediaTek ION could not be
selected. The defconfig now matches the factory selector path for these nodes.
The factory TCPC/MT6360 and USB role-switch selectors were also missing despite
MTU3 dual-role/extcon being enabled; those selectors and their direct I²C and
power-supply prerequisites are now represented. A follow-up source-path audit
found that the recovered PMIC and RT_REGMAP directories were not reachable from
the reconstruction's top-level MediaTek Kconfig/Makefile. Those source hooks
are now connected, and the MT6877 donor Makefile selects its `v1/` MT6360
implementation. A follow-up found the stock-enabled MT6360 FLED selector also
depends on the Richtek flashlight symbol, so the donor flashlight owner tree,
its Kconfig/Kbuild hooks, and factory `MTK_FLASHLIGHT*` selectors are now
restored as well. This makes the selector path statically reachable, but does
not prove generated config resolution or module-level parity.

No `olddefconfig`, generated-config comparison, compile, test, boot, or device
operation was run. Effective Kconfig resolution and remaining USB UDC/PHY/
clock supplier parity are still open. The exact #103 final FDT and runtime
FASTMETA route/ACM endpoint identity remain unproven.

## Superseding effective-config check — 2026-12-05

The preceding statement that effective Kconfig resolution had not been run is
now stale. Re-resolved the current primary defconfig through both
`bl8000_initramfs_defconfig` and `olddefconfig` into
`/tmp/bl8000-full-kconfig-review-20261205/.config` (SHA-256
`3b977a4ade8ee8ff085008b9625479fa685fe17d776fd9df810fee5ba19f47a6`). The
resolved values match the captured stock `.config` for these boot-critical
selectors: `STAGING`, `ANDROID`, `ION`/`MTK_ION`, `TTY`, `WATCHDOG`,
`WATCHDOG_HANDLE_BOOT_ENABLED`, `MEDIATEK_WATCHDOG`, `USB`, `USB_OTG`,
`USB_PHY`, `USB_MTU3`/`USB_MTU3_DUAL_ROLE`, `USB_GADGET`,
`USB_CONFIGFS_ACM`, `USB_CONFIGFS_MTK_FASTMETA`, `USB_ROLE_SWITCH`,
`EXTCON_MTK_USB`, `TCPC_CLASS`, `TCPC_MT6360`, `MTK_USB_TYPEC` and its U3
muxes. The same resolved config also retains the Android storage selectors
listed in the UFS closure report. This closes the configuration-resolution
gate for those named selectors only; it does not prove object/source parity,
provider probe success, the #103 final-FDT values, ACM role activation, or
watchdog runtime handoff. No kernel compilation, test, phone, flash or reboot
was performed. The UDC/PHY/clock supplier and exact Image-to-source review
remain open.
