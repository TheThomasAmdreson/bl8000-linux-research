# Fastboot и резервное копирование разделов

Дата: 2026-11-22. Телефон переведён в bootloader через `adb reboot bootloader`; команда не записывает и не стирает разделы. В fastboot он обнаружен как Blackview BL8000 / продукт `BL8000_EEA`.

## Снято

- Полный ответ `fastboot getvar all` плюс проверки слота и размеров критичных разделов: `fastboot-getvar-all.txt`.
- Телефон сообщает `unlocked: no`, `secure: yes`, текущий слот `a`; Android до перехода сообщал Verified Boot `green` и включённое шифрование.
- Fastboot-раскладка UFS: `userdata` `0x74d47f8000` (~500 GB decimal), `super` `0x200000000` (8 GiB).
- Для идентификации и заводской калибровки особенно важны raw-разделы: `nvram` 64 MiB, `nvdata` 64 MiB, `nvcfg` 32 MiB, `proinfo` 3 MiB, `protect1`/`protect2` по 8 MiB, `otp` 48 MiB, а также `sec1`, `flashinfo`, GPT/SGPT и области загрузчиков.

## Ограничение

Проверена стандартная команда чтения `fastboot fetch nvram ...`. Bootloader ответил: `Unable to get max-fetch-size. Device does not support fetch command.` Файл дампа не создан; никакие разделы не изменялись. Других readback-команд производитель в `getvar` не объявляет. Не выполнять `fastboot flashing unlock`: на Android это стирает пользовательские данные и не требуется для сбора `getvar`.

Повторная проверка в fastbootd (`is-userspace: yes`) тоже отказала: `max-fetch-size` отвечает `fetch not supported on user builds`, а физические разделы `nvram`, `nvdata`, `nvcfg`, `proinfo` там не открываются. Подробности записаны в `fastbootd-check.txt`.

На дату этой проверки каталог `backups/unique-partitions/` был пуст; актуальный результат root-бекапа приведён ниже.

Проверка 2026-11-22: телефон доступен в обычном bootloader fastboot (`is-userspace: no`). Raw-выгрузки пока нет; `fastboot-getvar-all.txt` — только метаданные загрузчика/разметки, не копия flash. Для Linux-портирования `userdata` не требуется; полный образ личных данных не планируется. На разделе ноутбука свободно около 358 GB. Критичные уникальные разделы занимают около 227 MB (216 MiB), плюс небольшие области загрузки/разметки; их selective backup помещается.

## Что сохранять для проекта

1. **Для разработки Linux:** GPT/SGPT, preloader и LK, `boot_a/b`, `vendor_boot_a/b`, `init_boot_a/b`, `dtbo_a/b`, `vbmeta*`, а также `super` (в первую очередь vendor/odm, device tree и firmware blobs). Раздел `userdata` не нужен.
2. **Для защиты заводских данных устройства перед экспериментами:** `nvram`, `nvdata`, `nvcfg`, `proinfo`, `protect1`, `protect2`, `otp`, `sec1`, `flashinfo` и доступные boot areas. Эти разделы могут содержать IMEI, радио-калибровки и другие уникальные данные; они нужны для восстановления телефона, а не для сборки Linux.
3. Полный raw-образ всего накопителя имеет смысл только как отдельный аварийный клон/архив, не как обязательный материал Linux-порта.

## Возможный следующий путь

Для raw-чтения потребуется MediaTek BootROM/preloader-интерфейс и инструмент, способный выгрузить разделы на MT6877 (на ноутбуке есть исходный проект mtkclient). Это отдельный режим: выйти из fastboot, полностью выключить телефон и подключить его в BROM/preloader с аппаратной комбинацией клавиш. До перехода нужно отдельно проверить поддержку MT6877 конкретной версией инструмента и точный сценарий только чтения. Дампировать нужно как минимум перечисленные калибровочные/радиоразделы, а затем всю доступную user area и boot areas; прочитать их может помешать Secure Boot/auth-защита.

Последняя проверка после сообщения пользователя «выполнил» (2026-11-22): устройство всё ещё определяется как обычный fastboot (`BL8000EEA… fastboot`, USB VID:PID `0e8d:201c`); ADB не видит телефон. В BROM/preloader для чтения оно не перешло.

## Обновление 2026-11-23: чтение через root ADB

После разблокировки загрузчика и установки Magisk получен root ADB (`uid=0`). Активен слот `_a`, сборка `BL8000_EEA_V930_V1.0_01_20250510V09`; загрузчик сообщает `unlocked`, Verified Boot — `orange`.

Raw-образы разделов сняты через `adb exec-out su -c cat`, размер каждого сравнен с `blockdev --getsize64`. SHA-256 манифест проверен для всех 59 образов. Сохранены boot-компоненты A/B, firmware-разделы A/B, `super` (8 GiB) и уникальные разделы `nvram`, `nvdata`, `nvcfg`, `proinfo`, `protect1`, `protect2`, `otp`, `sec1`, `seccfg`, `flashinfo`, `frp`. `userdata` и `metadata` не копировались. Подробности: `../backups/README.md` и `../backups/SHA256SUMS`.

`boot_a` начинается с Android boot image magic и содержит данные; он снят уже после установки Magisk. `boot_b`, `vendor_boot_a/b`, `init_boot_a/b` и несколько неактивных firmware-разделов прочитались нулевыми; OTP и sec1 тоже нулевые. Бекап не содержит подтверждённого pre-Magisk stock `boot_a`.
