# Разбор логов после неудачного старта mainline

Дата: 2026-11-24

## Что сохранено

- `expdb-after-mainline.img` — новый read-only raw-дамп раздела MediaTek `expdb`, снят после восстановления Android; 134,217,728 байт, SHA-256 `e98ad07759766a936997928e0281f6030c922d7f487e468418909631cca59c43`.
- `lk-pllk-current-fastboot.txt` и `lk-pllk-current-fastboot-unwrapped.txt` — ответ `fastboot oem dump_pllk_log`, полученный после неудачной загрузки mainline, до записи recovery-образа.
- `pstore-console-ramoops-latest.txt` — более ранний pstore штатного Android 4.19; это не лог теста mainline.

## Что видно

Телефон был возвращён в fastboot вручную. Проверенный Magisk-patched образ записан обратно в `boot_a`, затем fastboot успешно выполнил reboot. Телефон загрузил Android и появился в ADB как `BL8000_EEA`, слот `_a`.

Новый expdb после восстановления содержит обычный путь загрузки Android: `Kernel Enter Normal Boot`, штатный kernel image size `0x00d4889a` и `lk finished --> jump to linux kernel 64Bit`. `ro.boot.bootreason` после этой загрузки равен `PMIC_cold_reboot`. Это описывает загрузку recovery-ядра 4.19, а не предыдущую попытку Linux 7.3.6.

В pstore после возврата в Android файлов нет. Попытка чтения `/sys/fs/pstore` через Magisk `uid=0` получает `Permission denied`; прямой `console-ramoops-0` отсутствует. Сохранённый старый pstore относится к обычному Android shutdown и не содержит лога mainline.

Fastboot PL/LK dump, снятый до recovery, сообщает `pl log size 0xa4ac`, `lk log size 0`, `boot reason: 31`; в его извлечённом тексте есть `in_kernel=0`, но нет убедительного kernel panic/oops или сообщения о Linux 7.3.6. Поле `in_kernel=0` не считаем доказательством того, что ядро не получило управление: это поле из связанных платформенных/модемных логов.

Старые сообщения `boot image is NULL` и `boot image decapsulate fail!` находятся в прежнем `expdb-current.img` и относятся к тестам команды `fastboot boot`. Они не объясняют неудачу последнего теста, который использовал `fastboot flash boot_a` и обычный boot path.

## Вывод

Сейчас телефон восстановлен, но точная причина отказа mainline не установлена. Существующие PL/LK сведения не позволяют различить: раннюю остановку ядра, отсутствие UART/ранней консоли, сбой до запуска initramfs или проблему уже в инициализации USB gadget. Дамп expdb, снятый после загрузки Android, не является сохранённой kernel console предыдущего старта.

Для следующей попытки нужен ранний канал, работающий до USB gadget: предпочтительно UART, либо проверенный persistent kernel capture с безопасно подтверждённой областью и backend. Уже имеющийся ramoops в DT — vendor `mediatek,pstore`; совместимость mainline backend с ним сначала следует проверить на исходниках/DT, прежде чем полагаться на pstore. После этого сохранить данные немедленно, не загружая Android между тестом и чтением.

## Контрольный тест: заменено только ядро

Чтобы проверить гипотезу о DTB/ramdisk, собран `build/mainline-7.3.6/bl8000-mainline-kernel-only.img` (19,687,424 байта, SHA-256 `c57ae49cbf958fe7ac42cea20b64bc016b5b398f79133b983d8e85f118946c0`). Он содержит mainline `Image.gz`, но использует без изменений рабочие vendor DTB, Alpine USB ACM/RNDIS ramdisk, boot header/offsets и командную строку штатного probe. Хэши распакованных DTB и ramdisk совпали с оригиналами.

Образ прошит в `boot_a`; `fastboot reboot` завершился успешно. Около 35 секунд хост не видел никакого USB устройства телефона: ни Android/ADB, ни fastboot, ни Alpine gadget. Это существенно сужает поиск: сбой возникает при замене kernel или в его раннем взаимодействии с boot handoff/DT. Но USB gadget зависит от mainline UDC/PHY, так что отсутствие ACM/RNDIS не доказывает, что initramfs не запускался. Kernel log по-прежнему нужен.

Текущий образ оставлен установленным до следующего подключения телефона в fastboot. Для восстановления есть `backups/boot/boot_a-current-before-flash.img`.
