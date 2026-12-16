# Тест #80: USB clock providers + TCPC, USB data controller отключён

## Результат

#80 устраняет конфаундер #78/#79: `COMMON_CLK_MT6877_USB`, `MFD_SYSCON` и REGMAP включены, а USB core, gadget, XHCI, MTU3 и PHY отключены. I²C5 обнаружил MT6360, прочитал `chipID = 0x3493`, зарегистрировал `type_c_port0`; PD manager запустился. На подключении зафиксированы `Attached.SNK`, PD sink 5 V/3 A, `Attached-> SINK` и полное сообщение `usb_port_attached`. После этого ядро продолжило писать heartbeat до `29.275542` (30 маркеров), затем сработал ожидаемый унаследованный LK watchdog. Panic/oops в конце лога нет.

Это показывает, что TCPC/PD attach работает и сам по себе не обрывает лог, когда USB data controller выключен. `mtk-extcon-usb: failed to get usb role` ожидаемо для этой конфигурации: USB role-switch core зависит от отключённого USB stack.

## Конфигурация и образ

- База #70; watchdog отключён.
- Включены `COMMON_CLK_MT6877_USB`, `COMMON_CLK_MT6877_I2C`, `MFD_SYSCON`, REGMAP, I²C, TCPC/MT6360, Type-C и extcon.
- Отключены USB core, gadget, XHCI, MTU3 и PHY.
- Headless initramfs пишет heartbeat в `/dev/kmsg`.
- SHA-256 образа: `c6e6fb23d7567a1a8f3bf0e1f25522a4dd798ac42a7ffe777b32579f97c05b08`.
- Полный pstore: [`pstore-after-usb80-tcpc-clockprovider.txt`](pstore-after-usb80-tcpc-clockprovider.txt).

Остались нефатальные сообщения: `Cannot find dma_node`, `[I2C]No clk_compatible(-22)`, отсутствие mux clock, sysfs дубликаты VDEC/VENC, pinctrl hwirq WARNING и 11 предупреждений о переполнении таблицы reserved memory. Несмотря на них, I²C5 работает достаточно для успешного обмена с MT6360.
