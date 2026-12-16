# MT6877 — восстановление тактирования USB из штатного Image

2026-11-25. Реализован и собран минимальный драйвер в независимом Linux 4.19.191. Аппаратная работа нового драйвера пока не проверена. Телефон в этой части работы не прошивался, Android отвечает `sys.boot_completed=1`.

## Доказательства

Исходный Image имеет SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Все адреса ниже — смещения внутри Image, виртуальная база `0xffffff8008080000`.

[Декодер](../analysis/scripts/extract_bl8000_clocks.py) проверяет хеш, извлекает таблицы и разрешает AArch64 B-переходы CFI-заглушек. [Результат](../analysis/vendor-artifacts/bl8000/clock-evidence/tables.json), [символы kallsyms](../analysis/vendor-artifacts/bl8000/clock-evidence/symbols.txt), [дизассемблирование clocks](../analysis/vendor-artifacts/bl8000/clock-evidence/clock-code.s), [USB consumer](../analysis/vendor-artifacts/bl8000/clock-evidence/usb-clock-consumer.s).

| Вход MTU3 | Clock provider / ID | Цепочка |
|---|---|---|
| sys_ck | infracfg_ao / 36 | ifrao_ssusb ← fusb_ck ← usb_sel |
| ref_ck | apmixedsys / 12 | usbpll ← clk26m |
| dma_ck | infracfg_ao / 45 | ifrao_apdma ← axi_ck ← axi_sel |
| host_ck | infracfg_ao / 51 | ifrao_ssusb_xhci ← fssusb_xhci_ck ← ssusb_xhci_sel |

Три infrastructure gate используют status `0xac`, clear `0xa8`, set `0xa4`, биты 1, 18, 31. Указатели ops ведут через CFI на enable `0x63fba0` и disable `0x63fbd0`. Включение снимает бит через CLEAR.

`usb_sel` и `ssusb_xhci_sel` используют CLK_CFG по смещению `0xa0`, SET `0xa4`, CLR `0xa8`. Selector имеет ширину 2 бита со сдвигами 0 и 8, собственные gate-биты 7 и 15. Варианты родителей — 26 МГц, univpll/20, /24, /10. Ops ведут на `0x640b88` и `0x640c0c`. Gate включается отдельной записью CLR без update strobe. Update-биты 5 и 6 в регистре `0x8` относятся к смене родителя, которую новый драйвер не выполняет.

`axi_sel` — ID 122, регистр `0x10`, shift 0, width 3, gate 7. Поддержаны ветви clk26m и mainpll. Выбор osc_d4 или зарезервированного значения вызывает явный отказ probe. AXI помечен critical, чтобы откат ошибки USB не выключал системную шину.

## PLL

Stock probe `0x641bd4` читает dram_type и при значении 8 выбирает таблицу `0x19d7080`; иначе `0x19d7838`. В сохранённом живом DT и журнале Alpine значение равно 8.

| PLL | Enable / power | PCW и postdivider | Reset-bar |
|---|---|---|---|
| mainpll | 0x350 / 0x35c | 0x354 | bit 23 |
| univpll LPDDR5 | 0x370 / 0x37c | 0x30c | не применяется |
| univpll другая ветвь | 0x308 / 0x314 | 0x30c | bit 23 |
| usbpll | 0x318 / 0x324 | 0x31c | не применяется |

Эти смещения отсчитываются от apmixedsys `0x1000c000`. Записи содержат PCW width 22, integer width 8, PCW shift 0, postdivider shift 24. Stock recalc `0x63f708` подтверждает использование integer width. Upstream 4.19 предполагает 7 целых бит, поэтому его PLL helper без изменения здесь неприменим.

Stock prepare `0x63f12c` устанавливает power bit 0, выдерживает 1 мкс, снимает isolation bit 1, выдерживает 1 мкс, включает PLL bit 0, ждёт 20 мкс, затем при соответствующем флаге снимает reset. Новый драйвер воспроизводит этот путь для трёх PLL без tuner, не изменяет PCW/делители и не выключает общие PLL, которыми могут пользоваться ещё не описанные потребители.

## Изменения и проверка

[clk-mt6877-usb.c](../sources/linux-4.19.191/drivers/clk/mediatek/clk-mt6877-usb.c) предоставляет три clock provider, три PLL, три mux, три infrastructure gate и 12 fixed-factor clocks. Регистрация и освобождение ресурсов управляются devm. Неописанные clock ID возвращают ENOENT.

В MTU3 добавлен optional host_ck, его включение после dma_ck и обратный порядок выключения/обработки ошибки. Последовательность подтверждается функцией stock `ssusb_clks_enable` по адресу `0xc22880`, включая пять отдельных диагностических строк sys/ref/mcu/dma/host. В DT BL8000 mcu_ck отсутствует.

`tools/build-independent-alpine.sh` успешно собрал Image.gz и Alpine initramfs. Символы нового драйвера присутствуют в vmlinux. Отдельная сборка двух изменённых объектов с W=1 прошла; предупреждения относятся к старым host scripts kernel-doc и modpost, к новым функциям диагностик нет. QEMU на этом этапе не запускался.

- Image.gz SHA-256 `5de904728473753e4d1225ff2eb7a353550017fcded8dfa0fdb47d9393887d97`.
- Initramfs SHA-256 `b102d0fbb59d1ec16ea1371f3ac6ab5bf776e34c9560e61a879667c92d9dc5c7`.
- [Журнал сборки](../build/independent-4.19/build-usb-clocks.log), [W=1](../build/independent-4.19/usb-clocks-w1.log).
- [Патч](../analysis/vendor-artifacts/bl8000/clock-evidence/independent-usb.patch) включает также ранее добавленные NVMEM из LK и калибровки T-PHY. Он предназначен для чистого Linux 4.19.191. Проверено применение dry-run к исходным файлам из сохранённого архива kernel.org.

## Открытые вопросы перед аппаратным тестом

Реализована часть цепочки тактирования, успешная загрузка нового ядра этим не доказана. Следующий этап — подготовка boot-образа с сохранением исправлений DT от LK и доступного раннего журнала. Нужно задать peripheral до разбора OTG-ресурсов, проверить VBUS/BC1.2, питание PHY после LK и регистрацию UDC. Штатное ядро использует Type-C/charger stack, а upstream MTU3 по умолчанию ожидает аппаратную детекцию VBUS. В текущем init нужно также обработать отсутствие UART-консоли, чтобы PID 1 не завершился при открытии /dev/console. Эти пункты не закрыты текущим clock-драйвером.
