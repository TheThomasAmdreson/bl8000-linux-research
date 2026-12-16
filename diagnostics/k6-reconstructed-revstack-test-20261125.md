# Аппаратный тест реконструкции исходников #6

## Образ

- Кандидат: `build/independent-4.19/boot/bl8000-independent-k6-reconstructed-revstack.img`.
- SHA-256: `20c35ad8302293a8239d72eef6975a15999a53338d9f1c6a1b9194a22df1f096`.
- До прошивки сохранён fastboot PLLK: `diagnostics/fastboot-pllk-before-k6-reconstructed-revstack.txt`.
- Прошивка в `boot_a` и `fastboot reboot` завершились `OKAY`.

## Наблюдение и журналы

За примерно 80 секунд после reboot хост не увидел fastboot, ADB или Alpine ACM. Около минутной отметки кратковременно перечислилось USB `0e8d:0003` (MediaTek MT6227 phone); `/dev/ttyACM0` появился, но исчез до открытия. Затем пользователь вручную вернул аппарат в fastboot.

Post-test PLLK сохранён в `diagnostics/fastboot-pllk-after-k6-reconstructed-revstack.txt` (237501 байт; PL size `0xa4af`, LK size `0x0`). В доступной части видны завершённые строки `[md_bank4_remapping_by_slot]` и значения BANK4_MAP; маркеров `kernel real kernel_sz`, `booting linux`, `jump to K64` в этом PLLK dump нет. Это не исключает вход Linux: PLLK выдаёт только PL trace при LK log size 0.

Alpine recovery восстановлен в `boot_a`, после reboot ACM поднялся. Pstore считан и сохранён как `diagnostics/pstore-after-k6-reconstructed-revstack.txt` (32077 байт). Он содержит Linux `4.19.191-bl8000 #6`, запуск Alpine PID 1 и `Alpine ACM bound to 11201000.usb0` на 0.152155 с. Запись отличается по временным меткам от ранее сохранённых #6 логов и согласуется с успешным стартом кандидата. Однако прежнюю pstore-запись перед тестом не очистили, а воспроизведённая сборка намеренно имеет тот же kernel release/build stamp #6; поэтому приписывание pstore именно этому прогону вероятно, но не строго доказано.

В записи также остаются известные нефатальные сообщения #6: 11 предупреждений OF reserved-memory, `dma_init_reserved_memory ... returned -12`, дубли VDEC/VENC (`-EEXIST`) и первоначальная deferred-probe ошибка `failed to get phy-0`. Позднее MTU3 успешно инициализировался, сделал gadget pull-up, а initramfs привязал ACM. Oops/panic/watchdog reset в прочитанной записи нет. Ранний UART пользователю недоступен.

## Состояние

Проверенный Alpine recovery восстановлен в `boot_a` (SHA-256 `7f77a4f6a2a194fab842f53ef8ca7b24e25e5a86121783f20c776a6b80329216`); ACM доступен. Полный результат и ограничения атрибуции pstore учтены в `SESSION_CONTEXT.md`.
