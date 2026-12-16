# Тест #94: штатные timer/scheduler options + MTK watchdog

## Сборка

- База: build recipe #91, независимый kernel70, USB2-only DTB и Alpine delayed-ACM initramfs.
- Включены `CONFIG_HIGH_RES_TIMERS=y`, `CONFIG_NO_HZ=y`, `CONFIG_PREEMPT=y`, `CONFIG_WATCHDOG=y`, `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y`, `CONFIG_MEDIATEK_WATCHDOG=y`.
- Образ: `build/independent-kernel94-timers-watchdog/boot/bl8000-independent-usb94-timers-watchdog.img`.
- Размер: 5,666,816 bytes; SHA-256: `9061a2edf4937b52c4fcb487fb21b373f9fc9e4e4c5d03cb31dedab0e1d50421`.
- Фактический `.config` проверен после `olddefconfig`; все шесть перечисленных опций равны `y`. В package-check payload побайтно совпали с kernel, ramdisk и DTB до упаковки.

## Аппаратный запуск

- Пользователь подтвердил fastboot. #94 записан в `boot_a` (`Sending OKAY`, `Writing OKAY`) и запущен через `fastboot reboot` (`OKAY`).
- Во время примерно 70 секунд наблюдения хост не видел ACM или fastboot. Пользователь сообщил, что телефон оставался на Orange State, затем вручную вернул его в fastboot.
- Снят PLLK dump: `fastboot-pllk-after-usb94-timers-watchdog.txt`. В текущих полях LK `wdt_status=0`, `fiq_step=0`, `exp_type=0`; в сохранённых полях остаётся старый tuple `0x6/0x44/0x6`. Это не подтверждает watchdog reset от #94. Dump снят после ручного входа в fastboot и не содержит достоверной kernel-side точки остановки.
- В `boot_a` восстановлен проверенный `build/alpine-stock-screenoff/alpine-stock-screenoff.img`; fastboot flash/reboot успешны, ACM recovery вернулся.
- Сохранён pstore через ACM: `pstore-after-usb94-timers-watchdog.txt`. Его banner — `4.19.191-bl8000-usb93-from86-usb2-wdt-off`, а последние строки heartbeat — #93 до `28.880760 s`. Ни banner #94, ни его initramfs marker в pstore нет. Это stale #93, а не результат #94.

## Вывод

Включение штатных `HIGH_RES_TIMERS`, `NO_HZ` и `PREEMPT` не привело к появлению доступного свежего pstore в этом прогоне. Тест остаётся неразрешённым: отсутствие #94 в pstore не показывает, дошёл ли kernel до watchdog probe, либо запись снова пропала. Orange State и PLLK текущего fastboot не дают точного reset cause. Телефон восстановлен в Alpine recovery; ACM работает. ADB для обнаружения/диагностики Linux не использовался.
