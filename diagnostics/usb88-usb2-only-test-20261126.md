# USB #88 аппаратный прогон

- Устройство `BL8000EEA0005007` обнаружено в fastboot.
- `fastboot flash boot_a build/independent-kernel88-usb2-only/boot-bl8000-usb2-only.img`: Sending и Writing завершились `OKAY`.
- `fastboot reboot`: `OKAY`.
- После reboot USB/fastboot не появился в опросах. ACM отсутствует; `adb` не смог стартовать в окружении (`/dev/bus/usb` отсутствует). Свежий pstore снять невозможно.
- Результат не доказывает ни конкретный panic, ни причину остановки. Образ #88 остаётся в `boot_a`; при следующем fastboot нужно восстановить `build/alpine-stock-screenoff/alpine-stock-screenoff.img`, затем проверить ACM и pstore.

Tested image SHA-256: `6f503b5dea9075f9510a171d87ea8466f2d9e71e6ddb15e83b44b5702bf9464a`.

## Восстановление

После возвращения аппарата в fastboot Alpine recovery успешно записан в `boot_a` (Sending/Writing OKAY), затем выполнен `fastboot reboot` (OKAY). После загрузки хост кратковременно увидел USB gadget `1d6b:0105` и `/dev/ttyACM0`; при попытке открыть ACM устройство уже исчезло, позднее `lsusb` снова не смог инициализировать libusb (`-99`). Успешность записи recovery подтверждена fastboot, но устойчивый ACM-сеанс и pstore не подтверждены.

## Повторная проверка recovery

После сообщения пользователя, что телефон загружен нормально, ACM-консоль ответила. Текущие данные: Alpine Linux 3.24.3; Linux `4.19.191+ #1 SMP PREEMPT Mon Jan 8 11:37:06 CST 2024`; uptime 250.66 s. `/sys/kernel/config/usb_gadget/bl8000/UDC` содержит `usb0`, `/sys/class/udc/usb0/state` — `configured`; shell доступен по ACM. Значит, восстановленный Alpine recovery и USB gadget запущены. `console-ramoops-0` содержит старый лог #86 (`ACM High-Speed`, heartbeat до 29.300527 s), не использовать его как лог текущей загрузки или #87. По #87 отдельный отчёт прямо фиксирует отсутствие свежего marker и подтверждения watchdog handoff. UDC sysfs `speed` отсутствует, поэтому negotiated USB speed этой проверкой не определён.
