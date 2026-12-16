# Main PMIC regulator source reconstruction (2026-12-16)

Target: vendor-4.19.Image, SHA-256 d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35.

Added drivers/regulator/mt6359p-regulator.c, include/linux/regulator/mt6359p-regulator.h and include/linux/mfd/mt6359p/registers.h from the MediaTek Ruby comparator; integrated REGULATOR_MT6359P with the separately restored MFD_MT6358 provider. This is a reconstruction candidate, not an authenticated original source revision.

The factory mt6359_regulator_probe at 0xffffff80080c353c uses chip regmap +8, a 41-entry table, descriptor +0x90, entry stride 0x258, and constraints +0x1b0. Factory init_data at offset 0x1961958 is {10,41,0xffffff8009d8fce8}. The read-selector assembly at 0xffffff80080c3a24 confirms DA register/mask/shift at entry +0x228/+0x22c/+0x230.

analysis/scripts/check_mt6359p_factory_tables.py decodes source macros without a compiler. It confirms all 41 names and all eleven DA/status/mode/LP register, mask and shift fields per regulator against the actual factory table. Thirty referenced voltage/range arrays also match the target bytes via pointers in the factory descriptors. This does not establish parity of every descriptor field or callback body.

Deliberate integration differences: initialize overcurrent delayed_work before enabling the IRQ, propagate EPROBE_DEFER, defer without parent regmap, do not report an overcurrent for a failed enabled-state read, and install devres teardown to disable IRQ and cancel delayed work. These are source safety changes, not claims about factory behavior or the historical boot failure.

RT5133 is also connected in regulator Kconfig/Makefile and the bring-up defconfig; its separate source note records evidence and cleanup differences. MT6877 PPM Kbuild route is restored with the explicit MT6877 object/header selection. No compilation, kernel build, configuration generation, phone operation or runtime test was performed.
