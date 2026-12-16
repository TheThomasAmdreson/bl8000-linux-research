# Тест #78: TCPC/Type-C без USB-контроллера

## Результат

Образ #78 загрузил ядро и initramfs до PID 1. В pstore есть 30 heartbeat-маркеров, последний на `29.273956` с начала загрузки; затем лог заканчивается без panic/oops. Это согласуется с прежним наблюдением: при отключённой USB data path система живёт до примерно 30 секунд, после чего срабатывает унаследованный LK watchdog.

Первичное чтение лога сужало проблему #70/#76 до включённого USB-controller пути. Полный разбор обнаружил конфигурационный конфаундер: в #78 отсутствуют `CONFIG_MFD_SYSCON`, `CONFIG_REGMAP` и `CONFIG_REGMAP_MMIO`, хотя они включены в #70. Из-за этого не создаются системные regmap/clock providers, все 12 I²C контроллеров не получают основной clock, а TCPC-клиент не может работать. Поэтому #78 подтверждает, что ядро без USB data controller доходит до PID 1, но пока не является чистым тестом работающей TCPC/PD обвязки против USB controller.

## Конфигурация и образ

- База: контрольная конфигурация #70; watchdog отключён.
- Оставлены TCPC/MT6360, Type-C, MTK USB Type-C, extcon и USB role switch.
- Выключены USB core, USB gadget, XHCI, MTU3, MTK T-PHY и USB clock MT6877.
- Использован минимальный headless initramfs с PID 1 и heartbeat в `/dev/kmsg`.
- Образ: `build/independent-kernel78-tcpc-only/boot/bl8000-independent-usb78-tcpc-only.img`.
- SHA-256: `c58a2fbaeb7f3aa62b2c43225a60a34ead22c81155df6521009d9a0ffba43b2d`.

## Подтверждения pstore

- `0.158095`: initramfs достиг PID 1.
- `0.158181`–`29.273956`: heartbeat 1–30, интервал около 1.004 секунды.
- TCPC class init, Type-C init и role-switch core регистрируются около `0.0416`, но это только общие классы ядра.
- 11 предупреждений `OF: reserved mem: not enough space all defined regions`: в Linux 4.19 таблица `reserved_mem[]` ограничена 32 узлами, а дерево содержит больше. Поздние reserved-memory узлы не сохраняются/не обрабатываются этим проходом; нельзя считать карту reserved memory полностью применённой.
- CPU6 и CPU7 имеют другой MIDR и другой набор CPU feature bits, чем CPU0–5. Это ожидаемо для big.LITTLE, все 8 CPU онлайн; сообщение само по себе не фатально, но надо проверить, что ядро правильно распознаёт кластеры/совместимые CPU features.
- Два `sysfs_warn_dup`: `/devices/platform/1602f000.vdec` и `/devices/platform/17020000.venc` повторно добавляются при `of_platform_default_populate_init`. Это предупреждения о дублировании платформенных устройств, не panic; такие же сообщения уже были в контрольном #70.
- `hwirq 0xd9 is too large for :pinctrl` вызывает kernel WARNING при создании OF-устройства. Это проблема IRQ-domain/описания прерывания в DT или pinctrl mapping; точный узел пока не установлен.
- Несколько clock-wrapper драйверов сообщают `Cannot find regmap ...: -524`. В #78 это объясняется отсутствием `MFD_SYSCON`/REGMAP в `.config`.
- Все 12 I²C контроллеров заканчивают `could not get clock ...:main`, `cannot get main clock`, probe error `-2`; дополнительно `Cannot find dma_node` и `[I2C]No clk_compatible(-22)`. Отсутствующие syscon/regmap providers объясняют как минимум отказ main clock; без работающего I²C TCPC не мог подключиться. #79 подтвердил main-clock зависимость, а #80 показал дополнительную зависимость I²C DMA clocks от infracfg provider.
- `rt-pd-manager ... get tcpc dev fail` и `mtk-extcon-usb ... failed to get usb role` — каскадное следствие отсутствующего TCPC и USB role provider в этой конфигурации, а не самостоятельное доказательство поломки этих драйверов.
- `cacheinfo: Unable to detect cache hierarchy for CPU 0` (`-2`) — неполное описание cache topology в DT/ожиданиях этого ядра; CPU boot продолжается.
- `Warning: unable to open an initial console` ожидаемо для headless initramfs: заданные `tty0`/`ttyS0` не предоставили консоль, heartbeat всё равно пишет через `/dev/kmsg`.
- `OF: reserved mem` warnings повторяются для нескольких узлов, но не обрывают этот тест; это, однако, отдельная существенная ошибка совместимости дерева и ядра.
- Полный захват: [`pstore-after-usb78-tcpc-only.txt`](pstore-after-usb78-tcpc-only.txt).

## Состояние телефона

После тестовой загрузки прошит контрольный `build/alpine-stock-screenoff/alpine-stock-screenoff.img` в `boot_a` и загружен Alpine recovery. Pstore считан с ACM-консоли. Исправление #79 включило syscon/regmap, но отключило `COMMON_CLK_MT6877_USB`, который в этом дереве также предоставляет infracfg clocks; поэтому #79 всё ещё не поднял TCPC. Успешное продолжение исследования — #80 и #81: см. [`usb80-tcpc-clockprovider-test-20261126.md`](usb80-tcpc-clockprovider-test-20261126.md) и [`usb81-headless-full-stack-test-20261126.md`](usb81-headless-full-stack-test-20261126.md).
