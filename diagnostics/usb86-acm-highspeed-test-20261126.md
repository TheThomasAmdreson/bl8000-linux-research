# Тест #86: ACM gadget с kernel High-Speed cap

## Результат

В отличие от невалидного #85, #86 менял допустимую скорость в configfs driver template и composite driver на `USB_SPEED_HIGH`. Пустого runtime `max_speed` файла больше не использовали. Initramfs поднял ACM function, отложил bind на одну секунду, затем UDC успешно привязался на `1.188037 s`. MTU3 вывел `gadget (super-speed) pullup D+` на `1.187964 s`, несмотря на cap composite gadget до High-Speed. Heartbeat продолжался каждую секунду до `29.300527 s`.

Сравнение с #82, где после обычного ACM bind журнал остановился около `1.192 s`, поддерживает связь с максимальной скоростью ACM gadget: при cap High-Speed printk продолжался. Но строка MTU3 по-прежнему говорит `super-speed`, а хост не перечислил устройство; это не подтверждает фактическую negotiated скорость на разъёме и не доказывает, что физические SuperSpeed линии подключены.

Ядро использовало ту же watchdog конфигурацию, что #84: MediaTek watchdog driver выключен, поэтому экспериментальное окно закончилось на ~29.3 s. Пользователь вернул fastboot, PLLK сохранён, Alpine recovery восстановлен в `boot_a`; ACM снова доступен.

## Артефакты

- Образ: `../build/independent-kernel86-acm-highspeed/boot/bl8000-independent-usb86-acm-highspeed.img`
- SHA-256: `feacfae135611b075c129447554e3ab80c675effab73d31c483248ec40de8746`
- Pstore: `pstore-after-usb86-acm-highspeed.txt`
- PLLK до отката: `fastboot-pllk-after-usb86-acm-highspeed.txt`
- Сборщик: `../tools/build-independent-usb86-acm-highspeed.sh`

Следующий контроль #87 оставит High-Speed cap и ACM без изменений, но включит MediaTek watchdog handoff/ping. Это проверит, можно ли продлить наблюдение за пределами текущих ~30 секунд.
