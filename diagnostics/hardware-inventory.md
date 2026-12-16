# Аппаратная карта Blackview BL8000

Снимок собран с работающего телефона 2026-11-23: штатный Android 13, активный слот `a`, root через Magisk. Это инвентаризация работающей сборки, а не перечень деталей по разборке. Наличие узла в DT само по себе не доказывает, что соответствующий чип установлен или активен: дерево содержит SoC-блоки, варианты компонентов и неактивные узлы.

## Короткий ответ: сколько устройств

Одного точного числа физических микросхем из программной диагностики получить нельзя. Подсчёты ниже относятся к разным уровням:

| Что посчитано | Количество | Что означает |
|---|---:|---|
| DT-узлы с `compatible` | 664 | Включает внутренние блоки MT6877, контроллеры, виртуальные устройства и варианты. Это не число микросхем. |
| I²C-контроллеры | 12 | Шины `i2c0`–`i2c11`. |
| I²C-адреса устройств | 27 | Найдены в sysfs; модели большей части адресов пока неизвестны. |
| SPI-устройства | 4 | `spi0.0`, `spi1.0`, `spi4.0`, `spi5.0`; не все привязаны к драйверу. |
| Linux input-устройства | 7 | Два сенсорных ввода, кнопки, аудиоразъём и виртуальная клавиатура. |
| Сенсоры вендорского HAL | 21 | Android endpoints, не 21 отдельных датчиковых чипов; в числе есть вычисляемые и жестовые функции. |
| Логические камеры Android | 3 | Камерные ID HAL; это не обязательно 3 физических сенсора. |
| IIO-устройства | 3 | Все три — ADC/PMIC ADC, не акселерометр/гироскоп. |

Исходные файлы: `hardware/` рядом с этим документом, прежде всего `device-tree-live.dts`, `device-tree-live.dtb`, `device-tree-compatible-summary.txt`, `sensorservice.txt`, `input-devices.txt`, `i2c-devices.txt`, `spi-devices.txt`, `iio-devices.txt`, `sysfs-sensor-nodes.txt`, `camera-service.txt`, `fingerprint-service.txt`.

Дополнительно проверено установленным **Device Info HW 5.27.1** (экран приложения сохранён как `hardware/device-info-hw-overview.png`): приложение показывает платформу `mt6877`, основной дисплей `ili7807s_fhdp_dsi_vdo_auo_rt4831_dj`, задний touch `hyn_ts`, типы акселерометр/освещённость/магнитометр/гироскоп, сенсор NFC `st21nfc`, зарядную микросхему `sc8541`, PMIC/сопутствующие узлы `mt6360_*` и `wl2864c`.

Карточка CPU показывает `MT6877V/TTZA` / `MT6877`, 8 ядер: 2× Cortex-A78 до 2.60 GHz и 6× Cortex-A55 до 2.00 GHz, ARM64 (`aarch64`, ABI `arm64-v8a`), TSMC N6 и GPU Mali-G68 MC4. Это дополняет сведения из дерева устройства и подтверждает семейство Dimensity 1080/7050. Снимок карточки: `hardware/device-info-hw-cpu.png`.

Карточка GPU сообщает OpenGL ES 3.2 с драйверной строкой Mali `v1.r32p1-01eac0...`; среди объявленных расширений видны `GL_ARM_mali_shader_binary`, `GL_ARM_mali_program_binary`, ASTC texture compression, ETC1, `GL_ANDROID_extension_pack_es31a`, geometry/tessellation shaders, shader I/O blocks, texture buffer, YUV target, OVR multiview, protected textures и external/buffer storage. Это отражает установленный Android userspace/драйвер Mali, а не наличие такого же драйвера для Linux. Снимки списка: `hardware/device-info-hw-opengles.png`, `hardware/device-info-hw-opengles-2.png`, `hardware/device-info-hw-opengles-3.png`, `hardware/device-info-hw-opengles-last.png`.

### Android «Функции устройства»

Этот экран Device Info HW выводит Android feature IDs (например, `android.hardware.camera`, `.fingerprint`, `.nfc.hce`, `.camera.capability.raw`, `.opengles.aep`). Это объявления доступных для приложений функций через Android PackageManager, а не аппаратный опрос и не эквивалент `getprop`. Используем их как контрольный список заявленных возможностей Android: он может подсказать, какие подсистемы проверить, но не подтверждает модель/наличие конкретной микросхемы и не задаёт готовую Linux-поддержку. Снимок: `hardware/device-info-hw-features.png`.

### Камеры по Device Info HW

В активном аппаратном списке приложения обнаружены три строки:

| Camera ID | Строка модуля | Vendor в приложении | Разрешение |
|---:|---|---|---:|
| 0 | `s5kgn5spmain_mipiraw` | Samsung | 50.0 MP |
| 1 | `hi1634qsub_mipiraw` | Hynix | 16.0 MP |
| 2 | `hi846_mipiraw` | Hynix | 8.0 MP |

Программные характеристики Camera2 API дают соответствие: ID 0 — BACK 50.1 MP (8160×6144), ID 1 — FRONT 16.3 MP (4656×3504), ID 2 — BACK 8.0 MP (3264×2448). Итого приложение видит основную заднюю, переднюю и широкоугольную/вторую заднюю камеры. Отдельного активного 2 MP модуля здесь не показано.

Список **«Поддерживаемые камеры»** содержит шесть конфигураций: Samsung `s5kgn5spmain_mipi_raw` и `s5kgn5spmaincts_mipi_raw` (50 MP); Hynix `hi1634qsub_mipi_raw` и `hi1634qsubcts_mipi_raw` (16 MP); Hynix `hi846_mipi_raw` (8 MP); GalaxyCore `gc6133_mipi_yuv` (разрешение в этом списке не указано). Последняя строка согласуется с прежним кандидатом 2 MP модуля, но список поддерживаемых конфигураций не доказывает, что GC6133 установлен и активен именно в этом телефоне. Нужна проверка camera sensor status/DT и физической конфигурации.

Скриншоты: `device-info-hw-camera.png`, `device-info-hw-camera-2.png`, `device-info-hw-camera-3.png`, `device-info-hw-camera-supported.png`.

### Карточки сенсоров из Device Info HW

У всех показанных карточек производитель указан как `MTK`, версия 1. Это метаданные Android Sensor HAL, они подтверждают типы и диапазоны, но **не раскрывают маркировку датчиковых микросхем**.

| Сенсор | ID | Максимум | Разрешение | Единица |
|---|---:|---:|---:|---|
| Акселерометр | 1 | 78.453606 | 0.0012 | м/с² |
| Освещённость | 5 | 65535.0 | 1.0 | лк |
| Приближение | 8 | 1.0 | 1.0 | см |
| Магнитометр | 2 | 4912.0503 | 0.15 | µТл |
| Гироскоп | 4 | 34.9063 | 0.0011 | рад/с |

В карточках для всех пяти сенсоров поле мощности показывает `0.001` (приводится ровно как показано приложением). Скриншоты: `device-info-hw-accelerometer.png`, `device-info-hw-light.png`, `device-info-hw-proximity.png`, `device-info-hw-magnetometer.png`, `device-info-hw-gyroscope.png`.

Список приложения подтверждает 21 вендорскую запись Sensor HAL: accelerometer, magnetic field, orientation, gyroscope, light, proximity, gravity, linear acceleration, rotation vector, uncalibrated magnetic field, game rotation vector, uncalibrated gyroscope, significant motion, step detector, step counter, geomagnetic rotation vector, tilt detector, wake gesture, device orientation, uncalibrated accelerometer и step-detector wakeup. Большинство после базовых физических измерений — вычисляемые, калиброванные/некалиброванные или жестовые endpoints, поэтому список не означает 21 отдельную микросхему. Второй экран списка сохранён как `device-info-hw-sensor-list-2.png`; полный перечень также есть в `hardware/sensorservice.txt`.

## Представление дерева

```text
Blackview BL8000 (MT6877 / ARM64, vendor kernel 4.19.191)
├── SoC и память
│   ├── CPU / GIC / clocks / pinctrl / GPIO / DMA / IOMMU
│   ├── Mali Valhall GPU
│   ├── UFS host + UFS PHY → внутренняя UFS (по спецификации 512 GB)
│   ├── USB 2/3, Type-C, PD/charger
│   └── MediaTek SCP / SSPM / MCUPM / ADSP / TEE / modem subsystems
├── Питание
│   ├── PMIC MT6359 + регуляторы, RTC, fuel gauge, ADC
│   ├── MT6315 регуляторы; MT6360 зарядка / ADC / вспышка / RGB LED
│   ├── аккумулятор, вибромотор, кнопки
│   └── аудиоусилитель AW883xx
├── Дисплей и ввод
│   ├── Основной MIPI-DSI экран: Truly ILI7807S, 1080×2460, 120 Hz (DT)
│   ├── Задний MIPI-DSI экран: Truly TD4330, 240×240 (DT и hyn_ts input)
│   ├── Основной touch: Ilitek TDDI по SPI, input ILITEK_TDDI
│   ├── Задний touch: Hynitron, input hyn_ts; DT compatible hynitron,hyn_ts
│   ├── Goodix GT9886 (I²C) и GT9896S (SPI): видны в DT/sysfs,
│   │   но привязка/активность не подтверждена; могут быть варианты платы
│   └── gpio_keys / mtk-kpd / ff_key / ACCDET
├── Сенсоры
│   ├── Android HAL: accel, gyro, magnetometer, light, proximity
│   ├── HAL также предоставляет fusion, шагомер, tilt, wake-жесты и др.
│   └── Точные модели и отдельные физические корпуса пока не установлены;
│       MTK CPE/sensor-network узлы указывают на закрытый sensor hub path
├── Камеры
│   ├── Android Camera HAL: 3 логических камеры
│   ├── DT: 4 набора camera_main/sub с AF/EEPROM endpoints
│   └── vendor camera blobs содержат кандидаты сенсоров Samsung/HiSilicon/
│       GalaxyCore; точное сопоставление модулей с камерами ещё нужно проверить
├── Радио
│   ├── MediaTek combo connectivity: Wi-Fi / Bluetooth / GNSS / FM
│   ├── сотовый модем MediaTek (5G по спецификации)
│   └── NFC: Android service активен; DT содержит MediaTek NFC nodes
└── Остальное
    ├── LED/вспышка, датчики температуры, USB-C/PD
    └── камера ISP, видео/кодеки, DSP и защищённые TEE функции
```

### GPIO и физический доступ

На работающем телефоне без разборки read-only проверка Android обнаружила SoC platform device `10005000.gpio`, а также три PMIC GPIO-устройства `odm:rt5133-gpio1..3`. Это подтверждает наличие GPIO-контроллеров в системной топологии, но не означает, что на корпусе есть доступные GPIO-пины или разъём. В смартфоне линии обычно уже разведены к внутренним микросхемам и кнопкам; наружу могут быть выведены лишь отдельные тестовые площадки, которые нельзя уверенно определить без платы/схемы.

Для Linux-порта физический доступ не обязателен: важны GPIO/pinctrl контроллеры, назначения линий, IRQ и привязанные устройства в DT. Чтение `/sys/class/gpio` и `/sys/kernel/debug/gpio` в текущем Android не дало списка линий (debugfs/sysfs-интерфейсы могут быть выключены или ограничены), поэтому распиновка/номера GPIO пока не установлены. Не переключать неизвестные линии: некоторые управляют питанием, reset или режимами загрузки компонентов.

### Загруженные kernel modules (проверка на телефоне)

`adb shell su -c 'lsmod'` на BL8000 показал девять загруженных модулей: `wlan_drv_gen4m`, `wmt_chrdev_wifi`, `gps_drv`, `fmradio_drv_connac2x`, `bt_drv_6877`, `conninfra`, `connfem`, `fpsgo` и `trace_mmstat`. Это живой список загруженных модулей, а не полный список всех драйверов ядра. Основная группа — MediaTek connectivity stack (Wi-Fi, Bluetooth, GPS, FM и общая инфраструктура); `fpsgo` относится к Android/Mali performance policy, а `trace_mmstat` — к трассировке памяти.

`modinfo` на телефоне подтверждает для загруженных файлов `vermagic 4.19.191+` — они собраны именно под текущее ядро. В метаданных Wi-Fi/WMT/BT указаны `Dual BSD/GPL`, у GPS/FM/conninfra/connfem — `GPL`, у `fpsgo` — `Proprietary`; `trace_mmstat` помечен `intree: Y`. Лицензия в бинарнике сама по себе не доказывает, что точный исходный код опубликован. Однако Xiaomi действительно публикует отдельную ветку [`MTK_kernel_modules/ruby-s-oss`](https://github.com/MiCode/MTK_kernel_modules/tree/ruby-s-oss) с каталогом connectivity, что делает её первым местом для сравнения vendor connectivity-кода. Android-модули нельзя напрямую загружать в mainline: понадобятся совместимые исходники/драйверы и другой kernel ABI.

Подробное живое DT сохранено без фильтрации в `hardware/device-tree-live.dts`. Устройство имеет три DT panel compatible-строки, но только два размера/экрана по диагностике; строка панели не является отдельным физическим дисплеем.

## Что вероятнее адаптировать

Оценка предполагает порт на mainline или близкое к нему ядро и пока не означает, что найден совместимый драйвер для конкретной ревизии.

| Компонент | Сложность | Основание / что нужно выяснить |
|---|---|---|
| Кнопки, jack detect, базовые GPIO | Низкая–средняя | Стандартные input события видны. Нужны распиновка, GPIO/IRQ и питание в DT. |
| Вибратор, фонарик/вспышка, простые LED | Средняя | Узлы MTK/MT6360 есть. Проверить PWM/регуляторы и связать с стандартными LED/haptics интерфейсами. |
| Сенсорный ввод заднего дисплея | Средняя | `hyn_ts` активен. Сначала определить точную модель Hynitron и сравнить протокол с доступным драйвером. |
| Базовые датчики движения/окружения | Средняя, модель-зависимая | Android HAL работает, но IDs чипов не раскрыты в имеющихся снимках. Если чипы поддержаны Linux и подключены напрямую по I²C/SPI, адаптация реалистична; если данные идут через MTK sensor hub, нужен его протокол/firmware. |
| Основной тачскрин | Средняя–высокая | Активен `ILITEK_TDDI` на SPI. DT содержит нестандартный MediaTek/Ilitek путь; upstream I²C драйвер не считать подходящим доказательством поддержки этого SPI TDDI. |
| NFC | Средняя–высокая | NFC service и DT узел есть, но нужно определить IC/IRQ/reset и проверить, есть ли подходящий Linux driver. |
| Основной и задний дисплеи | Высокая | Панели перечислены в DT, но нужны последовательность питания, DSI режимы, reset, backlight и поддержка DSI/SoC. Для MT6877 это отдельный крупный кусок. |
| PMIC, зарядка, battery gauge, USB-C/PD | Высокая | MT6359/MT6360 критичны для питания, регуляторов и зарядки; многие DT bindings/vendor функции специфичны. Ошибки тут могут мешать раннему старту. |
| Аудио | Высокая | MTK AFE/ADSP, codec routing и AW883xx усилитель; Android vendor HAL не заменяет Linux ASoC machine driver. |
| Fingerprint FocalTech | Очень высокая | Android HAL работает, `Fingerprint21` активен, но библиотека использует SPI и `ff_trustlet_*`; вероятна зависимость от TEE trustlet. Это не «невозможно», но для полноценного Linux-порта потребуется протокол/доверенная среда или обходной открытый стек. |
| Камеры | Очень высокая | Три логических HAL камер, несколько CSI/ISP/VPU узлов и закрытый vendor camera stack. Нужно идентифицировать модули, сенсорные таблицы, EEPROM/AF и ISP путь. |
| Wi-Fi/BT/GNSS/FM | Очень высокая | MediaTek combo и проприетарные модули/firmware. Возможна повторная работа с vendor blobs, но интеграция power/transport/firmware сложная. |
| Сотовый модем / 5G | Очень высокая | Modem subsystem и firmware присутствуют; полный стек, RF и вызовы завязаны на vendor/Android интерфейсы. |
| GPU, видео, NPU | Очень высокая | Mali и MTK media/APU блоки видны в DT, но поддержка зависит от конкретных ядра, firmware и userspace. Для первого Linux bring-up можно отложить. |

## Приоритет исследования

1. Получить точные sensor IDs из `vendor` HAL/конфигураций и сопоставить их с I²C/SPI адресами и узлами DT. Сейчас 21 HAL endpoint нельзя считать 21 физическим сенсором.
2. Разобрать состояния `status`, `compatible`, `reg`, IRQ/reset и драйверные ссылки для 27 I²C адресов и четырёх SPI устройств; отдельно подтвердить, какие узлы реально активны на этой ревизии.
3. Извлечь штатную конфигурацию kernel modules/vendor для touch, NFC, display и sensors; сохранить соответствующие строки из `/vendor/etc`, `/vendor/firmware` и модульных файлов.
4. Составить минимальный boot target: serial/boot chain, UFS, clocks/regulators, interrupt controller, GPIO, основной экран и touch. Камеры, fingerprint, modem и GPU оставить после устойчивой загрузки.
5. Перед экспериментами на устройстве сохранить текущие образы разделов и держать доступ к fastboot/recovery: загрузчик уже разблокирован, но рабочая копия boot содержит Magisk.

## Можно ли использовать Android blobs под GNU/Linux

Да, часть можно переиспользовать, но обычно не путём прямого запуска каждого файла из обычной Linux-системы. Практический промежуточный вариант — оставить vendor kernel/Android HAL services и добавить совместимый слой вроде libhybris/Halium, чтобы GNU/Linux userspace обращался к этим Android hardware adaptations. В архитектуре Halium Android-компоненты могут запускаться отдельно в контейнере, а host-дистрибутив вызывает HAL через нативные интерфейсы, wrappers и совместимые middleware. Это способ сохранить больше закрытой аппаратной поддержки, но он оставляет Android-часть в системе и требует адаптации под конкретные Android HAL версии.

| Вид blob | Возможный путь использования | Ограничение |
|---|---|---|
| Firmware-файлы устройств (`.bin` и подобные) | Загрузить через Linux-драйвер, если он понимает соответствующий firmware и протокол чипа | Сам firmware не заменяет драйвер; формат/загрузка могут быть vendor-specific. |
| Android userspace HAL (`.so`) | Запустить в Android-compatible userspace/container; обращаться к ней через libhybris/Halium adapters | Требуются подходящие Bionic, Binder/HIDL/AIDL/vendor services, разрешения, SELinux policy и согласованные HAL API. Это не универсальный dlopen в glibc. |
| GPU, camera, audio, sensor, radio services | Сохранить их Android HAL и daemon dependencies; Linux приложения подключать через совместимые middleware | Особенно сильная зависимость от Android framework, gralloc/SurfaceFlinger, TEE и vendor services; камеры/связь могут не заработать от одного blob. |
| Kernel modules (`.ko`) и kernel-coupled drivers | Использовать только с совместимым vendor kernel (здесь исходная база 4.19.191, точный build/config важны) | Android-модуль не является переносимым на произвольное mainline ядро; отличаются ABI/KMI, symbols, config, DT и vendor hooks. |

Для этого проекта целевая архитектура — **GNU/Linux с mainline-ядром и Linux-драйверами**. В таком варианте Halium/libhybris не является обязательным этапом и не может считаться конечным результатом: этот путь сохраняет vendor Android kernel/HAL. Его можно рассматривать отдельно только как альтернативу, если позднее понадобится раньше проверить больше периферии.

Mainline-ядро при этом может загружать отдельные firmware blobs через соответствующие Linux-драйверы; это всё ещё Linux-драйверная схема, если управление устройством и API реализованы драйвером Linux. Android HAL `.so`, daemon stack и Android `.ko` автоматически не переносятся. Для целевого mainline-порта следующий этап — по каждому узлу SoC/периферии сверить наличие upstream драйвера и DT binding, затем отдельно классифицировать firmware, калибровки и проприетарные зависимости. Готовую поддержку всей комбинации BL8000/MT6877 в mainline пока не подтверждали.

### Сравнение с соседними MediaTek SoC

Исходники близких платформ полезны для поиска переиспользуемых IP-блоков и порядка их включения, особенно для pinctrl/GPIO, clocks, I²C/SPI, PMIC, power domains, UFS/USB и display pipeline. Сходство номера MT не доказывает совместимость: для каждого блока нужно сопоставлять `compatible`, регистровую карту, clocks/resets, interrupts, power domains и версии IP.

Предварительный просмотр upstream Linux показывает отдельную pinctrl-поддержку MT6878 и, например, MT6893 match-data в части SoC-драйверов. Это хорошие исходники для сравнения отдельных блоков, но не готовый MT6877 device tree. Полный аудит upstream tree и сопоставление его compatibles с runtime DT BL8000 ещё предстоят. Ссылки: [MT6878 pinctrl Kconfig](https://github.com/torvalds/linux/blob/master/drivers/pinctrl/mediatek/Kconfig), [MT6893 DVFSRC driver](https://github.com/torvalds/linux/blob/master/drivers/soc/mediatek/mtk-dvfsrc.c), [upstream MediaTek DT directory](https://code.googlesource.com/linux/torvalds/linux/+/master/arch/arm64/boot/dts/mediatek/).

### Сопоставимый BSP Xiaomi: Redmi Note 12 Pro (`ruby-s-oss`)

В официальном репозитории Xiaomi опубликована ветка [`ruby-s-oss`](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/ruby-s-oss), указанная для Redmi Note 12 Pro на Android S. В её `Makefile` версия ядра явно задана как **4.19.191** — совпадает с версией ядра, обнаруженной на BL8000. Официальная спецификация Xiaomi указывает для Redmi Note 12 Pro 5G SoC Dimensity 1080. Поэтому это ценный близкий vendor BSP для поиска MTK-кода, device tree и разделения общих SoC-компонентов и настроек конкретной платы.

Связь Dimensity 1080 и Dimensity 7050 рассматриваем как близость одной платформенной основы, а не как гарантию полной совместимости: для BL8000 нужно подтверждать аппаратную ревизию, `compatible`, IP-блоки, clocks/resets, IRQ и питание. Исходники Xiaomi — Android vendor kernel, не mainline Linux. Их можно использовать как карту и сравнительный материал при подготовке mainline-порта, но DTS/драйверные настройки Redmi для дисплея, камер, сенсоров, PMIC и питания нельзя переносить на Blackview без проверки. Ссылки: [таблица официальных веток Xiaomi](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/blob/README/README.md), [Makefile ruby-s-oss (4.19.191)](https://raw.githubusercontent.com/MiCode/Xiaomi_Kernel_OpenSource/ruby-s-oss/Makefile), [спецификация Redmi Note 12 Pro 5G](https://www.mi.com/global/product/redmi-note-12-pro-5g/specs/).

### Что дают vendor-блобы для написания Linux-драйверов

В `analysis/vendor-artifacts/` уже сохранены stripped ARM64 Android ELF: `sensors.mt6877.so`, `camera-provider.so` и `fingerprint.focaltech.default.so`; в `backups/firmware/` есть образы SCP/SSPM/MCUPM и camera VPU. Бинарники можно исследовать статически (ELF-зависимости, строки, символы, дизассемблирование/декомпиляция), а при работающем Android — сопоставлять с логами и состоянием устройств. Это может раскрыть названия интерфейсов, команды, структуры данных, порядок инициализации и требуемые firmware.

Первичный осмотр уже показывает разную ценность: sensor HAL зависит от Android/MTK библиотек `libksensor`, `libhfmanager` и `libsensor_custom`, то есть это подсказка о vendor sensor-hub пути, а не готовый I²C/Linux-драйвер; camera provider опирается на большой стек `libmtkcam*`; fingerprint HAL содержит SPI- и TEE-related функции, что согласуется с высокой сложностью и secure-world зависимостью. Это предварительные признаки по зависимостям и строкам, не установленное описание протокола. Обычно цель — извлечь спецификацию поведения и написать отдельный Linux-драйвер для штатной подсистемы ядра, сверяясь с Xiaomi BSP и общедоступными драйверами. Если периферийному контроллеру нужна отдельная прошивка, mainline-драйвер может загрузить её через kernel firmware API; Android HAL и его зависимости сами по себе в mainline не переносятся. См. [Linux firmware API](https://docs.kernel.org/driver-api/firmware/request_firmware.html) и [правила Device Tree bindings](https://docs.kernel.org/devicetree/bindings/submitting-patches.html).

## Примечания к достоверности

- Наблюдение Android HAL подтверждает, что функция работала в Android, но не указывает автоматически Linux driver/API.
- Имена из DT и vendor blobs могут описывать альтернативные компоненты или несколько вариантов сборки.
- Модели камер из vendor-библиотек являются кандидатами. Их ещё надо связать с camera ID по активной sensor-информации/логам и физической конфигурации.
- Вендорское дерево собрано из runtime DTB и содержит лишние для отдельного перечня детали SoC. Значимые результаты чтения можно воспроизвести по `diagnostics/hardware/`.
