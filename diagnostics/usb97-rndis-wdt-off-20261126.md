# USB test #97: recovery composite gadget, kernel watchdog disabled

## Образ

- Основа #93: независимое 4.19.191, USB2-only DTBO, High-Speed cap.
- `CONFIG_WATCHDOG` отключён; `CONFIG_MEDIATEK_WATCHDOG` и `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED` не включены.
- Configfs gadget повторяет recovery: ACM + RNDIS, VID:PID `1d6b:0105`, те же MAC и строки производителя/устройства. UDC привязывается через секунду после настройки.
- RNDIS добавлен в kernel config вместе с `CONFIG_NET=y`.
- Образ: `build/independent-kernel97-from86-usb2-rndis-wdt-off/boot/bl8000-independent-usb97-from86-usb2-rndis-wdt-off.img`.
- Размер 5,898,240 bytes; SHA-256 `bfff53fa7c8360aa8c214422acfe7af350dd8cf04fc29c1b58b6d4657501f603`.

## Запуск и результат

Образ записан в `boot_a` и загружен обычным `fastboot reboot`. Хост не увидел ACM, RNDIS, fastboot или иное устройство телефона; в `lsusb -t` порт телефона отсутствовал. Тест завершён возвратом в fastboot кнопками. Снят `diagnostics/fastboot-pllk-after-usb97-rndis-wdt-off-20261126.txt`, затем в `boot_a` восстановлен `build/alpine-stock-screenoff/alpine-stock-screenoff.img` и загружен. Recovery ACM вернулся.

Свежий console ramoops: `diagnostics/pstore-after-usb97-rndis-wdt-off-20261126.txt`. Он подтверждает, что #97 дошёл до PID 1. TCPC зарегистрировал `Attached.SNK`, extcon выбрал USB DEVICE, MTU3 применил DEVICE, после чего composite gadget был привязан к `11201000.usb0` и MTU3 вывел `gadget (high-speed) pullup D+`. Хост всё равно не перечислил устройство. Следовательно, одиночный ACM descriptor и PID `0104` не объясняют отсутствие обнаружения.

## Следующее направление

В штатном логе `diagnostics/alpine-stock-20261125/dmesg.txt` при переходе в DEVICE повторно выставляется PHY mode, PHY выключается/включается и выполняется IP reset с повторной инициализацией device port. Vendor исходник `sources/bl8000-linux-4.19/drivers/usb/mtu3/mtu3_dr.c` содержит эту последовательность; независимый `drivers/usb/mtu3/mtu3_dr.c` сводит переход к `ID_FLOAT` и `VBUS_VALID`. Следующий изолирующий тест должен добавить vendor-последовательность при смене роли, сохранив `CONFIG_WATCHDOG=n`, USB2 DT и composite gadget.
