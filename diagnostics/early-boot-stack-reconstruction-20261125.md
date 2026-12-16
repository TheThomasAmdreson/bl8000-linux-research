# Ранний стек BL8000: CPU, память и USB

Срез статического анализа сохранённого штатного ядра и сравнение с независимым Linux 4.19.191 и Xiaomi Ruby MT6877. Это отчёт по текущей реконструкции; код Xiaomi не считается исходником Blackview.

## Артефакты и происхождение

- Сохранённый `backups/boot/boot_a.img`: SHA-256 `0759ee8eccce886bfe58087d3994c787830d4c2cafe75098d1937a7002f3076a`. Это boot активного слота из состояния с Magisk; образ раздела не объявляется чистым заводским.
- Извлечённый сжатый kernel: SHA-256 `96e0b4d44f846fb1960b6048e97ceb358fe60089a6485c18a500fa6f55f812a7`. Несжатый штатный ARM64 Image: SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`, 32,860,160 байт. Этот же Image уже сохранён как `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`.
- В образе есть штатная таблица kallsyms на 168,096 символов. Извлечение проверяет границы и контрольные marker-значения; адреса в приложенных `.s` — смещения внутри Image, не адреса с учётом runtime KASLR.
- Штатный live DTB: `diagnostics/alpine-stock-20261125/live.dtb`, SHA-256 `335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`. Это снятое runtime-дерево, а не авторский исходный DTS.

## Что уже установлено по границе LK → Linux

**CPU.** Live DT описывает восемь Cortex-A55 и PSCI 1.0 с методом `smc`; штатный kernel содержит `cpu_psci_cpu_boot`. Следовательно, LK передаёт исполнение первичному CPU, а запуск вторичных ядер Linux делает через PSCI/EL3. В самостоятельном ядре для этого нужны корректные ARM64/PSCI настройки и совместимый DT. Восстанавливать DDR training или холодный запуск SoC из Linux здесь не требуется: DRAM и загрузка Image в RAM происходят до входа ядра. Kernel-side `dramc_probe` в бинарнике относится к драйверу/опросу DRAM-контроллера после старта Linux, это не preloader memory training.

**Карта памяти.** В штатном live DT есть 44 прямых дочерних узла `/reserved-memory`, включая 32 узла `mblock-*`; часть областей задана фиксированным `reg`, часть — как динамические пулы. При лимите массива из 32 записей это дерево больше лимита. В независимом дереве [of_reserved_mem.c](../sources/linux-4.19.191/drivers/of/of_reserved_mem.c) лимит уже 64. Это адресно устраняет известную причину переполнения таблицы, но исправление пока не подтверждено загрузкой #9: PL/LK после теста не сохранил новый переход к ядру и свежего pstore нет. Логи #6 показывали повторяющееся предупреждение `not enough space all defined regions`; это совместимо с лимитом 32, хотя сами старые логи не доказывают единственную причину сбоя.

**Зарезервированные области и LK.** LK/preloader уже передают ядру готовую карту RAM и размещённые области. Linux разбирает memory и reserved-memory из FDT, заносит области в memblock и настраивает reserved-memory pools до обычных драйверов. Статический дизассемблированный код `__reserved_mem_reserve_reg`, `fdt_init_reserved_mem`, `__reserved_mem_alloc_size` и `__reserved_mem_init_node` приложен ниже. Успешная загрузка #6 показывает, что сообщение LK `reserved_memory_conflict_check ... fatal error` само по себе не означало остановку перед handoff: тогда LK всё-таки передал управление ядру.

## USB: штатная цепочка и разница с #6

В runtime DT контроллер — `mediatek,mtu3` по `0x11201000` (IPPC `0x11203e00`), PHY — `mediatek,generic-tphy-v2` по `0x11e40000`; у SSUSB задан `dr_mode = "otg"` и `usb-role-switch`. Отдельный узел `mediatek,extcon-usb` связан с зарядным устройством MT6360 и SSUSB. DT также содержит MT6360 Type-C/PD узел.

Штатный журнал показывает последовательность: MTU3 и PHY проходят probe; затем Type-C/BC1.2 определяют подключение и VBUS; extcon переключает контроллер в device; PHY включается и контроллер делает pull-up D+. По сохранённому сравнению временные отметки — примерно 0.789 с для первоначального MTU3 probe и 2.2–2.46 с для VBUS/роли/pull-up.

В независимой #6 ACM gadget включился существенно раньше — около 0.144 с, до зафиксированного события `VBUS_VALID`. Это показывает, что низкоуровневый MTU3 gadget способен подняться, но режим и порядок включения отличаются от штатной OTG/Type-C цепочки. Ранее в проекте также зафиксировано, что старый vendor extcon при включении в независимую конфигурацию уходит в defer/retry и повреждает список device connections; поэтому переносить его целиком без адаптации нельзя.

По символам и дизассемблированию stock Image восстановлены процедуры:

- `mtk_tphy_probe` — разбор ресурсов/инициализация PHY;
- `mtu3_probe` и `ssusb_clks_enable` — получение ресурсов MTU3, включение clock-набора;
- `mtk_usb_extcon_probe`, `mtk_usb_extcon_update_role`, `ssusb_role_sw_set` — старый MediaTek extcon и переключение роли;
- MT6360 TCPC/PD присутствует в штатной конфигурации и live DT, но в этом отчёте машинный код всего PD policy engine ещё не восстановлен.

Полные машинные диапазоны сохранены в `analysis/vendor-artifacts/bl8000/early-boot/`:

- `tphy-probe.s`, `mtu3-probe.s`, `ssusb-clocks-enable.s`;
- `extcon-probe.s`, `extcon-update-role.s`, `ssusb-role-switch.s`;
- `reserved-mem-scan.s`, `reserved-mem-init.s`.

## Сопоставление деревьев

`sources/bl8000-linux-4.19` — worktree Xiaomi `ruby-s-oss`, а не найденное дерево Blackview; `sources/xiaomi-kernel-ruby` указывает на тот же Git commit `914ba8403bb3a957ed37b99dcecdbafce9d16121`. В проектной документации прямо запрещено собирать/прошивать Xiaomi-derived ядро на BL8000. Xiaomi применяем только как источник сравнения кода для родственного MT6877.

| Подсистема | Независимое `sources/linux-4.19.191` | Xiaomi MT6877 reference | Что следует переносить/сверять |
|---|---|---|---|
| ARM64 CPU/PSCI | Общий ARM64/PSCI код Linux 4.19; CPU описывается DT | В основном тот же базовый Linux-код и MT6877 DTS | Не копировать SoC bootloader в kernel; сверить PSCI, CPU topology и фактические DT значения |
| DRAM / memblock | Общий FDT/memblock; лимит reserved-memory уже 64 | MTK vendor BSP со своими резервами/совместимостями | Брать карту из BL8000 live DT; не подставлять Xiaomi физические диапазоны |
| MTU3 | Базовые `drivers/usb/mtu3`; есть рабочий независимый gadget путь | MTU3 расширен MediaTek для MT6877/OTG и управления питанием | Сверить вызовы/порядок `mtu3_probe`, clock, PHY и role switch; не переносить Android-хуки без нужды |
| PHY | Generic T-PHY плюс BL8000 NVMEM/калибровочные доработки | Generic MTK T-PHY; Xiaomi checkout содержит и отдельный MT6877 PHY source, но сохранённый stock config выключает `CONFIG_PHY_MTK_USB`, поэтому его участие в stock path не предполагается | Сохранить BL8000 значения калибровки; сверить регистровые последовательности с дизассемблированием |
| USB clocks | Независимая реализация subset `clk-mt6877-usb.c`, восстановленная в проекте по stock Image | Полный Xiaomi clock provider MT6877 | Сверять значения родителей/делителей и состояние LK; существующая реализация держит LK rates и имеет защёлку для AXI при ошибке probe |
| Type-C/PD/extcon | MTK `extcon-mtk-usb`, MT6360 TCPC и vendor Type-C стека отсутствуют | Есть `drivers/misc/mediatek/extcon/`, `typec/tcpc/`, MT6360 и mux/switch драйверы | Это главный отсутствующий слой для повторения штатного OTG-порядка; начать с минимального role/VBUS/BC1.2 пути и учесть уже найденный extcon баг |

В независимом дереве уже есть собственные точечные изменения: USB clock subset, чтение LK devinfo для PHY calibration, T-PHY изменения и лимит reserved-memory. Их состояние описано в текущем независимом defconfig и исходниках; Xiaomi дерево не следует использовать как замену этим целевым изменениям.

## Следующие шаги реконструкции

1. Повторить проверку лимита памяти только после подтверждённой передачи управления: нужен новый PL/LK dump и свежий pstore с версией #9 или новее. Без этого нельзя считать проблему RAM закрытой.
2. Сопоставить дизассемблированный `mtu3_probe` и clock/PHY вызовы со штатным dmesg и соответствующими Xiaomi functions; проверить совместимость конкретных драйверных предпосылок с независимым ядром.
3. Для USB сначала оставить рабочий минимальный gadget и согласовать роль с VBUS/PHY, затем добавить адаптированный role-switch/Type-C слой. Не включать прежний MTK extcon «как есть» из-за зафиксированной ошибки defer/retry.
4. Продолжить дизассемблирование MT6360 TCPC и BC1.2 только если минимальный USB role-switch не воспроизводит штатное подключение. В этом ходе ещё не восстановлен исходный C для всего драйвера и не доказана эквивалентность Xiaomi implementation бинарнику Blackview.

## Evidence limits

Machine code establishes observed control flow and constants in this saved Image; it does not prove source-file provenance or runtime register values. Runtime logs begin after part of the earliest boot, so they do not expose every FDT scan/initcall. The live DT is the best board-specific map currently saved, but its overlay history and exact relationship to the boot-time FDT are not fully known. No phone state was changed during this static analysis.
