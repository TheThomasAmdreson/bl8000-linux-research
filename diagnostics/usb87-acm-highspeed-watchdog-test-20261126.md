# Тест #87: ACM High-Speed cap с MediaTek watchdog handoff

## Результат

Образ #87 сохранял configfs gadget cap `USB_SPEED_HIGH` из #86 и добавлял MediaTek watchdog driver из проверенной ветки #73 с handoff активного LK watchdog в watchdog core. Ядро было записано в `boot_a` и перезагружено. До ~50 s хост не видел USB, fastboot или ACM. Примерно на ~75 s появился переходный USB ID MediaTek `0e8d:0003`, затем fastboot `0e8d:201c`.

После сохранения PLLK и возврата в Alpine recovery pstore оказался старым: в нём banner `4.19.191-bl8000-usb86-acm-highspeed` и heartbeat #86 до `29.300527 s`. Свежей строки kernel #87, `inherited watchdog active; handing off to watchdog core` или `[wdtk] kick watchdog` нет. PLLK содержит текущий tuple `wdt_status 0 / fiq_step 0 / exp_type 0` и retained `0x6 / 0x44 / 0x6`; эти значения не позволяют атрибутировать reset или подтвердить обслуживание watchdog.

Следовательно, время до fastboot похоже на #73, но тест #87 не подтвердил, что #87 дошёл до watchdog probe или что watchdog обслуживался. Нужен независимый ранний marker/capture до интерпретации тайминга.

## Восстановление и артефакты

- Проверенный Alpine recovery восстановлен в `boot_a`; ACM снова доступен.
- Образ #87: `../build/independent-kernel87-acm-hs-watchdog/boot/bl8000-independent-usb87-acm-hs-watchdog.img`
- SHA-256: `a8ed5c067167f0651f197af0aa4fc71161c02106c41e728dabdd36ddd719b580`
- Pstore, фактически содержащий старый #86: `pstore-after-usb87-acm-hs-watchdog.txt`
- PLLK: `fastboot-pllk-after-usb87-acm-hs-watchdog.txt`
- Builder: `../tools/build-independent-usb87-acm-hs-watchdog.sh`
