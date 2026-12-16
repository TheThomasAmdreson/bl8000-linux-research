# USB #88: исключение U3 из раннего MTU3 пути

## Вывод по штатному ядру

Штатный бинарник `analysis/vendor-artifacts/bl8000/vendor-4.19.Image` уже дизассемблирован в `analysis/vendor-artifacts/bl8000/early-boot/`. В `mtu3-probe.s` код по адресу `0xc22b8c` обходит ресурсы контроллера; в TPHY разложен probe по адресу `0x605780`. В исходном дереве Linux 4.19.191 виден конкретный startup-путь: `mtu3_probe()` вызывает `ssusb_rscs_init()`, тот включает clocks, затем вызывает `ssusb_phy_init()` для каждого PHY из DT `phys`, ещё до gadget setup. `mtk_phy_init()` для `PHY_TYPE_USB3` вызывает `u3_phy_instance_init()` и пишет в U3 PHY-регистры.

Поэтому только ограничение скорости configfs не исключало раннюю инициализацию U3. Оно оставляло прежний DT с двумя PHY (`U2 cb/03`, `U3 d0/04`) и `maximum-speed = "super-speed"`.

Исходники: `drivers/usb/mtu3/mtu3_plat.c` (`ssusb_phy_init`, `ssusb_rscs_init`, чтение `phys`), `drivers/usb/mtu3/mtu3_core.c` (`mtu3_set_speed`, `mtu3_dev_on_off`), `drivers/phy/mediatek/phy-mtk-tphy.c` (`mtk_phy_init`, `u3_phy_instance_init`). Исходная runtime-конфигурация сохранена в `diagnostics/hardware/device-tree-live.dts`.

## Подготовленный вариант

Создан образ `build/independent-kernel88-usb2-only/boot-bl8000-usb2-only.img` на базе проверенного kernel/ramdisk #87 с изменённым boot DTB:

- `maximum-speed = "high-speed"`;
- `phys = <0xcb 0x03>` — только USB2 PHY;
- удалено `mediatek,usb3-drd`;
- сохранены MTU3 dual-role, USB2 PHY, Type-C/TCPC и ACM userspace.

Проверено чтением FDT после повторной распаковки boot.img: эти свойства присутствуют в packaged DTB; kernel и ramdisk совпадают с входными побайтно. MediaTek DTBO-table header и размер entry пересчитаны под новый FDT. Образ SHA-256 `6f503b5dea9075f9510a171d87ea8466f2d9e71e6ddb15e83b44b5702bf9464a`.

Телефон не обнаружился командой `fastboot devices` во время этой сессии, поэтому #88 пока не загружался и причинную связь с зависанием ядра аппаратно не проверяли. Предыдущий #86 изменял только max_speed configfs и не является проверкой отключения U3 PHY.
