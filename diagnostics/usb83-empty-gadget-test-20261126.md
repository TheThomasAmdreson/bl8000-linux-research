# Тест #83: попытка bind пустого USB gadget

## Результат

Ядро #83 загрузилось, Alpine PID 1 стартовал, Type-C/PD завершил attach и MTU3 применил DEVICE role. Initramfs создал configfs gadget с одной конфигурацией без функций и через секунду попробовал привязать его к UDC. Каждая попытка завершалась `Config c/1 of bl8000 needs at least one function` и `failed to start bl8000: -22`; это ограничение configfs из исходников ядра. Поэтому UDC не привязался, pull-up не проверен, а отсутствие USB enumeration не является результатом по исходной гипотезе.

Повторные ошибки bind записывались до `29.319 s`. Это показывает, что выполнение ядра продолжалось в течение окна теста; отдельные heartbeat строки не появились, потому что initramfs ожидал успешного bind перед их циклом. Panic/Oops в сохранённом фрагменте не видно.

Телефон переведён пользователем в fastboot. PLLK сохранён до отката в `fastboot-pllk-after-usb83-empty-gadget.txt`. Затем проверенный Alpine recovery (`SHA-256 7f77a4f6a2a194fab842f53ef8ca7b24e25e5a86121783f20c776a6b80329216`) восстановлен в `boot_a`; recovery/ACM снова доступны.

## Артефакты

- Boot image: `../build/independent-kernel83-empty-gadget/boot/bl8000-independent-usb83-empty-gadget.img`
- SHA-256: `e143f47440435e61a6a3b71ad1200bb846881fd3806bb0efcf0f563ad48cbee4`
- Снимок pstore: `pstore-after-usb83-empty-gadget.txt`
- PLLK до отката: `fastboot-pllk-after-usb83-empty-gadget.txt`
- Initramfs: `../tools/alpine-empty-gadget-init`
- Сборщик: `../tools/build-independent-usb83-empty-gadget.sh`

## Следующий тест

Пустая конфигурация непригодна: Linux configfs требует минимум одну функцию. Следующий кандидат — конфигурация с минимальной HID-функцией без ACM, которая позволит реально bind-ить UDC и проверить поведение pull-up при другом наборе endpoints.
