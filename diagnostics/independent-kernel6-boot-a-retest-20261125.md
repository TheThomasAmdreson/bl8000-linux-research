# Повторный запуск независимого ядра #6 из boot_a — 2026-11-25

Образ `backups/boot/independent-kernel6/boot.img` был сначала передан командой `fastboot boot`. Fastboot завершил передачу сообщением `Status read failed (Protocol error)`; этот способ для текущего LK не дал пригодного теста.

После повторного ручного входа в fastboot образ #6 записан в `boot_a`:

```text
Sending 'boot_a' (5262 KB) OKAY
Writing 'boot_a' OKAY
fastboot reboot: OKAY
```

Сразу после `fastboot reboot` хост опрашивал USB каждые 0,5 секунды в течение 45 секунд. За всё это время телефон не определялся ни как MediaTek/fastboot, ни как ACM. В частности, около 31-й секунды fastboot не появился. Это не доказывает, что ядро оставалось живым: USB мог не подняться, устройство могло зависнуть либо уйти в другой режим. Причину reset этим опытом установить нельзя.

После ручного возврата в fastboot в `boot_a` восстановлен проверенный Alpine recovery `build/alpine-stock-screenoff/alpine-stock-screenoff.img` (fastboot подтвердил отправку и запись), затем выполнен `fastboot reboot`. Сначала ACM был нестабилен и serial shell находился в некорректном состоянии. После очистки состояния терминала pstore успешно прочитан и сохранён в `diagnostics/pstore-after-boot-a-retest-20261125.txt` (31,569 байт, 462 строки).

Полученная запись — Linux `4.19.191-bl8000 #6`: `Run /init`, Alpine PID 1, MTU3 deferred probe, `gadget (super-speed) pullup D+` и `Alpine ACM bound to 11201000.usb0` в `0.144120 s`. В pstore нет Oops, kernel panic или watchdog reset. Запись фиксирует успешный ранний старт и bind UDC, но не объясняет, почему хост не увидел устройство за 45 секунд, и не показывает причину последующего возврата в fastboot. Отдельные строки `watchdogd kick watchdog` прочитаны из текущего `dmesg` recovery и не относятся к независимому запуску.

Результат повторного теста — ядро из `boot_a` дошло до Alpine PID 1 и привязало ACM к UDC, но host-side USB enumeration не наблюдалась. Причина перезагрузки остаётся неизвестной.
