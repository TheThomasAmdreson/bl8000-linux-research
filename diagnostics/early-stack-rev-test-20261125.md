# Испытание независимого раннего стека #10

## Сборка

- Kernel release: `4.19.191-bl8000-early-stack-rev #10`.
- Kernel gzip SHA-256: `05795e2985db8e3182a93568c509a89e06ba9498ac3adcf097045821325d73a9`.
- Boot image: `build/independent-4.19/boot/bl8000-independent-early-stack-rev.img`, размер 5,392,384 байта, SHA-256 `bb801fe495b8f9708583ded884a3f24126687d622ed6b0a11cf7ad04aedeb562`.
- Для контроля ядра оставлены проверенные #6 Alpine initramfs (`4636a52260d3f79da68309bfa7e5d7054da5a566850275a90ef35b76e6dc5c29`) и тот же DTB container (`bafa4640263138241a1f18b4fb7db4670c28421f148fb51e4cf5ef90192777bd`). Изменён только kernel.
- Сборка подтверждает `CONFIG_ARM_PSCI_FW`, `CONFIG_OF_RESERVED_MEM`, `CONFIG_MEDIATEK_WATCHDOG`, `CONFIG_USB_MTU3`, `CONFIG_COMMON_CLK_MT6877_USB`, `CONFIG_PHY_MTK_TPHY`, `CONFIG_NVMEM_MTK_LK_DEVINFO`, `CONFIG_PSTORE_RAM` и `CONFIG_PSTORE_CONSOLE`. В OF reserved-memory установлен предел 64.

## Запуск и сбор логов

Образ прошит в `boot_a`; `fastboot reboot` вернул OKAY. Устройство пропало с USB-хоста и позднее вернулось в fastboot. Причина и момент сброса не установлены; срабатывание watchdog не доказано.

По просьбе пользователя до следующей прошивки снят `fastboot oem dump_pllk_log` напрямую с телефона. Сырые данные: [fastboot-pllk-before-restore-early-stack-rev.txt](fastboot-pllk-before-restore-early-stack-rev.txt), очищенный текст: [lk-pllk-early-stack-rev-unwrapped.txt](lk-pllk-early-stack-rev-unwrapped.txt). Заголовок сообщает `pl log size 0xa354`, `lk log size 0`.

- В этом PL/LK capture нет идентифицируемых `kernel real kernel_sz`, `booting linux` или `jump to K64` для #10. В записи также присутствует `get_dfd_size_from_dts: kernel fdt is NULL`; сама по себе эта ошибка не доказывает остановку загрузки.
- После capture `boot_a` восстановлен образом `build/alpine-stock-screenoff/alpine-stock-screenoff.img` (SHA-256 `7f77a4f6a2a194fab842f53ef8ca7b24e25e5a86121783f20c776a6b80329216`), затем recovery загрузился по ACM.
- Снятый ramoops [pstore-after-early-stack-rev-test.txt](pstore-after-early-stack-rev-test.txt) содержит старую успешную запись `#6`: deferred MTU3 probe, запуск Alpine PID 1 и ACM bind на 0.144120 с. Записи `#10` в pstore нет; это не доказывает, что #10 не получил управление, поскольку ramoops/PLLK backend мог не сохранить эту загрузку.
- Persistent expdb [lk-expdb-after-early-stack-rev-test.txt](lk-expdb-after-early-stack-rev-test.txt) смешан: в нём есть старый handoff #6 (`kernel_sz=0x0011c618`, `jump to K64`) и более поздние последовательности с `kernel fdt is NULL`, но нет подтверждённого kernel size #10. Снятый хвост [expdb-tail-after-early-stack-rev-test.txt](expdb-tail-after-early-stack-rev-test.txt) заканчивает последний похожий блок до появления строк загрузки ядра; из-за персистентности и смешения поколений это сильная зацепка, но не доказательство точки отказа #10.

## Вывод

Задача проверки ещё не пройдена: текущие логи не подтверждают handoff #10 и не позволяют доказать runtime ошибки памяти/CPU/USB ядра. Наиболее конкретное наблюдение — в доступном позднем фрагменте expdb нет `kernel real kernel_sz` и `jump to K64`; поэтому сначала нужно установить, почему LK не оставил однозначную запись о handoff, а не менять USB Type-C код по предположению. Не добавлялись Xiaomi Type-C/extcon драйверы. Они остаются вне этой сборки из-за ранее зафиксированной ошибки defer/retry.

На момент завершения `boot_a` содержит Alpine recovery для получения новых логов; независимый #10 сохранён отдельно в `build/independent-4.19/boot/`.
