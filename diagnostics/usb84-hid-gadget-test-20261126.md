# Тест #84: валидный HID gadget без ACM

## Результат

Ядро #84 прошло Type-C attach, применило DEVICE role и успешно привязало HID gadget к `11201000.usb0` через 1 секунду после attach. MTU3 записал `gadget (super-speed) pullup D+` на `1.184099 s`; initramfs зафиксировал успешный bind на `1.184175 s`. Heartbeat продолжался каждую секунду до `29.296556 s`.

Это показывает, что сам UDC bind/pull-up и USB gadget с не-ACM function не прекращают printk сразу. В сравнении с #82, где журнал остановился сразу после ACM bind/pull-up, это сдвигает подозрение к ACM function/endpoints или их SuperSpeed-пути, а не к общему MTU3 pull-up. Это не доказывает, что ядро целиком зависает в #82. Хост не увидел USB enumeration в течение теста; pstore подтверждает выполнение ядра до ~29.3 s. Panic/Oops в снятом фрагменте нет.

Пользователь вернул аппарат в fastboot; до восстановления сохранён PLLK. Затем проверенный Alpine recovery восстановлен в `boot_a`; после reboot ACM снова появился. Текущий `boot_a` — recovery.

## Артефакты

- Образ: `../build/independent-kernel84-hid-gadget/boot/bl8000-independent-usb84-hid-gadget.img`
- SHA-256: `30c5131adb31102a4dd1c1a3f989b8294af069cfedc1a3ebb4017a4647a722c2`
- Pstore: `pstore-after-usb84-hid-gadget.txt`
- PLLK до отката: `fastboot-pllk-after-usb84-hid-gadget.txt`
- Initramfs: `../tools/alpine-hid-gadget-init`
- Сборщик: `../tools/build-independent-usb84-hid-gadget.sh`

Следующий discriminator — повторить ACM bind при ограничении USB gadget до High-Speed, чтобы проверить, зависит ли обрыв журнала от SuperSpeed ACM endpoints.
