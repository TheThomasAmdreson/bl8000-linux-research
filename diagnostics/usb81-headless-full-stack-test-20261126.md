# Тест #81: полный USB stack с headless initramfs, без ACM gadget

## Результат и сравнение с #70

В #81 включены те же kernel config symbols, что и в #70; diff `.config` показывает только различие `LOCALVERSION`. В initramfs #81 не создаётся и не привязывается ACM gadget. Ядро успешно поднимает MTU3/XHCI, TCPC прочитал MT6360 (`chipID = 0x3493`), PD manager запускается, Type-C получает `Attached.SNK`. MTU3 выполняет переключение `role-switch` в `DEVICE`, после чего initramfs записывает heartbeat вплоть до `29.287825` (30 маркеров). Panic/oops в финальном логе нет.

Контрольный #70 использовал тот же USB stack, но его initramfs создал `acm.usb0` и привязал ACM к `11201000.usb0` до attach события. При Type-C attach MTU3 выполнял `gadget (super-speed) pullup D-`, затем `pullup D+`; последний лог обрывается сразу после полного `usb_port_attached` на `0.307618`. В #81 эти gadget pullup строки отсутствуют, роль DEVICE применяется, и лог/heartbeat продолжаются. Это сильное A/B свидетельство, что обрыв связан с активным ACM gadget/pullup путём на MTU3 при attach, а не с TCPC/PD, общим USB stack или самим role-switch переходом. По одному pstore нельзя определить, останавливается ли всё ядро или только дальнейший printk после pullup.

## Конфигурация и образ

- Полный stack: USB core, USB gadget, XHCI-MTK, MTU3 dual-role, USB role switch, MT6877 USB clocks и MTK T-PHY.
- TCPC/MT6360 и PD manager включены; watchdog отключён.
- Headless initramfs не создаёт gadget configfs/functions и пишет heartbeat в `/dev/kmsg`.
- SHA-256 образа: `c8190055a71e1609f5acabfd5ca1182059dcf84957fab343f89ce3bbfea60cdf`.
- Полный pstore: [`pstore-after-usb81-full-stack-headless.txt`](pstore-after-usb81-full-stack-headless.txt).
- Телефон возвращён на Alpine recovery в `boot_a` после захвата pstore.

В логе есть ранний `mtu3 ... failed to get phy-0`, затем отложенный probe проходит и MTU3 инициализируется. Также extcon сообщает об отсутствующем ID GPIO и используется dummy regulator; тест всё равно проходит attach и role-switch.
