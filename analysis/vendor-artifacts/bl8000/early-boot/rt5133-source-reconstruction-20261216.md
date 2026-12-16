# RT5133 source reconstruction candidate

Restored previously absent drivers/regulator/rt5133-regulator.c using the MediaTek Xiaomi Ruby comparator and the narrow public interrupt event header at include/linux/regulator/rt5133-event.h. No generic Makefile/Kconfig edits (parent owns them).

Factory Image contains probe at 0xffffff80086f9c84, regmap HW write at 0xffffff80086fa418 and HW read at 0xffffff80086fa4e8, DT match table 0xffffff8009a65980 and regulator descriptors 0xffffff8009a65c78. All three eight-entry voltage tables match exact bytes at Image offsets 0x19e6740, 0x19e6760, 0x19e6780. Write entry confirms variable buffer length count+3. Full callback/probe parity is not established.

Includes custom CRC8 I2C regmap bus, nine regulator descriptors (base plus eight LDOs), GPIO controller, IRQ dispatch, notifier and local debugfs. Integration: REGULATOR_RT5133 bool/tristate depends I2C, select REGMAP_I2C and CRC8; obj-$(CONFIG_REGULATOR_RT5133) += rt5133-regulator.o. GPIOLIB required for GPIO provider.

Safety differences from comparator: allocation null check in notifier registration, devm ownership retained on registration failure (removed broken cleanup loop), callback NULL and index bounds checks. No build, compile or device operations. Debugfs lifetime and complete target callback parity remain to be resolved.

## Teardown follow-up

Added devm debugfs removal action after initialization; recursive removal now targets only this device directory, preserving the shared ext_dev_io root and dropping borrowed lookup references. The allocated debug buffer is freed on root creation failure. These are reconstruction lifetime fixes, not claimed stock behavior.

Moved IRQ registration after regulator notifier registration, so devm release disables/frees and synchronizes the threaded IRQ before unregistering notifier resources and regulators. Added a managed interrupt-mask action before IRQ acquisition; it masks the chip on unmask/request failures and teardown while regmap remains alive. The driver has no workqueue or delayed-work item to cancel. No build was run.
