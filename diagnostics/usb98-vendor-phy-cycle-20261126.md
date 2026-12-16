# USB test #98: vendor PHY/device sequence, kernel watchdog disabled

## Образ

- База #97: USB2-only DTBO, High-Speed composite ACM+RNDIS gadget (`1d6b:0105`), delayed UDC bind.
- `CONFIG_WATCHDOG=n`; MediaTek watchdog driver и watchdog boot handoff выключены.
- При выборе USB DEVICE временно портирована последовательность vendor драйвера: `phy_set_mode(USB_DEVICE)`, PHY off/on, IP reset и повторное включение device port перед `VBUS_VALID`.
- Сборка/package-check прошли. Образ `build/independent-kernel98-from86-usb2-vendor-phy-cycle/boot/bl8000-independent-usb98-vendor-phy-cycle.img`, 5,898,240 bytes, SHA-256 `44ae049677dc14e7e477c51ef3525f10c2557448ec4da5f8016597e657da1380`.

## Запуск

Образ записан в `boot_a`, запущен обычным reboot. Хост кратковременно видел MediaTek Preloader, затем не перечислил gadget/ACM. Пользователь вручную вернул телефон в fastboot; PLLK capture: `fastboot-pllk-after-usb98-vendor-phy-cycle-20261126.txt`. Recovery `build/alpine-stock-screenoff/alpine-stock-screenoff.img` восстановлен в `boot_a` и загружен; recovery ACM вернулся.

Свежий ramoops `pstore-after-usb98-vendor-phy-cycle-20261126.txt` подтверждает успешный ранний этап: Type-C `Attached.SNK`, extcon DEVICE role, сообщение `reinitialized PHY and MTU3 device port for DEVICE role`, gadget bind и High-Speed `pullup D+` на 1.802 s. Хост всё равно не увидел USB устройство. Нет panic/Oops в сохранённой части лога.

После bind в initramfs нет периодических printk, поэтому последняя строка ramoops на 1.803 s не показывает, что ядро остановилось. Следующий образ должен писать heartbeat в `/dev/kmsg` после bind, чтобы различать тишину логов и остановку ядра.
