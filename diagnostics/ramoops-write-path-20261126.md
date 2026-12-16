# Как Linux пишет журнал в ramoops на BL8000

## Физическая область

LK и live DT резервируют `0x48090000..0x4816ffff`, размер `0xe0000` (896 KiB), как `mblock-16-pstore` с `no-map`; сразу после неё находится minirdump `0x48170000..0x4817ffff`. LK PLLK dump также указывает `pstore_addr=0x48090000`, `pstore_size=0xe0000`, console `0x40000`, pmsg `0x10000`. Это общий физический участок, из которого читаются записи `/sys/fs/pstore/console-ramoops-0` и `dmesg-ramoops-*`.

Независимое ядро использует не отдельный ramoops DT-узел, а параметры `ramoops.mem_address=0x48090000`, `ramoops.mem_size=0xe0000`, `ramoops.console_size=0x40000`, `ramoops.pmsg_size=0x10000` из command line. DT bootargs содержат их повторно, но значения совпадают. В успешных логах #93/#94 ramoops пишет `using module parameters` и `attached 0xe0000@0x48090000`, подтверждая выбранный диапазон.

При параметрах #93/#94 и исходных значениях ramoops (record size 4 KiB, ftrace area 4 KiB) раскладка backend по исходнику Linux 4.19 такая:

| Назначение | Адрес | Размер |
|---|---:|---:|
| dmesg/oops records | `0x48090000` | `0x8f000` |
| printk console ring | `0x4811f000` | `0x40000` |
| ftrace zone | `0x4815f000` | `0x1000` |
| userspace pmsg | `0x48160000` | `0x10000` |

Console ring занимает 256 KiB; заголовок `persistent_ram_buffer` уменьшает доступную область данных на несколько байтов. `dmesg-ramoops-*` и `console-ramoops-*` — разные области и разные механизмы записи.

## Путь каждой printk-записи

1. `ramoops_init()` создаёт платформенное устройство из параметров command line. В kernel log это `calling ramoops_init` и `ramoops: using module parameters`.
2. `ramoops_probe()` резервирует/отображает диапазон, создаёт persistent RAM zones и регистрирует pstore backend. В логах видны `console [pstore-1] enabled`, `Registered ramoops as persistent store backend`, `attached 0xe0000@0x48090000`.
3. `CONFIG_PSTORE_CONSOLE=y` регистрирует консоль `pstore` с `CON_ENABLED | CON_ANYTIME | CON_PRINTBUFFER`. `CON_PRINTBUFFER` сразу воспроизводит накопившийся printk ring в ramoops при регистрации.
4. Далее каждый printk, дошедший до console layer, вызывает `pstore_console_write()` → `ramoops_pstore_write(PSTORE_TYPE_CONSOLE)` → `persistent_ram_write()` → `memcpy_toio()` в кольцевую persistent RAM. Это происходит при обычной работе, не только при panic, и не ждёт userspace или ACM.
5. После следующей загрузки `persistent_ram_new()` валидирует header и копирует предыдущую console zone во временный `old_log`; backend публикует её как `/sys/fs/pstore/console-ramoops-0`. Новая console zone используется для следующей загрузки. Поэтому recovery читает то, что сохранилось в физической области до/во время предыдущего reset.

Важно различать две RAM-области: printk ring существует с самого старта ядра, но это обычная volatile память; ramoops region ещё не получает эти байты. Перенос накопленного текста начинается при регистрации pstore-консоли: `CON_PRINTBUFFER` воспроизводит ранний ring в ramoops. В успешных логах ramoops console регистрируется на `0.019–0.021 s`; общий watchdog core initcall наблюдался на `0.043472 s` в #76, а штатный MediaTek watchdog driver probe — около `0.962 s`. Это описывает успешные загрузки, но не доказывает порядок для неудачного #94: свежего лога нет, поэтому не подтверждено, что тот образ дошёл до регистрации pstore console. Если watchdog-путь в нём стартовал до этого момента и остановил/изменил ход загрузки, накопленные printk могли так и не попасть в ramoops.

`dmesg-ramoops-*` пишется иначе: pstore регистрируется как `kmsg_dumper`, а полный crash dump записывается при Oops/Panic и вызовах `kmsg_dump`. Обычный аппаратный WDT reset не даёт Linux выполнить panic callback; тогда ожидаемый канал — уже непрерывно записываемый `console-ramoops`, а отдельный dmesg dump может не появиться. `printk.always_kmsg_dump=Y` не превращает аппаратный reset в kernel panic и не заменяет console backend.

## Что говорят тесты

- Штатная конфигурация и независимый #94 включают `PSTORE`, `PSTORE_RAM`, `PSTORE_CONSOLE`. Значит, console logging не отключён конфигурацией #94.
- В stock дополнительно включены `PSTORE_COMPRESS`/deflate и `PSTORE_PMSG`; в #94 они выключены. Compression относится к dmesg crash records, PMSG — к пользовательским сообщениям. Ни одна из этих опций не является обязательной для console ring.
- Свежий #93 лог подтверждает, что тот же backend подключился около `0.0206 s` и записал console до heartbeat `28.880760 s`.
- После #94 recovery прочитал старый #93 banner и не нашёл #94. Это **исключает полную очистку этой ramoops console зоны после #94**: если бы память/запись были очищены, старый целый лог не сохранился бы. Более того, успешный `ramoops_init_prz()` для console зоны вызывает `persistent_ram_zap()` после сохранения старого буфера; затем `CON_PRINTBUFFER` записывает новый kernel log. Поэтому сохранность старого #93 означает, что #94, по всей видимости, не выполнил успешную инициализацию console zone по этому же адресу (либо загрузился с другими ramoops parameters). Это не похоже на «#94 записал, а reset потом стёр».

Вывод теперь сужен: #94 не оставил следа именно потому, что его kernel не дошёл до успешного ramoops console init на `0x48090000`/не использовал этот адрес. Возможны ранняя остановка/непередача управления ядру или несовпавшие на том прогоне bootargs/DT; имеющийся PLLK dump не различает их. В известных успешных загрузках ramoops console готов примерно на `0.02 s`, а stock watchdog probe наблюдался около `0.93 s`. Следовательно, отсутствие свежего #94 pstore само по себе не свидетельствует, что WDT-драйвер стёр уже записанный журнал.
