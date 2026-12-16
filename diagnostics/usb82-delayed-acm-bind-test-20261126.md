# Тест #82: привязка ACM после Type-C attach

## Результат

Задержка UDC bind на одну секунду не устранила обрыв. До bind система отработала Type-C attach: TCPC зарегистрировал `Attached.SNK`, PD manager сообщил sink 5 V/3 A, extcon запросил USB device role, а MTU3 успешно применил `DEVICE` (`0.283776`). Полное сообщение `usb_port_attached` присутствует на `0.307773`/`0.307775`.

В `1.191933` initramfs начал delayed bind, а в `1.192152` последняя запись pstore — `mtu3 ... gadget (super-speed) pullup D+`; затем ACM сообщает `bound to 11201000.usb0` на `1.192219`. Дальнейших kernel/heartbeat строк в pstore нет. Panic/oops не записан.

В сочетании с #81 это сильно указывает, что trigger связан с активацией gadget pullup на MTU3: #81 с тем же USB ядром и Type-C attach, но без привязанного gadget, продолжал писать heartbeat до 29.287825; #82 доходит до самого первого pullup и затем перестаёт оставлять лог. Задержка после attach не помогает. Pstore доказывает точку, после которой пропал printk, но сама по себе не различает hang всего ядра и остановку/блокировку логирования.

## Конфигурация и образ

- Ядро повторяет конфигурацию #81/#70; watchdog отключён.
- Alpine ACM gadget создаётся в initramfs, но UDC bind задержан на 1 секунду.
- SHA-256: `964bd281b833428f6d9d0ac5e83c64202e9bd967fd8e4dcaa7ec1440121bd87d`.
- Сценарий bind: [`../tools/alpine-acm-init-delayed-bind`](../tools/alpine-acm-init-delayed-bind).
- Полный pstore: [`pstore-after-usb82-delayed-acm.txt`](pstore-after-usb82-delayed-acm.txt).
- После захвата восстановлен Alpine recovery в `boot_a`.

Следующий изолирующий шаг — оставить MTU3/role-switch/Type-C включёнными, но bind-ить UDC с gadget без ACM function. Это разделит реакцию на сам UDC pullup и реакцию на ACM endpoints/function.
