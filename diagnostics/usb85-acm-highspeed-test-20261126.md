# Тест #85: невалидная попытка ограничить ACM gadget до High-Speed

Тест не дошёл до создания ACM gadget. Initramfs попробовал записать `high-speed` в `/sys/kernel/config/usb_gadget/bl8000/max_speed`, но в этой версии configfs такого атрибута нет. `fail()` завершил PID 1, и ядро записало `Kernel panic - not syncing: Attempted to kill init! exitcode=0x00000100` на `0.205664 s`. Поэтому этот результат ничего не говорит о High-Speed/USB 2.0 и ACM endpoints.

После запуска пользователь вернул телефон в fastboot. PLLK сохранён в `fastboot-pllk-after-usb85-acm-highspeed.txt`; Alpine recovery восстановлен в `boot_a`. Pstore #85 — `pstore-after-usb85-acm-highspeed.txt`.

Корректное ограничение задаётся в kernel configfs template/composite driver, а не через runtime configfs-файл. Следующая попытка #86 меняет только `max_speed` для configfs gadget на `USB_SPEED_HIGH`, оставляя конфигурацию watchdog такой же, как в #84.
