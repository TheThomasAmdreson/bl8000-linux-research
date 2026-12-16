# Ранняя запись printk в ramoops — образ #95

## Решение

У LK уже есть зарезервированная область pstore `0x48090000..0x4816ffff` (`0xe0000`). Её console ring размером `0x40000` начинается с `0x4811f000`: конец всей области `0x48170000` минус pmsg `0x10000`, ftrace `0x1000` и console `0x40000`. Новый carveout не нужен, и ранний логгер не меняет DT или ramoops bootargs.

Добавлен встроенный bootconsole `earlycon=blramoops`. Он напрямую пишет каждый переданный printk fragment в console ring по мере вызова консоли. Заголовок (`sig`, `start`, `size`) и циклическая раскладка повторяют Linux 4.19 `persistent_ram` без ECC, `sig=0`, поэтому последующий `ramoops_probe()` может прочитать ранние данные как прежний `console-ramoops-0`, сохранить их и очистить заголовок обычным способом.

Раннее отображение на время `early_ioremap_reset()` освобождается и сразу отображается заново через `ioremap_wc`. При probe ramoops bootconsole снимается до того, как обычный ramoops присвоит себе тот же участок; это предотвращает двойную запись. Тестовых строк/маркеров вокруг watchdog не добавлено.

## Образ #95

- Сборка: `tools/build-independent-usb95-earlyramlog.sh`
- Образ: `build/independent-kernel95-earlyramlog/boot/bl8000-independent-usb95-earlyramlog.img`
- Размер: 5,668,864 bytes
- SHA-256: `36ca0efbc7c91fc67af6666c6f73f166aa085ef6153e454fd670703ff3fde3e0`
- Kernel release: `4.19.191-bl8000-usb95-earlyramlog`, build `#92`
- Cmdline содержит `earlycon=blramoops`; в образе включены `PSTORE`, `PSTORE_RAM`, `PSTORE_CONSOLE`, watchdog core и MTK watchdog как в тесте #94.
- Образ собран и package-check пройден, прошит в `boot_a` и загружен обычным `fastboot reboot`. После теста PLLK сохранён, затем восстановлен Alpine recovery.
- Recovery вернул `console-ramoops-0`, но там остался старый #93 (`4.19.191-bl8000-usb93-from86-usb2-wdt-off`, heartbeat до `28.880760 s`); признаков #95/`blramoops` нет. Захват: `diagnostics/pstore-after-usb95-earlyramlog.txt`.
- PLLK capture `diagnostics/fastboot-pllk-after-usb95-earlyramlog.txt` (237,637 bytes) показывает `kedump: found content in expdb` и чтение `SYS_PSTORE_RAW` из offset `0x2800`, size `0xe0000` — ровно весь LK pstore carveout, в том числе наш console ring. Там же текущий watchdog tuple нулевой, retained tuple прежний `0x6 / 0x44 / 0x6`.
- Поэтому #95 **не подтверждает**, что ранняя консоль работала или не работала: после перезапуска LK читает сохранённую SYS_PSTORE_RAW область, что могло восстановить старый #93 поверх ранних данных #95. Ошибка выбора участка: будущий ранний логгер должен писать в отдельный carveout вне `0x48090000..0x48170000` и вне LK-managed expdb restore; затем его нужно извлекать отдельным pstore/readback путём.

## Про `/dev/mem` и прыжок в LK

`CONFIG_DEVMEM` может быть способом снять сырые байты отдельного carveout, если ядро recovery дошло до userspace и есть канал, чтобы передать дамп. Сам по себе он не создаёт раннюю запись и не поможет, если recovery не загрузился. Предложенный патч `cpu_soft_restart`/`drivers/jump` не нужен для этой проверки и меняет критический путь перезапуска; образ #95 его не содержит.
