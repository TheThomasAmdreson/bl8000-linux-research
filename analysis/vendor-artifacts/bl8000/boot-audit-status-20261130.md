# Статус аудита загрузки BL8000

> Заводской FDT pointer до Linux x0 — усиленное same-capture доказательство
> (2026-12-05): state-0 normal-boot selector в `pl_lk.txt` ведёт к AVB parent;
> успешный `avb_ret=0` при любой из двух ветвей `r9` проходит в статический
> `prepare_kernel_dtb` call (для `r9=1` helper `FUN_4605d1d0(0)` возвращает 1;
> для `r9=0` проходит проверка нулевого результата). LK логирует резерв
> `dtb_kernel_addr_mb=0x47c80000`; статический equality gate связывает его с
> FDT workspace и pointer цепочкой context `+0x3c` → `r8` → BL31 → Linux `x0`.
> Поэтому `x0=0x47c80000` — derived ordinary-stock значение, не прямой CPU
> register capture. Финальные FDT bytes и адрес #103 неизвестны. Подробно:
> `early-boot/stock-image-header-lk-address-crosscheck-20261205.md`.

> LK state-0 parent-path same-capture confirmation (2026-12-05): в той же
> заводской записи `diagnostics/android-stock-boot-20261130/pl_lk.txt`
> парные normal-boot selector messages сопоставлены точному store coordinator
> state 0; далее идут `avb_ret=0`, `ret=0`, завершённый `load boot image`,
> `booting linux @ 0x40080000` и `jump to K64 0x40080000`. Это подтверждает
> успешную ordinary stock state-0 parent preparation/handoff цепочку в одной
> capture, но не конкретную вложенную FDT ветку/байты и не #103. Подробно:
> `early-boot/lk-mt-boot-state-gate-review-20261201.md` и
> `early-boot/stock-image-header-lk-address-crosscheck-20261205.md`.

> Factory ARM64 Image/LK placement cross-check (2026-12-05): точный заголовок
> Image даёт `text_offset=0x80000`, `image_size=0x027fb000`, `flags=0x0a`;
> same-capture factory config выбирает 4-KiB pages, а LK резервирует и
> передаёт управление по `0x40080000`. Расчёт `0x40000000 + text_offset`
> совпадает с адресом LK; kernel workspace `0x40080000..0x47c80000`
> непосредственно примыкает к DTB workspace `0x47c80000..0x47d00000`.
> Это закрывает адресную согласованность обычной штатной загрузки, не #103:
> его регистры и финальные FDT bytes неизвестны. Отчёт:
> `early-boot/stock-image-header-lk-address-crosscheck-20261205.md`.

> Factory Android ConfigFS composition (2026-12-05): извлечены точные init
> scripts из сохранённого factory `super.img` и сопоставлены с same-boot
> properties/dmesg. `sys.usb.config=adb`, FunctionFS ready и
> `vendor.usb.acm_enable=0` выбирают только `ffs.adb` в `b.1/f1`; ACM+mass
> storage ветка исключена. System/vendor actions повторяют ADB link и UDC
> bind, поэтому победитель последней записи UDC неизвестен, но состав
> выбранной функции совпадает. Это source+state reconstruction: прямого
> ConfigFS link-tree snapshot нет. Детали, source hashes и ограничения:
> `early-boot/stock-usb-configfs-runtime-source-reconciliation-20261205.md`.
> Различие штатного ADB-only Android и #103 Alpine ACM+RNDIS зафиксировано.
> Factory USB composition gap закрыт на этом уровне; полная USB-паритетность
> ядра и общий аудит загрузки остаются открыты. Без сборки/теста/устройства/
> reboot/прошивки.

> FunctionFS stream-ingest progress (2026-12-05): exact `ffs_ep0_write`
> spans `0xffffff8008cece3c..0xffffff8008cee40c` (`0x15d0` bytes); stock
> compiler inlines `__ffs_data_got_descs` and descriptor walkers into it.
> Captured the whole bounded Image listing. Confirmed stream length/magic
> dispatch, callback CFI targets/arguments, packed OS header checks and
> `__ffs_data_do_os_desc` invocation at `0xffffff8008cedfcc`. Decoded all three
> optimized ordinary descriptor jump tables and matched INTERFACE, ENDPOINT,
> OTG, IAD, HID, and SS companion cases/length checks to source. Also
> reconciled the strings write happy path, endpoint-file allocation,
> `FFS_ACTIVE` state, and inlined `ffs_ready` callback. Malformed-input,
> allocation-failure/unwind details remain to be closed. Report/listing:
> `early-boot/functionfs-descriptor-stream-ingest-review-20261205.md` and
> `early-boot/ffs-ep0-write-stock-disassembly-20261205.s`. REA `list_documents`
> timed out at the client after 450 seconds, while the binary session remained
> open on Ghidra 12.1.4; local exact-Image evidence was used. No
> build/test/device/flash; full boot audit remains open.

> FunctionFS control-request callbacks (2026-12-05): exact
> `ffs_func_setup` and `ffs_func_req_match` bodies were reconciled with source.
> Confirmed interface/endpoint reverse mapping, virtual endpoint address,
> `CONFIG0_SETUP` and `ALL_CTRL_RECIP` gates, SETUP queue/eventfd publication,
> `-EDOM`/`-EOPNOTSUPP`/`-ENODEV` exits, and delayed status for zero-length
> requests. Reports/listings: `early-boot/functionfs-control-request-setup-review-20261205.md`,
> `early-boot/functionfs-control-request-match-review-20261205.md`,
> `early-boot/ffs-func-setup-stock-disassembly-20261205.s`, and
> `early-boot/ffs-func-req-match-stock-disassembly-20261205.s`. Exact source
> callback agreement is static; no factory control request/user-service
> consumption is demonstrated.

> FunctionFS EP0 event/read path (2026-12-05): bounded
> `ffs_ep0_read` (`0xffffff8008cec984..0xffffff8008cece3c`) was reconciled
> with the active event-read and setup data-stage code. Covered setup
> cancellation, event queue/blocking behavior, dequeue and setup-pending
> state, OUT-data EP0 queue/completion/copy, IN-request stall, and the separate
> `__ffs_ep0_queue_wait` target. Report/listing:
> `early-boot/functionfs-ep0-read-state-machine-review-20261205.md` and
> `early-boot/ffs-ep0-read-stock-disassembly-20261205.s`. This is static
> source/Image agreement, not evidence that factory userspace consumed a
> specific event; the exact ConfigFS function tree remains unavailable.
> Added the complementary active `ffs_ep0_write` control-IN response path to
> `early-boot/functionfs-descriptor-stream-ingest-review-20261205.md`: setup
> state/direction checks, length cap, cancellation recheck, EP0 queue/completion
> and copyback share the same bounded Image function.

> FunctionFS OS-descriptor callback closure (2026-12-05): exact factory
> `__ffs_data_do_os_desc` at `0xffffff8008cee944..0xffffff8008ceea80` was
> reconciled with active `f_fs.c`, including compatibility descriptor checks,
> extended-property type/length validation and counter updates. Confirmed
> `u8 length` truncates the 32-bit `dwSize` to its low byte; the Image's
> `ldrb w0,[x2]` at `0xffffff8008cee9f0` agrees with source. This resolves the
> apparent mismatch and is a quirk the reconstruction must preserve. Report
> and raw listing: `early-boot/functionfs-os-desc-entity-source-review-20261205.md`
> and `early-boot/ffs-user-os-desc-entity-stock-disassembly-20261205.s`.
> FunctionFS caller parser/transaction and active factory function set remain
> open; full boot audit remains incomplete. No build/test/device/flash.

> UFS HBA tail correction (2026-12-05): the Clang 11 layout record now
> confirms `skhpb_lup[8] +0x1378`, `skhpb_eh_work +0x13b8`,
> `skhpb_quirk +0x13e8`, quicklist bytes `+0x13ed`, and `sdev_ufs_lu[8]
> +0x13f8..+0x1437`. The factory crypto block begins at `+0x1458`; current
> reconstruction starts at `+0x1438`, leaving an unresolved `0x20` in the
> post-UFSF tail. No field identity is inferred from size alone. The narrow
> Ghidra instruction scan did not complete and provides no evidence. Continue
> by inspecting factory references/access widths/strides across
> `hba+0x1378..0x1458`; do not change struct without this evidence. Probe
> reproduction artifacts and hashes are in
> `early-boot/ufs-mtk-probe-image-source-closure-20261204.md`. Overall audit
> remains open.

> UFS SKHPB tail correction (2026-12-05; supersedes the earlier unresolved
> `0x20` tail note below): stock `skhpb_init_handler`, `skhpb_suspend` and
> `skhpb_error_handler` establish `skhpb_lup +0x1398` (8 entries),
> `skhpb_eh_work +0x13d8`, quirk word `+0x1408`, and SCSI-device pointer array
> `+0x1418` (8 entries); factory crypto starts `+0x1458`. Added an opaque
> `0x20` span before the table. Clang 11 syntax-only record layout now matches
> these offsets and crypto/KSM anchors. Field semantics remain unknown. Raw
> Image listings and hashes are in the UFS MTK probe closure report. No kernel
> object/Image or device operation; the overall boot audit is still open.

> UFS host reconstruction checkpoint (2026-12-04): statically compared
> factory `ufs_mtk_setup_clocks` and its inlined 15 ms link-state wait with
> the BL8000 4.19.191 candidate. Poll MMIO/state, `ktime_get`,
> `usleep_range(100, 200)`, timeout and PHY/ref-clock/PM-QoS order agree.
> Imported missing UFS MTK host/debug, crypto, HPB, Turbo Write, feature,
> block-log, BSG and trace-event sources plus RPMB/block-tag support into the
> active reconstruction. Recreated their Kconfig/Kbuild wiring; copied source
> hashes match the same-device candidate. These imported function bodies are
> not yet all Image-verified. Active generic `ufshcd.c/.h` remains unchanged;
> inline-block-crypto Kconfig/core integration is still incomplete. No
> Kconfig resolution/build/test/device/flash. Audit remains open; details in
> `early-boot/ufs-mtk-probe-image-source-closure-20261204.md`.

> UFS generic-init gap (2026-12-04): exact factory `ufshcd_init` listing shows
> HBA enable delay 1000 us, variant device-reset, `ufshcd_hba_init_crypto`,
> `ufshcd_hba_enable`, and HPB initialization before async scan. The BL8000
> candidate has these steps; active primary generic `ufshcd_init` does not.
> Exact listing SHA-256 `0416e84fd0146db627aad32bd59d862ad0ffaaed7d478002284e421c24c46faa`.
> The generic UFS core has not yet been edited; selective core/struct/helper
> reconstruction is required. Audit remains open.

> UFS PHY reconstruction checkpoint (2026-12-04): exact factory Image
> `ufs_mtk_phy_power_on/off` disassembly was compared with the BL8000 4.19.191
> candidate. Clock order/unwind, private member offsets, register offsets,
> masks and active/deep-hibernation write order agree, including the one-
> microsecond `__const_udelay` call. Added the source to active
> `stock-reconstruction/drivers/phy/mediatek/phy-mtk-ufs.c` and restored its
> `PHY_MTK_UFS` Kconfig and Makefile entries. Static source reconstruction only:
> no Kconfig resolution, build, runtime binding or PHY functional validation.
> The host FDT still has no `phys` property; whether LK changes it is open.
> Evidence and remaining UFS closure work:
> `early-boot/ufs-mtk-probe-image-source-closure-20261204.md`, listing SHA-256
> `d561c35ca6db8fa5b0fd8ae14c8e0ec981c8f995f58aff980471b9934e2be407`.
> Overall boot audit remains incomplete.

> SYST/LK timer cross-check correction (2026-12-05): the earlier generic-GPT
> interpretation of LK MMIO `0x10017078` is superseded. Exact stock Image
> `mtk_syst_clkevt_next_event` at VA `0xffffff8008e5b848` accesses only
> `sys_timer` offsets `+0x40/+0x44` (export SHA
> `bfb50de8e5015081a7b32cd9048664da3c8203f6114f0d0f3ead053e33995683`). A
> different MediaTek SoC's manual maps `+0x78` to SYST channel-7 control; this
> is corroboration only, not BL8000 identification. IRQ 316→timer channel 7 is
> still inference. No source edit or device validation. Watchdog report's
> current SHA-256 is `1026acd36fa55f34ac9ff87b23c2189263f40a9768b8474856029136f7730f2f`.
> Next boot-audit slice: bound the LK image-loader/state-loop to SMC/Linux-entry
> arguments and the final WDT refresh without attributing unrecorded #103 state.

> LK SMC wrapper ABI slice (2026-12-05): exact LK Thumb instructions connect
> `0x46028354 → 0x46035824 → 0x46035804 → SMC #0`. The secure-call ID is
> `0x82000115`; wrapper forwards three inputs in `r1-r3`, stages a fourth
> input in the first outgoing stack word, and conditionally stores returned
> `r1-r3` through three caller-supplied output pointers. The explicit loader
> callsite passes `(fp,r8,0,1)`, becoming SMC inputs `(fp,r8,0)` plus stacked
> arg `1`. Alternate callsite's `r3` value is not resolved. This is exact LK
> dataflow, not recovered SMC semantics or proof of #103 execution. Review:
> `early-boot/lk-smc-boot-abi-review-20261205.md`; raw listing:
> `early-boot/lk-smc-boot-candidate-thumb-20261201.s`. Final AArch64 entry
> context construction/normal `eret` route are independently covered by
> `analysis/vendor-artifacts/bl8000/tee-sip-handoff-review-20261201.md`. The
> alternate/K32 call is `(fp,0x1add,r8,0)`, with r3's zero reaching from the
> tested selector value; this supersedes the initial note's unresolved-r3
> statement. #103 branch choice, numeric `fp/r8`, final FDT bytes and last WDT
> refresh timing remain open.

> Ordinary stock FDT address join (2026-12-05): the 2026-11-30 LK log records
> `dtb_kernel_addr_mb=0x47c80000/0x80000`, overlay index 0, then a 64-bit jump
> to `0x40080000`; same-capture Linux `/proc/iomem` preserves a reserved range
> at `0x47c80000`. Joining this with the exact static LK pointer-identity path
> (reservation result → context `+0x3c` → r8 → BL31 x0) strongly supports
> stock-run FDT `x0=0x47c80000`, conditional on the guarded path. It is not a
> CPU register capture and must not be applied to #103. Full caveats/evidence:
> `early-boot/stock-fdt-address-handoff-crosscheck-20261205.md`. #103 final
> pointer/FDT and selected LK route remain open; broader source/config/DT and
> USB ACM path closure remains open. No build/test/device/flash.

> UFS active-source gap inventory (2026-12-04): confirmed the primary tree
> lacks candidate UFS MTK host/debug, crypto, HPB, Turbo Write, feature,
> block-log and BSG source/header pairs. Factory config has MTK UFS, inline
> crypto, UFS crypto, feature, HPB, TW, SKHPB and MTK block-tag/log enabled;
> BSG and TW-ignore-guarantee are disabled. The active generic platform glue
> already matches the Image-confirmed `ufshcd_pltfrm_init` path, so it was not
> replaced. `ufshcd.c` and `ufshcd.h` differ from BL8000 candidate by raw diff
> outputs of 4,456 and 635 lines respectively; those diffs need semantic
> triage before any core import. Inventory/evidence is in
> `early-boot/ufs-mtk-probe-image-source-closure-20261204.md`. Audit open.

> Scope correction (2026-12-04): единственная активная цель восстановления
> исходников штатного Linux 4.19 —
> `sources/linux-4.19.191-stock-reconstruction/`; эталон — декомпилированный
> `vendor-4.19.Image`. `sources/linux-4.19.191-kernel6/` — исторический
> эксперимент №6, не Linux 6 и не вторая активная линия. Старые записи ниже,
> называющие `kernel6` основной линией или описывающие миграции в неё,
> сохраняют исторический контекст и не задают текущую цель. Xiaomi используется
> только как сравнительный источник отдельных общих компонентов. Аудит
> загрузки не завершён.

> MTU3 wakeup source-gap correction (2026-12-04): старый отчёт `ssusb_wakeup_set`
> был привязан к историческому `kernel6`; его версия 101 уже имелась там, но
> отсутствовала в активном `stock-reconstruction`. Перенёс в активное дерево
> Image-подтверждённый enum `SSUSB_UWK_V1_1=101` и ветку
> `reg=base`, `mask=0xf0001040`, enabled value `0x80000040`, disabled value 0.
> Обновил область доказательств в отчёте. Этот helper теперь покрыт на уровне
> наличия исходника и констант; сборочная и runtime parity не проверялись.
> Точная версия DT для #103 остаётся неизвестной. Листинг SHA-256
> `ae647a8651b198c342e8bc69e231d0a7ec88e6afef0ff4ba76be25c2c86e1c63`.

> MTU3 role-switch drift correction (2026-12-04): rechecking the current
> `stock-reconstruction` source against saved Image CFGs found stale code
> despite older notes claiming it was fixed. Restored separate NORMAL=1
> operation mode (not USB_DR_MODE_OTG=3), manual-mode early return before
> role/extcon selection, immediate return on either extcon notifier error,
> and cancel-work-then-unregister exit order. These branches are Image-backed
> in `ssusb-role-switch-state-machine-20261201.md` and
> `ssusb-otg-switch-init-analysis-20261201.md`; no build/runtime check.

> USB role-switch descriptor correction (2026-12-04): the stack descriptor in
> the Image sets `allow_userspace_control=1` at `0xc2d268`. The active primary
> source had zero-initialized this field and set only callbacks; now it sets
> it true. Image CFI thunks resolve to `ssusb_role_sw_set` and
> `ssusb_role_sw_get`; the initial `USB_ROLE_NONE` call follows successful
> registration. This restores userspace role control semantics; no build or
> runtime validation.

> USB role-switch core correction (2026-12-04): factory Image
> `usb_role_switch_set_role` emits `kobject_uevent(&sw->dev.kobj,
> KOBJ_CHANGE)` only after a successful role callback, while holding the
> role-switch mutex. This was missing from active `drivers/usb/roles/class.c`;
> restored it and recorded the bounded API/struct-layout/source comparison in
> `early-boot/usb-role-switch-core-source-closure-20261204.md`. Compiler/runtime
> parity remains open.

> USB role-switch sysfs closure (2026-12-04): Image functions at offsets
> `0xc7f248` (`is_visible`), `0xc7f260` (`role_show`) and `0xc7f314`
> (`role_store`) confirm userspace visibility is gated by descriptor byte
> `sw+0x3f8`, role names are `none/host/device`, and text `0` is accepted as
> the boolean-false alias for `USB_ROLE_NONE` while `1` is rejected. Successful
> writes return the input size after the common setter. Bounded listing and
> exact source behavior are recorded in
> `early-boot/usb-role-switch-core-source-closure-20261204.md` and
> `early-boot/usb-role-sysfs-stock-disassembly-20261204.s` (SHA-256
> `2f0db71c260ee3a6d7b155e0b33f2dc98fff573c131b193099309374bc6ea7ee`).
> No build/test/device/flash.

> Factory watchdog runtime cross-check (2026-12-04): в том же rooted stock
> boot capture сохранённый PL/LK RGU snapshot показывает `WDT MODE=0x4D`;
> driver `WDT_MODE_EN=BIT(0)`, то есть EN=1. Позже в этом же kernel dmesg
> `watchdogd` kick-ает на 63.279, 78.780, 94.280 и 109.780 s. Stock config
> включает `WATCHDOG`, `WATCHDOG_HANDLE_BOOT_ENABLED`, `MEDIATEK_WATCHDOG`.
> Это подтверждает активный WDT и его servicing в штатном захвате; ранний
> pre-userspace kernel trace dmesg кольцом не сохранён. Не относится к #103:
> в его config `CONFIG_WATCHDOG` выключен, его reset cause остаётся открытым.
> Подробности и capture hashes: `early-boot/watchdog-inherited-handoff-20261201.md`.

> Correction — UFS allocator flags (2026-12-04): прежняя трактовка
> `scsi_host_alloc` была ошибочной: пропущена инструкция `orr w8,w8,#0x8000`
> по `0xb8ed84`. Она добавляет `__GFP_ZERO` к обычному GFP_KERNEL; реально
> выбранные флаги `0x006080c0` включают zero, а условная DMA-ветка
> `0x006080c1` тоже включает zero. Поэтому большое выделение `0x2900` через
> `kmalloc_order -> alloc_pages` обнуляется, несмотря на отключённый global
> `INIT_ON_ALLOC_DEFAULT_ON`; `want_init_on_alloc(flags)` возвращает true по
> `flags & __GFP_ZERO`. HBA `+0xe8` начинает с NULL; candidate `kzalloc()`
> согласуется с этим аспектом Image. Подробные instruction offsets и source
> cross-check внесены в `early-boot/ufs-crypto-image-source-closure-20261204.md`
> и `early-boot/ufshcd-crypto-set-vops-reference-scan-20261204.txt`. Bounded
> HBA init spans не меняют `+0xe8`; whole-Image indirect assignment census
> остаётся открытым. Listing hashes: `scsi-host-alloc-stock-disassembly-20261204.s`
> `df70bb816b10719f9e447876248b53d003da5a5d89d941222a4047cdb9768c2d`;
> `kmalloc-stock-disassembly-20261204.s`
> `9184d868160abb27f943a18bfd9150cb6664c0c35d00431437ab1a78ee50b6c4`;
> `ufshcd-alloc-host-stock-disassembly-20261204.s`
> `16b8f8d53550e0570a8120f72d111753e956cfbb28de0382891cf6c67640dd58`.
> Whole-Image direct-BL census к setter не нашёл callers; проверенный
> `ADRP(setter-page)+ADD #0xa8` шаблон также не найден. Ghidra xrefs timeout
> 450 s не трактуется как отрицательный результат. No build/test/device/flash.

> UFS query/descriptor follow-up (2026-12-04): уточнено по Image: перед
> формированием query UTRD заводской `ufshcd_exec_dev_cmd`
> (`Image+0xba4574..0xba5014`) очищает `lrbp->crypto_enable` byte `+0x78`
> (`strb wzr` по адресу `0xba4720`), поэтому stale crypto state исключён;
> затем общий builder кодирует keyslot/DUN только при enable. BL8000 candidate
> сохраняет это действие в `ufshcd_compose_dev_cmd:2829`; generic baseline его
> не содержит. Отчёт и listing hash:
> `early-boot/ufs-crypto-image-source-closure-20261204.md` и
> `ufshcd-exec-dev-cmd-nonscsi-stock-disassembly-20261204.s`.
> Снят bounded listing Image `__ufshcd_issue_tm_cmd` (`0xba8958..0xba8e4c`,
> SHA `c6fa17d7…`): дополнительно привязал `find_next_zero_bit`, waitqueue
> (`init_wait_entry`, `prepare_to_wait_event`, `finish_wait`),
> `ufshcd_hold/release`, trace и timeout cleanup symbols. Зафиксированы
> отдельные tag/completion waitqueues и bitmap offsets `hba+0x128/+0x110`,
> `+0x148/+0x140/+0xb8`. ABI (`x0=hba`, `x1=UTMRD*`, `w2=tm_function`),
> stride UTMRD `0x50`, изменение request UPIU dword `+0x10`, полное
> копирование и doorbell `base+0x78` сохранены в
> `early-boot/ufs-crypto-image-source-closure-20261204.md`. Literal 25
> передаётся в `schedule_timeout`, то есть это 25 jiffies; при
> `CONFIG_HZ=250` из captured stock config — 100 ms (фактический build config
> Image независимо не доказан). `schedule`, `_raw_spin_lock_irqsave` и
> `_raw_spin_unlock_irqrestore` тоже идентифицированы по KALLSYMS.
> Все прямые callers размечены по args: abort отправляет QUERY_TASK `0x80`
> затем ABORT_TASK `0x01`, reset — LOGICAL_RESET `0x08`, raw-UPIU берёт
> tm_function из запроса. Factory caller contract теперь в UFS closure report;
> соответствующий vendor wrapper и перенос ошибок в active source ещё открыты.
> Подтверждено обнуление полного
> 0x50-byte stack UTMRD в prologue raw-UPIU функции и в abort/reset callsites;
> после этого request-половина заполняется, response/reserved остаются нулевыми
> до DMA-ответа. Это совпадает с candidate `{ {0}, }`; прежнее замечание о
> различии снято после проверки function prologue. По `crypto_vops` раннее
> сомнение также разрешено: в `scsi_host_alloc` на `0xb8ed84` выставляется
> `__GFP_ZERO`, и zero flag сохраняется до `alloc_pages`. Поэтому HBA `+0xe8`
> начинается с NULL; заводской и кандидатный аллокаторы согласуются по
> обнулению. Bounded init spans не пишут это поле, а прямых BL к setter нет;
> Image-wide проверка непрямых записей всё ещё открыта. Resume/keyslot callbacks,
> non-SCSI descriptors и block crypto/fallback integration также остаются
> открытыми. См. correction в начале файла. Без сборки,
> теста, устройства и прошивки.

> UFS capability init/key encoding (2026-12-04): по штатным CFG закрыты
> `ufshcd_hba_init_crypto_spec` array fields, AES-XTS/256 mode mask,
> `config_count + 1` slot count, clear-all bounds и cleanup. Для достижимого
> AES-256-XTS keyslot path подтверждена раскладка raw 64-byte key двумя
> половинами по 32 bytes в `cfg.crypto_key[0..63]`, затем zeroization.
> Адреса, аргументы и SHA disassemblies внесены в
> `early-boot/ufs-crypto-image-source-closure-20261204.md`. Resume callbacks,
> non-SCSI descriptor callers и block crypto/fallback integration ещё открыты.
> Уточнение: generic suspend/resume wrappers и три PM callsites уже сняты;
> HBA start вызывает `ufshcd_crypto_enable` перед CRYPTO_GENERAL_ENABLE, где
> generic path восстанавливает keyslots после reset. Установлено, что initial
> `crypto_vops` pointer равен NULL вследствие `__GFP_ZERO`; непрямые поздние
> записи и non-SCSI descriptors ещё не закрыты. Raw listings и hashes
> записаны в UFS crypto source-closure отчёте.
> Сохранены wrapper и callsite listings: `ufshcd-crypto-suspend-resume-*`,
> `ufshcd-hba-start-crypto-enable-*`, `ufshcd-crypto-suspend-callsite-*`,
> `ufshcd-crypto-resume-callsite-*` (все `20261204.s`).

> F2FS/fscrypt bio merge gate (2026-12-04): восстановлен ABI
> `fscrypt_mergeable_bio(bio,inode,next_lblk)` и подтверждены три штатных
> callsite: `f2fs_merge_page_bio` (`0x51b1b8`),
> `f2fs_submit_page_write` (`0x51bc10`), `f2fs_mpage_readpages`
> (`0x51f728`); false прекращает merge и ведёт к отправке текущего bio.
> Отдельно зафиксирована GC encrypted-page ветка: запрет crypto context на
> bio и обязательное совпадение DM default-key skip состояния. Ext4 использует
> `fscrypt_mergeable_bio_bh(bio,next_bh)` (`0x47ac10`). Сопоставлено с
> candidate inline-crypt реализацией и внесено в
> `early-boot/ufs-blk-crypto-source-closure-20261204.md`; подробные исходные
> disassembly сохранены рядом. Основное восстановление F2FS под старую
> первичную базу ещё предстоит; полного аудита загрузки пока нет.
> Дополнительно снято тело `fscrypt_mergeable_bio` (`0x3f8ad0..0x3f8c68`,
> SHA-256 `6a7ebdbf433e38f6ddbb45aa2f7bdbc727a2ec70da8584d44e3c6fd631f54fa3`):
> Image подтверждает согласование наличия inline crypto context, DM skip,
> ключа и contiguous DUN; вызов `0x3f88d0` — генератор следующего DUN, а
> HIE flag выставляется отдельной inline-проверкой policy version/ext4 magic.
> Raw listing: `early-boot/fscrypt-mergeable-bio-stock-disassembly-20261204.s`.
> Следующий source gap подтверждён в generic `submit_bh_wbc`: factory
> вызывает `fscrypt_set_bio_crypt_ctx_bh(bio,bh,0x00600000=GFP_NOIO)` (`0x3d475c`)
> до заполнения и submit bio; candidate это содержит, primary `fs/buffer.c`
> пока нет. Записано в секции Generic buffer-head bio reconstruction gap
> того же source-closure отчёта.
> Также снято тело `fscrypt_mergeable_bio_bh` (`0x3f8c68..0x3f8cf4`, SHA-256
> `60df1f88c831f7b7c669f6b3da36eadd620ca46cf4765084478fed6eb1295054`):
> восстановлена формула logical block из page index и bh offset; без mapping
> merge разрешён только без crypto context и DM skip. Listing лежит в
> `early-boot/fscrypt-mergeable-bio-bh-stock-disassembly-20261204.s`.
> Сверен ext4 multipage read: заводской Image добавляет inline bio context,
> отдельно включает software decrypt/verity post-read steps и хранит pooled
> post-read state в `bi_private`. Базовое дерево использует там старый
> `fscrypt_ctx` и не имеет этого verity/context разветвления. ABI/ветки и
> хеш disassembly описаны в секции ext4 multipage read crypto/post-read split
> `early-boot/ufs-blk-crypto-source-closure-20261204.md`.
> Для ext4 writeback установлено: factory создаёт software bounce page только
> при `fscrypt_inode_uses_fs_layer_crypto`; иначе работает bio inline-context.
> Stock completion распознаёт bounce page, возвращает control page и освобождает
> его по завершению I/O. Primary base использует старые `fscrypt_encrypt_page`,
> `pullback/restore_control_page`; эти API/ownership несовместимы напрямую.
> Сопоставление Image/candidate/base добавлено в секцию ext4 writeback
> bounce-page ownership того же отчёта.

> UFS SG/crypto descriptor checkpoint (2026-12-04): снята factory функция
> `ufshcd_map_sg` (VA `0xffffff8008c24278`, Image `0xba4278`, размер `0xb8`).
> Подтверждены DMA map/error handling, PRDT length byte-granularity quirk,
> раскладка PRD и переход в crypto SG dispatcher; для MTK Image dispatcher
> завершается no-op fallback. Candidate `ufshcd_map_sg()` совпадает по
> bounded структуре. UTRD crypto header поля в candidate описаны, но нужный
> Image callsite ещё требуется проверить из-за inline helper. Сводный crypto
> отчёт и hash listing: `early-boot/ufs-crypto-image-source-closure-20261204.md`.
> Дополнительно Image callsite `ufshcd_comp_scsi_upiu` подтвердил UTRD crypto
> header: enable/keyslot в dword 0, DUN в dword 1/3, нули в reserved DUN words
> при plain I/O. Теперь descriptor stores для SCSI-команд закрыты по Image;
> listing `early-boot/ufshcd-comp-scsi-upiu-stock-disassembly-20261204.s`.
> Factory KALLSYMS также подтверждает связанную block-crypto реализацию
> (fallback, bio crypto, fscrypt hookup, keyslot manager); primary tree этих
> файлов не имеет. `ufshcd_crypto_cap_find` ограничен AES-256-XTS и валидными
> степенями двойки data-unit 512–65536. Inventory/hash и разрыв исходников
> зафиксированы в UFS crypto closure report и
> `early-boot/ufs-blk-crypto-stock-symbol-inventory-20261204.txt`.
> Разложен source closure: 8 самостоятельных candidate core/header файлов
> отсутствуют в primary tree, плюс требуются интеграционные hunks block bio/
> request queue, fscrypt/ext4/f2fs и UFS; Android KABI reserves отделены как
> несвязанные crypto changes, их копировать автоматически нельзя. Матрица
> файлов, хешей и следующих Image CFG проверок:
> `early-boot/ufs-blk-crypto-source-closure-20261204.md`. В primary source
> пока ничего не импортировано.
> Снята Image CFG `blk_crypto_init_key` (параметры x0–x6, проверки mode,
> wrapped key size, DUN 1..32 и power-of-two data unit) и UFS capability
> lookup; их listing hashes и сопоставление записаны в source closure report.
> Также закрыта цепочка bio context: allocation/free/clone/merge compatibility,
> queue-KSM match, keyslot ref acquire/release и fscrypt attachment с ext4 HIE
> flag. Это связывает fscrypt metadata с UFS request preparation статически;
> fallback submission/lifetime callsites и полный /data runtime путь остаются
> открыты. Hashes, offsets и параметры: `early-boot/ufs-blk-crypto-source-closure-20261204.md`.
> Новый checkpoint fallback dispatch: stock `blk_crypto_submit_bio` сначала
> берёт device keyslot по KSM/mode tuple, иначе уходит в fallback; write идёт
> через crypto bounce bio, read сохраняет crypto context для отложенной
> расшифровки. Stock-vs-active config подтверждает, что fallback включён в
> factory и отсутствует в active defconfig. Детали и hashes — в closure report.
> Hook order подтверждён в Image на `generic_make_request` и
> `direct_make_request`: blk-crypto submit вызывается перед queue make_request_fn;
> ненулевой результат останавливает дальнейшую отправку. Это не заменяет
> анализ stacked DM resubmit путей. Listings и VA: crypto source closure report.
> Completion/lifetime тоже уточнены по Image: `bio_endio` зовёт
> `blk_crypto_endio` перед integrity/обычной цепочкой; false удерживает bio
> до отложенной read decryption, успешный аппаратный путь освобождает slot.
> `bio_uninit` освобождает bio crypto context. DM remap и bounce ownership
> ещё открыты; дизассемблирования и hashes в UFS/block crypto closure report.
> Уточнён factory DM default-key путь: stock config включает
> `CONFIG_DM_DEFAULT_KEY`, `default_key_map` пропускает crypto-context для
> fscrypt-marked bio, иначе устанавливает DM key/DUN; DM split helper
> resubmits mapped bio через `generic_make_request`, где нижняя UFS очередь
> повторно проходит crypto dispatch. Primary tree target не содержит.
> Теперь bounded Image CFG также закрывает passthrough KSM setup и DM table
> intersection: DM создаёт очередь KSM (features=3, все mode masks стартуют
> `0xff`), а таблица оставляет только режимы, поддерживаемые каждым target и
> каждым underlying device; target без opt-in очищает все inline-crypto modes.
> Функции, AAPCS64 аргументы, queue offset `+0x308`, listing hashes и
> candidate cross-check: `early-boot/ufs-blk-crypto-source-closure-20261204.md`.
> Runtime target/table для dm-37 всё ещё неизвестны.

> Filesystem-to-fscrypt Image callsite census (2026-12-04): просканированы
> прямые ARM64 BL к factory `fscrypt_set_bio_crypt_ctx`/`_bh`: 14 generated
> callsites внутри `__blockdev_direct_IO`, четыре F2FS (`f2fs_submit_page_bio`,
> `f2fs_grab_read_bio`, `f2fs_merge_page_bio`, `f2fs_submit_page_write`), два ext4, два iomap,
> generic `submit_bh_wbc`, `fscrypt_zeroout_range` и внутренний bh-wrapper.
> Сохранены bounded listing/hash для основных FS функций и подтверждено
> соответствие точкам в candidate source. Это доказывает включённую в Image
> интеграцию, но не исполнение всех ветвей во время старта Android. Таблица
> callsites/аргументов и ограничения: `early-boot/ufs-blk-crypto-source-closure-20261204.md`.

> DM bio ownership closure (2026-12-04): factory Image `clone_bio()` явно
> вызывает `bio_crypt_clone(clone, original, GFP_NOIO)`; `bio_split()` также
> копирует crypto-context через `bio_clone_fast` → `bio_crypt_clone`. В DM
> bio_list ветке split создаёт processed-prefix, оставляет tail в исходном bio,
> а chain связывает их итоговое завершение. Пройдены
> `__map_bio`, `clone_endio`, `dec_pending`, DM split remainder, resubmit,
> REQUEUE/KILL и final `bio_endio`; clone completion снимает refs, оригинал
> завершается последним, после чего срабатывает `blk_crypto_endio`. Сохранены
> точные Image ranges и listing hashes в
> `early-boot/ufs-blk-crypto-source-closure-20261204.md`. Это закрывает
> статический data-bio DM remap/split lifecycle. Runtime target dm-37 ещё
> не атрибутирован.

> Block-crypto fallback ownership closure (2026-12-04): factory read path
> сохраняет исходные DUN/iterator в pooled fallback context, при I/O error
> освобождает wrapper и продолжает обычный error completion; успешное чтение
> удерживает первый bio_endio до workqueue decrypt, затем очищает keyslot/work/
> context и повторно вызывает bio_endio. Write fallback заменяет bvec pages на
> mempool bounce pages, а encrypt endio возвращает страницы, копирует status и
> завершает source bio; перед submit source keyslot отпускается и fallback KSM
> marker снимается. Ошибочные пути освобождают только выделенные ресурсы.
> Точные CFG и hashes в `early-boot/ufs-blk-crypto-source-closure-20261204.md`.
> Вместе с DM разбором статический clone/split/remap/completion lifecycle
> block-crypto закрыт; конфигурация не доказывает, hardware ли реально
> обслуживает каждый startup bio.
> Проверка primary reconstruction base выявила source-shape drift: в его
> F2FS отсутствует factory-символ `f2fs_merge_page_bio`, а `__bio_alloc`
> имеет прежнюю 7-аргументную форму; candidate уже рефакторит F2FS и fscrypt
> Kconfig/source units. Поэтому required code нужно адаптировать к baseline
> по factory CFG, не копировать файлы целиком. Детали и exact paths в
> closure report; в primary crypto/F2FS source пока не импортировался.
> Отдельно recovered factory ABI `f2fs_grab_read_bio(inode, blkaddr,
> nr_pages, op_flag, first_idx, for_write)` и оба callsite setup: page index
> проходит для DUN; software fscrypt decrypt/verity post-read остаются
> отдельными от inline crypto. Pseudocode, ranges/hashes и primary adaptation
> path: `early-boot/f2fs-grab-read-bio-source-reconstruction-20261204.md`.
> Stock runtime capture уточняет, что `/data` смонтирован с `/dev/block/dm-37`
> как F2FS `inlinecrypt`; самой `dmsetup table` в захвате нет, поэтому target
> type dm-37 пока не атрибутирован. Эта граница добавлена в closure report.

> UFS crypto request path update (2026-12-04): factory Image bounded CFG
> подтверждает `q->ksm` hookup (`hba+0x1478` → queue `+0x308`) и подготовку
> request crypto: enable/keyslot в LRB `+0x78/+0x79`, DUN в `+0x80`, включая
> ext4 HIE DUN `blk_rq_pos >> 3`. MTK callback slots для prepare/map/complete
> пусты: Image выбирает generic prepare и no-op map/complete fallback.
> Candidate совпадает по bounded ветке. Основная SG/UTRD crypto-доставка,
> blk-crypto plumbing, полный UFS/FS source closure и загрузочный аудит всё
> ещё открыты. Подробности, offsets и listings: `early-boot/ufs-crypto-image-source-closure-20261204.md`.

> MTK HCE crypto SMC (2026-12-04): Image подтверждает PRE_CHANGE reset path
> с задержкой 600 µs и assert/deassert порядком HCI/crypto/UniPro; затем при
> установленной crypto capability вызывается SMC `0xc2000276`, `cmd=4`,
> `enable=1`. Ошибка SMC только логируется. BL8000 candidate совпадает в
> bounded ветке. Listing и аргументы — в UFS crypto closure report.

> UFS inline-crypto init Image/source checkpoint (2026-12-04): factory
> `ufshcd_init()` вызывает `ufshcd_hba_init_crypto()` до
> `ufshcd_hba_enable()`; crypto init error идёт по ошибочному пути host.
> Зафиксированы CFI variant callback/fallback, MMIO crypto capability read,
> HBA offsets `+0x1458/+0x1460/+0x1468/+0x1478`, keyslot manager path и
> enable/reprogram flow. BL8000-кандидат совпадает в этих bounded ветках;
> полный request/keyslot/blk-crypto parity ещё открыт. Хеши и listings:
> `early-boot/ufs-crypto-image-source-closure-20261204.md`. Статический
> разбор, без source import/build/test/device/flash.

> UFS crypto keyslot callbacks (2026-12-04): factory program/evict CFG
> подтверждает AES mode/keyslot/capability/data-unit validation, временную
> crypto config с явным zeroing, программирование ключа и полную очистку slot
> при eviction; BL8000 source-последовательность совпадает. `ufshcd_program_key`
> также восстановлен до store-order: очистка dword 16, запись 0–15, затем 17
> и dword 16 последним, с барьерами и optional `vops->program_key` callback.
> Остаются key encoding и request-to-keyslot path.

> UFS MTK key callback selection (2026-12-04): `ufs_mtk_probe` передаёт
> vops object на Image offset `0x1e121f8`; slot `+0xb0`, который проверяет
> factory `ufshcd_program_key`, в Image object нулевой. Factory поэтому идёт
> через generic MMIO key write path, а кандидатный MTK initializer не задаёт
> `program_key`. Точная полная раскладка остальных vops-полей ещё открыта;
> это только подтверждение данной callback ветви.

> UFS probe/init Image cross-check (2026-12-04): сняты семь точных
> диапазонов factory Image для `ufs_mtk_phy_probe`, `ufs_mtk_probe`, PHY
> driver init, host driver init, `ufs_mtk_init`, `ufs_mtk_get_boot_type` и
> `ufshcd_pltfrm_init`.
> PHY probe показывает allocation/resource/
> MMIO/two-clock/PHY-provider flow; host probe допускает общий UFS init только
> при boot type `2`, иначе возвращает `-ENODEV`. BL8000 same-version candidate
> совпадает по общей форме; точное host match-data значение Image `0x5`
> совпало с MT6877-кандидатными quirk bits 0 и 2. Clock names также
> подтверждены (`unipro`, `mp`). Layout/parity остальных функций и полный
> UFS/crypto/filesystem source closure ещё не закрыты. Первичное дерево
> пока не содержит требуемую MTK UFS host/PHY реализацию; аудит загрузки
> открыт. Функции, VA/offset, хеши listing и дальнейшие шаги:
> `early-boot/ufs-mtk-probe-image-source-closure-20261204.md`. Только
> статический разбор сохранённых артефактов; без сборки, теста, доступа к
> устройству или прошивки.

> UFS PHY FDT bind discrepancy (2026-12-04): Image/candidate PHY compatible
> — `mediatek,mt8183-ufsphy`, тогда как официальный base+DTBO и отдельный
> live-DTB имеют `mediatek,ufs_mphy` на `/ufs_mphy@11fa0000`. Однако в обоих
> сохранённых DTB отсутствует `phys` у UFS host; BL8000-кандидатный
> `ufs_mtk_bind_mphy()` считает `-ENODEV` нефатальным, а Image содержит
> соответствующие диагностические строки. Поэтому mismatch реален для
> отдельного PHY node, но пока не доказан как блокер host/storage boot.
> Подробности и ограничения: `early-boot/ufs-mtk-probe-image-source-closure-20261204.md`.

> UFS host optional-PHY CFG (2026-12-04): дополнительно снята полная функция
> `ufs_mtk_init` (VA `0xffffff8008c5262c`, Image `0xbd262c`). Она зовёт
> `devm_of_phy_get_by_index(dev, of_node, 0)`; `-ENODEV` логирует, очищает
> mphy и переживает, но `-EPROBE_DEFER` и другие ошибки очищают variant и
> возвращаются. Это совпадает с BL8000-кандидатным `ufs_mtk_bind_mphy()` и
> объясняет отсутствие `phys` у сохранённого stock UFS host DTB. Статическая
> сверка, без сборки/устройства/прошивки; хеш listing и CFG в отчёте UFS.

> Android storage boot gate (2026-12-04): сверка stock runtime показывает
> `/` и `/vendor` на ext4, `/data` на f2fs; fastboot сообщает userdata=f2fs,
> а `ro.boot.boot_devices` включает `11270000.ufshci`. Текущий
> `stock-reconstruction` defconfig не включает EXT4/F2FS, DM verity/crypt,
> блочное inline encryption и UFS; в первичном дереве отсутствует MTK UFS
> host/PHY код, хотя stock `.config` и Image initcall descriptors подтверждают
> UFS host/PHY/debug init. Старое замечание о ненужности дисковых ФС относится
> только к Alpine initramfs (`kernel110-boot-stack-audit`), не к требуемой
> штатной Android storage path. Следующий обязательный source-closure блок:
> восстановить BL8000-кандидат UFS + blk-crypto + ext4/f2fs/DM по exact Image,
> без переноса Xiaomi-специфики. Подробный ABI/конфиг разрыв и хеши:
> `early-boot/stock-config-kconfig-closure-review-20261203.md`, “Stock Android
> storage/filesystem boot gate”. Сборку/тест/устройство/прошивку не выполнял.

> Watchdog parameter default (2026-12-04): captured factory config selects
> `WATCHDOG_HANDLE_BOOT_ENABLED=y`; current core initializes the boot handler
> parameter from `IS_ENABLED(...)`, and saved stock cmdline/bootconfig contain
> no override. The captured stock source/config path therefore defaults to
> servicing an inherited WDT. This does not prove #103 state: its config had
> `CONFIG_WATCHDOG` off, and runtime `WDT_MODE.EN`/reset cause remain unknown.
> Evidence and hashes in `early-boot/watchdog-inherited-handoff-20261201.md`.

> MTU3 IRQ softconnect correction (2026-12-04): exact parent-IRQ listing
> shows that with `softconnect=0`, pending MAC2 takes precedence: it logs,
> W1C-acks enabled U2-common status and exits; otherwise pending BMU logs,
> acknowledges enabled endpoint status and exits. Active `mtu3_irq()` had
> dispatched these handlers unconditionally. Added both exact pre-dispatch
> branches and recorded register/flag/string offsets in
> `early-boot/mtu3-irq-softconnect-source-correction-20261204.md`. This closes
> only the IRQ wrapper gates; sibling handlers and runtime #103 delivery stay
> open. Static only; no build/test/device/flash.

> Extcon notifier callback closure (2026-12-04): rechecked the exact factory
> power-supply and TCPC callback listings against current source. Confirmed
> property IDs/error defaults, role and USB_TYPE predicates, role-work ABI and
> CPU-8 queue; TCPC event IDs 9/14/17, registration mask `0x0e`, Type-C state
> and polarity branches, bypass-sink gate, DR_SWAP ordering and callback
> returns. This closes bounded callback semantic CFG only. Compiler parity,
> full driver/registration parity and #103/final-FDT runtime attribution remain
> open. Details/hashes: `early-boot/extcon-notifier-callback-source-closure-20261204.md`.
> Static only; no build/test/device/flash.

> #103 USB PHY log-provenance cross-check (2026-12-04): уточнено, что
> первоначальные T-PHY/MTU3 события 0.125–0.738 s подтверждаются полным
> `console-ramoops-0` (SHA-256 `2713b078…`), тогда как live ACM capture
> начинается уже при uptime 25.52 s и содержит только `dmesg | tail -n 180`;
> он показывает retry, но не является вторым свидетельством исходного
> `failed to get phy-0`. Первый `PTR_ERR`, provider-list state и финальный
> handoff FDT всё ещё неизвестны. Разбор с полными хешами:
> `early-boot/usb103-mtu3-phy-defer-attribution-20261202.md`, “Runtime-log
> provenance cross-check”. Статически/по сохранённым файлам; без
> build/test/device/flash.

> Extcon probe Image/source closure (2026-12-04): compared the exact factory
> `mtk_usb_extcon_probe` listing at Image offset `0xb27354` with the active
> `stock-reconstruction` source. Confirmed `charger` power-supply notifier
> initialization between ID setup and TCPC, and the nonfatal TCPC
> lookup/notifier behavior; matched direct role-switch, VBUS-regulator and
> workqueue failure returns, while ID/PSY/TCPC init failures log and continue.
> Function range, source/Image hashes, strings and remaining limitations are in
> `early-boot/extcon-probe-source-closure-20261204.md`. This closes only the
> bounded probe control-flow gap. Full extcon notifier/compiler parity,
> final-FDT attribution and #103 runtime probe evidence remain open. Static
> only; no build/test/device/flash.

> Android Binder config/source gap (2026-12-03): factory `.config` selects
> `ANDROID_BINDER_IPC=y`, devices `binder,hwbinder,vndbinder`, and
> `ANDROID_BINDERFS=y`; the factory initcall table contains level-6
> `binder_init` at `0xffffff8009271d44`. Enabled IPC, BinderFS and the stock
> device string in active `stock-reconstruction` defconfig; Kconfig resolution
> confirms all three. The refreshed resolved config has 697 enabled symbols
> (672 shared stock-enabled, 770 stock-enabled absent, 189 present but off);
> row-level delta is `early-boot/active-defconfig-vs-stock-config-binder-20261203.tsv`.
> Binder IPC/BinderFS update (2026-12-03): exact-base disassembly confirms
> factory `binder_init`→`init_binderfs` and BinderFS use from `binder_open` /
> `binder_release`. Restored donor-derived BinderFS source/UAPI/internal ABI,
> config/build wiring, and Binder open/release/init integration in active
> `stock-reconstruction`; excluded MIUI `proc_transaction`, absent from Image
> strings. This closes the source-presence gap only. BinderFS layout/lifetime
> comparison established `binderfs_info` (0x30 bytes), `binder_device`
> (0xa8 bytes), and the 264-byte ioctl request; corrected donor UAPI major/minor
> widths to `__u32`. BinderFS lifetime parity, full Binder bodies and runtime
> use remain open. It supersedes the
> earlier incomplete negative KALLSYMS search. Review, hashes and
> evidence limits: `early-boot/android-binder-source-closure-review-20261203.md`.
> No kernel build/test/device/flash.
> Binder lifetime continuation (2026-12-03): factory `binder_proc_dec_tmpref`
> now bounds `tsk/cred/context/binderfs_entry` at `proc+0x48/+0x78/+0x228/+0x238`
> and object size `0x240`; active candidate member placement and credential
> get/put were corrected accordingly. `binderfs_evict_inode` is also bounded:
> it clears inode state, decrements mount device count, releases the allocated
> minor, and frees context name/device at final ref. Compiled struct offsets
> remain unverified. Remaining Binder items include allocator/ioctl bodies,
> broader Binder function parity and runtime use.
> Raw refcount listing and hash/function map are recorded in the review above.
> BinderFS continuation: exact Image bodies for `binderfs_fill_super` and
> `binderfs_parse_mount_opts` were compared stage-by-stage with the active
> candidate. Default root/control/device/log creation, parser tokens/ranges,
> capability/error returns and remount stats-mode rollback agree semantically;
> compiled parity remains unverified. Recorded a factory lifetime quirk: the
> inline control-device creation stores its minor/device but has no observed
> `device_count` increment, while generic character-inode eviction decrements
> that counter. Active source mirrors this behavior; preserve as Image evidence,
> not a suggested fix. The full bounded `binderfs_binder_device_create` body
> was then
> compared: lock/count/max/IDA, allocation, request copy ordering, dentry
> collision, and rollback of name/device/count/minor/inode match the active
> source semantically. The optional global log-tree construction was then
> compared in exact order, with fops/data pairings and direct error returns;
> this BinderFS mount-tree path is semantically mapped. Compiled parity and
> broader Binder behavior remain open.
> `binder_ctl_ioctl`, `binderfs_unlink` and `binderfs_rename` were also fully
> bounded: only `BINDER_CTL_ADD` is accepted; copy failure is `-EFAULT`,
> unknown ioctl is `-EINVAL`; binder-control dentry cannot be unlinked or used
> as either rename endpoint (`-EPERM`); other operations delegate to generic
> VFS helpers. Active source semantics match. See function/argument map in the
> Binder review for exact Image addresses and limits.
> Factory Binder core ioctl pass found two missing active ABI paths:
> `BINDER_GET_NODE_INFO_FOR_REF` (`0xc018620c`) and
> `BINDER_SET_CONTEXT_MGR_EXT` (`0x4018620d`). Restored their UAPI and source
> branches after checking the exact Image's 24-byte layouts, output/reserved
> field checks, context-manager authorization, node ref/count offsets, and
> optional FBO delivery. The same factory helper passes saved `proc->cred`
> (`+0x78`) to `security_binder_set_context_mgr`; the candidate had passed
> `proc->tsk`. Updated generic LSM API and SELinux hook to consume credentials
> and use `cred_sid()`. This is a source correction with disassembly support;
> no compile/runtime check. Binder core and allocator audit remains open.

> Extcon stale-claim correction (2026-12-03): later Image-bounded changes
> resolve the `work_struct` +0x30 timer offset via two Android KABI reserve
> slots, `delayed_work` size 0x68, extcon/role-work 0x20-byte enclosing gaps,
> `id_gpiod` at extcon+0x38 and `bypss_typec_sink` at +0x148. Active headers
> represent all observed object offsets; gap-member identities and full
> whole-driver parity remain open. `mtk_usb_extcon_detect_cable` candidate
> now follows the bounded Image GPIO/VBUS/role-allocation/CPU-8 queue path.
> Older statements in the detailed extcon report that the +0x30 work layout,
> +0x148 tail or these worker fields remain unresolved are superseded by its
> later correction sections. See `early-boot/extcon-update-role-source-review-20261203.md`.

> KPD probe recovery comparison (2026-12-03): exact factory
> `kpd_pdrv_probe` `0xffffff8008d07cf4..0xffffff8008d0827c` ABI is
> `int(platform_device *)`; major clock, pinctrl, DT, input-device and IRQ
> control flow aligns with the MT6877 donor at the reviewed boundaries.
> Factory config has `KPD_PWRKEY_USE_PMIC` and `MTK_PMIC_NEW_ARCH` enabled,
> MRDUMP/ENG disabled. Further exact Image inspection found a second KPD source
> delta in addition to PROG1/2: call `hct_customkey_f1_init()` and then add
> KEY_F1 capability. No matching helper source exists in active/donor trees;
> bounded helper listing SHA-256 `4c6c857b87f5b2c1b8200699fb231e6b63a49826256327df3b3f7bffb3360e7b`.
> Full call/error comparison and known config gates:
> `early-boot/kpd-probe-source-recovery-review-20261203.md`; remaining HCT
> helper, tasklet/IRQ, sysfs/debugfs and PM source parity remain open. Static
> only; no integration/build/test/device/flash.

> Correction to the earlier KPD/extcon notes above (2026-12-04): those lines describe the pre-integration state and are superseded. The active primary reconstruction now has `drivers/input/keyboard/mediatek/kpd.c` plus `hct_customkey.c`, including the KPD input global, Image-confirmed PROG1/2 and F1 event paths, and has the extcon MT6877/V1 `mtk_usb_extcon_set_vbus(bool)` ABI/cable-worker corrections. This was verified by inspecting the current source and the later entries in `sources/linux-4.19.191-stock-reconstruction/RECONSTRUCTION_STATUS.md`; none of it has been built. Full source/compiler parity, FDT/probe runtime attribution and remaining extcon field identities stay open.

> LK watchdog timing comparison for #103 (2026-12-03): the exact LK K64
> candidate path writes WDT length `30 << 11` and reload key `0x1971` just
> before SMC handoff. The #103 pstore's final one-second heartbeat is at
> `28.921430 s`, with the next marker absent; this is consistent with a
> nominal 30-second expiry roughly 1.08 seconds later if that LK path and
> `WDT_MODE.EN` were active. The #103 config had `CONFIG_WATCHDOG` off, so it
> had no Linux driver/core service path. This timing raises watchdog expiry as
> a plausible hypothesis but does not establish it: no #103-matched LK log,
> WDT mode/last-reload sample, or fresh reset-cause record exists. Candidate
> #108's ~15.504 s kick interval is separate evidence, not attributable to
> #103. Details: `early-boot/watchdog-inherited-handoff-20261201.md`, section
> “#103 timeout-window comparison”. Static artifact review only.

> Factory DTB/DTBO provenance cross-check (2026-12-03): официальный `boot.img`
> распаковывается в тот же factory Image hash, а встроенный base FDT совпадает
> с сохранённым LK main-DTB. Entry 0 из официального `dtbo.img` совпадает с
> A-slot backup entry; применение overlay к штатному base побайтно
> воспроизводит сохранённый offline merge. Применение того же overlay к
> сохранённой пересборке #103 даёт ограниченный candidate FDT с KPD
> свойствами и USB-узлом #103, но это не FDT реально прошитого образа:
> хэши пересборки и записанного #103 различаются, а поздние LK fixup-ы
> `/reserved-memory` и `/chosen` отсутствуют. Статическая цепочка
> parser/context→FDT slot→mblock updater→SMC x2/Linux x0 описана, но выбор
> маршрута в #103, числовой указатель и финальные байты FDT остаются
> неизвестны. Доказательства: `early-boot/boot-dtb-dtbo-provenance-review-20261203.md`
> и `early-boot/lk-fdt-output-slot-writer-audit-20261201.md`. Offline/static;
> без build/test/device/flash.

> Extcon target correction (2026-12-03): raw BL target `0xb27b7c` resolves from the exact Image base to VMA `0xffffff8008ba7b7c`, not `0xffffff8008bd7b7c`; factory KALLSYMS identifies it as `mtk_usb_extcon_set_vbus`. Its ABI is `bool(w0)`, uses global `primary_charger`, enables OTG/sets 2,000,000 boost-current units/calls `mobile_source_handler` on enable, and disables OTG/calls the handler on off. That handler emits `KEY_PROG1`(148) for on and `KEY_PROG2`(149) for off through `kpd_input_dev`; direct BL census has four extcon callers, three of which send off. Active reconstruction lacks this keypad subtree and handler definition, so this is a coupled keypad/source-recovery gap. See `early-boot/extcon-update-role-source-review-20261203.md`, `early-boot/extcon-set-vbus-stock-disassembly-20261203.s` (SHA-256 `fad0b24483328cab341c6419529a54fd0c387ed3b194c8357e74a9f0215fa2e2`), and `early-boot/mobile-source-handler-stock-disassembly-20261203.s` (SHA-256 `75f76178bba90c3ae15c1d2814753617af604827770b8506a9b2d0bd1e51f4a5`). The earlier `0x8bd...` address/anomaly interpretation is superseded. The main source tree is `sources/linux-4.19.191-stock-reconstruction`; historical `kernel6` naming in older rows below is stale and does not indicate Linux 6.x or the active tree. Static only; no build/test/device/flash.

> MTK IOMMU probe error-path follow-up (2026-12-03): traced factory `mtk_iommu_probe` through the common epilogue and compared against `mtk_iommu_v2.c`. Resource/map/IRQ and helper errors preserve their return values; failed `cell-index` read logs and continues with zero ID; invalid controller ID/count returns success. After power-on, hardware-init/sysfs/register failures return directly with no probe-level power-off rollback in the Image or candidate. Secure IRQ failure returns `-ENODEV`; absent secure-node path returns success before the three-bank loop; bank IRQ failures continue. Late low-power off failure occurs after registration/list insertion, logs but returns the error. This is static control-flow evidence only; helper-internal unwind and factory DT branch remain open. Details/ABI/source line map: `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`, section “Factory probe return and unwind audit”; full Image listing SHA-256 `f905a7f299cbf8e1c81eec759eba57df8403852438a5bb77670c7bffa83bc5bb`. No build/test/device action.

> Уточнение watchdog initcall CFI 2026-12-03: найдено точное соответствие descriptor `__initcall_65_407_mtk_wdt_driver_init6` по адресу `0xffffff8009d39578`: его callback qword равен `0xffffff8009271514`; единственная инструкция thunk — `b 0xffffff8009c27180`, а KALLSYMS точно называет цель `mtk_wdt_driver_init`. Раньше thunk имя/цель считались недостаточно атрибутированными; теперь подтверждён переход descriptor→CFI thunk→driver init, неизвестно лишь hash-name компилятора. Listing и SHA добавлены в `early-boot/mtk-wdt-initcall-cfi-thunk-stock-20261203.s` и `reconstruction-notes.md`. Статический разбор.

> Driver-core/deferred-probe continuation 2026-12-03: `device_links_check_suppliers(dev)` (Image VA `0xffffff800887e400`, raw offset `0x7fe400`, ABI `x0=dev`) повторно сопоставлена с текущим `drivers/base/core.c` по сохранённому Image listing. Совпали ранняя проверка `needs_suppliers`/`need_for_probe`, блокировка списка поставщиков, MANAGED/SYNC_STATE_ONLY условия, inline rollback в AVAILABLE/DORMANT с `-EPROBE_DEFER`, финальная установка `DL_DEV_PROBING` и баланс mutex. Точная карта ABI/смещений и ветвей добавлена в `early-boot/android-sync-state-driver-core-source-gap-20261201.md`. Закрыта семантическая CFG только этой функции; фактический provider и исход deferred PHY lookup на #103 всё ещё не установлены. Статический разбор, без сборки и действий с телефоном.

> Deferred-probe retry path 2026-12-03: штатный Image путь `driver_deferred_probe_add` (`0xffffff80088855e0`), level-7 `deferred_probe_initcall` (`0xffffff8008885934`, CFI descriptor `0xffffff8009272430`) и `deferred_probe_work_func` (`0xffffff80088870a0`) сверен с `drivers/base/dd.c`. Подтверждены pending→active list splice, trigger counter, две синхронно flush-нутые retry pass-ветки, device ref удержание и вызов `bus_probe_device` на каждом элементе. В #103 этот механизм объясняет повтор MTU3 внутри initcall, но не первопричину первого PHY defer и не конкретный LK/FDT/provider набор. Offset/глобалы/хеши листингов: `early-boot/android-sync-state-driver-core-source-gap-20261201.md`; raw `.s` листинги `deferred-probe-{list-helpers,initcall,worker}-stock-disassembly-20261203.s`. Статика; без сборки и действий с телефоном.
> Сверка baseline #103: brace-bounded тела `deferred_probe_initcall`, `driver_deferred_probe_trigger`, `deferred_probe_work_func` побайтно совпадают с соответствующими функциями stock-reconstruction (`dd.c`: размеры 663/662/1535 байт). Это связывает generic retry-логику #103 с Image-сверенной веткой, но не раскрывает фактический PHY errno или FDT provider state.

> USB gserial data-path slice 2026-12-02: `gserial_connect` (`0xffffff8008cdeb50`, ABI `x0=gserial*`, `w1=port`) and `gs_start_io` (`0xffffff8008cdece4`) compared with active `u_serial.c`. Confirmed endpoint enable/rollback order, endpoint `driver_data`, `ioport`/`port_usb` association, 16-request RX/TX pools with endpoint `maxpacket` and `GFP_ATOMIC`, `gs_start_rx` startup and `-EIO` cleanup. `gs_read_complete` queues request and schedules TTY push tasklet; `gs_write_complete` recycles request/decrements count and handles normal, shutdown and transient-error statuses. Callback CFI entries and helper addresses recorded. This closes only bounded queue setup/completion; start_rx/start_tx, tasklet data delivery, TTY write path, MTU3 IRQ/requests and #103 endpoint attribution remain open. Review/listings: `early-boot/gserial-data-path-source-review-20261202.md`, `gserial-connect-stock-disassembly-20261202.s`, `gs-start-io-stock-disassembly-20261202.s`, `gs-read-complete-stock-disassembly-20261202.s`, `gs-write-complete-stock-disassembly-20261202.s`. No build or device operation.

> USB gserial follow-up 2026-12-02: The previously open generic serial-flow slices `gs_start_rx`, `gs_rx_push`, `gs_start_tx` and `gs_write` are now compared with `u_serial.c`. Image confirms the RX tasklet's partial TTY insertion accounting, backpressure/throttle branches, request recycling/refill, TX kfifo packetization and endpoint queue rollback. Exact helpers include `usb_ep_queue`, `__kfifo_in`, `tty_insert_flip_string_fixed_flag`, `tty_flip_buffer_push` and `__tasklet_schedule`. These close the generic TTY↔USB serial glue at the reviewed function boundaries; MTU3 QMU completion/IRQ/controller source parity, exact #103 endpoint/input attribution and whole-subsystem dependency closure remain open. Details/listings: `early-boot/gserial-data-path-source-review-20261202.md`, `gs-{rx-push,start-rx,start-tx,write}-stock-disassembly-20261202.s`. No build/device action.

> MTU3 queue-to-QMU continuation 2026-12-02: exact Image `mtu3_gadget_queue` (`0xffffff8008caaab8`), `mtu3_prepare_transfer` (`0xffffff8008cab2e8`), `mtu3_insert_gpd` (`0xffffff8008cab310`) and `mtu3_qmu_resume` (`0xffffff8008cab28c`) compared with active `mtu3_gadget.c`/`mtu3_qmu.c`. Corrected a source mismatch: factory TX/RX descriptor publication leaves checksum byte zero and executes `dmb ish` before setting HWO; active reconstruction had calculated/written generic nonzero checksums. Removed that helper and now use `smp_mb()` before HWO. Queue validation, DMA map, ring-full `-EAGAIN`, request list insertion, resume CSR choice/retry agree in reviewed spans. The Image contains an alternate GPD-format branch on `mtu+0x5ac` bit 9; `ssusb_gadget_init` (`0xffffff8008ca67dc`) explicitly clears it at `0xffffff8008ca6944..0x8ca6948`, and the exhaustive MTU3-range field-reference scan found no later write setting it. Thus the normal reachable format is the legacy format represented by the reconstruction. Review/raw listings: `early-boot/mtu3-gadget-qmu-queue-source-review-20261202.md`, `mtu3-{gadget-queue,qmu-resume,prepare-transfer,insert-gpd}-stock-disassembly-20261202.s`. No build/device action.

> QMU lifecycle continuation 2026-12-02: `mtu3_qmu_start/stop/flush` compared with Image. TX/RX start registers and DMA-request/error/ZLP setup, already-active early success, CSR STOP/poll timeout paths, flush order and HWO/ring-pointer reset agree with active `mtu3_qmu.c` at the reviewed boundaries. The bit-9 alternate GPD format exists in the Image but is not enabled by the audited normal factory initialization path. See `early-boot/mtu3-qmu-lifecycle-source-review-20261202.md` and three `mtu3-qmu-{start,stop,flush}-stock-disassembly-20261202.s` listings. Remaining QMU gaps: full register-helper/CFI and ISR compiler parity, all GPD helper/error paths, and exact #103 controller/endpoint runtime attribution. No build/device action.

> MTU3 endpoint lifecycle continuation 2026-12-02: `mtu3_gadget_ep_enable/disable`, `mtu3_config_ep/deconfig_ep` compared with reconstructed `mtu3_gadget.c`/`mtu3_core.c`. Descriptor validation, speed-dependent interval/burst/mult derivation, slot selection, FIFO bitmap allocation, TX/RX CSR programming, QMU done interrupt enable, ring-allocation rollback and disable/drain/free order agree in reviewed control-flow. The reachable legacy format is confirmed by the init-time clear of packed flag bit 9. ACM's actual endpoint descriptor values on #103 remain unproven. Review/listings: `early-boot/mtu3-gadget-ep-enable-source-review-20261202.md`, `mtu3-gadget-ep-enable-stock-disassembly-20261202.s`, `mtu3-gadget-ep-disable-stock-disassembly-20261202.s`, `mtu3-config-ep-stock-disassembly-20261202.s`, `mtu3-deconfig-ep-stock-disassembly-20261202.s`. Static only.

> MTU3 request giveback continuation 2026-12-02: `mtu3_req_complete` (`0xffffff8008ca91b4`) compared to active source, including list unlink, `-EINPROGRESS` status update, EP0 DMA-unmap exception, trace/debug order, lock release, `usb_gadget_giveback_request` call, lock reacquisition and busy-state restore. This confirms the QMU completion callback contract, but not the exact ACM request/runtime on #103. Review/listing: `early-boot/mtu3-request-completion-source-review-20261202.md`, `mtu3-req-complete-stock-disassembly-20261202.s`. No build/device action.

> ACM→UDC bridge continuation 2026-12-02: exact Image `config_ep_by_speed_and_alt` and `usb_ep_enable` compared with generic gadget source. Factory speed selection commits the chosen FS/HS/SS/SSP endpoint descriptor/maxpacket and companion fields; `usb_ep_enable` CFI-dispatches `ep->ops->enable`, sets enabled only on success, and traces the result. The MTU3 callback resolves to `0xffffff8008caa3d4`, CFI entry `0xffffff8009253f84`, type suffix `e942fe1a0e92e78cee604e2c023d008d`. This statically connects the exact Image ACM `set_alt` calls to the reviewed MTU3 hardware endpoint setup; it does not attribute factory userspace descriptors or #103 runtime values. Evidence/listings in `early-boot/acm-set-alt-source-review-20261202.md`, `config-ep-by-speed-stock-disassembly-20261202.s`, `usb-ep-enable-stock-disassembly-20261202.s`.

> CMA core-initcall audit 2026-12-02: `cma_init_reserved_areas` (core level 1, descriptor `0x1cb8090`, after `dma_init_reserved_memory`) and `cma_activate_area` compared with `mm/cma.c`. Confirmed array stride/struct offsets, zeroed bitmap allocation, PFN/zone checks per pageblock, `init_cma_reserved_pageblock`, mutex setup and `-ENOMEM`/`-EINVAL` cleanup. First activation error stops processing later CMA areas but remains a nonfatal initcall result. Exact #103 areas and runtime activation outcome unknown. Details/listings: `early-boot/cma-activate-area-review-20261202.md`, `cma-*-stock-disassembly-20261202.s`. No build/device operation.

> CMA продолжение 2026-12-02: `cma_declare_contiguous` (Image `0x1bc83c0..0x1bc86fc`) сопоставлена с `mm/cma.c`: ABI восьми аргументов, лимит 8 областей, power-of-two/4-MiB alignment, fixed/highmem guards, нормализация limit, `-EBUSY` для fixed overlap, high-first allocation с low fallback, `-ENOMEM`, CMA init и memblock rollback. Расхождений не найдено в bounded path; transitive helper/compiler parity и actual #103 branch/range неизвестны. Разбор/listing: `early-boot/cma-declare-contiguous-review-20261202.md`, `early-boot/cma-declare-contiguous-stock-disassembly-20261202.s`. Без сборки и операций с телефоном.

> Исправление arm64 CMA fixup 2026-12-02: штатный `dma_contiguous_early_fixup` — не generic no-op. Тело Image `0x1bb03c0` регистрирует максимум 8 пар base/size в `dma_mmu_remap`; два inlined half-open overlap scan в page-table mapping запрещают 1-GiB/2-MiB block mapping при пересечении зарегистрированной CMA-области. Активная реконструкция исправлена: добавлены explicit arm64 header override, таблица/хук и обе проверки. Donor-код использован только как кандидат и сверён с Image; CMA callback review и memory-handoff note уточнены. Defconfig `DMA_CMA=y`, `CMA_AREAS=7` даёт 8 слотов. Без build/device operation. Детали/raw evidence: `early-boot/dma-cma-arm64-fixup-review-20261202.md`.

> Продолжение аудита memory-limit 2026-12-02: `memblock_mem_limit_remove_map` и `memblock_cap_memory_range` сопоставлены с Image. Подтверждены поиск адреса по суммарному лимиту с учётом RAM-регионов, `isolate_range`, удаление внешних memory-регионов кроме `MEMBLOCK_NOMAP`, затем обрезка `reserved` по окну `[0,max)`. Это закрывает bounded source-flow данной ветки, но не доказывает наличие `memory_limit` у #103 и не даёт числовой карты. Детали/listing: `early-boot/memblock-cap-memory-range-review-20261202.md`, `early-boot/memblock-cap-memory-range-stock-disassembly-20261202.s`. Без сборок/операций с телефоном.

> Продолжение memblock-аудита 2026-12-02: `memblock_isolate_range` (Image `0x364540`) сверена с source: ABI `x0..x4`, cap/exclusive end, capacity check с `memblock_double_array`, split нижней/верхней границ региона с сохранением флагов и корректировкой total_size, выходные индексы contained-регионов. В связке `memblock_remove_range` это доказывает generic эффект частичного `no-map`: из memory удаляется только пересечение, внешние фрагменты остаются. Это не устанавливает numeric #103 map. Разбор: `early-boot/memblock-isolate-range-review-20261202.md`; listing: `early-boot/memblock-isolate-range-stock-disassembly-20261202.s`. Без сборок и операций с телефоном.

> Продолжение memblock-аудита 2026-12-02: встроенный в `memblock_add_range` loop `memblock_merge_regions` сверён с source: сравнение exclusive end/base, условие смежности, сравнение flags, сложение размера, `memmove` хвоста, декремент count и повтор с того же индекса для цепочек; нарушение непересечения ведёт в Image `brk #0x800`-путь. В этой emitted ветке сравнения node ID не видно; не делаю из этого отдельного утверждения о Kconfig без полного config closure. Детали: `early-boot/memblock-merge-regions-review-20261202.md`. Не раскрывает содержимое FDT #103; сборок/операций с устройством нет.

> Продолжение memblock-аудита 2026-12-02: тело `memblock_double_array` (Image `0x3636e8`) сверено с reconstruction: запрет до `memblock_allow_resize`, slab и ранний memblock allocation, исключение входящего диапазона при росте reserved-массива, retry ниже него, перенос/обнуление массива, освобождение старого и резервирование нового. Image `memblock_allow_resize` — store `1` в `memblock_can_resize`; в arm64 initcall/control-flow он идёт после FDT scan и `dma_contiguous_reserve`. Поэтому ранние FDT/CMA стадии не могут расширить dynamic memblock arrays. Это не доказывает, что #103 достигал отказа/переполнения; точный #103 FDT и numeric ranges неизвестны. Детали: `early-boot/memblock-double-array-review-20261202.md`, listing: `early-boot/memblock-double-array-stock-disassembly-20261202.s`. Без сборки и операций с устройством.

> Продолжение аудита ранней памяти 2026-12-02: `memblock_add_range`, обёртки `memblock_add`/`memblock_reserve`/`memblock_add_node`, а также `memblock_remove_range`/`memblock_remove`/`memblock_free` сопоставлены с exact factory Image. Зафиксированы ABI, exclusive-end и overflow cap, вставка только незанятых промежутков, проверка flags, resize/ENOMEM path и различие memory против reserved массивов. Image slice не использует аргумент nid (`w3`), поэтому проверка NUMA node здесь не заявляется. Исходный поток совпадает с Linux 4.19.191; внутренности double-array/merge helper и полная CFG/compiler parity не заявляются. #103 final FDT и числовая карта memblock по-прежнему неизвестны. Разбор: `early-boot/memblock-add-reserve-remove-review-20261202.md`, listing: `early-boot/memblock-add-reserve-remove-stock-disassembly-20261202.s`. Сборок, тестов, загрузок и операций с телефоном не выполнял.

> Дополнение аудита ранней памяти 2026-12-02: bounded Image disassembly закрывает общий `/reserved-memory` framework от `__fdt_scan_reserved_mem` до `fdt_init_reserved_mem`: root validation, availability gate, `reg` tuple reserve, `no-map`→`memblock_remove`, phandle fallback, 56-byte/64-entry table, overlap sort и dynamic `size`/`alignment`/`alloc-ranges` allocation. В Image обнаружена 14-entry compatible/init callback table. Donor-derived `removed-dma-pool` implementation добавлена в реконструкцию; её ABI и callback bodies сверены с Image, включая `removed_mem` на `device+0x2d8`, штатное обнуление `dma_mem` на `+0x2c8`, точные `removed_dma_ops`/`removed_mem_ops` slots и allocator logic. Все уникальные тела callbacks таблицы (removed-DMA, MCUPM, PICACHU, SCP, CCCI, GZ log, SSPM, minirdump, ION) bounded по Image и сопоставлены с donor source; CCCI использует один body для четырёх entries. В active tree добавлены removed-DMA, полные donor SCP/MCUPM/SSPM/AEE, base-power/EEM, CCCI/eCCCI/CCMNI, GenieZone и MediaTek ION trees с parent Kconfig/Kbuild и заводскими selectors; callback bodies Image-проверены, parity полных драйверов не установлена. Старый standalone minirdump adapter не линкуется, чтобы не дублировать AEE регистрацию. GZ log и SSPM owner/consumer trees восстановлены и привязаны к заводским Kconfig/Kbuild selectors; parity полных модулей и транзитивная closure остаются открыты. ION owner/consumer tree теперь восстановлен с полной заводской цепочкой `STAGING`→`ANDROID`→`ION`→`MTK_ION`; whole-module parity и зависимости открыты. AEE/mrdump subtree восстановлен с factory AEE/IPANIC selectors; full-module parity и transitive dependencies открыты. Для SCP/MCUPM восстановлены directly included MTK EMI/PM-QoS/clock-fmeter/AEE/PMIC/DVFSRC headers и mailbox/IPI/RPMSG/PM-QoS/EMI providers; для CCCI — common boot/CCCI headers и selected modem consumers. Остаток транзитивной closure открыт. Адреса/CFI и listings: `early-boot/arm64-memory-handoff-review-20261201.md`, `reserved-memory-kallsyms-20261202.txt`, `early-boot/*reserved-memory-stock-disassembly-20261202.s`. Stock CMA/compaction selectors восстановлены в `bl8000_initramfs_defconfig`; `.config` не регенерирован. Точный #103 FDT и dynamic addresses неизвестны. Ghidra dossier не получен из-за MCP client timeout 450 s; parity CFG не заявляется. Сборки/тесты/прошивки/операции с телефоном не выполнялись.
> Продолжение source-integration аудита 2026-12-02: создана `early-boot/reserved-memory-source-recovery-map-20261202.md` с donor paths, stock Kconfig/Kbuild selector chain и отсутствующими owner-tree корнями. Зафиксирован split factory config: `MACH_MT6877=y`, `MTK_PLATFORM="mt6853"`; параметры используют разные source/include selectors. `MTK_PLATFORM` восстановлен в active Kconfig/defconfig. Восстановлены owner/consumer subtrees для callbacks всех vendor rows, включая AEE/mrdump и ION, с проверенными factory selector paths; полная паритетность модулей и транзитивная dependency closure открыты. Exact Image callback-body review завершён; Kconfig/Kbuild reconstruction и exact #103 final FDT/runtime attribution открыты. Сборок/тестов/прошивок/операций с телефоном не выполнял.
> Исправление реконструкции 2026-12-02: активный `drivers/misc/mediatek/Kconfig` раньше не объявлял `MTK_PLATFORM`; строковый параметр восстановлен и в BL8000 defconfig задан как `"mt6853"`, при `MACH_MT6877=y`. Это совпадает с captured factory config; generated `.config` не обновлялся. Подробности — `sources/linux-4.19.191-stock-reconstruction/RECONSTRUCTION_STATUS.md`.

> 2026-12-01, MTU3/T-PHY delta: в точном factory Image найдены одинаковые вызовы перед setup драйвера: `mtu3_probe` `0xc22cc8` и `mtk_tphy_probe` `0x605854`, оба target raw `0x8018f4`, args `(device, of_node->name)`. Точный KALLSYMS lookup подтверждает `device_rename` по VA `0xffffff80088818f4` (следующий символ `device_move` по `0xffffff80088819f8`). Ошибка идёт в `_dev_info` `0x7fe1d8`, не `_dev_err`; обе функции после этого копируют `dev.kobj.name` в `pdev->name` (MTU3 `0xc22ce0..c22cf0`, T-PHY `0x60586c..0x60587c`). Reconstruction исправлен с точным уровнем логирования и перепривязкой имени. Подробности: `early-boot/dt-device-rename-vendor-delta-20261201.md`. Общий аудит загрузки открыт.

> Дополнение к полной сверке `mtu3_probe`: штатный Image вызывает `devm_clk_get_optional` (`0x62e180`) отдельно для `ref_ck`, `mcu_ck`, `dma_ck`, `host_ck`. Wrapper из Image превращает только `-ENOENT` в NULL; прочие ошибки сохраняются. Реконструированная версия до этого скрывала все ошибки, кроме `-EPROBE_DEFER`. В Linux 4.19 reconstruction отсутствовавший API добавлен в clk-devres/header, MTU3 переключён на прямые вызовы с возвратом `PTR_ERR`; дизассемблированный wrapper и таблица символов описаны в `early-boot/mtu3-optional-clock-api-analysis-20261201.md`. Полная сверка probe и общий аудит продолжаются.

> Восстановлен пропущенный USB3 D+ pull-up путь: exact Image KALLSYMS/CFG связывает `mtu3_irq` (`0xc272d0`) → `ssusb_phy_dp_pullup` (`0xc22838`) → unbound workqueue → `ssusb_dp_pullup_work` (`0xc235c8`), callback `phy_set_mode_ext(phy0, USB_DEVICE, 5)`, задержка 50 мс, затем submode 6. На успешном probe Image инициализирует `dp_work`, указывая CFI thunk worker. В reconstruction добавлены callsite, функции, декларация и `INIT_WORK`; дизассемблирования, exact targets и остающиеся ограничения записаны в `early-boot/mtu3-usb3-dp-pullup-analysis-20261201.md`. Это покрывает поздний USB enumeration путь, не закрывая MTU3/ACM или общий аудит.

> Erratum property mapping MTU3: в `mtu3_probe` property lookup результаты записываются не в одноимённые семантические поля. Image stores: `force-vbus`→`ssusb+0x148`; `clk-mgr`→`+0x149`, которое downstream является `noise_still_tr`; `spm-mgr`→`+0x161`, downstream `clk_mgr`; `noise-still-tr`→`+0x162`, downstream `spm_mgr`. Uses подтверждены независимо в `ssusb_set_noise_still_tr` (`0xc22544`) и `ssusb_role_sw_set` (`0xc2d6e4/0xc2d6f8`). Reconstruction отражает эту наблюдаемую перестановку; не «исправлять» по именам свойств. Полная карта: `early-boot/mtu3-probe-property-field-mapping-20261201.md`.

> Продолжение `device_add` 2026-12-01: по KALLSYMS идентифицированы основные прямые callees регистрации и отката (`dev_set_name`, `kmem_cache_alloc_trace`, `kobject_add/put`, `sysfs_create/remove_*`, `bus_add/remove_device`, `dpm_sysfs_add`, `device_pm_add`, `sysfs_remove_file_ns`, `kobject_uevent` CFI thunk). Зафиксирован размер Android `device_private` allocation `0xa8` и разделены cleanup ветви сбоя самого `kobject_add` и поздних ошибок. Полный адресный разбор каждого error edge всё ещё открыт; детали в `early-boot/android-sync-state-driver-core-source-gap-20261201.md`.

> Дополнение по callees `device_add`: разрешены ещё `klist_add_tail`, `sprintf`, `blocking_notifier_call_chain`, `_dev_warn`, `__cfi_slowpath`, `__warn_printk`, `__stack_chk_fail`; подтверждено уведомление bus notifier до KOBJ_ADD и добавление parent/class klist после `bus_probe_device`. Ghidra-импорт повторно превысил клиентский лимит 450 с при серверной настройке 600 с; незавершённый сеанс закрыт. Это не мешает ручному аудиту по точным raw Image listings и KALLSYMS, но Ghidra CFG-evidence для этого Image не получено.

> Source-integrity check: brace-bounded `device_add()` active reconstruction vs BL8000 reference differs only in a shortened explanatory comment; executable statements and ordering match exactly. Это подтверждает перенос reference logic, но не подменяет сверку этой логики с инструкциями factory Image.

> Продолжение 2026-12-01 (`device_add` unwind): raw Image listing теперь сопоставлен с основными прямыми error edges: нефатальный отказ `of_node` symlink; rollback class symlink partials; группа device attrs; `bus_add_device`; `dpm_sysfs_add`; devt attribute/sysfs entry; общий KOBJ_REMOVE/kobject/glue/private cleanup; ранние `get_device_parent`/allocation/name exits. Уточнена полярность ветки `0x7ffdfc`: переход на `0x800080` — успех, ошибка идёт через inline partial unlink. Основная карта добавлена в `early-boot/android-sync-state-driver-core-source-gap-20261201.md`. Inline helper internals, остаточные indirect CFI/type IDs и полная source↔Image эквивалентность не закрыты; общий аудит загрузки открыт. Никаких сборок/прошивок/операций с телефоном.

> Уточнение хвоста `device_add`: после probe восстановлен ABI class-interface callback-а (`x0=dev`, `x1=class_interface`, callback slot `+0x18`), mutex/list порядок и CFI type ID `0x99ae517ff2c5645e`; адрес специального thunk сравнения — `0x11d10a30`, имя пока не атрибутировано. Это закрывает один callsite hash, но не все CFI callbacks проекта.

> Следующий участок probe-chain: добавлен точный Image listing `bus_probe_device` (`0x803d00..0x803dd4`). Установлен порядок: при `drivers_autoprobe=1` вызывается `__device_attach(dev, true)`, затем под `subsys_private->mutex` обходятся `subsys_interface.add_dev`; для callback-а зафиксированы регистры `x0=dev`, `x1=sif`, CFI type id и special-case cpufreq thunk. Это только статическая возможность попытки probe, не доказательство bind/probe конкретного драйвера. Продолжить цепочку `__device_attach` → `driver_probe_device` → `really_probe`.

> Продолжение 2026-12-01: `device_links_check_suppliers` сопоставлен по всей ветке Image: `-EPROBE_DEFER`, обязательный `AVAILABLE`, исключение `SYNC_STATE_ONLY`, rollback `CONSUMER_PROBE` ссылок и установка `PROBING`; helper lock/warn targets разрешены. Для `device_add` составлена preliminary карта стадий регистрации и обратной очистки, уточнено важное различие: при сбое самого `kobject_add` делается cleanup glue-dir без `kobject_del`; `kobject_del` относится к более позднему отказу после успешной регистрации kobject. Адресная разметка каждого rollback helper ещё не завершена, поэтому parity `device_add` не заявляется. Полный аудит загрузки по-прежнему открыт; никаких сборок/прошивок/операций с устройством.

> Продолжение аудита 2026-12-01: завершена детальная ручная карта Image CFG для `device_links_driver_bound` и `__device_links_no_driver`, включая состояния managed/sync-only links, defer/list очереди, list-node-relative offsets и прямые helper targets (`mutex_*`, `__list_*_valid`, `driver_deferred_probe_add`, `refcount_dec_and_test_checked`, `__device_link_del`, `kobject_get`, `__stack_chk_fail`). Исправлена прежняя неоднозначная запись смещений: `device_link.status=+0x30`, `flags=+0x34`, `rpm_active=+0x38`, `kref=+0x3c`; поля в listing иногда отсчитываются от вложенного `s_node`/`c_node`, что отдельно разъяснено. OF `state_synced` расположен по `dev+0x370` (через `links.defer_sync+0x280`). Журнал: `early-boot/android-sync-state-driver-core-source-gap-20261201.md`. Это закрывает детали этих двух функций, но не весь драйверный путь и не общий аудит загрузки.

> Текущее уточнение 2026-12-01: два следующих за ABI аудита — `device_link_add` и `device_links_check_suppliers` — теперь частично сверены с инструкциями точного factory Image; дополнительно начата сверка `device_links_driver_bound`. Источники инструкций и установленные offsets/state-переходы записаны в `early-boot/android-sync-state-driver-core-source-gap-20261201.md`; новые листинги лежат рядом. Старые утверждения ниже о том, что реализации вообще отсутствуют, описывают состояние до восстановления исходников и более не являются текущим статусом. Эквивалентность исходников Image не доказана, аудит загрузки открыт; прошивок/сборок/тестов/операций с телефоном нет.

> Дополнение 2026-12-01 (OF fw_devlink): из штатного Image извлечены ровно 22 `of_supplier_bindings` callback-а в том же порядке, что в реконструированном `property.c`; отдельно подтверждены `of_fwnode_add_links`, `parse_clocks`, 14 стандартных supplier parser-callback-ов, suffix-парсеры регуляторов/GPIO, индексация `iommu-map` и custom MSM/QCOM callbacks (включая кеш `parse_msm_bus_name.bus_dev_np`). Новый разбор `of_phandle_iterator`/`__of_parse_phandle_with_args` подтверждает общий индексный, error и args-copy путь; recursive property/child return aggregation и ключевые disabled/ancestor decisions сопоставлены. Image и stock config показывают отсутствие `CONFIG_OF_DYNAMIC`: node get/put здесь compile-time no-op; реальный `get_device`/`put_device` supplier pair прослежен отдельно. Также найдены `__dynamic_dev_dbg` descriptors/messages и `__cfi_slowpath` type id callback dispatch. Raw листинги и offset/argument map: `early-boot/of-parse-simple-callbacks-stock-disassembly-20261201.s`, `early-boot/of-phandle-iterator-and-args-stock-disassembly-20261201.s`, общий журнал: `early-boot/android-sync-state-driver-core-source-gap-20261201.md`. Whole-function compiler CFG/source parity остаётся открытой.

> Уточнение OF phandle 2026-12-01: из точных инструкций дополнительно разобран inlined `of_link_to_phandle`: `of_device_is_available` → поиск `compatible`/подъём по parent → descendant reject → получение `device_node.fwnode.dev` через `get_device` → проверка OF_POPULATED → `device_link_add`/`put_device` или defer. Этот контрольный путь сверяется с тем же журналом; остаются баланс refcount на каждом error exit, все оставшиеся простые parser wrappers и точное recursive return aggregation. Аудит ещё открыт.

> Дополнение `device_add` 2026-12-01: прямое тело Image подтверждает inline fw_devlink hook после установки `fwnode->dev` и до `bus_probe_device`: сначала повторный поиск ссылок, затем `add_links`, defer-list при паузе и mandatory/optional supplier wait list по errno. Сверены `fwnode+0x10`, ops slot `+0x78`, `dev+0xf0/+0xe0/+0x100`, mutex/list/count globals; подробный offset/branch map в `early-boot/android-sync-state-driver-core-source-gap-20261201.md`. Rollback вокруг полной `device_add` и точный list/CFI helper parity остаются открытыми.

> Дополнение `sync_state` dispatch 2026-12-01: Image body `device_links_flush_sync_list` подтверждает вызов `bus->sync_state` первым, затем driver fallback, device mutex за исключением `dont_lock_dev`, callback после удаления из временного списка и последующий `put_device`. Смещения `dev.mutex=+0x80`, `bus=+0xa0`, `driver=+0xa8`, callback bus `+0x48`, callback driver `+0x40` согласуются с реконструированной Android ABI. Осталась точная сверка CFI/refcount helper-ов и всех queue/defer callers.

> Дополнение supplier `sync_state` pause/resume 2026-12-01: Image-инструкции и data подтверждают начальный `defer_sync_state_count=1`, self-linked `deferred_sync`, обязательный повторный проход по managed consumer-links при последнем resume и постановку в callback очередь только при `ACTIVE` у всех поставщиков-потребителей. Новый listing и state map находятся в `early-boot/android-sync-state-driver-core-source-gap-20261201.md`. Initcall callers и точные warning/helper paths ещё требуют аудита.

> Поправка порядка initcall: linker layout размещает `.initcall7.init` до `.initcall7s.init`, так что обычный `sync_state_resume_initcall` снимает начальный hold первым (2→1), а `of_platform_sync_state_init` снимает OF hold вторым (1→0). Диспетчер levels 0–7 и эти descriptor уровни подтверждены `initcall-descriptor-callbacks-20261201.md`; детали тела `of_platform_default_populate_init` теперь также есть в driver-core source-gap журнале.

> Update 2026-12-01 (OF supplier phandle parser): direct Image listings добавлены для стандартных callback-ов `parse_interconnects`…`parse_pinctrl3`, общего пути `of_phandle_iterator_{init,next,args}` → `__of_parse_phandle_with_args` → `of_parse_phandle_with_args` и recursive property/child error aggregation в `of_link_to_suppliers`. Зафиксированы parser ABI, offsets, точные property/cells strings, отрицательный index (`-EINVAL`), отсутствие записи (`-ENOENT`), malformed phandle (`-EINVAL`), WARN/truncate аргументов и граница `MAX_PHANDLE_ARGS=16`. Отдельно подтверждено, что `CONFIG_OF_DYNAMIC` не включён и node get/put операции компилируются в no-op; supplier `get_device`/`put_device` баланс прослежен. Установлены `__dynamic_dev_dbg` call sites/строки и `__cfi_slowpath` callback type id. Raw listings и function/argument map: `early-boot/of-parse-simple-callbacks-stock-disassembly-20261201.s`, `early-boot/of-phandle-iterator-and-args-stock-disassembly-20261201.s`, сводка — `early-boot/android-sync-state-driver-core-source-gap-20261201.md`. Открыта только whole-function compiler CFG/source parity OF path, не runtime correctness.

> Update 2026-12-01 (sync-state/fw_devlink source restoration pass): active 4.19.191 reconstruction now contains candidate implementations for `device_link_add` sync-only flag semantics, supplier wait/check/bind transitions, fw_devlink pause/resume and OF dependency parsing/population, clock state hold/release, and regulator proxy-consumer sync-state. Supporting fwnode/device/clk/regulator fields and Kconfig/Makefile wiring are restored from the BL8000 source reference. Exact Image symbol/initcall evidence and function signatures are inventoried in `early-boot/android-sync-state-driver-core-source-gap-20261201.md`. This is source-presence progress only: body-level Image equivalence, stock config proof for proxy/clock paths, and remaining LK/entry/FDT/USB boot closure are open. No build/test/flash/reboot/device operation.


> Update 2026-12-01 (Android driver-model ABI and sync-state gap; source presence later restored): `platform_match` ID-table load `drv+0xa8` is explained by Android `device_driver.sync_state` plus four 64-bit KABI reserves (`sizeof(device_driver)=0xa8`); platform `id_table` is then object `+0xd0`. Registration callback stores also match the shifted `probe/remove/shutdown` offsets. Android layouts/list fields are present in active reconstruction `device.h` and `device_initialize()`. Current source also contains `device_links_supplier_sync_state_{pause,resume}`, `sync_state_resume_initcall`, `of_platform_sync_state_init`, `clk_sync_state`, `regulator_sync_state`, `fw_devlink_pause/resume`, `of_link_to_suppliers`, and deferred-link state. This closes source-presence only; whole-function Image/source control-flow parity, stock config proof for every conditional path, and full LK/entry/FDT/USB boot closure remain open. Evidence/map: `early-boot/android-sync-state-driver-core-source-gap-20261201.md`. No build/test/device operation.

> Correction 2026-12-01 (watchdog registration/matching): a fresh direct qword dump shows `mtk_wdt_driver+0x50 = &mtk_wdt_dt_ids`; earlier notes placing it at `+0xa8` were wrong. The registration wrapper leaves that initialized field intact. Stock `platform_match` at `0x809f9c` reads the embedded driver OF table at `drv+0x28`, then stock DT matches the `mtk6589` fallback. Watchdog OF binding is statically established; the returned match `.data` is null, so the TopRGU reset-controller branch is skipped for BL8000. The `platform_match` post-OF ID-table load at `drv+0xa8` is explained by Android `device_driver.sync_state` plus four KABI reserve slots; the active reconstruction header now restores this layout. See `early-boot/platform-driver-layout-watchdog-review-20261201.md`.

> Update 2026-12-01 (MTK TopRGU reset-controller source recovery; corrected pointer read): exact probe tail resolves the conditional `of_device_get_match_data` → reset-registration path and its reset/assert/deassert callbacks. Restored match-data integers (11/19), private layout `wdt_base +0xa8`, lock `+0xb0`, `reset_controller_dev +0xb8`, and TopRGU `base+0x18` update semantics with key `0x88000000`. The driver object stores `mtk_wdt_dt_ids` at `+0x50`, the active `driver.of_match_table` field. Exact stock `platform_match` checks OF first, and the BL8000 DT matches fallback `mediatek,mt6589-wdt`; its `.data` is null, so watchdog matching succeeds while reset-controller registration is skipped. Removed an absent shutdown callback; PM callbacks are gated by stock-disabled `CONFIG_MEDIATEK_WATCHDOG_PM`; `CONFIG_RESET_CONTROLLER=y` matches factory config. Details: `early-boot/mtk-wdt-reset-controller-source-review-20261201.md` and `platform-driver-layout-watchdog-review-20261201.md`. No build/test/device operation.

> Correction 2026-12-01 (stock MTK watchdog OF table): уточнено чтение `mtk_wdt_dt_ids` в Image: три `struct of_device_id`-совместимых записи с шагом `0xc8` содержат `mediatek,mt2712-wdt`, `mediatek,mt6589-wdt`, `mediatek,mt8183-wdt`; активный `drivers/watchdog/mtk_wdt.c` восстановлен по всем трём записям. Штатный main DT для `toprgu@10007000` имеет `mediatek,mt6877-wdt` и fallback `mediatek,mt6589-wdt`. Уточнение 2026-12-01: точный qword dump объекта показывает адрес массива по `mtk_wdt_driver+0x50`; прежнее `+0xa8` было ошибкой смещения. Активное OF-сопоставление и fallback подтверждены инструкциями `platform_match`; детали и историческая коррекция приведены в `early-boot/platform-driver-layout-watchdog-review-20261201.md`. Подробности: `early-boot/platform-driver-layout-watchdog-review-20261201.md`; сборки/устройства не касались.

> Superseded 2026-12-01 (watchdog platform-driver layout first pass): раннее описание ошибочно сместило OF-table pointer с object `+0x50` на `+0xa8`; см. последующие corrections в этом файле и точный byte/word dump в `early-boot/platform-driver-layout-watchdog-review-20261201.md`. Не использовать этот first-pass вывод.

> Update 2026-12-01 (MTK8250 callbacks/DMA RX/termios): по точному Image добавлены callbacks `mtk8250_startup`, `mtk8250_shutdown`, `mtk8250_handle_irq`, `mtk8250_set_divisor`, DMA RX submit/completion/rearm и реконструирован `mtk8250_set_termios`. CFI jump-table branches из probe разрешены в адреса callbacks; termios порог 115200, HIGHS 0/3, формулы divisor/sample/fraction и fractional массивы подтверждены. Startup stores сопоставлены `state.xmit.head/tail`; DMA struct offsets и строки ошибок тоже сверены с Image. Stock DT включает `dma-names = "tx", "rx"` у обоих UART; config включает Clang LTO/CFI/shadow. Осталась полная source/compiler parity CFI exceptional paths и общий boot-critical source/config аудит. См. `early-boot/stock-mtk8250-dma-probe-review-20261201.md`, listings `stock-mtk8250-cfi-callback-stubs-20261201.s`, `stock-mtk8250-dma-rx-disassembly-20261201.s`, `stock-mtk8250-set-termios-disassembly-20261201.s`.

> Correction 2026-12-01 (MTK8250 runtime PM): сверка точного Image обнаружила, что реконструкция неправильно включала оба clock-а простым `clk_prepare_enable` и меняла порядок runtime-PM в probe/remove. В BL8000 `clk_count` управляет только `bus_clk`; suspend ждёт нулевого значения UART reg index `0x18`, затем при ненулевом счётчике отключает clock один раз и уменьшает счётчик; resume делает prepare/enable и обновляет его. Исправлены `runtime_suspend`, `runtime_resume`, `do_pm`, probe/remove ordering; `pm_runtime_set_active` удалён как отсутствующий в stock path. Повторная разметка установила, что loop в remove — PM usage-count balancing, не clock-count loop. См. функцию-к-функции разбор и raw listing `early-boot/stock-mtk8250-dma-probe-review-20261201.md`, `stock-mtk8250-remove-pm-disassembly-20261201.s`. Имя UART register `DEBUG0` пока является inferred label, сам индекс exact.

> Correction 2026-12-01 (FDT slot → handoff): прежние строки ниже о недоказанной связи output slot с `r8`/handoff superseded. Forced-Thumb audit восстановил статическую candidate chain от setter `0x4602dbe4` и merge `FUN_4602e0dc` через boot context `+0x3c`, loader mblock update и K64 SMC→Linux x0. Runtime execution для обычной загрузки и #103, численный #103 pointer/bytes и точный reservation map всё ещё открыты. Подробный маршрут и ограничения: `early-boot/lk-fdt-output-slot-writer-audit-20261201.md`.

> Update 2026-12-01 (boot config subset): extracted stock config and saved #103 build config agree on the audited USB path selectors `USB_MTU3`, `USB_MTU3_DUAL_ROLE`, `USB_GADGET`, `USB_F_ACM`, `USB_CONFIGFS`, `USB_CONFIGFS_ACM`, `USB_ROLE_SWITCH`, `TYPEC`, `EXTCON`, `PHY_MTK_TPHY`, plus `TCPC_MT6360` and `PINCTRL_MT6877`. This supports that those facilities were enabled in both builds; it does not establish whole-config parity or stock-source identity. #103 explicitly had `CONFIG_WATCHDOG` off while stock has `WATCHDOG=y`, `WATCHDOG_HANDLE_BOOT_ENABLED=y`, `MEDIATEK_WATCHDOG=y`, so #103's USB success is not evidence of watchdog parity. Inputs: `diagnostics/android-stock-boot-20261130/kernel-config.txt` and `build/independent-kernel103-force-vbus/.config`.
> Update 2026-12-01 (watchdog config source closure): exact stock config enables `WATCHDOG`, `WATCHDOG_HANDLE_BOOT_ENABLED`, `MEDIATEK_WATCHDOG`; source tree's `bl8000_initramfs_defconfig` had omitted all three even though stock-equivalent selectors were present in #104's saved `.config`. Added these three selectors to the reconstruction defconfig, matching stock config. This restores build-config intent for the LK→Linux watchdog handoff; it does not close runtime attribution of #103's reset or full config parity. No build or device operation was run.
> Correction 2026-12-01 (MTK WDT start callback): exact Image `mtk_wdt_start` (`0xffffff8008140048`, Image offset `0x000c0048`) does not clear MODE IRQ/DUAL bits; after setting MODE.EN and key it atomically ORs mask `8` into `wdt_dev->status`, setting `WDOG_HW_RUNNING` (bit index 3). The prior reconstruction cleared IRQ/DUAL and omitted the status update. Source corrected. Atomic helper at Image offset `0x5ce840` is `x0` mask / `x1` word pointer; caller passes `x0=8`, `x1=wdd+0x90`. Details: `early-boot/mtk-wdt-start-source-review-20261201.md`. Static callback parity remains under review; no build/device operation performed.

> Update 2026-12-01 (rodata branch): stock config содержит `STRICT_KERNEL_RWX=y`, а matching cmdline не содержит `rodata=`. Поэтому восстановленный `init/main.c` выбирает `rodata_enabled=true` и ветку `mark_rodata_ro`; runtime завершение page-table protection прямо не залогировано, поскольку у успешной ветки нет printk. Разбор: `early-boot/strict-kernel-rwx-stock-branch-review-20261201.md`.

> Update 2026-12-01 (bootprof callsites/source recovery): по exact Image проверены KALLSYMS-границы `bootprof_initcall`, `bootprof_probe`, `bootprof_pdev_register`, proc write/open/show и прямые caller sites в `do_one_initcall`, `really_probe`, `platform_add_devices`/`platform_device_register`. В reconstruction добавлены отсутствовавшие MTPROF timing/hook callsites в `init/main.c`, `drivers/base/dd.c`, `drivers/base/platform.c`, сверенные с BL8000 source candidate и Image ABI. Остались полный config/source closure и trace/module paths. Аргументы/пороги/сырые листинги: `early-boot/bootprof-callsite-source-recovery-20261201.md`.

> Update 2026-12-01 (same-capture LK→Linux memory addresses/FDT size): `android-stock-boot-20261130` включает LK log и `/proc/iomem` одной текущей stock-загрузки. LK workspace bases `kernel=0x40080000`, `ramdisk=0x51100000`, `dtb=0x47c80000` совпадают с более поздними Linux resource ranges/ядром; для `0x47c80000` Linux показывает вложенный reserved range меньшего размера. Read-only ADB подтвердил `4.19.191+ #1`, `linux,initrd-start=0x51100000` и metadata `/sys/firmware/fdt` размером `0x3e0fa`. Exact Image `of_fdt_raw_init`/`of_fdt_raw_read` подтверждает, что этот sysfs размер равен `fdt_totalsize(initial_boot_params)` после CRC check; чтение самих байтов запрещено SELinux. Это закрывает stock FDT totalsize и same-capture base-address cross-check, но не final FDT bytes/physical pointer, producer вложенного reserved range или численную карту #103. Разбор и raw listing: `early-boot/stock-lk-linux-memory-crosscheck-20261201.md`, `early-boot/of-fdt-raw-init-stock-image-disassembly-20261201.s`.

> Update 2026-12-01 (MTK printk/UART control source recovery): exact Image KALLSYMS/disassembly восстановили `mt_get_uartlog_status`, `mt_disable_uart`, `mt_enable_uart`, proc callbacks/open/show/write, `init_mt_printk_ctrl`, its level-6 initcall, fops CFI pointers, `printk_ctrl` initial value 1, and distinct `printk.disable_uart` parameter storage. The reconstructed tree now has mtprintk Kconfig/Kbuild/source and the stock printk identity prefix plus primary-UART suppression logic. Current-capture bootprof records two `mt6577-uart` probe intervals (0.909/0.929 s); archived pstore's `ttyS0 enabled` lines are historical/unattributed and are not assigned to this current boot. Details and ABI/address map: `early-boot/stock-mtk-printk-control-review-20261201.md`; raw lists: `early-boot/stock-uart-control-disassembly-20261201.s`, `early-boot/stock-uart-control-kallsyms-20261201.txt`.

> Superseded MTK8250 probe-only note (2026-12-01): subsequent source recovery established both stock UART nodes' `dma-names`, restored the callback/DMA/termios code, resolved the CFI callback table and corrected runtime-PM behavior. Current findings are in the consolidated updates above and `early-boot/stock-mtk8250-dma-probe-review-20261201.md`.

> Addendum 2026-12-01 (остаточный параметр UART): `printk.disable_uart` и `mtk_printk_ctrl.disable_uart` остаются разными параметрами/переменными. В reconstruction первый объявлен вместе с kernel_param descriptor, но C-consumer не восстановлен. REA xref к адресу `printk_disable_uart` превысил client timeout 450 s и не вернул evidence; вызов не повторяли. Дополнительный sweep точного Image через LLVM не нашёл прямой ADRP-derived load/store к `0x02067c20` в пределах проверенных шаблонов; это отрицательное ограниченное evidence, не proof полного отсутствия косвенных читателей. Xiaomi donor тоже не закрывает вопрос: legacy header лишь объявляет переменную и использует другое Kconfig-имя. Метод/границы: `early-boot/stock-printk-disable-uart-reference-sweep-20261201.md`; полный UART review: `early-boot/stock-mtk-printk-control-review-20261201.md`.

> Update 2026-12-01 (общий boot-context): getters пути `FUN_4602e0dc` и accessor Linux `r8` используют один объект runtime `0x48373164`. Main-DTB writer кладёт параметры в `+0x34/+0x38`; vendor_boot setter условно заполняет `+0x30/+0x3c`; DTBO candidate также пишет `+0x34`. Это уточняет происхождение полей, но не доказывает, что `r8` указывает на тот же DTB или что setter/candidate сработал в #103. Карта полей и Evidence ID добавлены в `lk-handoff-function-map-20261130.md`.

> Update 2026-12-01 (типизация DTBO pair): восстановлен `FUN_4602e520`: selector `FUN_4602e7b8` получает выбранный overlay, выделяет буфер, копирует туда FDT и возвращает его указатель вместе с `totalsize`. Основной `FUN_4604cb5c` сохраняет их в context `+0x34/+0x38`; AVB/DTB-кандидат использует ту же пару как pointer/size второго FDT для merge. Это закрывает происхождение пары на уровне кода, но не доказывает запуск AVB-кандидата или передачу результата в `r8` на #103. Для первой пары `+0x2c/+0x30` найден producer candidate: parser ищет FDT magic в vendor_boot extent и записывает найденный адрес в `+0x2c`; его внешняя достижимость и связь с #103 остаются открыты. Также не закрыта связь результата merge с финальным handoff FDT. Подробности и Evidence ID внесены в карту функций LK.

> Update 2026-12-01 (vendor_boot input FDT candidate): forced-Thumb listing показывает запись в context `+0x2c` по адресу `0x4604b942`: parser entry `0x4604b6fc` сканирует extent из `+0x30`, распознаёт FDT magic и сохраняет вычисленный адрес заголовка. Entry имеет прямые статические callers `0x46060f00` (AVB/DTB candidate; затем вызывается `FUN_4602e0dc`) и `0x4602caf0` (secondary loader parent). Поэтому прежняя формулировка об отсутствии external dispatch к body `0x4604b700` superseded: она искала call target не с начала parser entry. Runtime state, boot-item table population, реальный vendor_boot payload и выполнение этой ветви в #103 не доказаны; сохранённые vendor_boot partition файлы нулевые. Raw bounded listing и Evidence ID внесены в карту функций LK.

> Update 2026-12-01 (разделены `mt_boot` pre-gate и coordinator state): `0x4606b70c` всегда возвращает 0, поэтому `mt_boot` не пишет 3 в свой внешний DRAM объект (`slot 0x461592fc → raw pointer 0x46908f9a`) и вызывает coordinator, если именно это предварительное слово не равно 99. Сам coordinator читает другую переменную: `slot 0x46159afc → 0x4835c5d4`, первоначально нулевую BSS. Найдены 42 xrefs/15 прямых store к dispatch state; `FUN_460045a8` вызывается из platform-init до `mt_boot` и выбирает 99/4/2 по mode/key-веткам; дополнительные writers задают 0/2/7/8/9. TBB map теперь восстановлена: states 0,1,3,5,7,8,9 → `0x4602a500`; state 2 → `0x4602a4aa`; states 4/6 → `0x4602a3e6`. Это закрывает статическую producer/block map, но не runtime state обычного boot или #103: связь строки `lk boot mode = 0` с этой переменной ещё не доказана. Детали и ограничения: `early-boot/lk-mt-boot-state-gate-review-20261201.md`.

> Update 2026-12-01 (обычный selector, state 0 и parent runtime-корреляция; уточняет предшествующий status update): пара строк stock `lk.log` на 1852 ms — `Bypass Kernel Power off charging mode and enter Normal Boot` и `< Kernel Enter Normal Boot >` — связана с Thumb selector-кодом `FUN_46022798 → FUN_46022834 → FUN_460045a8`. Первая ветка записывает `0` в coordinator state `0x4835c5d4`; selector возвращает до key-selection loop. Этот state dispatch-ится в default block `0x4602a500` и вызывает parent `0x460611b0`. В том же stock capture далее видны AVB workspace, три kernel/DTB/ramdisk mblock reservations, сначала boot_a hash mismatch, затем `avb_ret = 0`/`ret = 0`, `load boot image` и итоговый Linux boot. Это runtime-корреляция успешной работы state-0 parent-кандидата в штатном запуске, но она не раскрывает точные parser/FDT ветви и не относится к #103: PLLK capture #103 не содержит LK log/state. Идентичность поздней печати `lk boot mode = 0` с coordinator state ещё не доказана. Bounded listings: `early-boot/lk-normal-mode-selector-thumb-20261201.s`, `early-boot/lk-normal-boot-state-selection-thumb-20261201.s`, `early-boot/lk-platform-init-state-readers-thumb-20261201.s`; полный разбор/границы: `early-boot/lk-mt-boot-state-gate-review-20261201.md`.
> Correction 2026-12-01 (boot-item population): механизм динамического заполнения таблицы теперь восстановлен статически. AVB partition loop вызывает `FUN_4604c3fc(name,size)`, который выделяет payload через per-record callback и кэширует pointer в `+0x0c`; следующий `FUN_4604c4d0("boot"/"vendor_boot")` читает этот кэш. Поэтому нулевые cache slots в бинарном снимке сами по себе не означают null runtime lookup. Остаётся не доказанным прохождение guarded AVB path и фактическое содержимое partition records в #103. Схема, callback offsets и evidence внесены в `early-boot/lk-boot-item-cache-and-avb-loop-20261201.md`.

> Update 2026-12-01: приоритетный блок LK→BL31 теперь подтверждён статически по точному `tee_a`-образу, загруженному штатным LK. См. `tee-sip-handoff-review-20261201.md`, раздел “Exact BL8000 image mapping and SMC dispatch”. Также расширен аудит stock SSUSB OTG init; см. `early-boot/ssusb-otg-switch-init-analysis-20261201.md`. В таблице ниже прежние формулировки о неизвестном FID теперь следует читать с этим уточнением; остальные открытые пункты остаются открытыми.

> Update 2026-12-01 (FDT comparison): штатный live DTB сопоставлен с сохранённым offline merge LK main-DTB+DTBO; узел SSUSB совпадает, но reserved-memory и `/chosen` различаются. Offline merge не является доказанным точным handoff FDT для #103. Подробности: `early-boot/lk-live-dtb-comparison-20261201.md`.

> Update 2026-12-01 (LK mblock writer): `FUN_4603e920(fdt)` вызывается напрямую из loader-кандидата `0x460285b4` по `0x460299f8` с `r0=r8`; этот же `r8` — кандидат из context `+0x3c`, передаваемый дальше как Linux x0. Это raw Thumb evidence, пропущенный Ghidra ARM-mode call graph. Для #103 numeric pointer и факт прохождения этой ветви пока не записаны. См. `lk-handoff-function-map-20261130.md`, `early-boot/lk-image-preparer-mblock-fdt-call-thumb-20261201.s` и Evidence `ev_aebaada5338154bc4d891b319913b252c4ec64ca63a87978b5e58fc577d5ca80`, `ev_da1a99240d34c4029f42fd253f5ea69c955eaabc758060ffc2533397dc9e6680`.

> Update 2026-12-01 (BL31 SMC return): статический маршрут `0x82000115` теперь прослежен от runtime-service descriptor/map через SMC handler до restore routine и `eret` (`0x48c25c7c`). Прежние пункты о недоказанном framework return edge ниже считать закрытыми этим уточнением. Ограничение #103 остаётся: неизвестны числовой FDT pointer/bytes и его связь с `r8`. Детали и raw disassembly: `tee-sip-handoff-review-20261201.md`, `early-boot/tee-sip-vector-return-20261201.s`.
> Update 2026-12-01 (secondary LK loader parent): дополнительно прослежен Thumb-кандидат `0x4602cac8`, который копирует `0x67c`-байтную boot-image record, вызывает vendor_boot decoder `0x4604b6fc` и затем напрямую вызывает общий loader wrapper `0x4602a2e8` по `0x4602cde8`. В LK tail data найден runtime Thumb pointer на этот entry (`0x461599cc` → `0x4822cac9`), но consumer таблицы и фактический dispatch неизвестны. Его FDT/context аргумент и реальный runtime путь пока не определены; это новая кандидатная ветвь, не доказательство источника #103 FDT. Raw listing, pointer bytes и регистровые аргументы: `early-boot/lk-boot-image-secondary-loader-parent-thumb-20261201.s`, `lk-secondary-parent-pointer-slot-20261201.txt`, function map addendum.
> Update 2026-12-01 (coordinator → AVB/boot-image DTB): перечитанный forced-Thumb coordinator имеет три прямых `BL` к parent candidate `0x460611b0` — из TBB cases 4/6, 2 и default-группы. Его внутренний AVB-путь условно вызывает DTB-preparer candidate `0x46060e88` (`0x46061388`). Поэтому статическая достижимость AVB/DTB-кандидата из coordinator уже установлена; точное состояние coordinator в штатном запуске/#103, прохождение guard и результирующий FDT pointer по-прежнему неизвестны. Связь этой ветви с отдельным `0x4602cac8` пока не найдена. Подробности внесены в `lk-handoff-function-map-20261130.md`, раздел “Coordinator → AVB/boot-image DTB candidate”.
> Update 2026-12-01 (FDT output getter/setter lineage): `FUN_4602dbf0` имеет 13 прямых Thumb `BL` callers в восьми code containers. Ghidra ARM-mode пропускал slot setter `0x4602dbe4`: forced-Thumb decode показывает `ldr literal; add pc; str r0,[0x4615fea4]; bx lr`. Его вызывает Thumb vendor_boot parser `0x4604b6fc` в `0x4604b802`; ранее в parser-е на альтернативных decoded paths `0x4604b9a4/0x4604b9d8` вызывается `FUN_4604b2b4`, который заполняет context `+0x3c`. Перед slot setter `r0` получает ожидаемый workspace address из local record `+0x20`, а то же значение записывается в общий boot context `+0x3c` (кандидат Linux K64 `r8`). `FUN_4602804c` проверяет layout и сравнивает reserve result `dtb_kernel_addr_mb` с этим ожидаемым адресом; она не возвращает в record замену pointer. Coordinator-connected AVB/DTB candidate вызывает parser в `0x46060f00`; затем merge consumer вызывается в `0x46060f04`. Статическая candidate цепочка до getter slot соединена, её #103 guard/state selection и runtime pointer/bytes не доказаны. Детали: `early-boot/lk-fdt-output-slot-writer-audit-20261201.md`; raw caller listing `lk-boot-context-setter-calls-thumb-20261201.s`; setter bytes `early-boot/lk-fdt-slot-setter-thumb-20261201.s`.

> Reachability correction 2026-12-01: два raw Thumb `BL` к `FUN_4604b2b4` на `0x4604b9a4/0x4604b9d8` находятся в теле vendor_boot parser `0x4604b6fc`, это не self-reentries. Его `TBH` выбирает блоки 3/4 из `[r4+0x28]`; блоки передают в context setter `r6`/`r5` соответственно. Parser статически вызывается coordinator-connected AVB/DTB candidate `0x46060e88` (`0x46060f00`), а после parser call следует merge consumer `FUN_4602e0dc` (`0x46060f04`). Следовательно, candidate static route до context-field setter, workspace validator, output-slot setter и merge consumer соединён. Остались AVB guard/normal coordinator state, выбор parser state 3/4 в #103 и точный final pointer/DTB bytes. Обновлённый raw route: `early-boot/lk-vendorboot-parser-reachability-20261201.s`, `early-boot/lk-boot-context-setter-calls-thumb-20261201.s`; подробный анализ — `early-boot/lk-fdt-output-slot-writer-audit-20261201.md`.

> Correction 2026-12-01 (typed writer-reference audit): прежний вывод по Ghidra xrefs был неполным из-за ARM-mode декодирования. Thumb setter `0x4602dbe4`, вызываемый из vendor_boot parser, найден на raw instruction level и записывает runtime slot `0x4835fea4`. Отрицательный xref результат ограничен coverage Ghidra и не доказывал отсутствие writer; теперь сама запись и статическая candidate call chain установлены. См. подробности в `early-boot/lk-fdt-output-slot-writer-audit-20261201.md`.

> Addendum 2026-12-01 (полная прямая BL census getter-а): halfword-aligned Thumb-2 BL decoder по полному LK core дал 13 callsites в восьми code containers. Один из них (`FUN_46021794`) имеет три callsites, merge routine `FUN_4602e0dc` имеет три, а unowned Thumb AVB preparer `0x46060e88` — два, которые ARM-mode Ghidra пропускает. Восьмой контейнер расширяет прежние seven resolved Ghidra callers; ни один из новых BL не указывает на setter слота. Это закрывает прямую callsite census, но не вычисляемые/indirect writes; подробная таблица/инструкционные Evidence в `early-boot/lk-fdt-output-slot-writer-audit-20261201.md`.

> Addendum 2026-12-01 (роль FDT slot и indirect callback): `FUN_4602e0dc` копирует FDT в pointer из `FUN_4602dbf0`, задаёт его header `totalsize=0x80000` и без промежуточных инструкций передаёт тот же pointer как `r0` в `FUN_4602dc98`, где он разбирается как FDT. Источник указателя ещё не найден. Кроме того, `FUN_4602beec` — не dead code: bootstrap загружает его runtime Thumb pointer `0x4822beed` из callback slot `0x46159b0c` и передаёт thread helper с именем `iothread`, arg 0, priority/value 17 и stack size 0x2000. Thread позже вызывает FDT consumer `FUN_460008cc`; это статическая reachability, не доказательство #103 execution и не writer слота. Raw route и Evidence: `early-boot/lk-bootstrap2-thread-creation-thumb-20261201.s`, `early-boot/lk-fdt-output-slot-writer-audit-20261201.md`.

> Correction 2026-12-01 (dtb_kernel_addr_mb lineage): reserve routine пишет свои region outputs в отдельные globals `0x4835db58/0x4835db3c/0x4835db38`; в `FUN_4604b2b4` local record `+0x20` — ожидаемый DTB workspace, подготовленный из context `+0x3c` либо fallback `0x7ff80000`. `FUN_4602804c` отдельно получает reserve result и валидирует его равенство ожидаемому `+0x20`. Затем caller копирует `+0x20` в context `+0x3c` и через Thumb setter `0x4602dbe4` в getter slot `0x4835fea4`. Поля и globals остаются разными storage objects, но success path статически связывает их pointer values через проверку равенства.

> Update 2026-12-01 (обычный main-DTB buffer): адрес `0x483731fc` сначала передаётся как input tree в `FUN_4602dfb0`, затем возвращённый FDT явно копируется туда через `FUN_46038f80` (`memmove`) с длиной из totalsize; следующий вызов `FUN_4602dc98` обрабатывает тот же буфер. Это закрывает идентичность основного main-DTB buffer на уровне этой функции, но не доказывает, что coordinator передаёт его как Linux `r8` (`0x483731a0` — отдельное BSS поле). Output/work buffer `FUN_4602dfb0` тоже отдельный. Evidence: `ev_c1f5830e34529602ad063029b04c021782f8f5e07159935b726d7a6a4f455f72`, `ev_bf4ba2a6a3ad593a2d41e3c491b45f2c52d635ed2325b544c4814f67bf0468eb`, `ev_f292325701f2ea2e05961b04dad8fd187c8b9b278bb6558f6c3906850954e699`, `ev_204f89647ca2d8d193d1773a319ff9ca806fca9e990bc0865d32dc9adfa64deb`.

Цель: восстановить по штатному ядру/boot evidence Linux 4.19.191 исходный код ядра, которое загружается LK как заводское. Это один проектный путь; #103 — контроль поведения, #124 и другие эксперименты — только исторические свидетельства. Пока аудит не закрыт, не собирать и не прошивать новые образы.

## Установленные факты

- Штатный Linux Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; AArch64, Linux 4.19.191, 168,096 KALLSYMS. Это источник истины поведения ядра.
- **Identity cross-check (2026-12-01):** compressed kernel payload extracted read-only from `backups/boot/boot_a-current-before-flash.img` (legacy boot header `page_size=0x800`, `kernel_size=0xd4889a`) gzip-decompresses to 32,860,160 bytes and exactly matches `vendor-4.19.Image` byte-for-byte (same SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`, `ARMd` at `+0x38`). The whole boot is the Magisk-patched working image; only kernel payload identity is asserted. This ties stock Image reconstruction to a saved BL8000 boot artifact; it does not attribute the separate reconstructed-kernel attempt #103. Details/method: `early-boot/boot-a-kernel-byte-identity-20261201.md`.
- Загрузочный ARM64 Image contract: штатный и независимые тестовые Image используют magic `ARMd`, `text_offset=0x80000`, flags `0xa`; сравнения лежат в `analysis/kernel110-boot-stack-audit-20261127.md`. Совпадение заголовка не доказывает, что LK передал управление ядру.
- LK способен загрузить как минимум #103 Linux: этот восстановленный kernel отвечал по ACM и дошёл до userspace, heartbeat был до 28.92 s. Это фактическое candidate runtime proof для #103, но не полная реконструкция register-level handoff.
- В отдельном #110 тесте exact expdb зафиксировал pre-Linux fatal `reserved_memory_conflict_check` из-за DTB, заранее содержавшего LK-generated `mblock` children. Для #110 это доказанный стоп до передачи Linux; не переносить диагноз на #103/#124.
- #124 не имеет атрибутируемого matching LK `kernel_sz`/handoff record; сохранившаяся `Twin@peaks #6` запись относится к другому образу. Не считать результат #124 доказательством выполнения Linux-кода.
- Stock runtime `device-tree-live.dts` (штатный Android, 2026-11-23) имеет активный `usb0@11201000`, compatible `mediatek,mtu3`, `dr_mode=otg`, SuperSpeed и `mediatek,force-vbus`. Не смешивать с изменённым diagnostic DT #103 (`peripheral`, USB2).
- Штатный ранний pstore: `watchdog_init` около 0.309 s; `ttyS0` console регистрируется около 0.543–0.546 s. Штатный command line содержит `console=ttyS0,921600n1`, без `earlycon=`. Это не даёт раннего UART-маркера до регистрации 8250.
- Штатный watchdog: core `subsys_initcall_sync` level 4s, MTK WDT driver `device_initcall` level 6. Бинарные функции/регистры и source 4.19 сопоставлены; отдельная #104 runtime-проверка с `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y` держала ACM/пинги 140.85 s. Для #103 сохранён именно build config `build/independent-kernel103-force-vbus/.config`, где `CONFIG_WATCHDOG` явно выключен; следовательно, в этом ядре отсутствуют и watchdog core, и MTK WDT driver, а Linux-side ping не мог обслужить унаследованный LK WDT. Это объясняет риск, но без #103 LK register trace и точно связанного reset record не доказывает причину конкретного перезапуска.
- На #103 базе продолжается ограниченное восстановление MTU3 force-VBUS; адреса/параметры/MMIO и спорные вызовы перечислены в `reconstruction-notes.md`.
- LK parser entry `0x4604b6fc` имеет статические direct-call edges из AVB/DTB candidate `0x46060f00` и secondary loader parent `0x4602caf0`; первый route статически соединён с coordinator parent `0x460611b0`. В AVB path перед parser call цикл вызывает `FUN_4604c3fc` для каждого partition name/size, кэшируя выделенный payload в descriptor `+0x0c`; parser затем получает его через `FUN_4604c4d0`. Это доказывает механизм runtime population в коде и снимает прежний вывод из нулевых начальных slots. Не доказаны guard/выполнение AVB route и наличие имен `boot`/`vendor_boot` в records попытки #103. Сохранённые vendor_boot partition dumps нулевые и фактический payload отсутствует. Детали — в `lk-handoff-function-map-20261130.md`, `early-boot/lk-vendorboot-parser-reachability-20261201.s` и `early-boot/lk-boot-item-cache-and-avb-loop-20261201.md`.
- Основной bootstrap2 candidate в Thumb-блоке `0x460267d0..0x46026824` вызывает app-init dispatcher `FUN_46027e78` (call `0x4602681e`). Dispatcher обходит ровно один 16-байтовый descriptor `[0x482b77f8,0x482b7808)`: `"mt_boot"`, callback `0x4602a674`, два нулевых поля. Он вызывает callback с descriptor в `r0`; нулевое поле `+8` не допускает создания отдельного thread. Callback входит в coordinator `0x4602a3bc` под state gate. Штатный LK log фиксирует `mt_boot.c lpddr_used_index=0,flash_type=0` на 8333 ms, далее allocation DTB/kernel, `booting linux` и K64 jump на `0x40080000` к 8511 ms в том же запуске. Это runtime cross-check штатной последовательности, но runtime coordinator state и привязка именно к #103 остаются открытыми; детали и bounded listings: `early-boot/lk-mt-boot-registration-20261201.txt`, `early-boot/lk-bootstrap2-app-init-dispatch-thumb-20261201.s` и `lk-handoff-function-map-20261130.md`.

## Чеклист закрытия

> Update 2026-12-01 (boot-item backing stores): `boot` cache callback accepts at most `0x08000000` bytes and returns fixed destination `0x49100000`; its release callback is a no-op. `vendor_boot` uses a separately reserved `vendorboot_work_buf` mblock range with size from the AVB record and observed alignment `0x1000`; release removes the tracked base/size range. This clarifies cache backing-store behavior, not the actual #103 partition list, callback timing, or workspace lifetime through handoff. See `early-boot/lk-boot-item-cache-and-avb-loop-20261201.md`.

> Update 2026-12-01 (cache lifetime before handoff): loader helper `0x4604c4dc` releases both cached partition entries before the success-edge `FUN_4603e920(r8)` reserved-memory FDT fixup. The vendor_boot workspace is therefore a staging input buffer on this candidate path, while `r8` points at the separate DTB workspace passed to SMC/Linux. Exact #103 execution and alternate/error-path lifetimes remain unproved. Raw listing: `early-boot/lk-boot-item-cache-release-thumb-20261201.s`.

LK runtime attribution cross-check (2026-12-03): ordinary stock normal-boot selector state 0 is attributed by the paired log messages and exact store in `early-boot/lk-mt-boot-state-gate-review-20261201.md`; this is a different capture and must not be assigned to #103. #103's preserved pstore proves kernel `4.19.191-bl8000-usb103-force-vbus #103`, `bootopt=64S3,32N2,64N2`, PID 1 and ACM heartbeat through 28.921430 s. Its post-run PLLK dump has `lk log size 0x0`, so no state-table value, LK branch, numeric FDT pointer or final-jump register trace is retained. Evidence inventory and attribution boundary: `early-boot/lk-state-pointer-writers-20261203.md` and `diagnostics/usb103-success-20261126.md`.

> LK PLPL producer trace (2026-12-03, corrected): exact PC arithmetic gives parser base `0x461595dc`; output-record pointer `0x48476da8` is written through cell `0x4847c7ec` selected by slot `0x46159830`. The later setter follows the same slot and reads the same output pointer, proving producer→setter record identity statically. Parsed ATAG ID `0x88610002` populates mode word `+4`; a preexisting PLPL source copies `0x5a40` bytes instead. The #103 input tag/mode and resulting selector are unknown. Previous alias uncertainty and the `0x46187bdc` base calculation are superseded. Listing: `early-boot/lk-plpl-atag-producer-stock-disassembly-20261203.s` (SHA-256 `c27ce8d42aa5e54b56b1058bfa9111da8811df7cf069379f3c4dcb0864707f66`); dataflow/evidence: `early-boot/lk-state-pointer-writers-20261203.md`.

> Update 2026-12-03 (LK entry ATAG argument): exact entry pseudocode at `FUN_46000024` stores incoming `r4` through literal `0x46000070`, whose value is `0x48200020`; the PLPL parser later dereferences that same runtime cell for its source tag pointer. Ordinary stock LK logs record `boot to LK by ATAG ... addr=0x49000000` and `boot_tag size=0x5DA4`, matching the expected argument/source and tag block. The log does not preserve `r4` or cell memory, so this is a same-capture correlation, not register-level proof. #103 remains unattributed. Evidence `ev_4d71b44508c320831a984ecf793098bce980b9f59e9e4e8e36d03beecf62ba91`; full limits/dataflow: `early-boot/lk-state-pointer-writers-20261203.md`.

| Этап | Статус | Что ещё требуется |
|---|---|---|
| Точная идентификация всех boot inputs | Частично | Штатный kernel payload теперь побайтно сопоставлен с сохранённым `boot_a` артефактом; сам boot образ Magisk-patched. Остаётся связать ramdisk/DTB/DTBO с exact stock runtime и matching LK log одного запуска, а также отдельно атрибутировать reconstructed #103 kernel/input. |
| LK → ARM64 entry и аргументы | Статический K64 FDT pointer identity chain закрыт для coordinator-connected AVB/DTB candidate; #103 runtime route/value частично открыты | Для K64 LK передаёт FID `0x82000115`, `x1=fp`, `x2=r8`, `x3=0`, `x4=1`; BL31 готовит Linux `pc=fp`, `x0=r8`, `x1-x3=0`. Статический descriptor-map выбирает handler `0x48c06884`, после нормального возврата dispatcher идёт в `FUN_48c25c80` и `eret` `0x48c25c7c`. #103 подтверждает K64 mode по pstore и `bootopt=64S3,32N2,64N2`, но raw LK register/FDT trace отсутствует. Установлена статическая candidate цепочка: vendor_boot parser заполняет context `+0x3c` и getter slot `0x4835fea4` одинаковым workspace pointer; `FUN_4602e0dc` merge-ит в getter buffer; coordinator считывает context `+0x3c` как `r8`; loader вызывает `FUN_4603e920(r8)` для mblock fixup; тот же `r8` уходит в SMC как Linux x0. Ветка условная: #103 coordinator state, AVB guard, parser state 3/4 и numeric pointer/bytes не атрибутированы. `FUN_4604cb5c` (LK main-DTB/overlay) и `FUN_4602e0dc` (AVB/boot-image candidate) — разные маршруты; не приписывать offline main-DTB merge #103. Watchdog: LK candidate loop повторно задаёт 30 s и reload key перед условными SMC вызовами; Linux handoff и точный #103 last-kick timestamp ещё не атрибутированы. `dtb_kernel_addr_mb=0x47c80000` относится к другому stock boot. #103 PLLK dump сообщает `lk log size 0x0` и не даёт matching LK sequence. Подробности/evidence: `tee-sip-handoff-review-20261201.md`, `lk-handoff-function-map-20261130.md`, `early-boot/lk-vendorboot-parser-reachability-20261201.s`, `early-boot/lk-boot-state-coordinator-thumb-20261201.s`, `early-boot/lk-image-preparer-mblock-fdt-call-thumb-20261201.s`.
| LK DT/резервации и Linux memory handoff | Частично | Embedded `lk_main_dtb` извлечён (189653 bytes, SHA `f98edb3a…f3b85882`); DTBO entry0 точно совпадает с логами (`dtbo_size=51860`), offline merge воспроизведён. Из точного Image KALLSYMS теперь адресованы `setup_machine_fdt` (`0x1bad0e8`), `arm64_memblock_init` (`0x1bafce4`), `early_init_fdt_scan_reserved_mem` (`0x1c01c94`), `fdt_reserved_mem_save_node` (`0x1c03c5c`), `fdt_init_reserved_mem` (`0x1c03cac`), `request_standard_resources` и `reserve_memblock_reserved_regions`; instruction slices сопоставлены C в `early-boot/arm64-memory-handoff-review-20261201.md`. В точном stock `fdt_reserved_mem_save_node` установлен лимит 64 (`cmp #0x40`); reconstruction исправлен с 32 на 64. Воспроизводимый #103 input имеет 9 `size`-based children; отдельный live Android DT имеет 43 saveable записи: 32 fixed `reg` + 11 dynamic `size`. Их точные ranges/alloc constraints, `no-map` и compatibles теперь выгружены в `early-boot/reserved-memory-live-dtb-inventory-20261201.md`; fixed ranges в этом snapshot не перекрываются. Новый same-run cross-check 2026-11-25 связывает LK final mblock report с финальным Linux DT: live memory — 12 GiB против ~998 MiB в base+overlay; все 32 fixed `/reserved-memory/reg` диапазона совпадают по `(base,size)` без unmatched rows, включая три RAM_CONSOLE области. Подробная таблица: `early-boot/lk-final-mblock-reserved-memory-dtb-crosscheck-20261206.md`. Остались адреса 11 size-only allocations, complete numerical memblock/page map, точное FDT #103 и runtime LK→Linux значение x0; отдельные captures не смешивать. #103 pstore сообщает ровно 11 overflow при лимите 32 (`43−32=11`), что сильно указывает на тот же final inventory, но точный flashed #103/final FDT не сохранён для побайтной атрибуции. При таком дереве stock capacity64 покрывает все 43. #110 reserved-memory stop относится только к #110. |
| CPU, ранняя память, GIC, timer, console init | Частично | Stock `setup_arch`/`bootmem_init`/`paging_init`/`gic_of_init`/`arch_timer_of_init`/`time_init` адреса, аргументы, роли и runtime stock DT/config сопоставлены в `reconstruction-notes.md` и узких листингах. В активном Kbuild-пути reconstruction удалены ранний RAM-log драйвер и его hooks в `setup.c`/pstore: их нет в штатном Image, поэтому они остаются только как не подключённые audit-артефакты. Exact Image и stock bootprof подтверждают MT6577 UART initcall level6 и два platform probe interval на 0.909/0.929 s; `earlycon` отсутствует в cmdline. Pstore `ttyS0 enabled` около 0.545 s не атрибутирован этому boot. Успешный GICv3/architected-timer runtime подтверждён тем же capture 2026-11-25; live DTB описывает GICv3, а IRQ snapshot показывает timer на всех восьми CPU. Отдельно закрыто сопоставление LK final memory report и того же final DT: 12-GiB extent и все 32 fixed reservations совпали; 11 dynamic allocation bases, полный memblock/page map и точная связь с #103 ещё открыты. Остались ранняя console attribution; #119 GIC/I2C panic остаётся отдельным kernel run. См. `early-boot/gicv3-successful-run-runtime-crosscheck-20261206.md`, `early-boot/arm64-arch-timer-of-init-source-review-20261206.md` и `early-boot/lk-final-mblock-reserved-memory-dtb-crosscheck-20261206.md`. |
| Watchdog handoff | LK refresh, stock watchdog OF binding и Linux watchdog-core ping path статически восстановлены; #103 end-to-end attribution открыта | Loader/state-loop candidate в LK (Thumb `0x46029f66..0x46029f70`) вызывает `FUN_4605a018(30)` и `FUN_4605a034()`: по телам helper это `(30<<11)|8` в WDT_LENGTH `0x10007004`, затем reload key `0x1971` в WDT_RST `0x10007008`. Это тот же протокол, что восстановленный `mtk_wdt_set_timeout()`/`mtk_wdt_ping()` в `sources/linux-4.19.191-stock-reconstruction/drivers/watchdog/mtk_wdt.c:87-119`. Значит LK имеет watchdog refresh в цикле перед условными SMC вызовами; статически доказано, что helper/значения присутствуют в candidate, но не доказано, что #103 прошёл именно этот candidate/branch или timestamp последнего kick. На Linux стороне `mtk_wdt_probe` при унаследованном enable задаёт 31 s; повторный pre-userspace ping требует одновременно `CONFIG_WATCHDOG`, успешных watchdog core/worker и device registration, `WDT_MODE.EN=1` и `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y`. В exact #103 config `CONFIG_WATCHDOG` выключен, значит оба Linux watchdog пути отсутствовали. В ходе аудита найдено, что основная `sources/linux-4.19.191-kernel6/arch/arm64/configs/bl8000_initramfs_defconfig` не выбирала эти опции; добавлены `WATCHDOG`, `WATCHDOG_HANDLE_BOOT_ENABLED`, `MEDIATEK_WATCHDOG` и stock-enabled `RESET_CONTROLLER`. Это исправление source config, ещё не проверенное generated config/build. Штатный defconfig включает `WATCHDOG`, `WATCHDOG_HANDLE_BOOT_ENABLED`, `MEDIATEK_WATCHDOG`; это пока source/config intent, не generated config/build proof. Image содержит core ping chain до MTK ops callback. Драйверный объект хранит OF table по `mtk_wdt_driver+0x50`; CFI bus match указывает на stock `platform_match` (`0x809f9c`), который проверяет OF до id/name пути. Штатный DT fallback `mediatek,mt6589-wdt` матчит таблицу, поэтому watchdog binding статически подтверждён; у этой записи `.data=NULL`, что ожидаемо пропускает reset-controller регистрацию. #103 runtime reachability / last-kick attribution по-прежнему не закрыты. Post-OF ID-table field offset `x1+0xa8` в `platform_match` закрыт: Android `device_driver.sync_state` и четыре KABI reserve slot дают размер `0xa8`, а `platform_driver.id_table` находится в object `+0xd0`; эти поля восстановлены в active `include/linux/device.h`. Это закрывает layout, но сам fallback путь для BL8000 неиспользуем из-за успешного OF match. Runtime 28.92 s плюс поздний `exp_type=0x6` сами по себе не устанавливают причину reset. Детали LK listing: `early-boot/lk-final-wdt-refresh-to-sip-thumb-20261201.s`; Linux path/ABI: `early-boot/watchdog-core-registration-and-ping.s`, `early-boot/platform-driver-layout-watchdog-review-20261201.md`, `early-boot/mtk-wdt-reset-controller-source-review-20261201.md`. #104/#116 — candidate runtime, не stock runtime. Сопоставление #103→#104: оба build-script берут один source `linux-4.19.191-kernel70-usb`, один USB2 DTB и один base ramdisk; Сохранённые `patched-sources/` для всех шести изменённых файлов после нормализации `USB103`→`USB104` побайтно/строчно совпадают; упакованный DTBO имеет одинаковый SHA-256 `194ac82b86c2f34058138f03494e539d358e2bd6c3816ce13d0920d0160f9167`. Init script также различается только метками. Generated configs после удаления watchdog-related строк различаются только `LOCALVERSION`; поэтому главный функциональный переключатель — включение в #104 `WATCHDOG`, `WATCHDOG_HANDLE_BOOT_ENABLED`, `MEDIATEK_WATCHDOG`. #104 держал ACM и heartbeat 140.85 s, а журнал показывает `[wdtk] kick watchdog` до 140.196602 s. Это хорошее candidate-свидетельство в пользу того, что отсутствие Linux watchdog handoff могло вызвать обрыв #103 около 29 s, но не доказывает причину reset #103: нет его last-kick/reset trace, а run #104 — отдельный candidate, не штатная загрузка. Не прошивать и не проверять устройство до завершения остальных boot-audit блоков. |
| USB ACM путь | Частично закрыт | #103 достиг ACM; stock probe связывает role свойства с `ssusb+281/+282/+280`, активная DT выбирает role-switch init с `USB_ROLE_NONE`. Два 16-байтных интервала остаются без установленной семантики, но представлены резервными полями в активном stock-reconstruction; role-switch поля и init path также находятся в этом дереве. По штатной Image восстановлены generic PHY callback ABI/layout, MTK T-PHY getter, submode 1–6, HOST/DEVICE tuning properties, main mode jump table (INVALID/HOST/DEVICE/OTG/UART; USB speed enum cases are no-ops), mtk_phy_init UART-preservation guard/clock unwind и прямое NVMEM-trim MMIO mapping (`phy-mode-api.s`, `mtk-tphy-mode-callbacks.s`, `mtk-tphy-init-control-flow-analysis-20261201.md`, `mtk-tphy-nvmem-trim-helper.s`); USB2 init ветка и USB3 регистровая последовательность сопоставлены с текущим C без найденного расхождения. Xlate/type dispatch и V1/V2 bank pointers дополнительно проверены (`early-boot/mtk-phy-xlate-review-20261201.md`). Trim slot таблица: `intr_cal`→USB2 COM+4[23:19], `iext_intr_ctrl`→USB3 PHYA+0[15:10], `rx_impsel`→PHYD+0x14[28:24], `tx_impsel`→PHYD+0x10[28:24]; debug ветки перед helper только печатают сообщение. Штатный `ssusb_role_sw_set` теперь перенесён в исходники с двумя state-bit проверками, DEVICE-before-HOST порядком, вызовами power/clock/PHY/IP helpers, populate/depopulate, IPPC и mailbox; guard задержки HOST-exit моделирует бинарное поведение: первый выход только выставляет байт, последующие выполняют 200×1 мс через `loops_per_jiffy`/`__delay` при stock `HZ=250`. Входные/skip-mode/PHY/VBUS_VALID logs и вызов `mtu3_dbg_trace` восстановлены; полные stock MTU3 trace event classes и candidate callsites восстановлены; raw KALLSYMS и выбранные Ghidra CFGs подтверждают event ABI/часть вызовов. Остались полная source↔Image parity всех caller sites и trace/config closure (`early-boot/mtu3-tracepoint-reconstruction-20261201.md`). Вызов `mtu3_regs_init` и source-level последовательность `mtu3_start` со вложенным `mtu3_set_speed` статически сверены с Image; interrupt masks совпадают точно (`0x37`, `0x207`, `0x2430`, `0x01600006`, `1`), speed clamp/ветви также совпадают. При продолжении проверки найден и восстановлен пропущенный `U3D_POWER_MANAGEMENT[10]` (MAC `+0x2404`) в хвосте `mtu3_regs_init`; имя функции бита неизвестно (`early-boot/mtu3-start-source-instruction-review-20261201.md`). Точная генерация DSB/readl/writel компилятором и side effects helper calls остаются открытыми. Source-to-instruction проверка callback, точная модель delay-guard global и helper return paths также остаются открытыми (см. `early-boot/ssusb-role-switch-state-machine-20261201.md`). Восстановлены `ssusb_ip_sleep`, `ssusb_set_power_resource` и `ssusb_set_noise_still_tr`; последний задаёт MAC `USB20_MISC_CONTROL[21]`. `ssusb_set_power_resource` принимает только mode 2/3, тогда как role callback вызывает 1/0, что в stock даёт unsupported-mode log без SMC. Не закрыты весь MTU3/T-PHY/clock/gadget/config closure. Stock SuperSpeed/OTG нельзя сводить к #103 USB2 peripheral control. README.md фиксирует единственное активное дерево восстановления: sources/linux-4.19.191-stock-reconstruction. Его USB/Type-C путь продолжать сверять и дополнять здесь; kernel6 и распакованная kernel103-baseline остаются историческими экспериментальной и контрольной копиями, а не вторым направлением переноса. Завершить в активном дереве source/Image, config, DT, initcall и defer closure до заявления о factory-style USB parity. Дополнительная Image/source сверка подтвердила шесть cable-state transitions и offsets `edev +8`, `role_sw +0x10`, `c_role +0x18`. Первоначальное `global_role` расхождение удалено; текущий extcon source содержит `bypss_typec_sink` gate и Image-reviewed DR_SWAP branches. Доказательства/история: `early-boot/extcon-update-role-source-review-20261203.md`. Точная state jump-table parity и полный MTU3/T-PHY/clock/gadget/config/DT/initcall/defer closure остаются открыты. |
| Источники/Kconfig/Kbuild для boot-critical subsystems | Не закрыт | Составить конечный список активных boot-critical драйверов и провести source, config, DT binding/resource, initcall/defer closure. Общие отчёты показывают большой stock-vs-candidate config delta и отсутствующие отдельные stock sources (включая ILI7807S); не объявлять parity по одному успешному build/link. По exact Image извлечены и проверены все 1,030 `__initcall_*` descriptor pointers и их уровни; level/address order согласуется с `init.h` и linker `INIT_CALLS`. Статический dispatcher path также закрыт по точному decode: `kernel_init_freeable` → `do_pre_smp_initcalls` → `do_basic_setup` → levels 0–7 / `do_initcall_level`. В stock есть USB core/roles level4 и T-PHY/MTU3/gadget_cfs/ACM level6; это presence, не probe/runtime success. Остались per-driver config/DT/defer closure и статическая реконструкция прочих boot-critical callbacks. См. `early-boot/initcall-reconstruction-review-20261201.md` и полную descriptor table. |
| Атрибутируемый ранний kernel evidence | Частично закрыт | #103 ACM даёт уверенное доказательство Linux execution, #104 — watchdog-enabled run. Текущий stock Android capture `4.19.191+ #1` имеет текущий bootprof marker `Kernel_init_done` и последующие PID 451 `init` этапы; это runtime corroboration для static `kernel_init` пути, см. `early-boot/bootprof-log-boot-stock-function-review-20261201.md`. Для candidate-попыток всё ещё нужна уникальная привязка kernel banner/размера к matching LK expdb/pstore и независимая свежесть записи; не использовать stale pstore/PLLK tail. |

> Correction to memory-row count (2026-12-06): one of the eleven dynamic
> reservation bases is now runtime-observed; ten remain unknown. This
> supersedes the row's earlier wording that all eleven bases were open.
> Same-run dynamic-memory evidence: the 2026-11-25 capture
> records the SCP reserve callback consumer using `0x8f000000/0x320000` at
> 1.010448 s; these values match the SCP range in the later static candidate
> map. The other ten possible size-node bases are not recoverable from that
> capture's dmesg because it starts at 0.692012 s, after reserved-memory
> setup. Do not assign the other addresses from the 11/29 checker to this boot
> or #103. The live inventory includes `ion-carveout-heap`, which the checker
> does not list; reason unresolved. Function addresses, ABI and raw-source
> boundaries: `early-boot/dynamic-reserved-memory-20261125-evidence-20261206.md`.
> #103 runtime memory follow-up: its own retained pstore reports
> `11964452K/12228908K`, far above the ~998-MiB extent in the retained rebuild
> candidate FDT, and contains eleven table-overflow warnings. Because the
> candidate image hash differs from the flashed #103 hash, this contrast does
> not establish which FDT #103 used; it shows the retained candidate cannot
> stand in as exact handoff proof. If that memory property was used, LK or
> another pre-kernel path had to expand/supplement it. Exact #103 final FDT/LK
> route remains unresolved. Keep candidate and runtime evidence
> separate: `early-boot/usb103-memory-handoff-runtime-crosscheck-20261206.md`.
> Count follow-up: the LK core contains the exact rank dummy-read strings at
> `0x460bcdbc` and `0x460bcde4`; the separate 11/25 final DT has both nodes
> and its LK log reports two DRAM ranks. Nine candidate size nodes + 32
> mblock rows + two rank nodes totals 43, consistent with #103's eleven
> capacity-32 overflow warnings. The string writer and #103 node identity are
> not proven; bounded xref returned no positive edge. See
> `early-boot/lk-dram-dummy-read-string-xref-review-20261206.md`.

### Corrections to the USB/ACM checklist

The USB row above is an accumulated status snapshot and contains superseded
candidate-tree notes. As of the current `stock-reconstruction` tree, the
`global_role` assignment/guard drift in `mtk_usb_extcon_update_role` has been
removed; the `bypss_typec_sink` gate and the Image-supported DR_SWAP branches
are represented in `drivers/misc/mediatek/extcon/extcon-mtk-usb.c`. The
earlier report `early-boot/extcon-update-role-source-review-20261203.md`
documents the history; use the current source hash and its later corrections
before drawing conclusions. Also, the raw #103 transcript now confirms a
`ttyGS0` shell command/output round trip at uptime 25.52 s, as documented above
and in `diagnostics/usb103-success-20261126.md`. These corrections close only
those bounded discrepancies; USB-wide source/config/DT/runtime closure remains
open.

### Active-tree and USB selector correction — 2026-12-11

The root `README.md` identifies `sources/linux-4.19.191-stock-reconstruction`
as the single active source-reconstruction target. `kernel103-baseline` is an
archived clean copy/control point; `kernel6` is another historical experiment,
not a second destination. This supersedes the USB row's stale instruction to
migrate the reconstructed stack into `kernel6`. The USB/Type-C audit and
remaining source work continue only in `stock-reconstruction`.

Checked the selected USB/Type-C feature set against the captured factory
`kernel-config.txt`, the active `bl8000_initramfs_defconfig`, and the saved
`build/stock-reconstruction-usb-bringup-20261208/.config`. The saved config
matches factory for `USB`, `USB_GADGET`, `USB_CONFIGFS`, ACM/RNDIS functions,
`USB_MTU3`, dual-role, role-switch, MTK T-PHY, MT6877 clocks, extcon, MT6360
TCPC, MTK Type-C and U3 mux. The current defconfig explicitly selects the
corresponding top-level symbols; `USB_F_ACM`/`USB_F_RNDIS` are selected by the
configfs function choices. This closes the selector-intent check only: no
fresh Kconfig resolution or build was performed after current source changes.
Exact caller-site parity, MTU3/T-PHY and clock-provider closure, final-FDT
identity, deferred-probe order and #103 execution attribution remain open.

### Stock ACM configfs registration

Static closure now establishes that factory acmmod_init (level 6, descriptor at 0x01cb9460) follows its CFI stub to usb_function_register(&acmusb_func). The registered usb_function_driver has name acm, built-in module pointer NULL, and CFI callback stubs to acm_alloc_instance and acm_alloc_func; exact live factory config has CONFIG_USB_CONFIGFS_ACM=y and CONFIG_USB_F_ACM=y. This proves stock built-in ACM configfs-function support and registration code, but not that this initcall ran in #103, the userspace configfs composition, controller/PHY bind result, or that #103's ACM endpoint is this exact stock function. See early-boot/acmmod-init-stock-function-review-20261201.md.

Static review of the exact level-6 `gadget_cfs_init` found a further vendor delta: after `configfs_register_subsystem`, it calls `meta_dt_get_mboot_params`, gates `class_create(NULL, "android_usb", ...)` on a zero result, and stores the class pointer at Image offset `0x0258cc30`. The helper uses `/chosen` (fallback `/chosen@0`), requires `atag,boot`, searches `saved_command_line` for `androidboot.usbconfig=`, and returns 1/2 for modes 1/2, zero otherwise. Read-only Ghidra xrefs confirm `gadgets_make` creates an `android0` device and attribute files from the same class, `create_function_device` uses the class/device globals, and `gadget_cfs_exit` destroys the class; the active reconstruction now contains this scaffold and both enabled config symbols `CONFIG_USB_CONFIGFS_MTK_FASTMETA` and `CONFIG_USB_F_MTK_FASTMETA`; bounded reviews cover `gadget_cfs_init`, `meta_dt_get_mboot_params`, `gadgets_make`, and `gadgets_drop`. Full `configfs.c`/`meta.c` source/compiler parity, remaining callbacks/error edges, and runtime mode/configfs composition remain open. Xiaomi Ruby is only a structural cross-check. Evidence: `early-boot/gadget-cfs-init-vendor-delta-20261201.md`, `early-boot/configfs-android-gadget-reconstruction-20261201.md`, `early-boot/gadgets-make-source-review-20261202.md`, `early-boot/gadgets-drop-source-review-20261202.md`, `early-boot/gadget-cfs-global-xrefs-20261201.log`, and `early-boot/android-usb-class-consumers-20261201.c`. The static source path is established for these reviewed slices; it does not prove which path ran or what USB composition a specific boot used.

Further static work traced the FASTMETA mass-storage route: the exact Image contains `fsg_inquiry_show/store`, `fsg_sysfs_update`, and the Android wrapper's mass-storage init/cleanup/bind functions, and their behavior aligns with the BL8000 source candidate for the reviewed spans. The stock config enables both FASTMETA symbols, ACM, configfs UDC support, and mass storage. Restored the corresponding Kconfig/Kbuild entries, copied BL8000 `meta.c`/header as reconstruction candidates, and added the exact LUN-name/sysfs-link and inquiry helpers to active `f_mass_storage.c`. This closes only those reviewed source slices; full `meta.c`, Android configfs callbacks, error paths and whole USB/probe closure remain open. Evidence: `early-boot/fastmeta-mass-storage-reconstruction-20261201.md`, `early-boot/fastmeta-mass-storage-stock-20261201.c`, and its export log. No build/test/flash/device action was performed.

### Static scheduler handoff from `start_kernel`

The exact stock Image closes `start_kernel` through `rest_init` and decodes `kernel_init_freeable` and `kernel_init` through the final init failure paths. `rest_init` creates PID 1 with `CLONE_FS`, pins it to the boot CPU via verified CFI `set_cpus_allowed_ptr` veneer, creates `kthreadd` with `CLONE_FS|CLONE_FILES`, sets `SYSTEM_SCHEDULING`, completes `kthreadd_done`, and enters `cpu_startup_entry(CPUHP_ONLINE)`. PID 1 waits on that completion, runs SMP/workqueue/MM setup, pre-SMP callbacks, SMP scheduler, late page allocator and `do_basic_setup`; after initcalls it opens `/dev/console`, checks `/init`, and conditionally calls `prepare_namespace`. `kernel_init` then performs async/initmem release, conditional readonly protection, transitions system state, records `Kernel_init_done`, and selects ramdisk, explicit or fallback init (`/sbin/init`, `/etc/init`, `/bin/init`, `/bin/sh`) with the expected panic branches. Exact Image evidence also found `bootprof_log_boot("Kernel_init_done")`; focused body decode matches the available BL8000 `bootprof.c` source candidate's logging, allocation, mutex and record-layout behavior. The early bootprof initcall that allocates/enables the logger is also decoded and matches the source; the current stock capture records `ON` then `Kernel_init_done`. The matching captured command line has no `rdinit=` or `init=`, with no bootconfig file; default `/init` selection is therefore the supported branch inference, while direct access/exec proof remains absent. The implementation/header plus MTPROF Kconfig/Makefile wiring are now restored in `linux-4.19.191-stock-reconstruction`; full profiler-subsystem instruction parity remains open. Stock config reconciles missing source hooks: `SOFTLOCKUP_DETECTOR=n`, `PAGE_EXTENSION=n`, `FUNCTION_TRACER=n`, `JUMP_LABEL=n`, generic `PAGE_TABLE_ISOLATION` unset, `NUMA=n`, and `DEBUG_RODATA_TEST=n` select inline/no-op paths; `STRICT_KERNEL_RWX=y` accounts for readonly protection. Inline task-field writes are recorded as offsets. This is static control-flow closure, not proof of runtime completion in any candidate boot. Still open: full bootprof/source parity, candidate branch attribution, exact rodata/initrd outcomes, and boot-critical source/config/DT/defer closure. Evidence: `early-boot/start-kernel-entry-audit-20261201.md`, three function listings (`rest-init`, `kernel-init-freeable`, `kernel-init`), and both bootprof reviews.

### Проверка сохранённых vendor_boot inputs

Оба файла `backups/boot/vendor_boot_{a,b}.img` (по 64 MiB) полностью нулевые и имеют один SHA-256; полный byte-scan подтверждает отсутствие любого payload. В проекте не найден другой файл vendor_boot. Следовательно, эти имена файлов не являются фактическим доказательством содержимого раздела и не позволяют сопоставить LK candidate parser `0x4604b700` с реальным header/DTB. Статический LK instruction evidence остаётся, но vendor_boot payload/context mapping и исполнение на #103 остаются неизвестны. Подробная проверка: `early-boot/vendor-boot-backup-validation-20261201.md`.

### Erratum: `mtu3_regs_init()` register base

The USB row's earlier wording about stock `mtu3_regs_init()` PHY/IPPC programming is superseded by the pointer-base proof in `early-boot/mtu3-start-register-sequence-20261201.md`: stock loads `x21 = *(mtu + 0x18) = mac_base`, then accesses the listed `0x14xx`/`0x24xx` offsets relative to that MAC base. These are MAC-window accesses, not IPPC accesses. Generic MTU3 definitions resolve the interrupt, link-power, link-reset, LTSSM control, USB2 test-mode, device-conf and U1/U2 control registers; MAC `+0x1570/+0x828/+0x860` remain unnamed. The reconstruction mirrors observed offsets and masks. The `0xdf0524` function is called with the OF-compatible lookup ABI; its symbol name remains an inference pending exact stock-symbol evidence. A further pull-up audit at `mtu3_dev_on_off` (`0xc257e4`) found that only on-requests at speed >= 5 use USB3; speed 4 uses USB2 soft-connect, and every off-request clears USB3_EN plus USB2 soft-connect bits. The reconstruction was corrected; details and string/key offsets are in `early-boot/mtu3-dev-on-off-20261201.md`.

### Addendum: SSUSB port transitions

The inlined U2/U3 MMIO sequence in stock `ssusb_set_mailbox` has now been decoded for `ID_FLOAT` and `ID_GROUND`. Final host/device selection, `is_u3_drd` gating, clock-check mask `BIT(16)`, and non-U3 session/soft-connect writes agree semantically with the reconstruction helpers. See `early-boot/ssusb-port-switch-and-clock-poll-20261201.md`; this closes only that register-transition slice, not the USB ACM, role callback, or boot-critical source/config audit.

Further mailbox audit at `ssusb_set_mailbox` found inlined regulator operations in ID_FLOAT/ID_GROUND, an IRQ-locked `mtu3_nuke_all_ep()` drain before VBUS_OFF `mtu3_stop()`, and conditional gadget disconnect/state cleanup after forced VBUS is disabled. These paths are now reflected in the reconstruction and documented with stock symbols/arguments in `early-boot/ssusb-role-switch-state-machine-20261201.md`. They still need full source-to-instruction review and no runtime validation has been performed.

### Addendum: #103 ACM runtime route attribution (2026-12-01)

The preserved #103 init script explicitly builds configfs gadget `bl8000` with VID:PID `1d6b:0105`, `acm.usb0` and `rndis.usb0`, then binds its UDC. The matching retained console reports `configfs-gadget ... high-speed config #1: c`, `/dev/ttyGS0`, and heartbeats through 28.92 s. The preserved candidate `.config` has ordinary `USB_CONFIGFS_ACM`/`USB_CONFIGFS_RNDIS` enabled and no FASTMETA selectors; the exact flashed artifact hash is recorded separately because its build output was later regenerated. This attributes #103's working ACM session to the ordinary `f_acm` configfs path of that candidate run. It does not identify the exact factory userspace composition, prove the regenerated artifact is byte-identical, or validate stock FASTMETA runtime selection. Factory Image remains authoritative for reconstruction. Full evidence and caveats: `early-boot/usb103-runtime-acm-path-20261201.md`. This is retrospective evidence only; no build, test, device operation, or flash was performed.

### Addendum: inherited watchdog pre-userspace service (2026-12-01)

Exact Image probe instructions show `mtk_wdt_probe` sets `WDOG_HW_RUNNING` when `WDT_MODE.EN` is already set, programs a 31-second timeout/reload, then registers the device. Exact `watchdog_dev_register` checks that status and, when stock `WATCHDOG_HANDLE_BOOT_ENABLED=y`, starts the hrtimer at zero delay; `watchdog_timer_expired` queues `watchdog_ping_work`, which calls `__watchdog_ping` and rearms the timer. The MTK `.ping` callback reloads the hardware watchdog. With `max_hw_heartbeat_ms=31000`, the core's source formula yields a nominal 15.5-second interval before userspace activation. This closes the reviewed static pre-userspace handoff sequence and supports the corrected watchdog config in the reconstruction. It does not establish #103 runtime execution; #103 had `CONFIG_WATCHDOG` disabled and its retained LK data cannot attribute the later reset. Addresses, status bits, callback arguments and limits: `early-boot/watchdog-inherited-handoff-20261201.md`. No build/test/device operation.

> Watchdog probe parity correction 2026-12-01: a re-read of exact Image `mtk_wdt_probe` (`0xbfbf4..0xbfe70`) caught a missing `wdt_base != NULL` guard in reconstructed `mtk_wdt_parse_dt()` and two unsupported explanatory log strings in `mtk_wdt_init()`. Restored the `np`/private-data/property-return/base checks and removed the invented logs; the DFD register write remains gated exactly as observed. Detail: `early-boot/mtk-wdt-reset-controller-source-review-20261201.md`. This is static-source correction only; no build/device operation.

> MTU3 tracepoint source restoration 2026-12-01: restored the complete stock event definitions (`mtu3_log`, U3/U2/QMU ISR, setup, request, GPD, endpoint classes) and active callsites across core, EP0, gadget request/endpoint, and QMU paths. Address-selected Image pseudocode confirms static-key dispatch in `mtu3_ep0_isr`, `mtu3_req_complete`, alloc/free request, endpoint enable, and QMU ISR; exact callsite args and all event IDs are in `early-boot/mtu3-tracepoint-reconstruction-20261201.md`. `mtu3_free_request` had been reduced to bare `kfree`; it now restores the Image/donor list unlink under endpoint lock. The GPD trace packs the reconstruction's byte fields into the same 16-byte/four-word view. Remaining: whole-source/compiler parity for all event callers and full USB/config/DT closure. No build/test/device operation.

> MTU3 completion lock-order correction 2026-12-01: rechecking active reconstruction against both the BL8000 reference function and exact Image pseudocode found `mtu3_req_complete()` unlocked before conditional DMA unmap and completion debug logging. Restored stock order: trace → optional unmap → debug log → unlock → giveback → relock → restore `busy`. ABI, field offsets, and Image sequence are recorded in `early-boot/mtu3-tracepoint-reconstruction-20261201.md`. This closes that function's reviewed lock-order delta only; no build/test/device operation.

> Historical clock-provider gap (2026-12-01, superseded): the first active tree contained only the USB subset and lacked the stock root-provider path. This was superseded by the restoration and exact table audit recorded below and in `early-boot/mt6877-clock-init-and-usb-supplier-audit-20261201.md`; full helper/probe/defer and runtime closure remain open.

> Clock audit correction/addendum 2026-12-01: corrected implementation VA from `0xffffff8009e5b1d4` to exact symbol-map VA `0xffffff8009c5b1d4`; raw bounded branch/body instructions are now retained in `early-boot/clk-mt6877-init-stock-disassembly-20261201.txt`. Spot-comparison confirms exact Image USB mux parent/register/shift descriptors, 1:1 factor entries, and infracfg gate bits/parents agree with the kernel110 structural donor. Scope is limited to USB-related table entries; all other descriptor tables and provider logic still require parity review. At that point source/Kbuild restoration was still pending; superseded by the active full-provider reconstruction and its 2026-12-02 Image-backed parity report. No build/test/flash/device operation.

> MT6877 probe donor delta 2026-12-01, corrected 2026-12-02: exact Image listings at `0x641b34`, `0x641bd4`, `0x641cb8`, `0x641d58` establish dispatch/error flow, LPDDR table selector (`dram_type == 8`, 13 PLLs), IFRAO table count 63, and top-provider registration order/counts. The top provider passes `0xce` (206) to its clock-data allocator; the earlier “512 slots” entry was wrong and is superseded. The source binding defines `CLK_TOP_NR_CLK=206`, and `mtk_alloc_clk_data` allocates exactly that many one-cell pointers. It then registers 118 factors, 63 muxes and 21 composites. Crucial discriminator: Image has bring-up `init begin/end` callsites; `bl8000-linux-4.19` donor sets `MT_CCF_BRINGUP=1`, while `kernel110-platform-base` sets it to 0 and removes those callsites. Exact disassembly remains `clock-evidence/clock-code.s`, detailed comparison is in `early-boot/mt6877-clock-init-and-usb-supplier-audit-20261201.md`. At that point full source/Kconfig/Kbuild restoration remained open; superseded by the later 12-provider restoration. Full helper/source parity remains open. No build/test/flash/device operation.

> Watchdog/USB config delta 2026-12-01: the active `bl8000_initramfs_defconfig` already enables `WATCHDOG`, `WATCHDOG_HANDLE_BOOT_ENABLED`, and `MEDIATEK_WATCHDOG`, matching captured stock config; historical #103 `.config` had `WATCHDOG` unset, explaining why that image could not service LK's inherited timer through Linux. The active defconfig lacked explicit host-side `USB=y` and `USB_MTU3_DUAL_ROLE=y` despite stock config enabling both; these are now explicit together with `EXTCON=y` and `EXTCON_MTK_USB=y`, satisfying the source Kconfig dependencies and matching stock. No Kconfig generation/build was run. The remaining config mismatch is substantial, including missing full stock `COMMON_CLK_MT6877` path; see the clock-provider audit above.

> Superseding MT6877 source restoration 2026-12-01: added candidate `clk-mt6877.c/.h` and `clk-mux.c/.h` to the active 4.19.191 reconstruction, wired `CONFIG_COMMON_CLK_MT6877` and the main object pair, removed the experimental USB-only provider from active Kconfig/Kbuild and archived its source as `clock-evidence/candidate/clk-mt6877-usb-incomplete-experimental.c`, leaving only the full stock-provider path; `bl8000_initramfs_defconfig` selects the full core plus I2C wrapper clock. Set `MT_CCF_BRINGUP=1` to match factory probe log callsites; the factory `dram_type==8` PLL selection is encoded. The complete driver still derives from kernel110 scaffolding; exact parity is verified only for init/probe control-flow portions and USB-relevant descriptors, not every table or the separately configured stock clock blocks. The previous status statements that the active tree lacks the main driver/wiring are superseded. No build/Kconfig generation/test/flash/device operation.

> MT6877 PLL-source dependency 2026-12-01: the imported driver initializes `pcwibits`, absent from pristine 4.19 `mtk_pll_data`. Added that field and per-data integer-bit handling in PLL recalc/set-rate, following the audited kernel110 source delta and the exact Image's nontrivial PLL paths. No build run; PLL helper full parity and all other clock-block source/config remain open.

> Core MT6877 clock table parity 2026-12-01: `analysis/scripts/audit_mt6877_clock_table_parity.py` is guarded by exact factory Image SHA. Retained output `clock-evidence/core-clock-table-parity-20261201.json` reports 63/63 IFRAO gates and 118/118 top fixed factors matched, zero mismatches. Compared fields: gate ID/name/parent/status-clear-set offsets/bit; factor ID/name/parent/multiplier/divisor. This supersedes the prior USB-gates-only scope. The later mux comparison below extends, rather than invalidates, this result.

> Core MT6877 mux/PLL/composite table parity 2026-12-02: fixed audit-script `BIT(n)` parsing and normalized source `INV_OFS=-1` to the unsigned 32-bit representation in the Image extract. The exact-Image SHA-guarded comparison now reports 63/63 IFRAO gates, 118/118 top fixed factors, 63/63 top muxes, 21/21 top composites and 26/26 APMIXED PLL descriptors matched, zero mismatches. Composite review found and restored missing `u8 mux_flags` at struct offset `0x39` and `mux->flags = mc->mux_flags`; `num_parents` is at `0x3a`, and `struct mtk_composite` size/stride is `0x40`. The audit script checks all 15 structure offsets and all 21 descriptor fields. PLL fields cover both 13-entry `dram_type` variants: IDs/names, register offsets/masks, flags/reset mask, tuner, post-divider, PCW, integer bits and frequency limits. Machine-readable result: `clock-evidence/core-clock-table-parity-20261202.json`. Provider source/helper parity, separately configured MT6877 clock blocks, consumer defer/order and runtime provider state remain open. No kernel build/test/flash/device operation.

> Дополнение 2026-12-02 (composite registration/top probe): по Image `mtk_clk_register_composite` (`0x63e9a8`) восстановлены условные allocations mux/gate/divider и cleanup/error-pointer path; `mtk_clk_register_composites` (`0x63ebd8`) делает skip уже занятого onecell slot, per-clock error+continue и сохраняет успешные clocks. Top probe (`0x641d58`) регистрирует factors→muxes→composites→provider, как active source. Это bounded semantic match; полная parity всех shared helpers, периферийных providers/consumers и runtime provider success всё ещё открыта. Подробности: `early-boot/mt6877-clock-init-and-usb-supplier-audit-20261201.md`.

> Дополнение 2026-12-02 (stock clock config gap и init order): 12 включённых MT6877 периферийных clock subdrivers восстановлены; все 163 gate records сверены с точным BL8000 Image. Порядок 13 peripheral initcall-объектов в активном Makefile приведён к descriptor order Image (level 3); root `clk_mt6877_init` и `of_platform_default_populate_init` остаются level 3s в штатном порядке. Скрипт `analysis/scripts/audit_mt6877_peripheral_clock_table_parity.py` проверяет таблицы, `CLK_*_NR_CLK` counts, OF compatible/callback mappings, wiring, порядок и coverage сохранённого Android stock DT (MSDC0 compatible отсутствует; это DT capture, не #103 final FDT). Полные probe/helper control-flow, defer/order потребителей и runtime state остаются открыты.

> Дополнение 2026-12-02 (I2C wrapper / shared gate ABI): разбор Image gate-регистратора `0x63e86c` показал stride `0x40`, `flags@+0x30`, `pwr_stat@+0x38`, optional `pwr-regmap` lookup и передачу power metadata в gate constructor. Исправлен active `struct mtk_gate` с 48 до 64 байт, восстановлены registrar/API/power-aware gate callbacks и `CLK_OPS_PARENT_ENABLE`. Шесть stock I2C wrapper probes (`0x80be9ac..0x80bece0`) сопоставлены: 12/12 gate descriptors совпали по Image (IDs/names/parent/register tuple/shift/flags/power pointer); `i2c5` uses `imp_iic_wrap_s`, clock ID 0. Табличный parity-script также проверяет CFI `clk_ops` setclr targets (`enable`, `disable`, `is_enabled`, `disable_unused`) и проходит без расхождений. Это закрывает данный static slice, не runtime success I2C/Type-C/USB и не остальные 12 stock clock blocks. Подробно: `early-boot/mt6877-clock-init-and-usb-supplier-audit-20261201.md`; JSON: `clock-evidence/core-clock-table-parity-20261202.json`.

> Addendum 2026-12-02 (PLL ABI / force-off recovery): exact Image function `clk_mt6877_pll_registration` at `0x641900` stores `(pll_table, mapped_base)` in two subsystem-indexed arrays after `of_clk_add_provider`, even if provider registration returns an error. The arrays are read by adjacent Image routines `0x641af4`/`0x641a24`, which iterate both PLL subsystems and clear reset/enable/power/isolation fields. This revealed that the active donor-based `mtk_pll_data` layout (`0x70`) was wrong: factory table stride is `0x98`. Restored BL8000's 28-field LP64 layout (`0x98`), added the missing `.en_reg` and `.fmin` initializers, per-subsystem pointer stores and both force-off routines. The strengthened audit script now checks every recorded PLL descriptor field plus expected C struct offsets/size; exact-Image table comparison passes with zero mismatches. Detailed function ABI, offsets, control flow and unresolved caller trigger: `early-boot/mt6877-pll-registration-stock-disassembly-20261202.md`. Generic PLL helper parity, force-off trigger/caller attribution, other MT6877 blocks, and overall boot audit remain open. No build/test/flash/device operation.

Further T-PHY review compared stock `mtk_phy_xlate` type validation and V1/V2 bank selection with the reconstructed source; no mismatch was found. Probe allocation sizes (`0x40` controller, `0x70` instance), field offsets, child loop order, shared/per-instance clock choice, optional SIF mapping and provider registration are documented in `early-boot/mtk-phy-xlate-review-20261201.md` and `early-boot/mtk-tphy-probe-review-20261201.md`. The captured Android stock DT resolves T-PHY V2/resource selection for that capture, but not yet the exact DT passed during #103. Full probe/provider closure remains open. For reachable trim IDs 0–3, current helper now matches stock property/NVMEM error returns, MMIO fields and logging; only invalid IDs differ, and no stock callsite supplies them (`early-boot/mtk-tphy-nvmem-trim-analysis-20261201.md`). The trim success line remains `dev_info`, matching `_dev_info` at `0x7fe1d8`; the separate dynamic-debug branch around trim calls matches the inlined `u3_phy_instance_init` `dev_dbg`.

The T-PHY power-callback comparison found another source mismatch: USB3 power-on/off logs are stock `_dev_info` calls with names `u3_phy_instance_power_on/off`, while the reconstruction had `dev_dbg` using outer callback names. The source now matches the level and function-name arguments in USB3 branches, with PCIe remaining silent as in the Image. See the updated callback map in `early-boot/mtk-tphy-power-on-off-analysis-20261201.md`. End-to-end T-PHY/USB source and config closure remains open.

Дополнение к power-callback проверке: USB2 type-3 power-on/off сообщения также восстановлены как stock _dev_info с именами u2_phy_instance_power_on/off; исходник исправлен с dev_dbg. PCIe остается без таких сообщений. На момент этой записи `instance+0x5c` provenance ещё считалось неизвестным; суперседирующий разбор выше трассирует USB2 property writer и normal type-4 zero path. Wider T-PHY/config closure remains open; см. `early-boot/mtk-tphy-power-on-off-analysis-20261201.md`.

> Суперседирующее уточнение 2026-12-01 по T-PHY `instance+0x5c`: происхождение теперь прослежено к USB2-only чтениям `mediatek,eq-leq-shift` в xlate и USB2 host-mode callback. Экземпляр выделяется zeroed; stock type-4 xlate/mode не записывает слот, поэтому опциональная ветка USB3 power-on не срабатывает при нормальной инициализации. См. обновлённые `mtk-tphy-power-on-off-analysis-20261201.md` и `phy-mode-api-analysis-20261201.md`. Более широкий T-PHY/USB/config аудит остаётся открыт.

> Доказательство zero-init теперь уточнено по самому Image: вызовы `devm_kmalloc` в `mtk_tphy_probe` используют размеры `0x40/0x70` и flags с `__GFP_ZERO` (`0x8000`); адрес `0x80beb0` разрешён точным KALLSYMS как `devm_kmalloc`. Запись внесена в `mtk-tphy-probe-review-20261201.md`.

> Stock T-PHY topology/config cross-check: сохранённый config включает MTK T-PHY, MTU3 dual-role, USB gadget, ACM/configfs ACM, USB role switch и extcon; live stock DT snapshot выбирает generic T-PHY V2 с USB2/USB3 children и shared reference clock. Это закрывает наличие/build-time topology для этих сохранённых артефактов, не привязку exact DT к #103 и не успешный probe/bind. SHA/config symbols и resources добавлены в `mtk-tphy-probe-review-20261201.md`.

> Update 2026-12-01 (Android configfs gadget source recovery): exact stock `gadgets_make` (`0xffffff8008cd53d0`) confirms a `0x548`-byte gadget state allocation, FASTMETA zero/nonzero gate, `android0` creation, drvdata attachment and attribute-vector installation; it also confirms `USB_SPEED_SUPER_PLUS`. `create_function_device`, Android setup/disconnect callbacks, `android_work`, and class teardown pseudocode have been indexed with addresses and roles in `early-boot/configfs-android-gadget-reconstruction-20261201.md`. The active reconstruction now includes candidate Android `configfs.c` source and fixes both speed fields. This closes source presence for that slice only: full instruction/source parity, callback error edges, and FASTMETA/configfs/ACM closure remain open. No build/test/flash/device operation.

> Follow-up 2026-12-01 (Android USB callback instruction review): raw exact-Image Listing instructions for `android_setup`, `android_disconnect`, `android_work`, and `gadgets_make` are saved in `early-boot/android-usb-callbacks-stock-disassembly-20261201.s`. Setup callback CFI type ID is `0xaaa624fa0627420c`; callback order is function setup → Accessory handler (when enabled) → composite setup, with separate connected/configured work scheduling. Disconnect's missing-data path ends in `BRK #0x800`; the reconstruction now includes the trap after WARN. The work handler transition/configured logic agrees with existing pseudocode. This verifies the callback control-flow slice, not all source/compiler parity or runtime execution in #103. No build/test/flash/device operation.

> Addendum 2026-12-01 (`gadget_dev_desc_UDC_store`): exact Image pseudocode at `0xffffff8008cd5d7c` confirms `none` and empty strings both request unregister, `USB ready` is logged through the shared `bootprof_log.first_shot` only after a successful store, and the same first-shot state suppresses the later `USB configured` log. The active `configfs.c` candidate now matches the accepted value and hook ordering; see `early-boot/configfs-udc-store-stock-20261201.c`. This is source-path closure for this hook only; overall configfs/boot audit remains open.

> Update 2026-12-01 (stock ACM implementation): decoded exact KALLSYMS and bounded Image Listing for `acm_alloc_instance`, `acm_alloc_func`, `acm_bind`, `acm_set_alt`, `acm_setup`, and `acm_disable`; restored BL8000 diagnostic additions in active `function/f_acm.c` after confirming the stock rate-limit/log callsites and CDC request dispatch. Also pseudodecompiled FASTMETA's separate four-instance ACM init/cleanup/bind wrappers and compared allocation size, four slots, quick-VCOM conditions, rollback, and cleanup to candidate `meta.c`; a raw three-instruction export now confirms `acm_function_unbind_config` clears `instances_on`. Address/argument/callback maps: `early-boot/acm-function-reconstruction-20261201.md`; pseudocode and raw Listing exports are adjacent evidence files. This proves static code structure only; neither Android route execution nor #103 endpoint identity is established. FASTMETA wrapper parity/error edges, full ACM/controller/DT closure, and boot audit remain open. No build/test/flash/device operation.

> FASTMETA selection detail 2026-12-01: exact `enable_meta_vcom` pseudocode confirms mode 1 selects VID:PID `0e8d:2007`, ACM slot 0; mode 2 selects `0e8d:202d`, ACM slots 0 and 3, and mass storage. The mode writes the enabled-function list then re-enables the gadget. Source candidate values agree. This narrows the static behavior map but cannot attribute #103 without its exact boot mode/runtime configuration. Evidence: `early-boot/fastmeta-vcom-stock-20261201.c` and `acm-function-reconstruction-20261201.md`.

> Generic PHY стык MTU3↔T-PHY теперь разобран по exact Image: `phy_init/exit/power_on/off/set_mode_ext` ABI, ops offsets, CFI IDs, init/power refcounts, runtime-PM и regulator error-unwind; установлен CFI thunk set для `mtk_phy_*`. В role-switch note функция `0x604678` теперь названа `phy_set_mode_ext`; DEVICE transition делает mode `(6,0)` до `ssusb_phy_power_on`, это разные действия. Сводка и raw listing: `early-boot/generic-phy-core-callback-review-20261201.md`, `early-boot/generic-phy-core-stock-disassembly-20261201.s`. Это закрывает generic wrapper boundary статически, но не весь PHY probe/controller source parity или runtime attribution #103.

> Addendum: #103 final-FDT provenance. The retained #103 note records a flashed image SHA different from the later regenerated `build/independent-kernel103-force-vbus/boot/...img`; the build directory's present DTB/image therefore cannot be attributed byte-for-byte to the #103 handoff. Existing retained pstore supplies behavior and limited DT-derived messages, not a full flattened tree or numeric `x0` dump. Do not substitute the separately captured factory Android DT or the current regenerated candidate DT. Candidate LK FDT pointer identity is statically mapped, but final #103 FDT bytes, pointer, and reservation inventory remain open.

> Дополнение 2026-12-02 (MT6877 PLL profile): активная реконструкция теперь объявляет `MACH_MT6877` и выбирает его в `bl8000_initramfs_defconfig` вместе с `ARCH_MEDIATEK`/`COMMON_CLK_MT6877`, чтобы выбрать MT6877-specific ветви восстановленного PLL helper. Большой donor `select` block не перенесён: из 65 его символов 39 пока не определены в reconstructed source tree; копирование такого блока создало бы нерешённые Kconfig references. Это только compile-time platform selector; полный stock Kconfig остаётся открытым. Семантика PLL prepare/unprepare/is_prepared и операций пересчёта/округления/установки частоты частично сопоставлена с Image; shape `clk_ops` и её CFI targets декодированы. Полная parity регистрации/error paths и внешний caller/trigger `pll_force_off` не установлены. Подробности и адреса: `early-boot/mt6877-pll-registration-stock-disassembly-20261202.md`. Kconfig generation/build не запускались.

> Продолжение PLL-аудита 2026-12-02: уточнён exact `mtk_clk_register_plls` (`0xffffff80086beeb8`) helper: `of_iomap(node,0)` fail только логируется; каждый descriptor идёт со stride `0x98`; source-level `mtk_clk_register_pll` встроен в цикл, его отдельный Image entry не найден. Ошибка регистрации PLL логируется и пропускается, а helper возвращает `void`; внешний `clk_mt6877_pll_registration` поэтому всё ещё может вернуть успех `of_clk_add_provider`, не подтверждая успешную регистрацию всех PLL. После подготовки объекта цикл вызывает `clk_register` по Image VA `0xffffff80086b3c48` (`x0=NULL`, `x1=&pll->hw`); совпадение подтверждено полным factory KALLSYMS и exact slice analysis. Подробные идентификаторы и SHA записаны в PLL-досье. Source/MMIO/FDT runtime parity, внешний trigger `pll_force_off`, полный Kconfig и общий boot audit остаются открыты. Прошивки и устройство не трогал.

> Продолжение clock-аудита 2026-12-02 (AUDSYS, CAM, IMG, MSDC, IPESYS, MDPSYS, MFGCFG, DISPSYS, VDE, VEN, SCP_ADSP, APU): по точному Image восстановлены сигнатуры и таблицы всех 12 отсутствовавших clock-блоков, суммарно **163 gate records**, включая 48 APU entries в шести под-провайдерах; CFI callback targets, `pdev+0x308`, register tuples и power-status metadata внесены в журнал. Таблицы совпали с Image и сверены с BL8000 donor кодом; stock live DT содержит соответствующие узлы для перечисленных providers, кроме MSDC compatible, которого в сохранённом DT нет. Добавлены 12 provider source files, Kconfig/Makefile и defconfig wiring плюс общий `GATE_PWR_STAT`. Порядок 13 периферийных clock initcall-объектов исправлен по Image; root clock registration идёт на уровне 3s перед OF population на том же уровне. По точным Ghidra-досье для AUDSYS/MSDC0/SCP_PAR/VDE2 сверены аргументы и тело block-probe (node `pdev+0x308`, onecell allocation, gate registration, provider error/return), а CAM/APU dispatchers — match-data/CFI/error path; активный C совпадает по последовательности. `mtk_clk_register_gates` продолжает цикл после individual gate errors, а block-probe игнорирует его результат и возвращает только `of_clk_add_provider`; provider-add success сам по себе не доказывает регистрацию каждого clock ID. Машинная сверка таблиц/counts/wiring/order сообщает `matched: true`, mismatches: 0. Подробная карта: `early-boot/mt6877-clock-init-and-usb-supplier-audit-20261201.md`, разделы AUDSYS, CAM, IMG, MSDC, IPESYS, MDPSYS, MFGCFG, DISPSYS, VDE, VEN, SCP_ADSP и APU. Пробел в таблицах периферийных clock providers закрыт на статическом уровне; full probe/helper control-flow parity, поведение consumer defer/order, runtime attribution к #103 и LK watchdog остаются открыты. Сборку, тест, прошивку и операции с телефоном не выполнял.

> Уточнение driver-core 2026-12-02: в `really_probe` добавлена адресная карта exact Image ветвей defer/supplier check, `-EBUSY`, pinctrl/DMA/probe unwind, error normalization и success tail (`0x805f80..0x806748`). Подтверждён важный возврат: после обычной setup/probe ошибки функция очищает bind и возвращает `0`, позволяя iterator-у проверить следующий драйвер; supplier defer возвращает `-517`, а preexisting devres `-EBUSY` остаётся видимым. Это уточняет статическую причину, по которой неудачный probe сам по себе не обязан обрывать загрузку. Полная CFI/helper parity и конкретный binding в #103 всё ещё не установлены; никаких сборок/прошивок/операций с устройством.

> Продолжение driver-core 2026-12-02 (`platform_drv_probe`): по точному Image slice `0x8097b0` восстановлен wrapper callback: `of_clk_set_defaults(node,false)` → `dev_pm_domain_attach(dev,true)` → platform driver's `probe(pdev)`; при callback error выполняется detach, `prevent_deferred_probe` преобразует `-EPROBE_DEFER` в `-ENXIO`. Exact KALLSYMS разрешает оба helper адреса. Статические `mtu3_driver` и `mtk_tphy_driver` содержат probe CFI thunks правильного `int(struct platform_device *)` типа; общий `device_driver.probe` slot равен нулю только в pre-initcall данных и записывается регистрационным wrapper-ом. Это доказывает статическую достижимость callback chain, не runtime bind в #103. Подробности/адреса/CFI и raw-slice SHA — `early-boot/android-sync-state-driver-core-source-gap-20261201.md`. Аудит остаётся открытым; устройство и прошивку не трогал.

> Продолжение ARM64 early-memory handoff 2026-12-02: сохранены точные Image disassembly `setup_arch`, `setup_machine_fdt`, `arm64_memblock_init`, `early_init_fdt_scan_reserved_mem` и wrapper `early_ioremap_init` (SHA factory Image `d3e99b...059c35`). Direct-call/branch order сверён с активным 4.19.191 source: FDT mapping/reserve/verify → early chosen/root/memory scan → memstart/linear-map and kernel/initrd reservations → `/memreserve/` and `/reserved-memory` scan → DMA/crashkernel tail. Image setup_arch вызывает `early_ioremap_setup` напрямую; сохранённая `early_ioremap_init` только вызывает этот helper и возвращается. Stock config: Clang 11.0.1, ThinLTO/LTO enabled; cross-TU wrapper bypass правдоподобен, но конкретный optimizer pass не доказан. Raw call maps and helper names are in `early-boot/arm64-memory-handoff-review-20261201.md` and five adjacent `*-stock-disassembly-20261202.s` files. Bounded direct CFG review done; transitive helper/source parity, exact final #103 FDT and numeric reservations remain open. REA full-image call timed out at client deadline and yielded no evidence; the exact review here is from bounded byte-identical Image disassembly + factory KALLSYMS. Никаких build/flash/device operations.

> Продолжение watchdog handoff 2026-12-02: точный initcall inventory ставит штатный `watchdog_init` на `subsys_initcall_sync` (уровень 4s, descriptor `0x1cb86a8`), а `mtk_wdt_driver_init` — на уровень 6 (descriptor `0x1cb9578`). Это статически устанавливает, что watchdog worker/core setup предшествует регистрации MTK WDT platform driver; обе factory/reconstruction configs включают `WATCHDOG_HANDLE_BOOT_ENABLED`. При наличии `MODE.EN` stock probe выставляет `WDOG_HW_RUNNING`, после чего core может запустить zero-delay ping timer до userspace. Runtime успех initcall, `MODE.EN` и причина позднего reset в #103 не доказаны; #103 kernel был собран без watchdog. Подробности: `early-boot/watchdog-inherited-handoff-20261201.md`. Никаких операций с устройством.

> Историческая runtime-проверка watchdog 2026-12-02 (отдельный #108): pstore, извлечённый при сессии #109, по banner/build и `.config` однозначно относится к kernel #108, не #109/#103. В нём watchdog core init прошёл на 0.044558 s, MTK WDT probe обнаружил inherited active на 0.673405 s, а `wdtk` refresh идут с шагом около 15.504 s до 109.205 s; в 124.227 s записан orderly `reboot: Power down`. Это поддерживает корректность ранее собранного candidate handoff path, но не доказывает байтовую идентичность текущей реконструкции и не устанавливает причину cutoff/reset #103. Источники: `diagnostics/pstore-after-usb109-console-ramoops-0-20261126.txt`, `diagnostics/usb109-ramoops-expdb-review-20261126.md`, `.config` сборки #108 и watchdog note. Не смешивать логи #108/#109/#103.

> Erratum ARM64 FDT helper 2026-12-02: точный callsite `setup_machine_fdt` передаёт в Image-символ `fixmap_remap_fdt` три аргумента (`dt_phys`, `&size`, `PAGE_KERNEL_RO`); само тело имеет ABI/логику source `__fixmap_remap_fdt`, проверяет 8-byte alignment, FDT magic и лимит 2 MiB и отображает chunk-ами. `memblock_reserve(dt_phys,size)` находится явно в caller после возврата, а не в этом emitted body. Это опровергает прежнюю ошибочную трактовку symbol label/prototype и границы wrapper; active source semantics/order при этом совпадает. KALLSYMS/source boundary split и exact branches занесены в `early-boot/arm64-memory-handoff-review-20261201.md`, точный raw listing — `early-boot/fixmap-remap-fdt-stock-disassembly-20261202.s`. Причина LTO symbol attribution остаётся inference; exact #103 FDT и transitive page-table helper parity открыты. Проект не собирал/не прошивал, телефона не касался.

> Продолжение CCF VDD audit 2026-12-02: по Image подтверждено нулевое `clk_init_data` для PLL/gate/CPU-mux/mux и generic fixed-factor/composite конструкторов; `vdd_class`, `rate_max`, `num_rate_max` для этих MT6877 provider paths равны NULL/NULL/0. Проверка primary tree (`sources/linux-4.19.191-stock-reconstruction`) нашла два source mismatch: `clk_hw_register_fixed_factor()` и `clk_hw_register_composite()` не инициализировали расширенный `clk_init_data`, хотя Image обнуляет его, а stock config задаёт `CONFIG_INIT_STACK_NONE=y`. Исправлено на `init = {};`. Другие built-in clock callers и module-side clients ещё не инвентаризированы; CCF VDD и полный clock audit не закрыты. No build/test/device/flash.

> Erratum/расширение CCF init-data audit 2026-12-02: Image обнуляет stack extension для generic divider/fixed-rate/gate/mux/fractional-divider/fixed-factor/composite helpers и для `xgene_pllclk_init`; stock config включает `COMMON_CLK`, `COMMON_CLK_XGENE`, `COMMON_CLK_MT6877`, `INIT_STACK_NONE=y`. В primary reconstruction соответствующие declarations в `clk-divider.c`, `clk-fixed-rate.c`, `clk-gate.c`, `clk-mux.c`, `clk-fractional-divider.c`, `clk-fixed-factor.c`, `clk-composite.c` и `clk-xgene.c` заменены на нулевую инициализацию. Для X-Gene доказан пока только PLL caller path, а не остальные два объявления в файле. Raw функции/адреса, stack clear spans и ограничения: `early-boot/clk-init-data-zeroing-audit-20261202.md`. Источник-only; не собирал и не тестировал.

> CCF primary-tree correction 2026-12-02: повторная сверка подтвердила, что generic VDD extension, описанный в VDD helper reviews, имеется только в `sources/linux-4.19.191-kernel6`; основной `sources/linux-4.19.191-stock-reconstruction` пока не содержит ни VDD fields/API в заголовке, ни vote/update/list логики в `drivers/clk/clk.c`. Поэтому init-data zeroing edits primary полезны для целевых metadata offsets только после восстановления этих extension fields, но сами по себе не обеспечивают VDD parity. Реализация kernel6 пока не перенесена из-за незакрытых ветвей ошибок/runtime-PM/transaction cleanup. Зафиксировано в `early-boot/clk-vdd-provider-source-gap-20261202.md`; аудит CCF и загрузки открыт.

> Продолжение CCF layout/runtime-PM 2026-12-02: exact `clk_register` Image slice (`0xffffff80086b3c48`, listing `early-boot/clk-register-rpm-enabled-stock-disassembly-20261202.s`) подтверждает `core->dev=dev` независимо от runtime-PM, а `rpm_enabled` хранит результат `pm_runtime_enabled(dev)` по полю `dev+0x210`. В основном `stock-reconstruction` это было сведено в условное присваивание и helper gate по `core->dev`; исправлено: всегда сохранять `dev`, добавлен отдельный `rpm_enabled`, оба PM helper-а проверяют его. `num_parents` и `new_parent_index` widened до 32 bit, что совпадает с Image offsets `+0x40/+0x44`; следующие поля сохраняют прежнее смещение из-за alignment. Детали и ограничение полного `clk_register` body: `early-boot/clk-speculate-rates-review-20261202.md`. Без сборки и устройства.

> Продолжение CCF VDD port 2026-12-02: первый Image-derived VDD framework перенесён из вспомогательной копии в основное `stock-reconstruction`: class/init/core layouts, `clk_register` metadata copy/list init, level selection/vote/unvote, regulator update/rollback, first-prepare/last-unprepare lifecycle, prepared subtree votes, `clk_change_rate` error propagation и rate transaction cleanup. В Image evidence `clk_core` allocation — `0x110`; вместе с offsets `children=+0xb8`, `notifier_count=+0xd8`, class `+0xe0`, rate table/count `+0x100/+0x108` это даёт целевой layout при восьмибайтовом opaque slot и `DEBUG_FS=n`; defconfig скорректирован. Это расчёт layout и source reconstruction, не compiler/object proof. В `clk_calc_subtree` Image при отсутствующей частотной границе может протащить `-EINVAL` как signed VDD level в level-vote path; прямой level helper проверяет верхний предел, но не отрицательное значение, и затем адресует signed index. Reconstruction сохраняет этот наблюдаемый stock edge. Остались полный branch-by-branch comparison CCF, runtime-PM error behavior, провайдерские class/rate/voltage initializers и callers/modules; общий boot audit открыт. Документ: `early-boot/clk-core-vdd-layout-reconstruction-20261202.md`. No build/test/device/flash.

## Ограничения вывода и правило операций

> Уточнение порядка USB clock/PHY 2026-12-02: clock `u3phya_ref` в сохранённом live DT — это `clk26m` fixed-clock (phandle `0x38`). Точный штатный Image `time_init` (`0x1bad770`) вызывает `of_clk_init(NULL)` (`0x1bdadb0`) раньше `timer_probe`; KALLSYMS/таблица подтверждают `__of_table_fixed_clk` (`0x1cb5608`) с compatible `fixed-clock` и callback `of_fixed_clk_setup.cfi_jt` (VA `0xffffff800925e694`, Image offset `0x11de694`), тело — `0x1bdb030`. Raw listing `time_init` сохранён как `early-boot/time-init-stock-disassembly-20261202.s`. Поэтому поздний `of_fixed_clk_driver_init` уровня 6 сам по себе не означает, что T-PHY обязан получить `-EPROBE_DEFER`. MTU3 clock driver registrations идут на уровнях 3/3s до OF population, а T-PHY driver registration уровня 6 предшествует MTU3 уровня 6. Данные live DT не привязаны к точному FDT попытки #103; успешные provider probes/binds и runtime defer всё ещё не доказаны. Детали: `early-boot/usb-clock-phy-init-order-review-20261202.md`. Без сборок/операций с устройством.

> Уточнение MTU3 `vusb33` 2026-12-02: в live-DT capture нет `vusb33-supply`; в штатном Image inlined `mtu3_probe` вызывает `devm_regulator_get(dev,"vusb33")` по `0xffffff8008ca2d00` и `regulator_enable()` по `0xffffff8008ca2ee0` до clocks/PHY. Linux 4.19 regulator-core при populated DT разрешает отсутствующий normal supply в dummy regulator (предполагая физическое питание уже включённым); dummy initcall предшествует USB driver init. Сериал #103 прямо показывает `vusb33 not found, using dummy regulator` на 0.706 s, T-PHY сообщение на 0.712 s, успешный MTU3 probe на 0.738 s и последующее high-speed gadget configuration на 2.202 s. Эти сообщения находятся внутри `deferred_probe_initcall`; успешный отложенный проход подтверждён, но первоначальная причина/поставщик defer не записаны. Missing `vusb33` этим не объясняется: dummy lookup прошёл, probe продолжился. Физическое управление линией питания со стороны Linux не доказано. Досье с SHA артефактов: `early-boot/mtu3-vusb33-dummy-regulator-review-20261202.md`. Текущий исходник/бинарную идентичность не доказывает; сборок/операций не было.

> Уточнение PHY-provider противоречия #103 (2026-12-02): в 4.19.191 `mtk_tphy_probe` создаёт PHY из каждого прямого child T-PHY node и только после этого регистрирует provider на `dev->of_node`; generic lookup проверяет provider node и его прямых детей. Сохранённые live DT и #103 candidate DTB имеют именно эту топологию: USB2 PHY child непосредственно под `usb-phy0`, а MTU3 phandle указывает на него. Поэтому если T-PHY ранний `probe returned 1` означает успешную регистрацию на том же final FDT, обычный initcall ordering не объясняет первый defer MTU3. Точная идентичность FDT/артефакта #103 и errno первой ошибки отсутствуют; это ограничивает возможные объяснения, но root cause не найден. Подробная проверка: `early-boot/usb103-mtu3-phy-defer-attribution-20261202.md` (раздел “Cross-check constraint from the provider tree”). Без build/device operation.

> Продолжение ARM64 FDT scan (2026-12-02): по exact Image сверены `early_init_dt_scan_root`, `dt_mem_next_cell`, `early_init_dt_scan_memory`, `early_init_dt_scan_chosen`; сохранён новый raw listing `early-boot/early-init-dt-scan-callbacks-stock-disassembly-20261202.s`. Подтверждены root cell defaults 1/1 и остановка root scan, big-endian multi-cell conversion, приоритет `linux,usable-memory` перед `reg`, полные tuple iteration, hotplug handling, а также chosen depth/name/data guards, initrd-before-bootargs и bounded copy. Stock config подтверждает, что built-in `CONFIG_CMDLINE` применяется только когда bootloader/FDT command line пустой; `FORCE`/`EXTEND` не включены. Точный #103 FDT и фактические значения bootargs/memory остаются неизвестны. Детали: `early-boot/early-init-dt-scan-callbacks-review-20261202.md`. Без сборки и операций с устройством.

> Дополнение ARM64 initrd handoff (2026-12-02): отдельно разобран вызванный из `/chosen` `early_init_dt_check_for_initrd` (Image `0xffffff8009c82aec..0xffffff8009c82c54`, `CONFIG_BLK_DEV_INITRD=y`). Принимает start и end только если присутствуют оба свойства; складывает big-endian cell sequences как физические значения прямо в `initrd_start/end` и не включает generic `initrd_below_start_ok`. `arm64_memblock_init` затем проверяет физическую доступность, резервирует диапазон и лишь после этого переводит globals в kernel VA, как описано в source. Значения #103 и результат runtime accessibility branch неизвестны без его final FDT/map. Raw listing и ABI/ограничения: `early-boot/early-init-dt-initrd-check-stock-disassembly-20261202.s`, `early-boot/early-init-dt-initrd-check-review-20261202.md`. Без build/device operation.

> Продолжение ARM64 memory handoff (2026-12-02): по exact Image сверены `early_init_dt_scan_usablemem` и `fdt_enforce_memory_region`: callback принимает только depth-1 `chosen`, ищет `linux,usable-memory-range`, декодирует base/size по root cell counts, а caller запускает `memblock_cap_memory_range` только при ненулевом size до последующих arm64 memory-limit операций. Сохранённый #103 candidate FDT и отдельный stock live DT не содержат свойства; candidate SHA `356fddc0...f463272`, но он не доказан как точный flashed/final LK FDT #103. Поэтому путь source закрыт, runtime branch и диапазон #103 не атрибутированы. Raw listing/review: `early-boot/fdt-usable-memory-range-stock-disassembly-20261202.s`, `early-boot/fdt-usable-memory-range-review-20261202.md`. Без сборки/устройства.

> Generic FDT iterator closure (2026-12-02): exact Image `of_scan_flat_dt` (`0xffffff8009c81d64`) confirms callback ABI `(node_offset, basename, depth, data)`, preorder traversal via `fdt_next_node`, path extraction, propagation of nonzero callback result and termination of that pass. This confirms that early callbacks returning 1 stop only their own scan; subsequent caller-started scans still execute. Review/listing: `early-boot/of-scan-flat-dt-review-20261202.md`, `early-boot/of-scan-flat-dt-stock-disassembly-20261202.s`. Separately, read-only SHA-256 search across 173 archived `*.img` files (17,130,336,256 bytes) found no copy of flashed #103 image hash `ec21899ae9b148ab6a5f365d941ba94d8353db0f90f1f43354d12a419696e4bb`; exact image/DTB attribution cannot be recovered from those saved boot images. Other archives/unpacked components were not part of this hash scan. No device/build action.

> FDT token traversal continuation (2026-12-02): exact Image `fdt_next_node` (`0xffffff8009226684`) is matched to libfdt source: aligned node-offset validation, begin/end depth accounting, preorder next-node return, root-close depth `-1`, `FDT_END`/truncation mapping, and propagation of malformed-tag errors. This closes node-iterator semantics used by all early FDT callbacks, but not `fdt_next_tag` token bounds/string parsing or final #103 FDT validity. Review/raw listing: `early-boot/fdt-next-node-review-20261202.md`, `early-boot/fdt-next-node-stock-disassembly-20261202.s`. Static only.

> FDT tag parser continuation (2026-12-02): exact Image `fdt_next_tag` (`0xffffff800922646c`) matched to libfdt source for token byte-swap, initial `-FDT_ERR_TRUNCATED`/post-tag `-FDT_ERR_BADSTRUCTURE` states, node-name NUL scan, property length/value walk, legacy v<16 alignment, end/NOP tags, final aligned span validation, and return/error pairing. This closes the bounded parser helper behind the reviewed early node iterator; underlying `fdt_offset_ptr` internals and actual #103 FDT validity remain open. Review/raw listing: `early-boot/fdt-next-tag-review-20261202.md`, `early-boot/fdt-next-tag-stock-disassembly-20261202.s`. No build/device operation.

> FDT bounded pointer helper (2026-12-02): exact Image `fdt_offset_ptr` (`0xffffff80092263bc`) matched to libfdt source for overflow-safe `off_dt_struct + offset`, totalsize and `len` bounds, version-17+ structure-size limit, and successful pointer formation. This closes the directly used boundary helper beneath `fdt_next_tag`; exact #103 header/structure validity and `fdt_check_header` full semantics remain outside this slice. Review/raw listing: `early-boot/fdt-offset-ptr-review-20261202.md`, `early-boot/fdt-offset-ptr-stock-disassembly-20261202.s`. Static only.

- Успешная загрузка #103/104 показывает наблюдавшийся runtime результата, но не оригинальный исходный код; декомпиляция, KALLSYMS, точный DT и runtime log должны взаимно сверяться.
- Xiaomi MT6877 source — структурный/API ориентир. Это другое устройство/BSP; его отличающиеся имена, поля, call order или Kconfig не являются доказательством поведения BL8000.
- `diagnostics/android-stock-boot-20261130/` — атрибутируемые Android stock-kernel logs; captures с именами #110–#124 — отдельные boot attempts, не собирать их в одну временную шкалу.
- До снятия всех пунктов чеклиста: только read-only анализ бинарей/исходников/логов и документированная реконструкция. Не выполнять build, flash или reboot для проверки.

> Memblock allocation search 2026-12-02: exact Image `memblock_find_in_range_node` (`0xffffff80083e3054`, args `x0=size`, `x1=align`, `x2=start`, `x3=end`, `w4=nid`, `w5=flags`) reviewed against `mm/memblock.c`. Confirmed accessible-limit normalization, page-zero exclusion, top-down/bottom-up iterator selection, clipped free intervals, alignment/fit checks and zero failure return. This helps explain how FDT/CMA/kernel allocations choose free ranges, but exact #103 ranges still depend on the unrecovered final LK-edited FDT/cmdline. Internal local helper names not inferred beyond retained evidence. Listing/review: `early-boot/memblock-find-in-range-node-stock-disassembly-20261202.s`, `memblock-find-in-range-node-review-20261202.md`. No build/device operation.

> Superseding FDT header check (2026-12-02): exact Image `fdt_check_header` (`0xffffff8009226264..0xffffff80092263bc`) proved the active reconstructed `scripts/dtc/libfdt/fdt.c` was too permissive: it accepted sequential-write magic and omitted header/structure/strings bounds. Restored the Image-matching header-size and overflow-safe block-bound checks, strict magic/version compatibility, and `TRUNCATED` error paths using the matching BL8000 donor implementation; exact bounded listing/review: `early-boot/fdt-check-header-stock-disassembly-20261202.s`, `fdt-check-header-review-20261202.md`. This supersedes the prior statement above that `fdt_check_header` remained unaudited. Static source edit only; no build/test/device/flash.

> FDT acceptance-to-scan wrapper (2026-12-02): exact Image `early_init_dt_scan` (`0xffffff8009c82cf4..0xffffff8009c82d1c`) confirms `early_init_dt_verify` false returns immediately; true calls `early_init_dt_scan_nodes` and returns true. Active `drivers/of/fdt.c` matches. Together with the already reviewed ordered `/chosen`→root→memory scans, this closes the wrapper transition, not exact #103 FDT validity/results. Listing/review: `early-boot/early-init-dt-scan-stock-disassembly-20261202.s`, `early-init-dt-scan-review-20261202.md`. Static only.

> OF tree construction continuation (2026-12-02): exact Image `unflatten_device_tree` (`0xffffff8009c82d1c..0xffffff8009c82d64`) passes `(initial_boot_params, NULL, &of_root, early_init_dt_alloc_memory_arch, false)` to exact `__unflatten_device_tree` (`0xffffff8008e766e4`), then calls exact KALLSYMS `of_alias_scan` at `0xffffff8008e71ab0` with the same allocator and returns. This matches active source order. `CONFIG_OF_UNITTEST` is disabled, matching the absent emitted unittest call. Exact alias symbol mapping is retained in `early-boot/unflatten-kallsyms-20261202.txt`; caller listing/review: `early-boot/unflatten-device-tree-stock-disassembly-20261202.s`, `unflatten-device-tree-review-20261202.md`. The alias-scan body, exact #103 aliases and later device population remain open. Static only.

> OF tree construction internals (2026-12-02): Ghidra 12.1.4 analyzed exact raw Image SHA `d3e99b...059c35` at `__unflatten_device_tree` `0xffffff8008e766e4` (Evidence `ev_60312ade889780a96b814a72e0601fd8743505e087cfdc8172f61f6f2fb8fd46`). Two-pass node walk, header rejection, negative size/allocation failure returns, 4-byte size rounding, `aligned_size+4` allocation at `__alignof__(device_node)=8`, zeroing, `0xdeadbeef` overrun marker, second population pass, warning and optional `OF_DETACHED` flag all match active `drivers/of/fdt.c`. Decompiler output retained separately and marked non-source: `early-boot/__unflatten-device-tree-stock-pseudocode-20261202.c`; review: `early-boot/__unflatten-device-tree-review-20261202.md`. `unflatten_dt_nodes` body and exact #103 tree remain open. No build/device operation.

> OF node walker closure (2026-12-02): exact Image KALLSYMS names `unflatten_dt_nodes` (`0xffffff8008e769b4`), `reverse_nodes` (`0xffffff8008e76d40`) and `populate_properties` (`0xffffff8008e76da4`) are now recovered from the Image's 168,096-symbol table. Ghidra evidence `ev_da079f5d0fec1dd8c9d7609cc48694b5d5db0f4143cc433e62bf4f780ac78261` and bounded raw listing confirm depth stack (64), FDT traversal, per-node allocator/population, root out-parameter, iterator-error handling and child reversal. `CONFIG_OF_KOBJ=y` compiles out the availability filter. The apparent depth guard discrepancy is resolved by the post-`brk` branch implementing the source `continue`. Active source matches. See `early-boot/unflatten-dt-nodes-stock-pseudocode-20261202.c`, `unflatten-dt-nodes-stock-disassembly-20261202.s`, `unflatten-dt-nodes-review-20261202.md`, and `early-boot/unflatten-kallsyms-20261202.txt`.

> OF property population closure (2026-12-02): exact Image `populate_properties` (`0xffffff8008e76da4..0xffffff8008e77028`) reconciled against the raw listing and KALLSYMS-resolved FDT helpers. Verified valid/missing-value warning paths, property loop, dry-run cursor accounting, `phandle`/`linux,phandle` first-value rule, unconditional `ibm,phandle`, linked-list fields, synthetic `name` property extraction/copy/NUL and dynamic-debug call. Active reconstruction and BL8000 donor function slices are identical (2,271 bytes, SHA `9a619d857d01380a17f3266ebc33e12a86e88f90551a1688a7a5e21411a4a9a2`) and agree with Image; no change needed. Review/listing: `early-boot/populate-properties-review-20261202.md`, `populate-properties-stock-disassembly-20261202.s`. Exact #103 properties remain unknown. Static only.

> OF alias construction closure (2026-12-02): exact Image `of_alias_scan` (`0xffffff8008e71ab0..0xffffff8008e71d5c`) reconciled with active `drivers/of/base.c` and the raw listing. Confirmed `/aliases`, `/chosen`→`/chosen@0`, `stdout-path`→`linux,stdout-path`, property exclusions, path resolution, decimal suffix/stem parsing, allocator ABI/size/alignment, `alias_prop` offsets (`link=+0`, alias `+0x10`, node `+0x18`, id `+0x20`, stem `+0x24`), list insertion and dynamic debug. Exact helper targets were mapped through the 168,096-entry factory KALLSYMS; `of_alias_add` is inlined. Legacy PPC stdout alias fallback is absent in Image and stock config. Active and BL8000 donor `of_alias_scan` slices are identical (1,607 bytes, SHA `ae1bebd69ac90d29c2269bbfb4b75a50b3d3d7886949f8531a1cfad107b4d784`); no correction needed. Details/listing: `early-boot/of-alias-scan-review-20261202.md`, `of-alias-scan-stock-disassembly-20261202.s`. Exact #103 FDT contents and later device binding remain open. Static only.

> OF platform population initcall audit (2026-12-02): exact Image callback `of_platform_default_populate_init` (`0xffffff8009c81bb4`) and level-3s descriptor (`0x01cb8388`) reviewed against `drivers/of/platform.c`. Image order: supplier-sync pause; inline populated-tree check; reserved-memory compatible matches/device creation; `/firmware` population; fw_devlink pause → default population → resume; return zero while ignoring per-population errors. Audit found four missing active-source pieces despite earlier donor-based source-presence notes: the supplier pause, fw_devlink bracket, and `of_platform_sync_state_init` late sync callback were absent in active `platform.c`. Restored them; active initcall slice is now byte-identical to BL8000 donor (927 bytes, SHA `e169da8aa1be3ecad51943fcd9deb5e417c175c154e57f87a7b9ef6cada2567d`). Details: `early-boot/of-platform-default-populate-review-20261202.md`, raw listing `of-platform-default-populate-init-stock-disassembly-20261201.s`; initcall descriptor inventory `initcall-descriptor-callbacks-20261201.md`. This closes only the wrapper and source gap; exact #103 DT nodes and downstream bind/probe outcomes remain open. No build/test/device/flash.

> Correction to OF population restoration status (2026-12-02): the previous entry's “restored them” means only that the exact Image-confirmed call sites and late initcall were added to active `drivers/of/platform.c`. Follow-up source inventory shows active `drivers/base/core.c` and headers still lack their implementations/declarations, sync-state fields, and fw_devlink dependency graph logic. The current platform slice is donor-identical, but the active source tree is not yet self-contained/build-ready for this path. This uncovered cross-file reconstruction gap remains open; no build was run. See `early-boot/of-platform-default-populate-review-20261202.md`.

> Superseding sync-state/fw_devlink source restoration (2026-12-02): after revalidating the active #103 reconstruction, restored Android KABI/device-link/fwnode fields and declarations in `include/linux/device.h` and `include/linux/fwnode.h`; active `drivers/base/core.c` is now byte-identical to BL8000 donor (107,630 bytes, SHA `5c56f7bdcb7edf9f8dd16291778a87045a40d5dfd1c04c2b5a3eae3c1e5d2de4`) and includes the previously audited sync-only link, supplier wait, pause/resume, fw_devlink link-device and device-add paths. Active `drivers/of/property.c` is byte-identical to donor after adding the Image-reviewed OF supplier parser and `.add_links` callback. Restored `clk_sync_state` plus boot-enabled clock hold/release gates and `regulator_sync_state`/proxy-consumer interface based on recorded factory symbol/call evidence; bounded raw listings now exist for `clk_sync_state` (`0x63139c..0x6314e8`), its recursive worker (`0x6314e8..0x63155c`), and regulator callback (`0x674fc4..0x674ff0`). Factory worker accesses `clk_core.dev` at `+0x20` and `need_sync` at `+0x7a`; active field ordering was adjusted to match these observed offsets. This repairs the source-presence regression caused by returning to the #103 baseline, but `clk_core` complete-layout/source parity, clock and regulator transitive callback/caller parity, and the broader boot audit remain open. No compile/test/device/flash.

> Clock/regulator sync-state bounded review (2026-12-02): raw Image listings now resolve `clk_sync_state` traversal and worker field offsets (`clk_core.dev=+0x20`, `need_sync=+0x7a`), including root/orphan walks and `clk_core_disable_unprepare`; active callback/hold helper match the BL8000 donor. `regulator_sync_state` calls exact `class_for_each_device` with CFI callback `regulator_sync_supply`; active callback/helper, `proxy_consumer` struct/interface and config-disabled inline stubs were restored. Review/listings: `early-boot/clock-regulator-sync-state-review-20261202.md`, `clk-sync-state-stock-disassembly-20261202.s`, `clk-unprepare-disable-dev-subtree-stock-disassembly-20261202.s`, `regulator-sync-state-stock-disassembly-20261202.s`. Does not close the rest of Common Clock/regulator source parity, callback installation/actual provider selection, or #103 runtime tree. Static only.
# 2026-12-02 continuation: OF platform population

Reviewed the exact Image functions `of_platform_device_create_pdata`,
`of_platform_bus_create`, and `of_platform_populate`; see
`early-boot/of-platform-population-source-review-20261202.md` and their raw
disassemblies. Restored three confirmed Image behaviors in active
`sources/linux-4.19.191-kernel6/drivers/of/platform.c`: reserved-memory index 0
initialization before device registration; supplier sync-state pause/resume
around top-level population; and top-level population's ignored recursive
return values followed by unconditional success for an existing root. The
recursive helper itself still handles and propagates failures within its own
subtree. No build, test, device access, or flashing was done.

This closes only this bounded OF population slice. Full boot audit remains
open; continue with the next unresolved early-boot path and record each
function's Image VA, arguments, calls, data/structure observations, and source
confidence.

# 2026-12-02 continuation: OF bus probe wrapper

Exact Image `of_platform_bus_probe` (`0xffffff8008e72ca4`) is reviewed in
`early-boot/of-platform-bus-probe-review-20261202.md`, with raw instructions in
`early-boot/of-platform-bus-probe-stock-disassembly-20261202.s`. The wrapper
returns `-EINVAL` only when root resolution fails; on a valid tree it ignores
`of_platform_bus_create` errors for a matched root or matching direct children,
continues the child walk, drops the root reference, and returns zero. Active
`drivers/of/platform.c` was corrected to match. Recursive child error handling
remains local to `of_platform_bus_create`. This says nothing about #103 runtime
match-table results. No build/test/device/flash.

# 2026-12-02 continuation: OF device registration wrapper

Exact `of_device_add` (`0xffffff8008e720cc..0xffffff8008e7210c`) is reviewed in
`early-boot/of-device-add-review-20261202.md`; raw instructions are saved in
`early-boot/of-device-add-stock-disassembly-20261202.s`. The wrapper asserts a
non-null OF node, derives name and NUMA node, sets platform ID to `-1`, then
returns `device_add()`'s result. Active `drivers/of/device.c` matches this
bounded path. Generic `device_add` and subsequent driver binding were audited
separately; exact #103 tree/runtime branch remains unknown. No build/test/device/flash.

# 2026-12-02 continuation: OF DMA configuration

Reviewed exact `of_dma_configure` (`0xffffff8008e7210c..0xffffff8008e72398`)
against `drivers/of/device.c`; see `early-boot/of-dma-configure-review-20261202.md`
and `of-dma-configure-stock-disassembly-20261202.s`. The Image's range parsing,
`force_dma` fallback/error behavior, odd/zero size handling, mask derivation,
coherency check, IOMMU defer propagation, and `arch_setup_dma_ops` ordering
match active source. No source change needed. The exact #103 `dma-ranges`, mask,
IOMMU provider, and caller's `force_dma` value remain unproven. Static only;
no build/test/device/flash.

# 2026-12-02 continuation: MTU3 request structure ABI

Exact `mtu3_gadget_queue` uses `request.status` at `+0x50`, the containing
`mtu3_request.list` at `+0x60`, `mep` at `+0x70`, and `mtu` at `+0x78`.
Therefore the stock `usb_request` is `0x60` bytes. The active header lacked
BL8000's trailing `udc_priv` word and produced `0x58`; restored the field after
`actual`, which also aligns the embedded MTU3 members to the Image offsets.
Evidence and field map: `early-boot/usb-request-mtu3-layout-review-20261202.md`.
Static source correction only; no build/test/device/flash.

# 2026-12-02 continuation: USB endpoint/GSI ABI

The stock MTU3 setup loop steps endpoint records by `0xd8`; the bounded `usb_func_ep_queue` listing loads a byte at endpoint argument `+0x35` on its debug path. That byte is not yet proven to be `usb_ep.address`. The four endpoint-tail fields in the candidate yield `sizeof(usb_ep)==0x50` and the observed `mtu3_ep` stride `0xd8`; the exact Image member mapping still needs review. Exact `usb_gsi_ep_op` disassembly loads
`usb_ep_ops.gsi_ep_op` at `+0x58`, CFI-checks and dispatches `(ep, request,
operation)`, or returns `-EOPNOTSUPP`. Restored the callback slot, GSI types,
and wrapper in active source. The Image also has `usb_func_ep_queue`; its
debug-path member mapping and exact GSI request field offsets remain open.
Details/listings: `early-boot/usb-endpoint-gsi-abi-review-20261202.md` and
`usb-gsi-ep-op-stock-disassembly-20261202.s`. No build/test/device/flash.

# 2026-12-02 continuation: composite function wakeup/queue path

Exact Image `usb_func_wakeup` and `usb_func_ep_queue` bodies are now listed
and compared against the restored BL8000 candidate paths. Image offsets prove
`usb_function.intf_id=+0x08`, `config=+0x38`, and suspend state at `+0xb8`;
restored those missing fields and both exported functions in active
`composite.h`/`composite.c`. Function suspend returns `-ENOTSUPP` (`-524`),
distinct from `-EOPNOTSUPP`. The exact `composite_setup` path invokes
`func_suspend` without writing the common state bits; a BL8000 source census
finds no C assignments to the three flags. An out-of-tree or otherwise
unlocated Image writer is still possible. Remaining work includes full
callback/CFI parity and resolving the endpoint byte access at `ep+0x35`.
Review/listings:
`early-boot/composite-function-wakeup-queue-review-20261202.md` and its two
adjacent `usb-func-*-stock-disassembly-20261202.s` files, plus
`early-boot/composite-setup-stock-disassembly-20261202.s`. Static only.

## Analysis tooling note (2026-12-02)

An optional REA/Ghidra import of the exact Image was attempted with the verified
SHA and raw Image load base `0xffffff8008080000`; the MCP client returned
`timed out awaiting tools/call after 450s` for both import and a subsequent
function query. `binary_session` then reported the target open with
`cleanup_pending=false`, but no REA Evidence was returned. Do not interpret this
as Ghidra analysis completion or repeat the same broad import. Function
findings in this continuation use the exact saved Image raw AArch64 listings,
KALLSYMS decoded directly from that Image, and active-source comparison.

# 2026-12-02 continuation: OF device allocation ABI correction

Exact Image `of_device_alloc` (`0xffffff8008e728b0..0xffffff8008e72a84`)
allocates each `struct resource` at a `0x60` stride (the checked multiply in
the emitted code is `count * 96`). The active #103 header had only the base
64-byte fields and omitted four Android KABI `u64` reserve slots. Restored the
four reserves plus `<linux/android_kabi.h>` in
`sources/linux-4.19.191-kernel6/include/linux/ioport.h`, giving the Image-sized
96-byte structure while preserving existing field offsets. The companion
bus-ID helper matches source. `of_irq_to_resource_table`
(`0xffffff8008e795e4..0xffffff8008e79654`) independently advances each IRQ
resource by `0x60`, corroborating the same layout; its raw listing is saved.
Full ABI verification/build remains intentionally
pending; no test/build/device/flash. Evidence:
`early-boot/of-device-allocation-review-20261202.md` and the two
`of-device-*-stock-disassembly-20261202.s` listings.

# 2026-12-02 continuation: MTU3 IRQ acquisition chain

Exact Image `ssusb_gadget_init` calls `platform_get_irq(pdev, 0)` at
`0xffffff8008ca6820`; a negative result exits before MAC mapping/controller
initialization. Reviewed the exact wrappers `platform_get_irq`
(`0xffffff8008888d7c..0xffffff8008888e60`) and `of_irq_get`
(`0xffffff8008e793d4..0xffffff8008e7948c`) in
`early-boot/platform-of-irq-resolution-review-20261202.md` and saved both raw
listings. Image prefers OF IRQ mapping, returns `-EPROBE_DEFER` directly,
otherwise falls back to the platform resource array using the verified
`0x60` stride and applies any IRQ trigger bits. `of_irq_get` uses wired then
any-domain fwspec lookup before `irq_create_of_mapping`. Active source matches;
exact #103 FDT specifier/domain/IRQ and the fallback branch remain unknown.
No build/test/device/flash.

# 2026-12-02 continuation: OF interrupt-tree parser

Reviewed exact Image `of_irq_parse_one` (`0xffffff8008e783f0..0xffffff8008e78600`),
`of_irq_find_parent` (`0xffffff8008e78600..0xffffff8008e786bc`), and
`of_irq_parse_raw` (`0xffffff8008e786bc..0xffffff8008e78e38`). The raw listings
are saved in `early-boot/of-irq-{parse-one,find-parent,parse-raw}-stock-disassembly-20261202.s`;
control flow is documented in `early-boot/of-irq-tree-walk-review-20261202.md`.
The Image follows `interrupts-extended` or `interrupt-parent`/`interrupts`,
walks `interrupt-map` with masks and endian conversion, checks specifier bounds,
and stops at an interrupt-controller. Active `drivers/of/irq.c` matches this
reviewed path; no patch was identified. Exact #103 properties/map/domain remain
unknown. No build/test/device/flash.

# 2026-12-02 continuation: USB gadget/workqueue ABI offsets

Rechecked the active headers against the Image offsets in
`mtu3_gadget_setup` and generic UDC dispatch. Stock `g.ops` is at
`mtu+0xd8` while `g` begins at `mtu+0xa0`, so `usb_gadget.ops` is at `g+0x38`;
the stock ops object and UDC bind code independently show the NULL slot at
`+0x10` and callbacks at `+0x18/+0x48/+0x50/+0x58`. The active header on disk
was missing the previously claimed ops placeholder and `work_struct` size
reserves. Added the `func_wakeup` pointer at `ops+0x10` (its exact name and
prototype are now proven by `usb_gadget_func_wakeup` disassembly), and two
Android KABI reserve slots at the end of `work_struct`. Further Image offsets place
`mtu3.gadget_driver` at `+0x508` and prove a `0x468`-byte embedded gadget;
restored `usb_gadget.remote_wakeup` and its four trailing KABI reserves to
match that next-member boundary. `device` already had the eight stock
reserves. See `early-boot/usb-gadget-workqueue-abi-review-20261202.md`.
The local offsets now reconcile, though compiler layout/full USB call-path
parity are not claimed. Static only; no build/test/device/flash.

# 2026-12-02 continuation: IRQ domain flexible-array ABI

Exact Image `__irq_domain_add` (`0xffffff80082b5010`) computes allocation
size as `count * 4 + 0xb0`, directly fixing the `linear_revmap[]` base at
`0xb0`. Active upstream layout had a `0x90` base; restored four Android KABI
reserve slots in `include/linux/irqdomain.h`, matching the exact Image size,
and restored donor enum token `DOMAIN_BUS_WAKEUP`. See
`early-boot/irq-domain-abi-review-20261202.md` and its bounded raw listing.
This does not close complete IRQ domain implementation/callers or the #103
interrupt-controller DT/runtime mapping. Static only; no
build/test/device/flash.

The same follow-up checked `ssusb_otg_switch_exit` (`0xc2d4f0..0xc2d540`):
stock cancels ID work, cancels VBUS work, then unconditionally unregisters the
role-switch pointer. Primary source now follows this exact order and does not
call the unobserved debugfs-removal path there. Static only.

# 2026-12-02 continuation: MTU3 wakeup-property parser

Exact Image `ssusb_wakeup_of_property_parse` (`0xffffff8008ca4f20..0xffffff8008ca4ff4`)
was compared with the active #103 `mtu3_host.c`. It reads optional
`wakeup-source`, and only when present parses two fixed arguments from
`mediatek,syscon-wakeup`; observed `ssusb_mtk` offsets are `uwk_en=+0x14a`,
`uwk=+0x150`, `uwk_reg_base=+0x158`, and `uwk_vers=+0x15c`. The parser drops
the phandle node after `syscon_node_to_regmap` and propagates parse/regmap
errors. Active source matches the bounded flow. Exact #103 property/phandle
values and provider readiness remain unproven. See
`early-boot/ssusb-wakeup-property-source-review-20261202.md` and its raw
listing. Static only; no build/test/device/flash.

# 2026-12-02 continuation: migrate the audited MTU3 role-switch path to the primary source tree

Rechecking the primary `sources/linux-4.19.191-kernel6` tree found a critical
source gap: its `ssusb_otg_switch_init()` did not register `usb-role-switch`,
even though the captured factory DT selects `usb-role-switch` and omits
`enable-manual-drd`. It therefore could not perform the exact Image's initial
`USB_ROLE_NONE` callback or later role transitions. Migrated the already
Image-reviewed MTU3 reconstruction slice from the temporary
`linux-4.19.191-stock-reconstruction` copy into the primary tree: `mtu3_dr.c`,
`mtu3_plat.c`, `mtu3_core.c`, `mtu3_gadget.c`, `mtu3_host.c`, and `mtu3.h`.
At migration time their SHA-256 values matched exactly; `mtu3_host.c` was then
extended with the separately Image-proven V1.1 wakeup branch. Also migrated
`mtu3_trace.c/.h` and the trace Makefile wiring required by those files, and
added the directly referenced MAC register offsets to `mtu3_hw_regs.h`.

This restores the stock role-switch registration/state machine, initial NONE
transition, USB role enable/disable helpers, gadget request drain, MTU3
register/start paths, and the V1.1 wakeup branch in the primary reconstruction
line. A follow-up comparison caught and fixed the migrated callback's
operation-mode enum error: Image's NORMAL value is 1, while `USB_DR_MODE_OTG`
is 3, so that enum is now modeled separately. The follow-up expanded the
`ssusb_otg_switch_init` listing through its actual next KALLSYMS boundary at
`0xc2d430` (the prior listing ended early at `0xc2d3b4`): Image checks
`manual_drd_enabled` before `role_sw_used`, and manual mode returns without
role/extcon setup. Corrected the primary source branch priority accordingly;
the captured factory DT still selects role-switch. The role-switch review remains a bounded static reconstruction, not a
complete instruction-level proof of every helper or runtime outcome. The
primary source has not been built; no tests, device access, or flashing were
performed. Continue auditing dependencies and exact source parity before any
build or flash.

# 2026-12-02 continuation: MTU3 wakeup V1.1 register branch

Exact Image `ssusb_wakeup_set` (`0xffffff8008ca4ff4..0xffffff8008ca5084`)
has three accepted wakeup versions: 1, 2, and 101. The active #103
`mtu3_host.c` implemented only 1 and 2, although the BL8000 donor contains the
vendor V1.1 branch. Restored version 101 with the Image-confirmed
`uwk_reg_base`, mask `0xf0001040`, and enabled value `0x80000040` (PERI_WK_CTRL0
layout). Versions 1 and 2 also match their emitted register/mask/value
constants. Exact #103 `mediatek,syscon-wakeup` version and runtime update remain
unknown. See `early-boot/ssusb-wakeup-set-source-review-20261202.md` and raw
listing. This source restoration is statically evidenced; no build/test/device/flash.

# 2026-12-02 continuation: migrate inherited watchdog service into primary source

The primary `kernel6` tree had a conflicting watchdog probe that stopped the
LK-inherited watchdog, lacked the Image's DFD setup, and omitted watchdog-core
opaque padding needed for the factory `wd_data`/work offsets. Migrated the
reviewed MTK driver and watchdog-device core source from the temporary
reconstruction copy, plus its two required reset-binding headers. The driver
now follows the Image handoff path; `watchdog_dev.c` restores the `wdd=+0x440`
and work `+0x4c0` layout. `watchdog_core.c` was already identical. This remains
static; #103 had watchdog disabled, and no build/test/device/flash was done.
Details: `early-boot/watchdog-handoff-primary-tree-migration-20261202.md`.

# 2026-12-02 continuation: OTG init CFG and extcon error edges

Extended the exact `ssusb_otg_switch_init` listing through its next KALLSYMS
boundary `0xc2d430`; the previous saved listing stopped at `0xc2d3b4`. The full
CFG confirms `manual_drd_enabled` is checked before `role_sw_used`, and manual
mode returns through the success epilogue without entering role-switch or
extcon setup. The primary source now follows that priority (factory-DT route
remains role-switch). The extcon path also returns immediately on either
`devm_extcon_register_notifier` error (`EXTCON_USB` or `EXTCON_USB_HOST`);
previous source only logged and continued, so both failure edges were fixed.
Evidence: `early-boot/ssusb-otg-switch-init.s` and
`early-boot/ssusb-role-switch-state-machine-20261201.md`. Static only; no
build/test/device/flash.

# 2026-12-02 continuation: migrate the reviewed QMU reconstruction into the primary tree

Revalidation found that the QMU reviews were based on
`linux-4.19.191-stock-reconstruction`, while the primary `kernel6` source still
contained the older donor implementation. The stale primary `mtu3_qmu.c`
calculated/wrote GPD checksums in ordinary TX/RX descriptor preparation and
again in the TX ZLP bypass path. Exact Image listings show a zero checksum
byte for ordinary descriptors and a combined BPS/HWO flag update for ZLP
without a checksum store. Migrated the reviewed QMU source into the primary
tree; SHA-256 now matches the reviewed candidate at
`18c08f0fee1779161dcf961f4b5d3d3e27d3bb2c8f6a89f933817fce75179eb5`.
The primary file now includes the reviewed `smp_mb()` publication ordering
and QMU tracepoints already wired with the MTU3 migration. Details and
remaining limits: `early-boot/mtu3-qmu-primary-tree-migration-20261202.md`.
This closes the QMU source-migration gap only; full register-helper/CFI,
compiler, controller dependency, and #103 runtime parity remain open. No
build, test, device operation, or flash was performed.

# 2026-12-02 continuation: clock parent-selection `CLK_IS_MEASURE` branch

Compared the complete exact Image function `clk_core_set_parent_nolock`
(`0xffffff80086b2920..0xffffff80086b2f5c`) with active `drivers/clk/clk.c`.
The same-parent branch checks byte `core+0x72`, flags bit 16: ordinary clocks
return immediately, but `CLK_IS_MEASURE` clocks continue through parent-index
resolution and the normal set-parent/rate-notifier path. Active kernel6 lacked
the vendor flag and unconditionally returned for every same-parent request.
Restored `CLK_IS_MEASURE = BIT(16)` in `include/linux/clk-provider.h` and the
Image-matching early-return condition in `clk_core_set_parent_nolock`. The
rest of the reviewed parent validation, rate protection, runtime-PM, notifier,
callback/topology and recalc ordering matches the bounded Image CFG. Details,
addresses, fields, and error behavior are in
`early-boot/clk-core-set-parent-nolock-review-20261202.md`; raw Image listing:
`clk-core-set-parent-nolock-stock-disassembly-20261202.s`. Whether a BL8000
clock sets this flag during early boot or #103 remains unknown; this does not
close the full CCF. No build, test, device operation, or flash was performed.

# 2026-12-02 continuation: clock parent migration setup

Reviewed exact Image `__clk_set_parent_before`
(`0xffffff80086b9b3c..0xffffff80086b9df4`) against active `drivers/clk/clk.c`.
The path conditionally prepares both parents for `CLK_OPS_PARENT_ENABLE`,
migrates `prepare_count` state, then updates the child/orphan lists under the
enable lock and returns the old parent. Direct fields confirmed include
`parent=+0x28`, `prepare_count=+0x80`, `new_child=+0x68`, `orphan=+0x78`,
`children=+0xb8`, and `child_node=+0xc0`; calls to
`clk_core_prepare_enable`, `clk_core_enable`, and
`clk_core_update_orphan_status` are resolved in
`early-boot/clk-set-parent-before-review-20261202.md`. No mismatch found in
this bounded helper. Sibling teardown, provider callbacks, full CCF parity,
and #103 runtime clock graph remain open. No build, test, device operation, or
flash was performed.

# 2026-12-02 continuation: clock parent migration teardown and rollback balance

Reviewed exact Image `__clk_set_parent_after`
(`0xffffff80086b9df4..0xffffff80086b9f30`) against the active CCF source.
For a prepared clock it disables the core under the enable lock and releases
the old parent's prepare/enable reference; if `CLK_OPS_PARENT_ENABLE` is set,
it then releases the callback parent's and old parent's temporary references.
The surrounding caller reverses `(parent, old_parent)` on hardware callback
failure after restoring topology. Source ordering and arguments match. Details
and listing: `early-boot/clk-set-parent-after-review-20261202.md` and
`clk-set-parent-after-stock-disassembly-20261202.s`. Full provider/runtime
path and #103 attribution remain open. No build, test, device operation, or
flash was performed.

# 2026-12-02 continuation: speculative clock-rate notification path

Reviewed the exact Image `__clk_speculate_rates` (`0xffffff80086b9f84..0xffffff80086ba194`), arguments `(clk_core *core, unsigned long parent_rate)`, temporary rate calculation, runtime-PM/recalc callback path, notifier traversal, STOP handling, and recursive child walk. Field evidence confirms `rpm_enabled=+0x79`, `notifier_count=+0xd8`, `children=+0xb8`, `child_node=+0xc0`; the notifier callee resolves to `srcu_notifier_call_chain` and the list to `clk_notifier_list`. Image `clk_register` shows `core->dev` is stored whenever a device is supplied, while `rpm_enabled` independently reflects `pm_runtime_enabled(dev)`. Corrected active `clk_register` and runtime-PM get/put helpers accordingly. Raw listing, KALLSYMS lookup, and analysis: `early-boot/clk-speculate-rates-stock-disassembly-20261202.s`, `clk-register-rpm-enabled-stock-disassembly-20261202.s`, `clk-speculate-rates-kallsyms-20261202.txt`, and `clk-speculate-rates-review-20261202.md`. No build, test, device operation, or flash.

# 2026-12-02 continuation: speculative duty-cycle refresh helper

Reviewed exact Image `clk_core_update_duty_cycle_nolock` (`0xffffff80086ba194..0xffffff80086ba244`) against active source. Confirmed `get_duty_cycle` callback ABI `(core->hw, &core->duty)`, result validation (`den!=0`, `num<=den`), `-EINVAL` and default 1/2 reset, provider-error preservation, and recursive inheritance under `CLK_DUTY_CYCLE_PARENT` (bit 13). Bounded source flow matches; no change made. Raw/KALLSYMS/review: `early-boot/clk-update-duty-cycle-stock-disassembly-20261202.s`, `clk-update-duty-cycle-kallsyms-20261202.txt`, `clk-update-duty-cycle-review-20261202.md`. No build, test, device operation, or flash.

# 2026-12-02 continuation: `clk_calc_subtree` stock-only parent/cache branch

Compared exact Image `clk_calc_subtree` (`0xffffff80086b96e4..0xffffff80086b9b3c`) with active `clk.c`. The normal pending-rate/new-parent/new-child updates and child recursion are identifiable, but Image includes a substantially larger precondition path: runtime-PM-wrapped `is_prepared`, a counter check, a rate-rounded pointer-table loop, and error unwind. Candidate offsets (`core+0xe0`, `+0x100`, `+0xec`, `+0x108`, referenced object `+0x1f4`) remain deliberately unnamed pending type attribution. Active source lacks this path, so CCF parity is open and no speculative source edit was made. Ghidra's per-function request exceeded the 450 s client timeout; no unchanged retry. Details/raw listing: `early-boot/clk-calc-subtree-review-20261202.md` and `clk-calc-subtree-stock-disassembly-20261202.s`. No build/device action.

Follow-up resolves most of this branch as stock clock VDD voting: exact `clk_vote_rate_vdd` uses `core+0xe0`, rate vector `+0x100`, count `+0x108`; `clk_register` copies these from vendor-extended init data `+0x28/+0x30/+0x38`. The helper chooses a rounded rate ceiling, increments a class level refcount under mutex, calls `clk_update_vdd`, and rolls back on failure. Further Image flow identifies `core+0xec` as the currently applied VDD level and `core+0xf0` as the node for global `clk_rate_change_list`; active source currently has neither. The `is_prepared`/prepare-count gates still need attribution; full VDD data structures and `clk_update_vdd` remain open. See `early-boot/clk-vote-rate-vdd-review-20261202.md` and the expanded `clk-calc-subtree-review-20261202.md`.

`clk_unvote_rate_vdd` and `clk_unvote_vdd_level` were then bounded: they repeat rate-level selection, validate an existing nonzero vote, decrement under the same class mutex, update VDD, and restore the refcount on update failure. Exact BUG/rollback behavior and raw listings are called out in `early-boot/clk-vote-rate-vdd-review-20261202.md`, `clk-unvote-rate-vdd-stock-disassembly-20261202.s`, and `clk-unvote-vdd-level-stock-disassembly-20261202.s`. Regulator-programming details in `clk_update_vdd` remain open.

# 2026-12-02 continuation: clock sync-state disable/unprepare callee

Bounded the direct callee `clk_core_disable_unprepare` from the clock
`sync_state` worker using exact Image KALLSYMS and raw instructions. Its ABI is
`x0=struct clk_core *`; it performs the recursive enable-spinlock protocol,
calls `clk_core_disable`, then performs the prepare-mutex recursive protocol
and calls `clk_core_unprepare`. The exact helper targets, owner/refcount trap
paths, argument flow, and active `clk.c` wrapper match are recorded in
`early-boot/clk-core-disable-unprepare-review-20261202.md` with the raw listing
`clk-core-disable-unprepare-stock-disassembly-20261202.s`. This closes that
callee boundary only; complete `clk_core` layout, provider callback wiring,
and #103 runtime selection remain open. No build, test, device operation, or
flash was performed.

# 2026-12-02 continuation: extend direct `clk_core` ABI map

Reviewed exact Image `__clk_core_update_orphan_hold_state`
(`0xffffff80086ba244..0xffffff80086ba30c`). Its ABI, recursive caller,
provider callback-presence checks, `clk_core_prepare_enable` target, branch
conditions and direct object offsets are recorded in
`early-boot/clk-core-orphan-hold-state-review-20261202.md`; raw instructions
are in `clk-core-orphan-hold-state-stock-disassembly-20261202.s`. This adds
direct evidence for `dev=+0x20`, `flags=+0x70`, `orphan=+0x78`,
`need_sync=+0x7a`, `boot_enabled=+0x7b`, `children=+0xb8`, and
`child_node=+0xc0`, with no mismatch found in the matching active source.
It does not prove the full `clk_core` size/layout, all registration/reparent
callers, or #103 provider runtime graph. Static only; no build, test, device
operation, or flash.

# 2026-12-02 continuation: parent and orphan fields in `clk_core`

Two more exact Image bodies were compared with active `drivers/clk/clk.c`:
`clk_core_update_orphan_status` (`0xffffff80086b9f30..0xffffff80086b9f84`)
sets `orphan` at `core+0x78` and recurses through children; and
`clk_core_evict_parent_cache_subtree`
(`0xffffff80086ba30c..0xffffff80086ba394`) scans the parent cache at
`parents=+0x38`, `num_parents=+0x40`, clears matching entries, then recurses
through `children=+0xb8` / `child_node=+0xc0`. The active source matches these
bounded paths. ABI map and raw listings: `early-boot/clk-core-reparent-layout-review-20261202.md`.
This extends direct `clk_core` offsets but does not prove full object size,
all Common Clock Framework paths, or attempt #103 runtime graph. No build,
test, device operation, or flash was performed.

# 2026-12-02 continuation: `clk_set_rate` VDD transaction

Bounded the factory `clk_set_rate` entry at `0xffffff80086b1b7c` and traced
the body through rate calculation, PRE/ABORT notification, `clk_change_rate`,
`req_rate` commit, and three VDD/list cleanup phases. `clk_rate_change_list`
is at `0xffffff8009e056f0`; its per-clock node is `core+0xf0`, with class
pointer `core+0xe0` and two signed phase indices at node offsets `-8` and `-4`.
Stock decrements old votes, transfers/updates pending votes with counter/list
rollback on failure, then unvotes temporary state. Active `clk.c` lacks this
vendor transaction logic, so clock-rate parity remains incomplete. Exact
phase-index semantics, list-head lifecycle, `clk_update_vdd`, class/init-data
types, and prepared-state gates remain open. See
`early-boot/clk-set-rate-review-20261202.md` and its raw disassembly. Static
only; no build, test, device operation, or flash.

# 2026-12-02 continuation: aggregate regulator update in `clk_update_vdd`

Reviewed exact `clk_update_vdd` (`0xffffff80086b05f0..0xffffff80086b083c`).
It scans class vote counts for the highest requested level (zero when no
votes), compares it with the applied-level field, applies the corresponding
level-major voltage-table row to the regulator array, enables/disables rails
for transitions involving level zero, and unwinds prior regulators on a
partial failure. A CFI-checked class callback and the precise predicate for
that branch remain unresolved. Tentative class offsets and direct flow are
recorded in `early-boot/clk-update-vdd-review-20261202.md`; no speculative C
port was made. This confirms another substantial missing vendor extension in
active `clk.c`. Static only; no build, test, device operation, or flash.

Follow-up comparison of the VDD gate in `clk_calc_subtree` with
`clk_core_is_prepared()` attributes the previously open conditions: the Image
calls `ops->is_prepared(hw)` under runtime PM when supplied, otherwise falls
back to `prepare_count`; only a prepared clock enters VDD vote selection.
The active helper contract matches. This closes that gate's interpretation,
not the distinct callback at VDD-class `+0x18` in `clk_update_vdd`.

A read-only cross-check against Xiaomi's available `clk_vdd_class` header and
`drivers/clk/clk.c` now assigns class fields by name at matching offsets:
`regulator`, `num_regulators`, `set_vdd`, `vdd_uv`, `level_votes`,
`num_levels`, `cur_level`, and `lock`. It also resolves the Image callback
predicate (`set_vdd` only when `num_regulators == 0`) and the Image's
`cur_level == num_levels` comparison on the nonzero-target enable path. The
Image's class initializer has not yet been located. These are cross-source
corroborations only: Xiaomi's flat `rate_max` array does not
explain the BL8000 Image's per-entry `+0x1f4` thresholds, and no Xiaomi SoC or
provider assumptions were transferred. See
`early-boot/clk-update-vdd-review-20261202.md`.

# 2026-12-02 erratum: `rate_max` is a flat frequency vector

The earlier statements above that left `rate_max` as a per-entry structure
with a field at `+0x1f4` are superseded. In the ARM64 instruction
`add x12, x12, #0x1f4`, `0x1f4` is the immediate decimal value 500; it is
added to a frequency before integer division by 1000. The Image reads
`unsigned long` elements from `clk_core+0x100` and the element count from
`clk_core+0x108`, comparing rounded kHz values to select the first supported
ceiling. This agrees with Xiaomi's `unsigned long *rate_max` declaration and
is independently visible in the BL8000 Image. Xiaomi remains a structural
cross-check only. The revised interpretation is recorded in
`early-boot/clk-vote-rate-vdd-review-20261202.md`,
`early-boot/clk-calc-subtree-review-20261202.md`, and
`early-boot/clk-update-vdd-review-20261202.md`.

The predicate for the optional class callback is also resolved from the
Image: it is called only when `num_regulators == 0`; the callback pointer is
at class `+0x18` and is CFI-checked. This does not identify the callback
implementation or BL8000 class initializers. CCF source reconstruction is
still pending: active `clk.c` has no VDD vote transaction and its
`clk_change_rate()` is `void`, whereas Image uses the rate-change result and
performs vendor vote/list cleanup. No source-code parity or audit completion
is claimed by this erratum. Static analysis only; no build, test, device
action, or flash.

# 2026-12-02 continuation: reconcile reviewed MTU3 subtree into primary tree

After migrating the reviewed QMU file, a full directory comparison found one
more stale source in primary: `mtu3_gadget_ep0.c` lacked the Image-present
`mtu3_handle_setup` tracepoint after setup-packet read. The exact tracepoint
symbol and `mtu3_ep0_isr` caller were already recorded in
`early-boot/mtu3-tracepoint-reconstruction-20261201.md`; copied the reviewed
EP0 source into primary and verified SHA-256 equality with the reconstruction
copy (`3bcbae6a...5920e6`). The complete MTU3 directory comparison now leaves
only four previously reviewed deltas: OTG operation-mode/error/exit fixes,
the wakeup V1.1 branch, and the required MAC register definitions. File-by-file
details and scope limits are in
`early-boot/mtu3-primary-subtree-reconciliation-20261202.md`. This closes
reviewed-source migration gaps inside MTU3 only; transitive dependencies,
compiler/object parity, and exact #103 runtime attribution remain open. No
build, test, device operation, or flash was performed.

# 2026-12-02 correction: `clk_core` committed and pending VDD vote fields

Correction to earlier VDD status entries above: `core+0xe8` is the committed
`vdd_class_vote`; `core+0xec` is the pending `new_vdd_class_vote`. Thus
`clk_set_rate` discards pending votes on pre-change failure, preserves the
higher of old/new votes on hardware-change failure, and on success unvotes the
old committed level before committing the new level and removing the list
entry. This replaces earlier descriptions that called `+0xec` the current vote
or assigned node `-4` as the old vote. Detailed corrected flow is in
`early-boot/clk-set-rate-review-20261202.md` and
`early-boot/clk-calc-subtree-review-20261202.md`.

The first VDD CCF reconstruction was initially developed in
`sources/linux-4.19.191-kernel6`. On 2026-12-02, the Image-derived structures,
helpers, prepare/unprepare hooks, subtree voting and transaction cleanup were
ported into the primary `stock-reconstruction` tree. Exact Image-versus-C
review is still required, especially for startup/handoff votes, provider
clients, and nested failures. Factory offsets require `CONFIG_DEBUG_FS=n`.
No compile or device action was performed.

Further Image review closed the clock prepare/unprepare vote lifecycle at
`clk_core_prepare` (`0xffffff80086b6bdc`) and `clk_core_unprepare`
(`0xffffff80086b6894`). The source now votes the current rate on first
prepare, records committed/pending levels, rolls back when provider prepare
fails, and unvotes/clears state on last unprepare. This exposed and corrected
the `clk_vote_rate_vdd` return contract: it returns status, while prepare
independently records the level. The raw listing and unresolved runtime-PM
error-path note are in `early-boot/clk-core-prepare-unprepare-review-20261202.md`.

Provider-side CCF restoration is a separate confirmed gap: active
`drivers/clk/mediatek` has no `.vdd_class`/`num_rate_max` clock initializers,
and the only MT6877-specific clock source present is the USB subset. Stock
KALLSYMS proves VDD APIs are exported but does not name local class/table data
or callers. Recover stock `clk_register` callers and provider class/rate/
voltage/regulator data before claiming clock-tree parity; see
`early-boot/clk-vdd-provider-source-gap-20261202.md`. No build or device action.
> CCF `clk_change_rate` 2026-12-02: bounded Image-to-source review at Image VA `0xffffff80086e8c94` now records runtime-PM gating, pending-parent change, parent-enable, ungate, callback, cached-rate/POST, child recursion and error return. A provider `.set_rate` error exits after trace completion and PM put without cached-rate/POST or local ungate/parent-enable cleanup; the outer set-rate layer sends ABORT then applies safe VDD votes. Primary source now mirrors this observed error path. Full trace/compiler/CFI parity and #103 runtime reachability remain open. Evidence: `early-boot/clk-change-rate-source-review-20261202.md`. No build/test/device/flash.

> CCF init-data sweep follow-up (2026-12-02): targeted scan of primary `drivers/clk/mediatek` now finds no remaining bare `struct clk_init_data` locals; the Image-confirmed MT6877 CPU-mux caller at `0x6403fc` is explicitly zero-initialized in `clk-cpumux.c`. The broader generic/X-Gene sweep remains qualified by Image callsites; notably `CONFIG_COMMON_CLK_XGENE` is disabled in the candidate defconfig, so its non-MTK constructors are not treated as BL8000 active boot paths. Evidence and scope: `early-boot/clk-init-data-zeroing-audit-20261202.md`. Source-only; no build/test/device/flash.

> CCF VDD active-source caller sweep (2026-12-02): repository-wide search in primary finds VDD API references only in generic CCF core/header, no external active source callers; defconfig enables MT6877 clocks/regulators and disables X-Gene. This narrows the source gap but leaves omitted factory module/Image callers un-attributed. `early-boot/clk-vdd-provider-source-gap-20261202.md` records method and limits. No build/test/device/flash.

> USB configfs uevent wiring correction (2026-12-02): the target defconfig requested `CONFIG_USB_CONFIGFS_UEVENT=y`, but active gadget Kconfig lacked its declaration. Restored the `bool` option under `USB_CONFIGFS` so the guarded configfs source branches can be selected; also corrected `gadget_cfs_init` from `class_create(THIS_MODULE, ...)` to exact-Image `class_create(NULL, ...)`. The retained #103 config omits this option, so no #103 runtime claim is made. Effective Kconfig output is not verified. Evidence: `early-boot/gadget-cfs-init-vendor-delta-20261201.md`. Source-only.

> Accessory/audio-source config closure (2026-12-02): exact level-6 Image descriptors include `accessorymod_init` (`0x01cb94a8`) and `audio_sourcemod_init` (`0x01cb94b0`), after `gadget_cfs_init`/`acmmod_init`. Their CFI wrappers were traced to `usb_function_register` with Image-resident `accessoryusb_func`/`audio_sourceusb_func` objects; names, null module/list fields and allocator callback pointers match candidate `DECLARE_USB_FUNCTION_INIT` structure. Allocator CFI targets now resolve to Image offsets `0xc7430c`, `0xc744f8`, `0xc76f24`, `0xc77038`, providing exact next disassembly anchors. Active tree lacked both source files and four Kconfig symbols despite target defconfig selecting ACC/audio-source. Restored definitions, headers and function Makefile wiring; copied BL8000 reference files as explicitly unreviewed candidates. All 158 target defconfig assignments now have textual Kconfig declarations; this is not a resolved `.config` or build proof. Callback bodies remain open. See `early-boot/accessory-audio-source-wiring-audit-20261202.md`, `accessory-audio-cfi-init-stubs-20261202.s`, and `accessory-audio-allocator-callback-disassembly-20261202.s`. No build/test/device/flash.
> Bounded audio-source allocator review (2026-12-02): exact Image `audio_source_alloc_inst` `0xc76f24..0xc77038` matches copied candidate allocation sizes/zeroing, config-group setup, `f_audio_source` device creation, `pcm` attribute handling, success drvdata/global-store/return and error cleanup; `audio_source_alloc` returns the observed `_audio_dev.func` address. PCM stream/endpoint callbacks, bind and descriptor paths remain open. Review is appended to `early-boot/accessory-audio-source-wiring-audit-20261202.md`; raw Listing is `accessory-audio-allocator-callback-disassembly-20261202.s`. Static only.


> USB composite function wakeup primary-tree migration (2026-12-02): clarified that `linux-4.19.191-kernel6` is a separate copy name, not Linux 6; active audit target is `linux-4.19.191-stock-reconstruction`. Primary USB headers already had Image-derived interface ID, suspend bits, gadget callback slot/remote-wakeup reserves and API prototypes, but the three implementations were absent. Added `usb_gadget_func_wakeup` to UDC core and `usb_func_wakeup`/`usb_func_ep_queue` to composite core using the Image-reviewed candidate logic. Source-only; no compile/runtime parity claim. Exact flag writers and endpoint-relative byte semantics remain open. See `early-boot/composite-function-wakeup-queue-review-20261202.md`.

> USB endpoint ABI migration (2026-12-02): the active `stock-reconstruction` tree lacked the endpoint tail/GSI callback slice documented in the separate `kernel6` copy. Migrated `usb_ep` tail fields, GSI callback/API wrapper and candidate request/GSI declarations, including `usb_request.udc_priv`. GSI/request layout remains Image-unverified. Corrected the earlier `ep+0x35` = address inference: Image proves only a relative byte load in a debug path. See `early-boot/usb-endpoint-gsi-abi-review-20261202.md`. Source-only.

> Accessory allocator/init unwind review (2026-12-02): exact Image body `acc_alloc_inst` at `0xc7430c` allocates the `0xc0` function instance, stores callbacks at `+0xa8/+0xb0`, checks singleton contention, allocates/initializes the `0x868` device, compare-exchange publishes it, registers misc, initializes kref and configfs group. Allocation errors return `-ENOMEM`; contention/publication race return `-EBUSY` after rollback; misc error clears publication, frees the device and preserves the error. These branches now match the candidate `acc_alloc_inst()`/`acc_setup()` flow. HID, descriptor and read/write data-path/runtime behavior remain open. Details: `early-boot/accessory-audio-source-wiring-audit-20261202.md` and the allocator Listing.

> Accessory `acc_alloc` callback wiring (2026-12-02): complete Image body `0xc744f8..0xc74594` writes `name`, `strings`, FS/HS descriptors, bind/unbind/free, set_alt, disable and setup callback slots at the exact offsets declared by reconstructed `usb_function`, with Image pointer values mapped in the detailed note. Candidate `acc_alloc()` assignments match. This closes only the allocator's field wiring; callback implementations and the singleton-success precondition remain open. Listing: `early-boot/accessory-alloc-function-stock-disassembly-20261202.s`.

> Accessory bind callback first pass (2026-12-02): bind CFI entry `Image+0x11db104` resolves to body `0xc75554`. Exact KALLSYMS maps calls to `usb_string_id` (`0xffffff8008cd147c`), `__hid_register_driver` (`0xffffff8008e60258`) and `usb_interface_id` (`0xffffff8008cd0a64`); the three-argument HID call matches the built-in `hid_register_driver()` macro (`acc_hid_driver`, NULL owner, `usb_f_accessory` module-name string), so it is not a candidate-source discrepancy. The body stores `cdev` at `dev+0xe8`, clears `start_requested` at `+0x71c`, then configures IN/OUT endpoints via `usb_ep_autoconfig`, storing them at `+0x100/+0x108` and setting `ep->driver_data=dev`, matching candidate field flow. Request allocation/cleanup and remaining bind paths are still open. Full bounded listing and map: `early-boot/accessory-bind-configfs-stock-disassembly-20261202.s`, `early-boot/accessory-audio-source-wiring-audit-20261202.md`.

> Accessory bind request-pool mapping and failure unwind (2026-12-02): Image body calls `usb_ep_alloc_request` six times (4 IN, 2 OUT), each with a 16 KiB buffer allocation via `kmalloc_order_trace(size=0x4000, GFP_KERNEL, order=2)`. It writes complete at request `+0x30`, links request list node `+0x40`, queues four TX records under `dev+0x728`, and stores two RX pointers at `dev+0x768/+0x770`. CFI pointers resolve `acc_complete_in` to body `0xc75ed0` and `acc_complete_out` to `0xc76010`; counts/sizes/slots match candidate macros and struct fields. Allocation failure frees the partially created request if its buffer fails, drains all prior TX requests, frees non-NULL RX slots, then returns `-1`; endpoint-autoconfig errors return `-ENODEV` before pool allocation. Candidate unwind matches the bounded Image branch region. Completion callback bodies were separately reviewed below. Evidence: `early-boot/accessory-bind-configfs-stock-disassembly-20261202.s` and the accessory audit note.

> Accessory completion callbacks (2026-12-02): exact Image bodies `acc_complete_in` (`0xc75ed0`) and `acc_complete_out` (`0xc76010`) now match candidate behavior and struct offsets. IN returns the request to `tx_idle`, wakes `write_wq`; OUT sets `rx_done`, wakes `read_wq`; both acquire/release the singleton ref and set `disconnected` on `-ESHUTDOWN`. Separate listings: `early-boot/accessory-complete-in-stock-disassembly-20261202.s` and `accessory-complete-out-stock-disassembly-20261202.s`. Whole accessory state-machine and bind error-path parity remain open.

> Accessory endpoint activation/disable (2026-12-02): exact Image `set_alt` body `0xc75ccc..0xc75db4` configures/enables IN then OUT; on OUT enable failure it disables IN. Success writes the adjacent `online=1, disconnected=0` fields at `dev+0x110` and wakes `read_wq`. Exact `disable` body `0xc75db4..0xc75e30` writes `online=0, disconnected=1`, disables both endpoints and wakes the same queue. Argument flow, state writes and failure ordering match candidate `acc_function_set_alt()`/`acc_function_disable()`. Raw bounded listings and limits are recorded in `early-boot/accessory-audio-source-wiring-audit-20261202.md`. Four helper targets are recorded by Image offset but not independently KALLSYMS-identified in this slice. Bind cleanup, setup/HID, descriptors and read/write state machine remain open; static only.

> Accessory unbind cleanup (2026-12-02): exact `acc_function_unbind` (`0xc75b78..0xc75ccc`) clears online, wakes both read/write waiters, drains TX idle requests under the device lock and frees TX/RX buffers and endpoint requests from the matching endpoint. It then unregisters the HID driver and schedules cleanup of HID devices. This matches the candidate cleanup ordering and request/device offsets. Bounded listing and concurrency/HID teardown caveats are documented in `early-boot/accessory-audio-source-wiring-audit-20261202.md` and `accessory-unbind-stock-disassembly-20261202.s`. Control request, descriptors, allocation-failure unwind and whole read/write protocol remain open; static only.

> Accessory control dispatcher (2026-12-02): exact `acc_ctrlrequest` body `0xc73930..0xc73ea4` confirms AOA vendor request routing (`0x40`, requests `0x34..0x3a`; IN protocol request `0xc0/0x33`), setup-field decoding, string/start/audio offsets (`dev+0x718/+0x71c/+0x720`), GET_PROTOCOL v2 reset/defaults, HID list lookup/descriptor bounds and ep0 `GFP_ATOMIC` response queue. The configfs wrapper at `0xc74298` rejects absent config/cdev with `-EPERM` then delegates. Candidate top-level dispatch matches; HID helper completion bodies, exact host sequence and runtime AOA transition remain open. Full Image listing and review: `early-boot/accessory-control-request-stock-disassembly-20261202.s`, `accessory-audio-source-wiring-audit-20261202.md`. Static only.

> Accessory control completions (2026-12-02): exact Image bodies `acc_complete_set_string`, `acc_complete_set_hid_report_desc`, and `acc_complete_send_hid_event` (`0xc73ea8..0xc74074`) match the candidate: string copy is capped/NUL-terminated under lock; HID descriptor chunks advance the received offset and queue registration work when complete; HID input events call the raw-event path with actual length. Listing and limits: `early-boot/accessory-control-completions-stock-disassembly-20261202.s` and the accessory wiring audit. Runtime HID/host behavior remains unverified; static only.

> Accessory final free (2026-12-02): Image `acc_free` body `0xc75e30..0xc75ea0` verifies singleton ownership, drops the kref and on last release synchronously cancels delayed-start/HID work, clears the published device pointer, then frees the device. This matches candidate `acc_free()` plus `put_acc_dev()`/`__put_acc_dev()`; configfs instance cleanup remains the separate `acc_free_inst` path. Listing and lifetime caveat: `early-boot/accessory-free-stock-disassembly-20261202.s`, detailed note in the accessory wiring audit. Static only.

> Accessory HID deferred worker/init (2026-12-02): exact Image `acc_hid_work` (`0xc751d8..0xc754fc`) moves only descriptor-complete new HID entries to a local ready list, drains the dead list under lock, initializes ready devices and promotes them under lock, frees failed registrations, destroys/frees dead devices, and releases the accessory reference. Its inlined init path resolves to exact `hid_allocate_device`, `hid_add_device`, and `hid_destroy_device` symbols and matches candidate field/callback wiring and cleanup. Runtime scheduling, HID core success and race behavior remain open. Listing: `early-boot/accessory-hid-work-stock-disassembly-20261202.s`; symbol lookup: `early-boot/accessory-hid-worker-symbols-20261202.txt`; map: accessory wiring audit. Static only.

> Accessory bulk read/write (2026-12-02): exact `acc_read` (`0xc74700..0xc74a64`) and `acc_write` (`0xc74a64..0xc74e90`) now match candidate state, request/wait fields, interrupt/error returns, RX maxpacket rounding/zero-packet retry/dequeue retention, TX chunking/ZLP policy and failed-request return. `usb_ep_queue` and `usb_ep_dequeue` targets are exact KALLSYMS-identified. Listings/maps: `early-boot/accessory-read-stock-disassembly-20261202.s`, `accessory-write-stock-disassembly-20261202.s`, `accessory-io-helper-symbols-20261202.txt`, accessory wiring audit. This closes static source-flow parity only; host traffic and concurrent runtime behavior are unverified.

> Accessory file operations (2026-12-02): exact Image `acc_open`, `acc_release`, `acc_ioctl` bodies (`0xc74e90..0xc75174`) match candidate singleton-ref/open-exclusive handling, disconnected transitions, private-data lifetime, six string ioctl copies, scalar start/audio queries and error returns. `open_excl` is `dev+0x724`; ioctl strings use `+0x118..+0x618`, state queries `+0x71c/+0x720`. Listing/map: `early-boot/accessory-file-operations-stock-disassembly-20261202.s` and accessory wiring audit. This does not prove any boot's userspace opened or used the misc device.

> Accessory descriptors (2026-12-02): exact Image pointer arrays, `0x0409` gadget string table and `Android Accessory Interface` string match candidate. Static descriptor bytes match the candidate interface and FS/HS bulk IN/OUT entries; FS maxpacket is initially zero for autoconfiguration and HS is 512. Offsets/raw bytes are in `early-boot/accessory-audio-source-wiring-audit-20261202.md`. No enumeration/runtime claim.

> Accessory HID request/driver path (2026-12-02): inline register/unregister branches in exact `acc_ctrlrequest` now match candidate ID lookup, duplicate-to-dead transition, GFP_ATOMIC device/descriptor allocation, `dev+0x838/+0x848/+0x858` list roles, error returns and work scheduling. Low-level callbacks/probe also match: exact `hid_parse_report`, `hid_open_report`, and `hid_hw_start(HID_CONNECT_DEFAULT=0x2d)` calls; start/open no-ops and stop/close no-ops. Listings/symbols and field maps: `early-boot/accessory-hid-lowlevel-callbacks-stock-disassembly-20261202.s`, `accessory-hid-probe-stock-disassembly-20261202.s`, `accessory-hid-parse-symbols-20261202.txt`, accessory wiring audit. No HID runtime success claim.

> Accessory configfs instance and START event (2026-12-02): exact `acc_set_inst_name` enforces NUL-inclusive 40-byte maximum and `GFP_KERNEL` duplication, `acc_free_inst` frees the name/deregisters misc/drops both held krefs, and `acc_start_work` emits `KOBJ_CHANGE` with `ACCESSORY=START`. These match the candidate callbacks and setup reference balance. Listings: `early-boot/accessory-instance-configfs-stock-disassembly-20261202.s`, `accessory-start-work-stock-disassembly-20261202.s`; detailed review in accessory audit. Userspace event delivery is unverified.

> Exported accessory composite setup wrapper (2026-12-02): factory KALLSYMS and `__ksymtab` prove GPL-exported `acc_ctrlrequest_composite` (`0xc74074`). It caps oversized IN `wLength` to 4096, rejects oversized OUT with `-EINVAL`, then delegates to `acc_ctrlrequest`. The active reconstruction had no implementation/declaration; restored both using LE conversions. The configfs `.setup` path remains its distinct wrapper. Exact listing/symbol map and source gap: `early-boot/accessory-composite-control-wrapper-stock-disassembly-20261202.s`, `accessory-composite-control-wrapper-symbols-20261202.txt`, accessory wiring audit. Not compiled; external caller path remains unattributed.

> Configfs accessory disconnect (2026-12-02): exact Image `acc_disconnect` (`0xc740b0..0xc74144`) gets the singleton, queues all HID devices for cleanup, drops the ref; active `configfs.c:android_disconnect()` calls this under `CONFIG_USB_CONFIGFS_F_ACC` before `composite_disconnect`. Candidate source and call wiring agree. Listing/map: `early-boot/accessory-disconnect-stock-disassembly-20261202.s`, accessory wiring audit. No runtime invocation claim.

> Audio-source ALSA/USB bind path (2026-12-02): exact `snd_card_setup` (`0xc76150..0xc762d4`), `audio_bind` (`0xc762d4..0xc76624`), `audio_source_bind_config`, and ALSA PCM callbacks (`0xc76ce8..0xc76f24`) are now bounded against the active candidate. Image confirms ALSA card/PCM creation, playback ops, 64-KiB preallocation, stereo/44.1-kHz validation, vmalloc buffer calls, latency QoS lifetime, buffer-pointer setup, command dispatch, two interface IDs, isochronous IN endpoint and four 256-byte requests. Cleanup/error edges reviewed here match source; PCM transfer concurrency, audio request completions and whether factory userspace selected this function remain open. Listings/maps: `early-boot/audio-source-card-setup-stock-disassembly-20261202.s`, `audio-source-bind-stock-disassembly-20261202.s`, `audio-source-pcm-kallsyms-20261202.txt`, accessory wiring audit. Static only; no build/test/device/flash.
> Audio-source stream pump (2026-12-02): exact Image `audio_data_complete` (`0xc76980`), `audio_send` (`0xc76a68`) and no-op `audio_control_complete` (`0xc76ce4`) now match candidate request recycling, period accounting, ALSA period notification, ktime-based 44.1-kHz frame pacing, 441-frame lag correction, 44-frame minimum, 256-byte packet cap, PCM ring wrap and `GFP_ATOMIC` endpoint queue/error recycling. Listings and helper identities: `early-boot/audio-source-stream-stock-disassembly-20261202.s`, `audio-source-stream-kallsyms-20261202.txt`; detailed map in accessory wiring audit. This closes only the static source flow; stream runtime and concurrency remain unverified.

> Audio-source gadget control/teardown (2026-12-02): `audio_unbind`, `audio_free_func`, `audio_set_alt`, `audio_disable` and `audio_setup` now match exact Image at `0xc76624..0xc76980`: idle request/card teardown, configfs state reset, endpoint speed configuration/enable behavior, endpoint disable, UAC SET/GET sample-rate request policy and ep0 `GFP_ATOMIC` response queue are mapped. Evidence: `early-boot/audio-source-control-lifecycle-stock-disassembly-20261202.s` and accessory wiring audit. Static code path only; userspace selection and host requests are unknown.

> MTU3 gadget link-state callbacks (2026-12-03): exact Image bodies `mtu3_gadget_resume/suspend/disconnect/reset` (`0xc29a6c..0xc29d34`) are now compared with `mtu3_gadget.c`. The gadget-driver callback slots/guards, unlock-call-relock order under the IRQ lock, CFI checks, controller state reset fields, `USB_STATE_NOTATTACHED`, and reset's `g.speed != UNKNOWN` disconnect gate match the candidate. Evidence and offsets: `early-boot/mtu3-gadget-link-callbacks-source-review-20261203.md`, its bounded listing and symbol map. This closes those callees only; #103 interrupt attribution and whole MTU3 IRQ/compiler parity remain open. No build/device operation.

> MTU3 EP0 standard requests (2026-12-03): reviewed every non-default standard-request branch in the exact Image dispatch table. SET_ADDRESS register/state changes, SET_CONFIGURATION transitions plus callback delegation, six-byte SET_SEL request setup/queue/error result, and locally handled SET_ISOCH_DELAY match `mtu3_gadget_ep0.c`; GET_STATUS and feature cases have separate prior reviews. Evidence: `early-boot/mtu3-ep0-standard-request-cases-source-review-20261203.md` and bounded listing/symbol extract. This closes semantic coverage of the standard-request cases, not full EP0 compiler parity or #103 host-sequence attribution.

> LK coordinator mutable state (2026-12-03): exact core slot `0x46159afc` contains pointer `0x4835c5d4` into LK BSS; coordinator reads this 32-bit state word for TBB dispatch. Table: state 2→`0x4602a4aa`, states 4/6→`0x4602a3e6`, states 0/1/3/5/7/8/9→`0x4602a500`; `>9`→`0x4602a434`. Writers/callers: `FUN_460260a4` validates a separate input record (`PLPL` at `+0`, mode byte at `+4`) and copies accepted `{1,2,4,5,6,7,99}` into coordinator state; reset `FUN_46022798` stores 0; `FUN_46005bbc` stores 2; manager `FUN_460045a8` from `FUN_46003800` also stores 99/2/4; wrapper `FUN_46022834` can store 8 or zero. The helper normalizes input-record `+4` with `ldrb`→32-bit `str` before checking its signature; this field is not inside coordinator BSS. Evidence/limits: `early-boot/lk-state-pointer-writers-20261203.md`. Static production/call wiring is mapped; live #103 state and executed branch remain unknown. No device operation/flash.

> Type-C USB 3.x orientation mux (2026-12-03): stock TCPC state callback invokes Image offset `0xb51798` (VA `0xffffff8008bd1798`); polarity maps 0→REVERSE (2), nonzero→NORMAL (1). Helper skips if mux-device pointer is null; otherwise it logs before checking equality, compares state at context `+0x18` before locking, then on change takes `mutex_lock` (`0xffffff800923e594`), walks CFI-checked switch callbacks, stores orientation and unlocks (`0xffffff800923e5e0`). Candidate instead locks before equality and logs only changed values. Context owner/layout is still unreconciled with the donor's file-static state/list. Exact adjusted-VMA listing and source discrepancy: `early-boot/typec-mux-orientation-stock-disassembly-20261203.s`, `early-boot/extcon-update-role-source-review-20261203.md`. Full source parity and hardware lane-switch success remain unverified.

> Type-C mux probe/lifecycle (2026-12-03): exact Image probe `0xb518bc` allocates zeroed 0x20-byte context `{dev*, switch_handle*, mux_handle*, orientation@+0x18, mux_state@+0x1c}`, calls vendor two-argument `typec_switch_register(dev, desc)` then `typec_mux_register(dev, desc)`, stores singleton pointer at VA `0xffffff800a5631c8` and drvdata at `pdev+0xc8`. Callback CFI targets: switch `0xffffff80092542c4`, mux `0xffffff80092522e8`; exact local function names resolved by KALLSYMS. Image remove callback `0xb51a14` is a two-instruction success stub with no cleanup, unlike donor candidate which clears a global device pointer. This is a strong probe/source parity gap; candidate does not model the factory descriptors/context. Listings and field map: `early-boot/typec-mux-probe-stock-disassembly-20261203.s`, `typec-mux-set-stock-disassembly-20261203.s`, and `extcon-update-role-source-review-20261203.md`. Active `stock-reconstruction` still lacks this source stack; no migration/build/device action.

> Type-C core API mismatch (2026-12-03): Image `typec_switch_register`/`typec_mux_register` at `0xffffff8008cfe008`/`0xffffff8008cfe324` consume `(device, descriptor)` and return child-registration handles/error pointers. Active `stock-reconstruction` header and `drivers/usb/typec/mux.c` still declare/use upstream one-argument struct registration. The factory mux probe cannot be restored correctly against that ABI; reconstruct the vendor registration API first. Exact registration listings are `early-boot/typec-switch-register-stock-disassembly-20261203.s` and `typec-mux-register-stock-disassembly-20261203.s`.

> Descriptor semantics cross-check: Image stores descriptor fields into the child device at offsets `fwnode@+0x300`, `drvdata@+0xb8`, `set@+0x3b8`; probe's descriptor field 0 at `pdev+0x310` is parent `dev+0x300`. Xiaomi Ruby declares the same three-field `{fwnode,set,drvdata}` descriptors and two-argument API; this is architecture corroboration only. Updated field map is in `early-boot/extcon-update-role-source-review-20261203.md`.

> Active tree naming correction (2026-12-03): authoritative reconstruction notes identify `sources/linux-4.19.191-stock-reconstruction` as the active source tree. `sources/linux-4.19.191-kernel6` is a separate historical independent-kernel snapshot/experiment, and “kernel6” does not mean Linux 6.x. Prior audit prose that called `kernel6` primary is stale and must not steer edits. Read-only caller inventory confirms the active tree still has upstream Type-C mux APIs; donor `sources/bl8000-linux-4.19` has the two-argument vendor-style candidate, with required coupled changes in `class.c` and `pi3usb30532.c`. The active MTK FUSB304 bridge is another list-based path and is not proven equivalent to the factory child-device provider. No migration/build/device operation was performed. Detailed scope: `early-boot/extcon-update-role-source-review-20261203.md`.

> #103 T-PHY defer narrowing (2026-12-03): exact Image `mtk_phy_xlate` (`0xffffff8008685b44..0xffffff8008685e38`) returns `-EINVAL` for bad cells/child/type/version and has no `-EPROBE_DEFER` path; valid arguments return the constructed PHY. Factory T-PHY and MTU3 are built in, so `THIS_MODULE`/`try_module_get(NULL)` cannot explain a defer. The T-PHY probe's final provider registration has a NULL owner and is required for its successful return. Under the same source/config, an actual MTU3 `-EPROBE_DEFER` therefore means `_of_phy_get()` did not find a provider for that parsed phandle. This makes the archived candidate FDT's correct-looking relationship insufficient to explain #103: the flashed image and final LK FDT are absent, and the first PHY errno/provider list was not logged. Do not call this an initcall-order or invalid-PHY-type issue. Evidence/listing and caveats: `early-boot/usb103-mtu3-phy-defer-attribution-20261202.md`, `early-boot/mtk-phy-xlate-stock-disassembly-20261203.s` (SHA-256 `e22348438ece499bf5df8d108cdb710e91577e7dec218ccf51663bb6375b9f77`). Static narrowing only.

> #103 driver-core log interpretation (2026-12-03): Image `driver_probe_device` prints the raw `really_probe()` return under `initcall_debug`; success/bound is `1`, while a queued `-EPROBE_DEFER` is normalized to `0` without the generic error warning. In the #103 pstore T-PHY returns `1` at 0.126689 s; MTU3 logs `failed to get phy-0`, returns `0` at 0.567453 s without a generic probe-failed warning, then the deferred-probe initcall retries it and it returns `1` at 0.738400 s. This confirms the initial MTU3 PHY lookup was deferred, and the log comes from inside its `devm_of_phy_get_by_index` loop rather than a pre-probe supplier gate. Exact errno and final provider/FDT state remain unknown. Evidence: `early-boot/driver-probe-device-stock-disassembly-20261201.s`, `really-probe-stock-disassembly-20261201.s`, and `early-boot/usb103-mtu3-phy-defer-attribution-20261202.md`. Static/runtime-log correlation only.

> Active extcon correction (2026-12-03): the primary reconstruction's `extcon-mtk-usb.c` now follows the bounded Image evidence for role-state decisions: removed unsupported `global_role`, applied the `bypss_typec_sink` sink-attach gate, restored the Image SINK message, and made UFP/DFP DR_SWAP decisions depend on `c_role` (already DEVICE/HOST respectively means no transition). Power-supply rejection retains the observed HOST and online-invalid-type conditions. These are local branch corrections, not whole-driver parity; probe/notifier registration, event masks, concurrency and boot reachability remain open. Evidence: `early-boot/extcon-update-role-source-review-20261203.md`. Source only; no build/test/device/flash.

> Type-C mux get/put core (2026-12-03): exact stock KALLSYMS plus an Image instruction slice now map `typec_switch_get/match/put`, `typec_mux_get/match/put`, drvdata accessors and unregister guards. Switch lookup uses `orientation-switch`, fwnode/optional connection-ID filtering or endpoint name, then acquires parent-driver module and device refs; mux lookup uses `mode-switch`, accessory property or SVID-array matching and the same reference lifetime. A connected but not-yet-registered child returns `-EPROBE_DEFER`. This proves the active list-node core is structurally incompatible and bounds the full migration consumers; it does not close the indirect class match callbacks or complete the port. Evidence/listing/hash: `early-boot/typec-mux-core-get-put-review-20261203.md`, `typec-mux-core-get-put-stock-disassembly-20261203.s` SHA-256 `98868474daf5ea4e5ec6fe9e43480dfc79ac41a2950da072bc4efaf5bda1e819`. No source migration/build/device/flash.

> Type-C core/FUSB bridge reconstruction (2026-12-03): migrated the active Type-C core from list-backed caller objects to factory-shaped descriptor registrations and device-backed switch/mux handles; converted the port-class mux lookup and class init, PI3USB30532, the MTK registration wrappers, FUSB304 and the MTK mux-switch provider. Exact Image callbacks show FUSB's `{fwnode,set,drvdata}` descriptor, wrapper register→generic register→list linkage, unregister→generic unregister, singleton forwarding, and stateful callback fan-out. Follow-up Image comparison confirms the Type-C port-class fwnode/endpoint matcher and class initialization/error-unwind order against the active source; endpoint miss returns `-EPROBE_DEFER`, while an absent fwnode match returns NULL. The Image's duplicate-parent scan reads list-record `+0` without a store in that wrapper; source preserves this unexplained behavior rather than adding a guessed assignment. FUSB allocation is 0x58 bytes while mapped fields account for 0x38; the active struct pads the unknown tail without assigning fields. Exact listings and residuals: `early-boot/fusb304-typec-bridge-source-review-20261203.md`; core get/put evidence remains in `early-boot/typec-mux-core-get-put-review-20261203.md`. PI3USB30532 parity, full driver/runtime/compiler parity, and boot-specific probe reachability remain open. No build/test/device/flash.

> ARM64 entry FDT preservation (2026-12-03): exact factory Image bytes confirm `stext → preserve_boot_args → __primary_switched`; entry x0 is copied into x21, all x0-x3 are preserved in `boot_args`, then x21 is stored in `__fdt_pointer` before BSS clearing. The global is KALLSYMS-resolved at `0xffffff8009d29398` and source-declared `__initdata`; `setup_arch()` later supplies it to `setup_machine_fdt()`. This closes the static Image/source pointer flow, not #103's numeric pointer or final FDT content. Evidence: `early-boot/arm64-entry-fdt-pointer-review-20261203.md`; Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. No build/test/device/flash.

> ARM64 EL2 entry/config alignment (2026-12-03): exact Image `el2_setup` (`0xffffff8009246008`) reads `CurrentEL`, sets up EL1 directly or enters EL2 setup, and contains the `ID_AA64MMFR1_EL1` VHE detection/HCR path. The active defconfig previously disabled VHE and multiple ARM64 errata/hardening/stack/vmemmap/timer options enabled in the saved stock-config audit `.config`; those inspected defconfig families have since been enabled and resolved in a separate temporary Kconfig output. The captured stock-config audit `.config` remains an immutable evidence artifact, not Image-embedded config and not a regenerated target config. Full stock Kconfig/source closure and exact #103 entry level/feature values remain open. Evidence: `early-boot/arm64-el2-entry-and-config-review-20261203.md` and `early-boot/stock-config-kconfig-closure-review-20261203.md`. No build/test/device/flash.

> Stock config/Kconfig closure comparison (2026-12-03): resolved the active defconfig in `/tmp` and separately passed a copy of the captured stock `.config` through active-tree `olddefconfig`. After restoring ARM64 `HAVE_KERNEL_GZIP`/`HAVE_KERNEL_LZ4` selectors, the stock remap has 4,627 input symbols / 3,891 remapped / 3,861 shared; 277 stock-enabled symbols fail to survive, 18 despite active-tree declarations; all are located in donor Kconfig. Five shared values differ (two step-wise thermal settings, kallsyms relative mode, debugfs, generated GCC-version metadata). After also correcting missing `SOUND=y` and `SND_SOC=y` target selectors, active-defconfig output has 2,134 symbols / 2,102 shared / 207 value differences / 837 stock-enabled symbols absent / 15 target-only enabled. It is not a factory remap. Missing families include MediaTek scheduler, DMA/IOMMU, CPU idle, power/thermal/PMIC, UFS, imaging/connectivity/audio, trusted memory/TEE and Android filesystem/security. This establishes unresolved source/config closure, not a list of options to force on. Hashes, exact counts and method: `early-boot/stock-config-kconfig-closure-review-20261203.md`; row-level inventory: `early-boot/stock-config-missing-kconfig-symbols-20261203.tsv`. Kconfig resolution only; no kernel build/test/device/flash.

> Config-resolution correction (2026-12-03): temporary active defconfig resolution found `SND=y` had no `SOUND=y` parent, leaving ALSA disabled; added `SOUND=y` and stock `SND_SOC=y`. Then ARM64 Kconfig was corrected to select `HAVE_KERNEL_GZIP` and `HAVE_KERNEL_LZ4`, with `KERNEL_GZIP=y` for the factory gzip mode. Current resolved output has 2,134 symbols; versus saved stock config, 2,102 shared, 207 differing values, 837 stock-enabled keys absent and 15 enabled extras. Factory `SND_SOC_MEDIATEK`, `SND_SOC_MT6877`, and `SND_SOC_MT6877_MT6359` still do not resolve: active sound Kconfig/Makefile and source tree lack the MT6877 machine driver; donor carries a candidate, not yet Image-validated. Updated hashes/gap detail: `early-boot/stock-config-kconfig-closure-review-20261203.md`. No compile/test/device/flash.

> ARM64 DMA/IOMMU source gap (2026-12-03): exact factory Image contains `arch_setup_dma_ops` (`0xffffff8008220054`; ABI `(dev,dma_base,size,iommu_ops,coherent)`), qcom `iommu-group`/`iommu-dma-addr-pool` handling, IOMMU domain type 3 and attrs 14/17, the `iommu_dma_init_domain` path, `arm64_dma_remap/unremap` callbacks/CFI entries, and level-3 `arm64_dma_init`/`__iommu_dma_init` descriptors. Active source now has the ARM64 selector/alignment, conditional mapping pointer, callbacks/table slots, vendor setup path and enum values for attrs 14/17. The full public `dma_iommu_mapping` structure/API, provider-side attr semantics and whole driver/dependency closure remain open. Donor fast-SMMU implementation does not match the exact attr-17 branch. Exact branch behavior, disassembly hashes, donor paths and #103 limits: `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`. No build/test/device/flash.

> ARM64 DMA callback/initcall follow-up (2026-12-03): compared factory `arm64_dma_remap/unremap` instructions to donor C and confirmed `dma_pfn_offset`/`dma_coherent` at device offsets `+0x2a8/+0x2e8`, ops slots `+0x90/+0x98`, page-offset-preserving mapping, and the 4-MiB TLB invalidation split. The separate `archdata.mapping` offset is inferred from layout, not read by these callbacks. Restored both callback bodies and their ARM64 ops assignments in active `arch/arm64/mm/dma-mapping.c`. Donor/active `arm64_dma_init` and `__iommu_dma_init` wrappers match Image control flow and level-3 initcall placement. Vendor setup, generic IOMMU helpers, exact layout/config/compiler closure remain open. No build/device action. Details are in `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`.

> ARM64 DMA attr-17 correction (2026-12-03): exact `arch_setup_dma_ops` instructions show attr 14 nonzero selects `arm64_swiotlb_dma_ops`; with attr 14 zero and attr 17 nonzero, stock skips cookie/domain initialization, emits `Failed to get dma cookie`, and retains existing DMA ops. With both zero, it gets a missing IOMMU cookie, calls `iommu_dma_init_domain`, and installs generic `iommu_dma_ops` only on success. No direct `fast_smmu_init_mapping()` call is present in this function. This differs from donor `is_fast -> fast_smmu_init_mapping -> fast_smmu_dma_ops`, so that donor implementation is not verified factory source. Attribute producer semantics and helper tree remain under audit. Detailed branch and offsets: `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`. No source/build/device operation.

> ARM64 DMA source restoration (2026-12-03): restored Image-bounded `arm64_dma_remap/unremap` bodies and populated ARM64 SWIOTLB ops slots in active `arch/arm64/mm/dma-mapping.c`; the generic `dma_map_ops` fields/wrappers were already present. Added ARM64 DMA-IOMMU Kconfig selector/alignment option and conditional `dev_archdata.mapping` accessor, then selected y/alignment 9 in the target defconfig. Temporary Kconfig resolution succeeds (`IOMMU_DMA=y`, output SHA `ed76d17f642e9e11fa0b7344dac62dfbc2999a2ac14a8d5843b69932fb0f4040`). Mapping struct and qcom/vendor setup branch remain to reconstruct; no kernel build/device action. Full evidence: `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`.

> ARM64 vendor IOMMU setup reconstruction (2026-12-03): restored the qcom window parser, domain-type/debug-test gate, attrs 14/17, cookie ownership and `iommu_dma_init_domain` setup in active `arch/arm64/mm/dma-mapping.c`; attr 17 retains fallback ops and logs the Image string without the donor fast-SMMU call. Added vendor `enum iommu_attr` entries so `S1_BYPASS=14` and `FAST=17`, and restored the GPL export after confirming `__ksymtab_arch_setup_dma_ops` in factory KALLSYMS. Kconfig re-resolves to ARM64 IOMMU y/alignment 9 and `IOMMU_DMA=y` (same temp config SHA). This is static source reconstruction only; mapping API/struct, provider semantics, cross-driver closure and compiler parity remain open. No build/device action. See `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`.

> Factory MTK IOMMU attr-provider audit (2026-12-03): decoded `mtk_iommu_ops` at Image VA `0xffffff8009e1bcf8` / file offset `0x1d9bcf8`, SHA `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Vendor `map_sg` and `iova_to_phys_hard` fields shift `domain_get_attr`/`domain_set_attr` to offsets `+0x80/+0x88`; both qwords are zero. The upstream-layout interpretation of qword `+0x70` as `domain_get_attr` was wrong: it is `remove_device` in the vendor layout. Local donor initializer also omits both attr callbacks, corroborating layout only. Factory provider does not implement either query. Active `stock-reconstruction` still lacks full vendor ops layout/provider and DMA mapping API closure; no build/device/flash. Exact evidence is in `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`.

> Factory attr-output storage correction (2026-12-03): exact Image `iommu_domain_get_attr` at VA `0xffffff800872c680` returns `-EINVAL` for attrs 14/17 when provider callback `domain->ops+0x80` is null, without writing output. Attr14 output `sp+4` aliases property length / 4 if qcom property parsing succeeds; if absent, the slot remains unknown stack residue. Attr17 output `sp` is explicitly zeroed. Captured LK main DTB/overlay lack both qcom property names but the main tree has 39 `iommus` entries, with phandle `0x7e` resolving to `mediatek,iommu_v0`; therefore IOMMU setup is plausible while the runtime attr14 branch remains undetermined without final effective-DTB/provider-domain evidence. Current active source initializes both to zero and is not Image-equivalent at this point. Wrapper listing: `early-boot/iommu-domain-get-attr-stock-disassembly-20261203.s` SHA `53bc296dde1d518903d59e3111f8039036cd546dbda1845c93cbc55a90fd0612`; details in DMA/IOMMU review. No compile/device/flash.

> DTB cross-check for DMA setup (2026-12-03): decompiled captured LK main DTB and overlay with `dtc`; main DTB SHA `f98edb3ae5b5d973550e7736da13ade7b8dbbaa841d84e51dbd89c49f3b85882`, overlay SHA `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`. Neither contains `qcom,iommu-group` / `qcom,iommu-dma-addr-pool`; main tree has 39 `iommus` properties and provider phandle `0x7e` is `mediatek,iommu_v0`. Thus the stock attr14 stack word likely reaches the no-property path on this captured tree and remains unknown stack residue; actual runtime domain/provider and final LK-applied DTB still need closure. Evidence folded into `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`; no build/device action.

> Effective-DTB closure follow-up (2026-12-03): parsed saved `dtbo_a.img` (one entry at offset `0x40`; entry SHA `046273401cb1e9b3fc7a824dd154149bdfda290ad359f198b1cf8c1da2ffb26c` matching `lk-dtbo-a-entry0-20261130.dtbo`); `dtbo_b.img` is empty. `fdtoverlay` applied the only saved overlay to `lk-main-dtb-embedded-20261130.fdt` and produced bytes identical to saved `lk-main-dtb-overlay0-20261130.fdt` (SHA `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`). Effective tree has 39 `iommus` properties and no qcom DMA group/window property names; stack residue branch remains statically unknowable. Updated DMA/IOMMU report. No build/device/flash.

> MTK IOMMU ops table field map (2026-12-03): resolved exact `mtk_iommu_ops` populated slots and CFI targets against the vendor field order; includes `default_iommu_map_sg`, MTK domain/map/TLB/group callbacks, `of_xlate`, reserved-region callbacks, and null `domain_get_attr`/`domain_set_attr` at `+0x80/+0x88`. Exact `mtk_iommu_probe` stores ops address `0xffffff8009e1bcf8` into per-IOMMU state `+0x2e8`. Table is preserved in the DMA/IOMMU review; narrow probe listing SHA `31e6766a82817b1ddf255b511aa306a1cfa32af1d3eda60cf956d94d17efba19`. Device-to-domain association remains open; no build/device action.

> Attr14 source parity edit (2026-12-03): active `arch/arm64/mm/dma-mapping.c` now leaves the attr-14 output local uninitialized and retains explicit zero initialization for attr 17, following the exact Image's missing `sp+4` store and zeroed `sp` store. The window parser is still a separate helper, so reproducing exact compiler stack-slot reuse is not established. No compilation/device test; full audit/build gate remains closed.

> IOMMU API scope refinement (2026-12-03): exact 168,096-symbol factory KALLSYMS has `iommu_dma_ops`, `iommu_dma_init_domain`, cookie functions and generic mapping helpers, but no `arm_iommu_*` names / public `arm_iommu_create_mapping`, `attach_device`, or `release_mapping` APIs. Narrowed the open item: do not port the donor's public ARM mapping API as factory behavior without evidence; `dev_archdata.mapping` at the inferred `dev+0x2f0` slot remains layout-only and was not loaded in remap/unremap. Active report/status updated. This does not close MTK provider source or device-layout parity; no build/device action.

> ARM64 device-layout cross-check (2026-12-03): exact Image writes `dev_archdata.dma_coherent` at `dev+0x2e8` and accesses `of_node` at `dev+0x2f8`; the intervening 8-byte slot at `+0x2f0` is required by layout. Active candidate with `CONFIG_IOMMU_API` has an `iommu` pointer at `+0x2e0`; with `ARM64_DMA_USE_IOMMU` it places an additional pointer at `+0x2f0`, matching the observed `of_node` offset. Donor layout strongly names this slot `dev_archdata.mapping`, but its consumers/type remain unproven. Detailed report updated. No build/device action.

> Generic IOMMU DMA helper/source comparison (2026-12-03): exact `iommu_dma_init_domain` at VA `0xffffff800872efa4` takes `(domain,base,size,dev)`, validates cookie/type, derives granule/PFNs, only raises base PFN to aperture start under `force_aperture`, initializes IOVA end/base, and reserves regions. The factory does not contain the upstream “range outside capability” rejection or the donor MTK-v2 aperture replacement; removed only the upstream rejection from active `drivers/iommu/dma-iommu.c`. Exact `iommu_domain_alloc` stores vendor `is_debug_domain` and `name[32]`; MTK container list offsets establish base-domain size `0x70`. Added fields and allocator clear in active core/header. Evidence/listing hashes in the DMA/IOMMU review; no compile/device action.

> IOMMU domain-name consumer (2026-12-03): exact `__iommu_attach_device` at `0xffffff800872a7cc` calls provider attach, then if successful checks `strnlen(domain->name, 32)` and copies `dev_name(dev)` into an empty name. Restored the missing post-trace naming behavior in active `drivers/iommu/iommu.c` alongside vendor domain fields. Listing `iommu-attach-device-core-stock-disassembly-20261203.s` SHA `47c0441119952c7081e89ee51b1d1926d1a3a9d37b505897acd37cea4eba57b2`. No compile/device action.

> MTK IOMMU v2 provider/probe audit (2026-12-03): exact `mtk_iommu_domain_alloc` matches the local v2 donor's shared page-table lookup, ARM64 DMA-domain gate, `init_domain_id` selection and embedded domain return. Recovered exact factory probe body at `0xffffff8008739d24..0xffffff800873a994`: `cell-index`, two-controller bound, state allocation `0x320`, `iommu_device` offsets (`ops +0x2e8`, `fwnode +0x2f0`), list/count, conditional bus registration. Inline hardware-init slice confirms MMIO fields/values, base and secure IRQ setup, 400-byte register backup, and three bank IRQ slots. Active v2 source/Kconfig/Makefile remain missing; current upstream probe is materially different. Reports and listing hashes are in `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`; no build, boot, or flash.

> MTK IOMMU clock/power path (2026-12-03): exact Image instructions recover the inline `mtk_iommu_clks_get` in probe, `mtk_iommu_hw_clock_power_switch` at `0xffffff8008736ac4`, and `mtk_iommu_power_switch` at `0xffffff8008736df0`. Clock state is allocated as 0x30 bytes, accepts at most four OF clock names, separates literal `power` handles from clocks, and publishes `m4u_clks` at data+0x78; `poweron` is at data+0x84 and global support flag at `0xffffff800a186248`. Enable order is power then clocks; disable is clocks then power; a helper failure unwinds completed handles in the selected class. If no power handles exist, switch returns success without clock switching and hardware register initialization remains gated off. Active stock-reconstruction lacks this v2 provider path. Focused listing SHA-256 `399dd0d03b32ae52a830141d19f8d55723a8b8e5606547391429b98665904747`; full details in `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`. DT clock-name values, framework-callee identity and runtime branch remain open; no build/device/flash.

> MTK IOMMU association follow-up (2026-12-03): exact ops table and factory KALLSYMS locate non-null `mtk_iommu_add_device` (`0xffffff8008729f7c`), `remove_device` (`0xffffff800872a010`), `device_group` (`0xffffff800872a068`) and `of_xlate` (`0xffffff800872a7d8`) callbacks; saved Image slice SHA `8ac154a55babb27bc01347ebecb39a3be1e6bb7f10298a2a34e280bb5a17cf10`. The slice includes compiler-shared generic group/fwspec code and indirect callbacks, so donor ARM64 behavior is still only a candidate and device-to-domain `iommu_priv` flow remains open. Config gate is now evidenced directly: captured stock `.config` enables `MTK_IOMMU_V2` and disables `MTK_IOMMU`; active Kconfig/Makefile lack V2 symbol/object, donor V2 builds `mtk_iommu_v2.o` plus `mtk_iommu_ext.o`. No provider migration or build/device operation. Full caveats in `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`.

> MTK IOMMU `of_xlate` exact body (2026-12-03): decoded ops-slot CFI thunk `0xffffff8009255bb8` to implementation `0xffffff800873c740`. It rejects `args_count != 1`, uses `dev->iommu_fwspec` (`dev+0x368`), resolves `args->np` to a platform device if `iommu_priv` is empty, copies platform drvdata (`pdev+0xc8`) into `iommu_priv` (`fwspec+0x10`), then calls `iommu_fwspec_add_ids(dev,args->args,1)`. The controller-pointer write is now proven; null lookup warning/trap and subsequent group/domain selection remain open. Narrow listing SHA `2f84d2a068d390089737ae64c4390c2278488ed4543ce06b40750e2ab1b5001d`; detailed field/branch notes in `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`.

> MTK IOMMU `device_group` callback follow-up (2026-12-03): slot `+0x78` CFI thunk `0xffffff800925d13c` reaches `0xffffff800873bfd0`. Exact reads confirm `dev+0x368` fwspec, `fwspec+0x10` provider data, controller ID `data+0x318` copied to global `0xffffff800a186290`, pgtable pointer `data+0x70`, shared pgtable global `0xffffff800a186240`, and splitting request ID at `fwspec+0x1c` into `[9:5]`/`[4:0]` for helper `0xffffff8008739bb4`. The body walks provider/group structures and initializes IOVA state; full field names/error unwinds and per-client runtime success remain open. Listing SHA `6969d0a60b41f019755dd049e4a0b3e1de9d203f5e97b0d62f6e7a2c20597804`; report has offsets and limits.

> MTK IOMMU `add_device`/`remove_device` exact bodies (2026-12-03): CFI thunks `0xffffff800927296c` / `0xffffff800926b288` reach implementations `0xffffff800873bee4` / `0xffffff800873bf78`. `add_device` checks fwspec ops identity, links `data+0x2d8` to the client, gets the generic IOMMU group, propagates group errors and drops the success reference. `remove_device` applies the same fwspec/ops guard, unlinks, removes the group device and frees fwspec. Both match donor ARM64 order/branches. Focused listing SHA `9ab0ed9637f97308f2929aee6305fa424f24d1154b13bc38839933913d35a3e9`; group/domain internals remain under exact review.

> MTK IOMMU domain selection and group unwind (2026-12-03): exact helper `__mtk_iommu_get_domain_id` at `0xffffff8008739bb4` rejects larb IDs above 23, checks port bits against ten `0xe0`-byte records at `0xffffff8009a68f80`, returns domain ID 0–9 or sentinel 10. `device_group` splits request ID `[9:5]`/`[4:0]`, then links a new domain into `pgtable->m4u_dom` after setting `domain_count`/`init_domain_id` at pgtable offsets `+0x74/+0x78`; list head starts `+0x60`, domain list node is `+0x90`. After `iommu_get_dma_cookie` failure, Image frees group/domain but leaves the linked list/count state; invalid IOVA boundary cleanup also shows no visible cookie release/list/count rollback. This mirrors donor cleanup and must be preserved for parity absent contrary evidence. Domain-ID slice SHA `d50bb5cb61a193e24f972db69597186c3298a27768a953bf88096ae175708413`; group listing SHA `6969d0a60b41f019755dd049e4a0b3e1de9d203f5e97b0d62f6e7a2c20597804`. Per-client mapping for the saved effective tree is now statically closed at the first-ID/domain-mask level (see the next entry); #103's final DTB and probe success remain open.

> Effective-LK-tree domain mapping (2026-12-03): decompiled the saved effective tree (main DTB plus saved overlay) and applied exact Image port masks to each `iommus` property's first request ID, the ID actually read by `device_group`. All 39 provider-backed entries map to domains 0–7; none returns sentinel 10. Counts: controller 0 domains 0/1/2/3/4 = 12/6/13/1/1; controller 1 domains 5/6/7 = 1/3/2; domains 8/9 unused. Both provider nodes have one IOMMU cell and `power` clock-name entries (controller 0 also has `disp-iommu-ck`), so the Image will enter hardware init if clock acquisition succeeds. Inventory: `early-boot/mtk-iommu-effective-dtb-domain-map-20261203.tsv`, SHA `9fe1d359e1d27f5600363091447de700f451a3d2f0c438c2bc1345cf73fc282a`. This is the saved tree, not proof of #103's final DTB or successful client probe/clock acquisition.

> Correction — MTK IOMMU attach/detach debug gate (2026-12-03): the prior entry incorrectly described global byte `0xffffff8009f708ba` bit 2 as selecting logging *instead of* port-mask updates. Re-reading both paths shows it gates only `__dynamic_dev_dbg` (`0xffffff800867405c`); the branch rejoins the loop, and OR/BIC port-mask updates always occur. KALLSYMS places `mtk_iommu_config.descriptor` at `0xffffff8009f70898`, immediately before the byte, supporting the dev_dbg association. The byte's exact field/key identity remains unproven. Updated `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`; exact callback listing SHA remains `a63b85cf2a65cb2d2acb7b1978420171db00d5e30f12dbb8fee0a17b20392be4`.

> MTK IOMMU domain allocation and attach/detach (2026-12-03): exact factory `domain_alloc` at `0xffffff800873b9a0` accepts only type 3, looks up `pgtable->init_domain_id` in the existing list, and returns the embedded domain; this matches the ARM64 donor shape. Exact `attach_dev`/`detach_dev` at `0xffffff800873bad4`/`0xffffff800873bbac` iterate all fwspec IDs, split larb/port, then OR/clear the port bit at `data + larb*16 + 0xd8`; attach returns `-ENODEV` for null priv, detach no-ops. The `0xffffff8009f708ba` bit-2 branch gates only `__dynamic_dev_dbg`, then rejoins the mask-update path. KALLSYMS locates `mtk_iommu_config.descriptor` at `0xffffff8009f70898`; stock `.config` has `CONFIG_MTK_SMI_EXT=y`. Saved attach/detach listing SHA `a63b85cf2a65cb2d2acb7b1978420171db00d5e30f12dbb8fee0a17b20392be4`. No migration/build/device/flash. Full audit: `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`.

> MTK IOMMU domain_free (2026-12-03): exact factory body at `0xffffff800873ba40` reads pgtable through embedded-domain `+0x78`, calls `iommu_put_dma_cookie`, frees domain container, decrements count under pgtable lock, and when count reaches zero frees io-pgtable ops (`pgtable+0x58`) and pgtable. It visibly does not unlink `dom->list` before `kfree(dom)`; when count remains nonzero, the list is left with a freed entry. Donor code has the same cleanup shape; runtime caller/lifetime consequences remain unproven. Listing SHA `bc60e9bd3087957189fbdc0c0bf716b9dc2b6ff1d8aec6abca07aa7fc0d19a4f`. No build/device/flash.

> MTK IOMMU IOVA/IOTLB callbacks (2026-12-03): factory `iova_to_phys`, `map`, `unmap` at `0xffffff800873b90c`, `0xffffff800873bc78`, `0xffffff800873bd34` load pgtable from domain+`0x78`, lock pgtable+`0x70`, and invoke CFI-checked io-pgtable ops at `+0x10/+0/+8`; returns are passed through. `iotlb_flush_all` at `0xffffff800873bdd8` traverses controllers under register locks; its exact write sequence is resolved in the immediately following entry. `iotlb_range_add` delegates to `iommu_iotlb_gather_add_page`; `iotlb_sync` is a no-op. Combined listing SHA `8fcd7ed8431ccf2f1b1e8352593fbf4991ad0e531cd924359b9fdaecb802e509`. Donor shape matches these generic operations; generic ARMv7S implementation and boot-path reachability remain open. No build/device/flash.

> MTK IOMMU flush-all exact MMIO path (2026-12-03): refined factory callback `0xffffff800873bdd8` from listing `mtk-iommu-domain-map-iotlb-stock-disassembly-20261203.s` (SHA `8fcd7ed8431ccf2f1b1e8352593fbf4991ad0e531cd924359b9fdaecb802e509`). It walks the controller list at Image VA `0xffffff8009e1bc08`, bounded by list head and count `0xffffff800a106254`; per node controller base is `node-0x308`, reg-lock is `node-0x288`, with lock/unlock calls at `0xffffff80091c2ba8`/`0xffffff80091c2cec`. It skips null/error MMIO base. When byte `controller+0x24` is nonzero, writes 3 to `base+0x2c`, 2 to `base+0x20`, then `dsb st`; zero skips these writes. Register offsets/values align with donor-family invalidate-selection/full-invalidate constants, but donor layout does not identify the state byte, so its field name remains unresolved. No build/device/flash.

> MTK IOMMU factory ARMv7S allocator config (2026-12-03): in `device_group`'s no-existing-pgtable path, exact call at `0xffffff800873c3b4` invokes allocator target `0xffffff8008730c9c` with format 4 (`ARM_V7S`), config at shared pgtable+`0x08`, and controller-data cookie. Image config fields: quirks `7`, conditionally `15` if data+`0x2d0` byte is set; page-size bitmap `0x01111000` from VA `0xffffff8009e1be00`; IAS/OAS `34/35` (`0x0000002300000022`); TLB ops pointer `0xffffff8009a69b58`; iommu_dev from data+`0x30`; ARMv7S TTBR/TCR/NMRR/PRRR fields zero before allocator entry. KALLSYMS confirms `mtk_iommu_gather_ops` at that address; its callbacks are dummy flush-all/add-range/sync CFI thunks at `0xffffff800926234c`, `0xffffff8009252eb0`, `0xffffff800926217c`, targeting `0xffffff800873701c`, `0xffffff800873c7cc`, `0xffffff800873c7d0`. The real provider `flush_iotlb_all` at `0xffffff800873bdd8` remains separate and performs the controller-list MMIO path. Enum/config corroboration is local 4.19 header; stock config has `CONFIG_IOMMU_IO_PGTABLE_ARMV7S=y` and `CONFIG_MTK_IOMMU_PGTABLE_EXT=34`. Quirk meanings 7/15 match ARM_NS|NO_PERMS|TLBI_ON_MAP and conditional ARM_MTK_4GB. Probe stores data+`0x2d0` from a `>4GiB` comparison; this directly identifies the conditional flag as `enable_4GB` (probe listing SHA `f905a7f299cbf8e1c81eec759eba57df8403852438a5bb77670c7bffa83bc5bb`). Full evidence in `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`; listing `mtk-iommu-device-group-stock-disassembly-20261203.s`, SHA `6969d0a60b41f019755dd049e4a0b3e1de9d203f5e97b0d62f6e7a2c20597804`. No build/device/flash.
> Factory ARMv7S callback/source audit (2026-12-03): KALLSYMS names bodies `arm_v7s_alloc_pgtable` (`0xffffff8008730fc8`), `free_pgtable` (`0xffffff800873126c`), `map` (`0xffffff8008731444`), `unmap` (`0xffffff8008731638`), `iova_to_phys` (`0xffffff8008731684`), and `switch_acp` (`0xffffff800873179c`). `io_pgtable_arm_v7s_init_fns` at `0xffffff8009e1ba00` points through alloc/free CFI thunks `0xffffff80092558b8`/`0xffffff8009259d04`; ops callbacks use CFI thunks map `0xffffff8009251b80`, unmap `0xffffff8009253cf4`, iova-to-phys `0xffffff8009256e58`, switch-acp `0xffffff8009251ef4`. Allocator allows IAS<=34/OAS<=35, validates quirks and requires NO_PERMS with ARM_MTK_4GB. Factory map with no READ/WRITE returns 0; otherwise validates/aligned 34/35-bit addresses and invokes `__arm_v7s_map`. Quirk TLBI_ON_MAP calls dummy gather add/sync callbacks; without it executes `dsb st`. Unmap bounds by IAS; translation reconstructs high PA bits when ARM_MTK_4GB is set. Current active reconstruction remains generic upstream `ARM_V7S_ADDR_BITS=32`; donor custom `CONFIG_MTK_IOMMU_PGTABLE_EXT=34` is a candidate but not yet fully audited for exact parity. Listing `early-boot/armv7s-io-pgtable-stock-disassembly-20261203.s`, SHA `effeab1eaabd82137e10d575688995635277638a1f3f9da65a4ff668d6b32b09`; full details in DMA/IOMMU review. No build/device/flash.
> ARMv7S MTK descriptor encoding confirmed (2026-12-03): factory `__arm_v7s_map` at `0xffffff8008731e10` sets PTE bit 9 for PA bit 32, bit 4 for PA bit 33, and bit 5 for PA bit 34 when ARM_MTK_4GB is enabled; factory translation reverses these bits. This matches donor macros `ARM_V7S_ATTR_MTK_PA_BIT32/33/34` exactly by bit position and strongly confirms donor encoding. Listing `early-boot/armv7s-map-helper-stock-disassembly-20261203.s`, SHA `2da7537b986b728afa1ab4f44fb591c2a0dc48ed14d4b4a8cb21294539aed4e7`. No build/device/flash.
> ARMv7S root-table/TCR setup confirmed (2026-12-03): factory allocator creates 1-KiB L2 cache, sets TCR `0x20`, NMRR `0x40004000`, PRRR `0x800b8204`, requires root-table PA 64-KiB alignment, and writes TTBR0 `low32|0x6a`, TTBR1 `PA>>32`. At IAS 34, 16,384 root entries require 64 KiB; this matches donor's extension alignment formula and WBWA/TTBR macros. Detailed disassembly and comparisons are in DMA/IOMMU review and `early-boot/armv7s-io-pgtable-stock-disassembly-20261203.s`. No build/device/flash.
> ARMv7S page-table DMA allocation (2026-12-03): factory `__arm_v7s_alloc_table` at `0xffffff8008731b50` allocates 64-KiB level-1 and 1-KiB level-2 tables, requires table PA to fit the 32-bit descriptor pointer, then (factory quirks omit NO_DMA) maps each table DMA_TO_DEVICE through the IOMMU controller device and rejects any non-identity DMA address; failure unwinds/unmaps. Donor source follows the same checks. This creates a concrete dependency on controller-device DMA ops during shared pgtable construction; successful runtime callback behavior remains open. Listing `early-boot/armv7s-table-alloc-stock-disassembly-20261203.s`, SHA `7b2ce542dd64dec455c4fe58a0009d62bb567d12108e8bd633b610bc148408b9`. No build/device/flash.
> ARMv7S PTE DMA sync/tracker (2026-12-03): factory `__arm_v7s_pte_sync` at Image offset `0x6b24cc` takes `(ptep,num_entries,cfg)`, skips when NO_DMA, otherwise syncs `num_entries*4` bytes via `cfg->iommu_dev` at cfg+`0x20` with `DMA_TO_DEVICE`. Exact Image has one-shot tracker globals at offsets `0x2106210/218/220/228` (expected DMA target, count, IOVA, level); map/unmap set them before PTE updates, sync helper checks target after DMA operation, warns on mismatch, then clears all values. Restored this diagnostic sequence into active reconstruction `drivers/iommu/io-pgtable-arm-v7s.c`; source is compared against both exact Image slice and donor. No build/runtime verification. Listing `early-boot/armv7s-map-helper-stock-disassembly-20261203.s`, SHA `2da7537b986b728afa1ab4f44fb591c2a0dc48ed14d4b4a8cb21294539aed4e7`.
> ARMv7S 34-bit build-path gap (2026-12-03): rechecked the active reconstruction after the PTE tracker change. Its `drivers/iommu/Kconfig` lacks both `MTK_IOMMU_V2` and `MTK_IOMMU_PGTABLE_EXT`, and the BL8000 defconfig lacks `CONFIG_MTK_IOMMU_PGTABLE_EXT=34`; active `io-pgtable-arm-v7s.c` still selects generic 32-bit indexing/IAS limits. Stock config inventory records value 34 and exact Image config records IAS/OAS 34/35. This is an unresolved source/config blocker; donor Kconfig/implementation remain candidates pending line-by-line Image audit. No build or runtime verification.
> ARMv7S 34/35-bit source reconstruction update (2026-12-03): supersedes the preceding gap snapshot. Added `MTK_IOMMU_V2` and `MTK_IOMMU_PGTABLE_EXT` Kconfig declarations and stock `=34` defconfig setting. Active `io-pgtable-arm-v7s.c` now selects a 34-bit IOVA index/table-size layout, accepts IAS/OAS 34/35, bounds map/unmap inputs using cfg widths, encodes/restores PA bits 32/33/34 at the Image-confirmed descriptor positions 9/4/5 under ARM_MTK_4GB, splits TTBR low/high words, and checks root PA alignment to 64 KiB with cleanup on failure. This is bounded by stock Image allocator/map/helper evidence and stock config inventory; Kconfig dependency shape is taken from donor as a candidate. Static inspection only; no Kconfig resolution, compile, test, device interaction, or flash. Remaining audit: split/contiguous mapping and unmapping semantics, width/alignment failure parity and log strings, table descriptor/setup paths, and generated source/config closure. Detailed review in `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`.
> Correction — ARMv7S L1/L2 table PA handling (2026-12-03): supersedes the blanket 32-bit table-PA claim in the earlier allocator entry. Exact `__arm_v7s_alloc_table` branch at `0x6b1bf0..0x6b1c18` rejects high-word PA only when `level==1`; level-2 continues through DMA mapping and may use identity-mapped memory above 4 GiB. In `__arm_v7s_map`, the ARM_MTK_4GB path encodes high L2-table PA bits in the parent descriptor at bits 9/4/5. Active reconstruction now limits the `phys <= 32-bit` rejection to L1, adds the encoded bits in `arm_v7s_install_table`, and restores them in cfg-aware `iopte_deref`; free/unmap/translation callers pass cfg. Root remains subject to Image's separate 64-KiB alignment check. Above-35-bit L2 PA behavior and exact error/log parity remain open. Listing `early-boot/armv7s-table-alloc-stock-disassembly-20261203.s` SHA `7b2ce542dd64dec455c4fe58a0009d62bb567d12108e8bd633b610bc148408b9`; map-helper slice SHA `2da7537b986b728afa1ab4f44fb591c2a0dc48ed14d4b4a8cb21294539aed4e7`. No build, tests, device access, or flash.
> ARMv7S L1 block-split unmap dataflow (2026-12-03): exact `__arm_v7s_unmap` listing `early-boot/armv7s-unmap-stock-disassembly-20261203.s` SHA `2bcd7bc40f0ae4986a8cbaa0dfffe1537ac2fa86511fa66236b803dc877501f5` confirms the L1 split call to `arm_v7s_prot_to_pte(prot, 2, cfg, 0)` (`x3=xzr`, offset `0x6b2a44`). The L2 fill increments the generated PTE by unmap `size` and omits a visible OR/add of the old block PA; on this path the still-mapped entries therefore appear to be rebuilt from PA zero. Treat as exact factory behavior/likely defect, not valid mapping intent. Active reconstruction currently mirrors this. Distinct contiguous paths, install race, failure cleanup, and log parity remain open. Detailed evidence added to `arm64-dma-iommu-source-gap-review-20261203.md`. No compile, tests, device access, or flash.
> ARMv7S contiguous-entry unmap path (2026-12-03): the same exact Image body re-reads a contiguous PTE under `data+0x90` split lock, clears the level-specific contiguous encoding, expands the full 16-entry group into ordinary descriptors at one block-size stride, syncs 16 entries via `__arm_v7s_pte_sync`, performs a full-group TLB-gather flush/sync, releases the lock and retries the requested unmap. This structurally matches active `arm_v7s_split_cont`; exact marker arithmetic/race and log parity still need comparison. Details in `arm64-dma-iommu-source-gap-review-20261203.md`, raw listing SHA `2bcd7bc40f0ae4986a8cbaa0dfffe1537ac2fa86511fa66236b803dc877501f5`. No build, tests, device access, or flash.
> ARMv7S split/unmap race and marker parity follow-up (2026-12-03): supersedes the prior open items for L1 split allocation/race and contiguous marker arithmetic. Factory confirms level-1 bit-18 removal and `i<<20` expansion; level-2 restores XN 15->0 and TEX 12..14->6..8, changes type 01->10, then expands by `i<<12`. The split path returns 0 on L2 allocation failure; after compare-exchange loses, it frees its candidate table and retries on the already-installed table, or returns 0 if the competing parent is not a table. Successful install flushes the requested range and returns `size`. These paths match active source; only exact diagnostic strings and remaining unmap branches are open. Detailed analysis in `arm64-dma-iommu-source-gap-review-20261203.md`, raw listing SHA `2bcd7bc40f0ae4986a8cbaa0dfffe1537ac2fa86511fa66236b803dc877501f5`. No build, tests, device access, or flash.
> ARMv7S unmap diagnostic parity (2026-12-03): exact unmap Image calls pass source line values 812 (split L2 entry log, offset `0x6b2aec`), 827 (lost table-install race, `0x6b3060`), and 865 (invalid PTE, `0x6b2c04`). Invalid-PTE path additionally invokes `iova_to_phys` for the failing IOVA before returning 0. Restored all three `pr_notice` calls and translation side effect in active stock-reconstruction `io-pgtable-arm-v7s.c`; explicit source-line constants preserve factory values despite different reconstructed line layout. Other driver diagnostics remain unaudited. Raw listing SHA `2bcd7bc40f0ae4986a8cbaa0dfffe1537ac2fa86511fa66236b803dc877501f5`. No compile, tests, device access, or flash.
> ARMv7S ordinary unmap traversal static comparison (2026-12-03): full `__arm_v7s_unmap` listing now matches active control flow for level-overrun return, invalid-PTE diagnostics, contiguous split, positive-entry clearing/sync, table-child partial-walk flush and free, leaf flush, L1 block split, high-address table dereference, and recursive descent. TLB provider callback runtime behavior is not proven by this comparison. No build, tests, device access, or flash.
> MTK IOMMU v2 Kconfig correction (2026-12-03): factory `.config` has `MTK_IOMMU_V2=y`, `MTK_IOMMU` unset, and enables IOMMU_API/DMA, ARMv7S pgtable, MEMORY and MTK_SMI. Removed the active v2 option's incorrect `select MTK_IOMMU` (which would enable the upstream provider) and selected those factory-enabled framework options. The build graph remains incomplete: active IOMMU Makefile has no V2 object rule and reconstruction lacks `mtk_iommu_v2.c`/`mtk_iommu_ext.c`. Donor implementations remain unverified comparisons. Full correction/gap in `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`; no Kconfig resolution or build.
> MTK v2 provider-state layout follow-up (2026-12-03): factory device-group reads `enable_4GB` at `data+0x2d0`; probe establishes `iommu_device +0x2d8`, `plat_data +0x300`, list +0x308 and `m4uid +0x318`. Donor SMI layout's 32 larb slots are needed to approach these offsets; corrected active `MTK_LARB_NR_MAX` from 16 to 32 and represented the remaining factory-private 0x14 bytes as opaque padding before `enable_4GB`. The gap's semantics remain unknown. Evidence and limitations are in `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`. No compile/test/device action.
> MTK v2 domain-free candidate comparison (2026-12-03): factory `mtk_iommu_domain_free` confirms ARM64 candidate order: release DMA cookie from embedded domain, free domain container, decrement shared pgtable domain count under lock, and free io-pgtable ops plus shared pgtable only when count reaches zero. The callback's `domain+0x78` load is container `dom->pgtable +0x80`. This closes parity for that candidate callback only; active provider translation unit/build wiring remains absent. Evidence in DMA/IOMMU review. No build/test/device action.
> MTK v2 ARM64 add/remove-device callbacks (2026-12-03): exact factory callbacks match donor ARM64 branches: verify fwspec ops, link/unlink `iommu_device` at provider offset `+0x2d8`, get/put group with `PTR_ERR` propagation, generic group removal and fwspec free. Call timing remains outside this callback parity check; v2 translation unit/build wiring is still absent. Detailed review in DMA/IOMMU report. No build/test/device action.
> MTK v2 of_xlate candidate parity (2026-12-03): factory callback matches donor validation, platform-device lookup, `platform_get_drvdata` storage, and one-cell `iommu_fwspec_add_ids` flow. Donor `of_node_put` compiles to a no-op because `CONFIG_OF_DYNAMIC` is absent in the factory config. Missing-node branch warns/traps (`brk #0x800`) before `-EINVAL`; runtime recovery is not claimed. Active v2 unit/build wiring remains absent. See DMA/IOMMU review. No build/test/device action.
> MTK v2 ARM64 device_group candidate comparison (2026-12-03): completed branch-level comparison of factory group callback with donor `device_group` plus inlined IOVA-group creation. Allocation size, domain ID validation, shared count/list/cookie/geometry/owner sequence, existing-group reference and factory unwind quirks agree; shared-table config excludes donor's private `dom->data` assignment. This establishes callback parity only; active provider source and build graph remain absent, as does runtime caller/lifetime verification. Detailed evidence in DMA/IOMMU review. No build/test/device action.
> MTK v2 reserved-region callbacks (2026-12-03): saved focused Image disassembly and matched get/put callbacks to donor logic. Factory record stride/fields are `0xe0`, starts +0x18, sizes +0x48, type +0x78; six slots implement REMOVE=1 and STAY=2 reserved intervals; put safely frees list entries. This closes callback source parity, not runtime domain selection or provider restoration. Raw listing SHA `39b9514cc269021819f9231365a919c7881aa87dd5b54336d6b8670ce46b5b14`; no build/test/device action.
> MTK v2 architecture DMA Kconfig selector (2026-12-03): stock `.config` includes `ARM64_DMA_USE_IOMMU=y`; active v2 option now selects the ARM or ARM64 DMA/IOMMU integration conditionally, alongside prior factory framework selects. Corrected stale comment implying the generic MTK provider is also enabled; factory config disables it. No Kconfig resolution/build; provider sources remain absent.
> MTK v2 platform remove callback (2026-12-03): saved Image slice and matched ARM64 donor order: null drvdata returns 0; otherwise sysfs remove/unregister, conditional bus IOMMU clear, conditional IRQ release when a power handle exists, then component-master deletion. Raw listing SHA `4052be0e8520c85e582acf76bc63899fafb8b95d251902289eea7b5222c3df82`. Callback runtime use is unverified; no build/test/device action.
> MTK IOMMU initcall (2026-12-03): exact Image `mtk_iommu_init` registers driver `0xffffff8009e1bc18`, logs failure or calls debug init on success; initcall table places it at `subsys_initcall` level 4, matching active donor branch and excluding disabled `IOMMU_OF_DECLARE` path. Probe timing remains device-dependent. Raw listing SHA `8d860a33109eb4d9761158f309963e164464278717aaa577e7ecebf1c8600efd`; no build/test/device action.
> MTK IOMMU factory symbol inventory (2026-12-03): extracted a provider-focused 121-entry index from the exact factory KALLSYMS/Image hash, covering named symbols, CFI thunks, tables and globals. It is a navigation artifact, not proof all bodies are audited. Index SHA `f54812a93764360f730d3237899a25aafaf5eef5450bac8cde1e595a8a35f9ed`.
> MTK v2 page-table base helpers (2026-12-03): exact listings confirm shared-pgtable fallback, ARMv7S TTBR0/TTBR1 offsets, 34-bit high-word bound, 64-KiB root mask and `-1/-2` failure returns; both public/helper candidate bodies match. Listing SHA `5f9dc2f16cb21c974d12d2a9868117fa23f6c23631178de4b360c9a6c846c74e`. No build/test/device action.
> MTK v2 shared-pgtable/client-ID APIs (2026-12-03): factory set_pgtable stores global shared table; get_port_id null/missing-provider fallback is GPU pseudo-port 1023; get_boundary_id scans ten 0xe0-byte records, uses larb mask at `+0x7c+4*larb`, returns boundary `+0x78` only for values 0..3, else -1. Candidate logic/constants match; per-client runtime use not established. Listing SHA `dcf9c979892b5b1715a41b972bbc731bbc0209906770a9ca08e5e92a4ca058bd`.
> Factory pseudo-M4U initcall/source gap (2026-12-03): stock config enables `MTK_PSEUDO_M4U=y`; active reconstruction lacks its Kconfig option and driver directory despite ION call sites. Factory `mtk_pseudo_init` runs at device-initcall level 6, registers pseudo-port driver then pseudo driver; first failure unregisters pseudo driver and returns `-ENODEV`, second failure returns `-ENODEV` without rolling back the first registration. Matches donor init sequence. Device probe/matching path still open. Listing SHA `11bd70c7fbe1192057e92feef636d27f6c30efcf7fb8f206cbb0e5c4aa9d63bc`.
> MTK pseudo-M4U probe audit (2026-12-03): compared factory `pseudo_probe` and `pseudo_port_probe` listings against donor candidates. Factory pseudo probe defers on SMI-ext/LARB readiness, allocates `m4u_device`, creates `/proc/m4u`, maps IOMMU/LARB MMIO, clock-cycles LARBs/configures ports and obtains ION client; pseudo-port probe uses 256 MiB max segment, stock extended IOVA mask 35-bit, 21 real-LARB slots (`0x98` stride) plus six fake slots. Exact listings: `pseudo-m4u-probe-remove-stock-disassembly-20261203.s` SHA `4c152d6d1e79596a49d2e20580d89c9bb5de97c1f6efbfee2311081182723b82`; `pseudo-m4u-port-probe-remove-stock-disassembly-20261203.s` SHA `2bfc7fc21054c15055d0f0b0138e2b53afa1efce920ec2ebeac56b90379d0202`. Probe-body static shape aligns with donor, but factory `pseudo_remove`, full error unwind, and #103 DT/binding/runtime proof remain open; active driver/Kconfig/Makefile source gap remains. No build/test/device/flash.
> MTK pseudo-M4U remove callback follow-up (2026-12-03): factory `pseudo_remove` listing now confirms conditional `proc_remove`, `pseudo_put_m4u_client` (`0xffffff8008b90574`), ION client's `count` read at `+0x38` for log, and `pseudo_destroy_client` (`0xffffff8008b911c4`), then return 0. This matches donor ordering. Listing SHA `79521e8499cf0b845f78f8947945fd29404cb1d039ba23af6234fa23ba08be6f`; helper internals and complete probe unwind remain open.
> Pseudo-M4U stock-control runtime cross-check (2026-12-03): saved `pstore-after-stockkernel-dtbo-control.txt` shows factory pseudo-port probe success for 20 IDs (0,1,2,4,7,9,11,13,14,16–20,22–27), then `pseudo_probe done` at ~0.756 s. `SESSION_CONTEXT.md` identifies this as stock-kernel + recovery ramdisk + corrected-DTBO control. This proves binding/probe success for that control environment, not the distinct #103 DT/runtime. No new device operation.
> Pseudo-M4U ION-client lifecycle (2026-12-03): exact Image bodies for `pseudo_create_client`/`pseudo_get_m4u_client`/`pseudo_put_m4u_client` and `pseudo_destroy_client` now compared with BL8000 candidate. Stock client is 0x40 bytes, list head at +0x28, count at +0x38; create initializes PID/TGID and mutex, get lazily publishes/increments, put decrements only, destroy drains mappings outside lock then frees. Listings SHA `9eb2bb9d2340d15b7d0f12fe089f718890ff4692fa3eedaf4b946b1f67527c12` and `13061cbe0177d443352b407867b1786b2626472ae9f28b21bf9c5c22cb876896`. Pseudo IOMMU mapping/deallocation helpers and source/build wiring remain open.
> Pseudo-M4U dependency-closure correction (2026-12-03): the active tree has generic `drivers/memory/mtk-smi` only; `MTK_SMI_EXT`, `smi_public.h`, and MT6877 `mach/pseudo_m4u.h` / `_plat.h` are absent. Stock config enables both `MTK_SMI_EXT` and `MTK_PSEUDO_M4U`, and audited pseudo-probe calls depend on the SMI-ext startup/LARB clock API. Target defconfig currently declares neither. Therefore restoring only pseudo-M4U object/source would not reproduce its prerequisites; the SMI-ext subtree/API/config must be reconstructed too. No compile/build was attempted.
> Factory pseudo-M4U deallocation path (partial, 2026-12-03): exact Image slice `pseudo-m4u-dealloc-path-stock-disassembly-20261203.s` (SHA-256 `004001018048fe60bbe8dff92fb2a05d63f1f8874c0ebf0ee4afaab4dc7f178f`) covers the common `__pseudo_dealloc_mva` body at offset `0xb10918` and list find/delete helper at `0xb10e28`. Separate exact wrapper listing `pseudo-m4u-dealloc-wrapper-stock-disassembly-20261203.s` (SHA-256 `0bb8680a97379872808a00ca24a355dba2d844a1e0e1c8a7def67f19d8fc5f4f`) covers `pseudo_dealloc_mva` at `0xb1105c`: it detaches the client record under mutex, aligns VA/size and invokes common deallocation; it frees the detached record only on success. Common path performs DMA SG unmap with BIDIRECTIONAL + SKIP_CPU_SYNC and page release under the reviewed conditions. Broad donor logic aligns; helper internals and complete diagnostic/compiler-branch parity are open. REA procedure search timed out at host 450-second deadline, not retried unchanged; bounded Image objdump used. No build/test/device/flash.
> Factory pseudo-M4U port-to-device lookup (2026-12-03): Image function at offset `0xb0c3f4` (`0xffffff8008b8c3f4`) matches donor candidate `pseudo_get_larbdev`: parses larb/local-port fields, bounds larb to 0..26 and local port <32, selects 21 real LARB entries or scans six fake entries (each with 32 port IDs) using 0x98-byte records, and returns the selected device pointer. Image `ubfx`/`and` operations match MT6877 `MTK_IOMMU_TO_LARB` / `MTK_IOMMU_TO_PORT` macros. Config-specific 32-bit OVL fallback is absent in this 34-bit factory configuration. Exact function listing SHA-256 `e68624aeebb3eee154c541126efcb7c0f532525fad478064f25128f631c13954` ends at next KALLSYMS function offset `0xb0c62c`. NULL-result handling by callers remains open; no source change/build/test/device/flash.
> MTK_SMI_EXT pseudo-M4U readiness chain (partial, 2026-12-03): exact KALLSYMS functions `smi_mm_first_get`/`smi_bus_prepare_enable`/`smi_bus_disable_unprepare` are at Image offsets `0x9de27c/0x9de290/0x9de564`; `smi_mm_first_get` returns `smi_mm_first != 0`, while bus clock-on bounds 29 devices, defers when device state is absent, and enables common ID 21 before LARB IDs. Exact `smi_register` body at `0x9df494` writes all ones to the readiness word after SMI subsystem setup. A direct-call scan of the exact Image confirms `mtk_smi_dev_probe` (`0x7f6644`) calls `smi_register` at `0x7f6c38` once `count_number == smi_dev_number + 1`. KALLSYMS initcall entries place `mtk_smi_init` at level 3 and `smi_late_init` at level 7. Listings: bus/readiness SHA-256 `c6910f67f93d5f91cb620fe36d8a6023ac37159bccd26fbde8575ce4fc6579fd`, registration `2c504ee799410b519dd723bf3ae555f9efd4b232285f96a42a1eaed8160b6bfe`, device probe `852b0c4eddf39d11eee3434a3c54f984c56d2372b626a5993bd1d0e1b19433fe`. Donor logic is broadly consistent; full probe/clock source parity, ordering, and active SMI_EXT build closure remain open. No source change/build/test/device/flash.
> Pseudo-M4U probe failure flow (2026-12-03): complete static callback comparison now closes the visible Image return/unwind branches against donor `pseudo_probe`: early readiness defers; alloc/proc/client failures return `-ENOMEM/-ENODEV` with the same leaked/unwound state; missing v0 node only logs and proceeds; missing LARB/clock errors continue. TEE/display-notifier and dynamic-debug config variants remain outside the closed comparison, and failure branches are untested. Stock runtime success is separately proven. No source/build/device action.
> MTK SMI probe wrappers (2026-12-03): exact factory `mtk_smi_common_probe` at offset `0x7f6494` and `mtk_smi_larb_probe` at `0x7f6cbc` match donor probe accounting: common initializes expected count from `smi_get_dev_num`, reads SMI ID/count and allocates the array; both wrappers increment the arrival count and call `mtk_smi_dev_probe`. Listings SHA-256 `73e6b7be91c2ef0c5a487219bd8a2958663840e5e838ad32a3b01d15b53475a5` and `5fc9d221d98d28934ffef1800b7e9c2a59874b19b7ab862a2c7e270e62e8f248`. Actual DT node count/order and helper subpaths remain open. No source/build/device action.
> MTK SMI driver initcall registration (2026-12-03): exact Image `mtk_smi_init` at offset `0x1bdf1f8` plus level-3 initcall table matches donor order: register common driver, then LARB driver; on second registration failure unregister common and return the error. Listing SHA-256 `665e07eab5467936ab7438a057c01ac8f6e21a0cd864aee3faba59d8fc986380`. This closes the registration helper only; provider probe ordering and SMI_EXT build closure remain open. No source/build/device action.
> SMI readiness runtime check (2026-12-03): saved stock-control pstore logs `pseudo_probe: 1` at 0.750214 s, confirming `smi_mm_first_get()` was true before pseudo-M4U setup. It then logs absent LARB nodes 3, 5, 6, 8, 10, 12 and 15 as skipped and reaches `pseudo_probe done`. This validates readiness and absent-node continuation in that stock-control environment only; no #103 claim/device action.
> MTK SMI clock helpers (2026-12-03): exact `mtk_smi_clk_enable`/`mtk_smi_clk_disable` at offsets `0x7f6130/0x7f627c` match donor behavior: validate state/dev/clock array; enable clocks 1..n-1 ascending with reverse rollback on error, increment refcount on success; disable decrements and releases descending. Listing SHA-256 `c49218ccd0deb1db57c3d16496a566c662cca949fe2e9a47beaeb1d9ac01d401`. Clock framework internal behavior and runtime error/refcount paths remain open. No source/build/device action.
> SMI bus-level clock ordering (2026-12-03): Image `smi_bus_prepare_enable` inlines donor `smi_unit_prepare_enable`: clock 0 `clk_prepare_enable`, then `mtk_smi_clk_enable` for remaining clocks, releasing clock 0 if stage two fails. Disable runs the remaining-clock helper then clock 0. Call-target lookup resolves the exact Image targets to clock prepare/enable/disable/unprepare functions. Framework internals remain outside this comparison. Lookup artifact `smi-clock-call-targets-kallsyms-20261203.txt`; no source/build/device action.
> Pseudo-M4U LARB clock wrappers (2026-12-03): exact factory functions `larb_clock_on/off` at offsets `0xb0c62c/0xb0c814` (`0xffffff8008b8c62c/0xffffff8008b8c814`) match donor behavior: bounds IDs to 0..20, skip absent/`m4u_none` devices, call SMI_EXT bus prepare/disable helpers where a clock-name entry exists, normalize on-error to -1, and only log off-error. `config_mtcmos` is unused. Listing SHA-256 `fe6f65c0b632896708e24bb69f57041710797cf47ab5c3a87a89a20b58dc0220`; next symbol boundary `m4u_va_align` at 0xb0c9dc. This closes only wrapper-level parity; no source/build/device action.
> Pseudo-M4U allocation entry/alignment (2026-12-03): exact Image `pseudo_alloc_mva_sg` at offset `0xb1069c` receives `(port_info, sg_table)`, gets the shared ION M4U client, derives FIX_MVA/SG_READY, clears VA without SG_READY, page-aligns VA/size, calls `__pseudo_alloc_mva`, then returns the MVA plus original VA offset. Matches donor wrapper. `m4u_va_align` at `0xb0c9dc` returns low 12-bit offset and rounds start down / size up to 4 KiB, also matching donor. Listing SHA-256s `f4e8c9aaae16135d115dcc84c305a1b4dd77b5bbd2b181c392df1ca096cac570` and `5e5b34dd62840ea1b625b96a8e4c8c30778143405c170730c9eec1f60e013e01`; next symbol after allocation entry is `pseudo_put_sgtable_pages` at `0xb1088c`. Main mapping helper remains open; no source/build/device action.
> Pseudo-M4U SG page release (2026-12-03): factory `pseudo_put_sgtable_pages(table,nents)` at `0xb1088c` walks SG entries, skips null pages, returns zero on an error pointer, and drops valid references via `__put_page`; it matches donor `IS_ERR`/`put_page`. Exact listing SHA-256 `bcae337084cb1f37b7ec6071e577eb885fdd194851fa3e811277deb37728f41b`; next symbol is `__pseudo_dealloc_mva` at `0xb10918`. No source/build/device action.
> Main pseudo-M4U allocation helper progress (2026-12-03): exact bounded factory body `__pseudo_alloc_mva` is at `0xb0f56c..0xb103d0` (VA `0xffffff8008b8f56c` to next symbol `pseudo_create_client`); prototype registers `(client,port,va,size,sg_table,flags,retmva)`. Saved 928-line listing SHA-256 `627c77b5b8da4f2b55d725e4cdfd328c484a431677de469e0e589b51d1ed67e0`. Confirmed calls include device lookup, SG allocation/iteration, sched_clock, IOVA-space diagnostic lookup, page-table dump, buffer/client list publication, task comm, and IOMMU trace. Broad stages align with donor candidate, but exact error/unwind parity remains open. REA pseudocode request for this body hit 450s host deadline; not repeated. No source/build/device action.
> Pseudo-M4U VA-to-SG builder progress (2026-12-03): exact `pseudo_get_sg(portid,va,size)` at `0xb0db2c` ends at `m4u_switch_acp` `0xb0ed74`; listing SHA-256 `daf40e59c8dbc57b4a6ee2d3b9b456c1deaa8c234a95193bb95002a831e62dc2`. Stock broad flow matches donor: page count, SG and PA-array allocation, inlined `m4u_get_pages`/`m4u_user_v2p`, VM_PFNMAP branch, SG fill, nonzero final-page fallback, and cleanup. The loop's `va += i * PAGE_SIZE` progression is cumulative, matching donor; callers align VA first. Detailed log/error branch parity remains open. No source/build/device action.
> Pseudo-M4U user-page pinning helpers (2026-12-03): stock `__m4u_get_user_pages` at `0xb0d088` and wrapper `m4u_get_user_pages` at `0xb0dae4` match donor argument/flag flow and VMA checks. Helper resolves exact calls to `find_extend_vma`, `get_user_pages`, `handle_mm_fault`, `up_read`, `find_vma`, `vfree`, and `__put_page`; partial page acquisitions are released by caller before returning `-EFAULT`. Listings SHA-256 `569c842f4eedf28236b0ae015956dfa2433ec4ca3726344fe5e3c17e9e07c4a4` and `6c75501e712177a4b80a4f538c7c77b582d48f2dda17ad805624010db23e2448`. Static analysis only; MM failure paths not runtime-exercised and full log parity remains open.
> Pseudo-M4U user VA translation (2026-12-03): exact stock `m4u_user_v2p(va)` at `0xb15704` checks `current/mm`, walks PGD/PUD/PMD/PTE, returns zero for invalid/non-present entries, else masks to the physical page and restores the VA offset. It matches donor implementation. Listing SHA-256 `4c3b699ac0fdf5df40a6fc1cba9a0dc44eacb965b176c116fe170498f2375f93`; no source/build/device action.
> Inlined pseudo-M4U page gathering policy (2026-12-03): exact `pseudo_get_sg` Image body confirms donor `m4u_get_pages`: 200 MiB cap, user VA/VMA path, PFNMAP translation/fault retry (30 maximum, returns -1 after >20), regular GUP with release of partial pins and -EFAULT, and ARM64 kernel VA `virt_to_phys` path. Non-ARM64 vmalloc branch is excluded by this Image. No source/build/device action.
> Pseudo-M4U allocation registry duplicate/error ownership (2026-12-03): exact `__pseudo_alloc_mva` Image flow links a newly allocated 0x20-byte SG record at `0xb0fd08..0xb0fd14`; duplicate MVA logs and skips insertion (`0xb0fcd0..0xb0fce8`), while caller ignores the existing-table return, leaving the new record leaked on success. If the later 0x80-byte buffer-record allocation fails, common cleanup frees the already-linked SG record without unlinking it; when internally owned, its SG table is also freed, leaving dangling registry pointers. Returns `-EINVAL`/`-ERANGE` and clears output MVA. This is static factory behavior; no active-source fix was made. Detailed paths in `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`; listing SHA-256 `627c77b5b8da4f2b55d725e4cdfd328c484a431677de469e0e589b51d1ed67e0`. Remaining `__pseudo_alloc_mva` diagnostic/success/error branches remain open; no build/test/device/flash.
> Pseudo-M4U allocation entry validation/SG setup (2026-12-03): factory exact `__pseudo_alloc_mva` confirms NULL device returns `-1`, `(va,sg_table)==(0,NULL)` returns `-EINVAL`, both supplied logs and continues; these early returns do not clear `retmva`. Non-`SG_READY` path allocates a 0x10-byte table and calls `sg_alloc_table`; wrapper alloc failure returns `-ENOMEM` without clearing output, SG allocation failure frees wrapper, clears output and propagates error. `SG_READY` uses caller-owned table. Detailed offsets `0xb0f5b8..0xb0f764` in DMA/IOMMU review; later SG copy, DMA failure and success metadata remain open. No build/test/device/flash.
> Pseudo-M4U SG copy and DMA-map error path (2026-12-03): stock copies each SG page/length into a local table, initializes its physical/DMA fields and totals length; empty/NULL-built tables enter common cleanup. Indirect device `map_sg` at `0xb0f844` uses `DMA_BIDIRECTIONAL`, `DMA_ATTR_SKIP_CPU_SYNC`, with nents/orig_nents based on input type; negative result reaches `brk #0x800`. Zero or `DMA_MAPPING_ERROR` first DMA address triggers `mtk_iommu_get_iova_space`, page-table dump, owner-based `m4u_find_max_port_size` or size=-1, then leakage report and common errno selection (`-EINVAL/-ERANGE` by first SG PA). When input SG exists, mapped output is copied back as first IOVA plus cumulative segment lengths. Matches donor source; concrete indirect DMA callback/runtime error path remain unverified. Detail in DMA/IOMMU review. No build/test/device/flash.
> Pseudo-M4U success buffer record (2026-12-03): factory allocates 0x80 bytes and stores fields at offsets VA +0x10, MVA +0x18, size +0x20, port +0x28, flags +0x30, SG table +0x38, MVA/size aligned +0x40/+0x48, timestamp +0x60, comm +0x68 (16 bytes), PID +0x78. MT6877 candidate header names these members; `prot`, `seq_id` and debug VA remain zero from kzalloc. Converts sched_clock to ms; captures group-leader comm/PID; under client mutex adds link at client+0x28; traces `IOMMU_ALLOC,mva,size,flags|(port<<16)` and returns 0. This matches donor success path; runtime consumers/client lifetime remain open. See DMA/IOMMU review. No build/test/device/flash.
> Pseudo-M4U allocation/deallocation ownership cross-check (2026-12-03): SG deallocation removes the client record and registry node before comparing only the first backing page. Missing table or mismatch returns `-EINVAL`; mismatch has already freed registry node but leaves detached client record/table and active DMA mapping, while missing table also leaks the detached client record. VA-only wrapper similarly detaches client record before common teardown and frees it only on success. Successful path unmaps `orig_nents` BIDIRECTIONAL + SKIP_CPU_SYNC, conditionally releases user pages, then always `sg_free_table+kfree(table)`; SG_READY therefore transfers original table ownership to deallocation. Exact evidence and bounds in DMA/IOMMU report; no mismatch was induced. No build/test/device/flash.
> Pseudo-M4U destroy-client error interaction (2026-12-03): `pseudo_destroy_client` ignores `pseudo_dealloc_mva` errors. If `pseudo_get_larbdev` fails, dealloc has already detached the client record but has not removed the SG registry or unmapped DMA; destroy then sees an empty client list and frees the client object. This leaves the detached pbuf, mapping and SG-table registry state. Static cross-function consequence only; runtime failure not induced. Detailed in DMA/IOMMU report. No build/test/device/flash.
> REA independent metadata check of `__pseudo_dealloc_mva` (2026-12-03): `procedure_info(0xffffff8008b90918)` hit the Codex/REA host deadline after 450 s without Evidence. Read-only `binary_session` afterward confirms correct Image SHA/path, open target, and `cleanup_pending=false`, but no observed analysis activity. Per the REA recovery guide, the unchanged request is not repeated; exact saved Image disassembly remains the basis. This does not invalidate the local static findings. No device/build/test/flash.
> Pseudo-M4U allocation ordinary error-unwind matrix (2026-12-03): exact tail `0xb0fa8c..0xb0fb58` now compared against donor. NULL device, both VA/table absent, and private-table allocation failure are direct returns that leave output MVA untouched; SG-table allocator failure frees wrapper and clears output; later common failures select `-ERANGE` from first PA width or `-EINVAL`, clear output, and free table only when locally owned (`free_table=true`), always freeing local registry node. SG_READY caller table is retained on common errors. Negative indirect map_sg return reaches `brk #0x800`, bypassing ordinary unwind. Allocation buffer-record failure retains the already-documented dangling-list consequence. Matrix and limits added to `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`; listing SHA `627c77b5b8da4f2b55d725e4cdfd328c484a431677de469e0e589b51d1ed67e0`. No source/build/test/device/flash.
> Pseudo-M4U active-source gap (2026-12-03): inventory confirms `sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/pseudo_m4u/` does not exist; candidate implementation is only in the separate `sources/bl8000-linux-4.19` comparison tree. Active ION call sites retain `CONFIG_MTK_PSEUDO_M4U` branches. Do not treat donor as factory source: port-specific tables/build wiring need Image review. Added explicit source-status subsection to the DMA/IOMMU report. Reconstruction remains incomplete; no copy/build/device/flash.
> Pseudo-M4U `pseudo_get_sg` branch/unwind review (2026-12-03): exact Image body now records initial table allocation failure, sg_alloc failure freeing wrapper, PA-array vmalloc/page-gather/zero non-final PA failures converging on cleanup (`sg_free_table`, `kfree`, conditional `vfree`), and return NULL. Missing VMA chooses `have_page` path; only PFNMAP/raw-address branch substitutes a missing final PA, while a page-backed final zero reaches `phys_to_page(0)`. Exact call targets resolved from factory KALLSYMS; listing SHA `daf40e59c8dbc57b4a6ee2d3b9b456c1deaa8c234a95193bb95002a831e62dc2`. Static branch findings only; runtime #103 path and validity of missing-VMA/page conversion remain open. No source/build/test/device/flash.
> Pseudo-M4U user-page helper branch review (2026-12-03): exact `__m4u_get_user_pages` body records nonpositive-count return, log-only FOLL_GET/pages mismatch, all-four-flags garbage predicate, VM_IO warning, independent PFNMAP rejection, permission-intersection test, partial-count returns, OOM/SIGBUS/HWPOISON handling, major/minor counters, FOLL_WRITE adjustment and VMA-span iteration. Fatal signal is checked before initial GUP, not inside the custom fault retry loop; no retry bound is visible. Resolved the apparent `PTR_ERR` mismatch: exact factory `get_user_pages` calls `__get_user_pages`, which tests GUP errors before writing the output page pointer; failed GUP leaves the helper's initialized `page=NULL`, so its later `IS_ERR(page)` branch is unreachable through this path. Saved exact GUP listings with hashes below. Runtime MM behavior remains untested.
> Factory GUP output-pointer contract (2026-12-03): KALLSYMS resolves pseudo helper call `0xffffff80083cb7a0` as `get_user_pages`, which calls `__get_user_pages` at `0xffffff80083cbb60`; exact body ranges end at `__mm_populate` (`0xffffff80083cbe8c`). Error returns from `follow_page_mask` are handled before any store to the caller pages array; only valid pages are written. This establishes that failed GUP leaves `page` NULL for the caller's `while (!page)` logic. Saved listings: `early-boot/get-user-pages-stock-disassembly-20261203.s` SHA-256 `0c8d1aa7a5ba122402b110f36b9b16f52cbd047c458974ccc5d003e7e897792c`; `early-boot/__get-user-pages-stock-disassembly-20261203.s` SHA-256 `dd505c944f1146378e20848825beebe424349b2fb5051d9e667afb2a4b7304e9`. No runtime/device/build action.
> `__m4u_get_user_pages` diagnostic-pointer audit (2026-12-03): exact ADRP/ADD string references in the bounded Image body were resolved to factory messages for FOLL_GET/pages mismatch, VM_IO, VMA lookup/flags, permission checks, GUP flags/start, OOM/invalid VA/faulty page, major/minor fault counters, and garbage-page rejection. Call sites and branch interpretations are tabulated in `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`. The duplicated call shapes and globals `m4u_log_level`/`m4u_log_to_uart` now map to donor `_M4ULOG` info/debug gating; runtime values/selected arm and exact argument parity remain open. REA pseudo-code request hit provider/client timeout at 450 s without evidence and was not repeated; local disassembly and Image bytes are authoritative. No build/test/device/flash.
> Factory pseudo-M4U allocation caller census (2026-12-03): aligned whole-Image scan for direct AArch64 `BL` targets found ten calls to `__pseudo_alloc_mva` (normal SG wrapper, seven named M4U tests, two `m4u_debug_set` call sites) and three calls to `pseudo_alloc_mva_sg` (public `m4u_alloc_mva_sg`, `ion_mm_heap_phys`, `ion_fb_heap_phys`). Caller PCs, symbol ranges, scan method and limits are recorded in `early-boot/pseudo-m4u-allocation-direct-caller-census-20261203.md`. This proves an ION production consumer path exists, not that it allocates during early boot or before #103 ACM. Indirect calls and runtime invocation remain open. Static only; no source/build/test/device/flash.
> ION→pseudo-M4U exact call-target correction (2026-12-03; source update follows below): bounded factory Image listings show `ion_mm_heap_phys` (`0xffffff8008e936ec`) and `ion_fb_heap_phys` (`0xffffff8008e95480`) call `pseudo_alloc_mva_sg(port_mva_info,sg_table)` directly. At discovery, active reconstruction and BL8000 donor spelled this `m4u_alloc_mva_sg`; the wrapper exists and forwards to pseudo allocation, but the whole-Image direct-BL scan found no direct callers of it. Factory config is `MTK_PSEUDO_M4U=y`, `MTK_IOMMU_V2=y`, `MTK_M4U` unset. The active two ION callers have since been updated; declaration/header/provider/Kconfig/Kbuild closure remains open. Review and listing hashes: `early-boot/pseudo-m4u-allocation-direct-caller-census-20261203.md`.
> Pseudo-M4U ION ABI/caller follow-up (2026-12-03): factory `pseudo_alloc_mva_sg` reads `port_mva_info_t` at `+0` module ID (32-bit), `+8` VA (64-bit), `+16` size (64-bit), `+32` flags (32-bit), `+48` MVA (64-bit); FIX_MVA and SG_READY bits are 1 and 4. These offsets match the arm64 MT6877 comparison-header layout. Active defconfig's `MTK_PLATFORM=mt6853` plus `MACH_MT6877` selects the donor's explicit MT6877 redirects, consistent with the Image's 21 primary and six fake LARB slots. The two ION callers now use the direct pseudo target; the active platform headers, provider source, Kconfig/Kbuild, and SMI-ext dependencies remain absent. Evidence/gaps are in `early-boot/pseudo-m4u-allocation-direct-caller-census-20261203.md`. No build/test/device/flash.
> Correction — pseudo-M4U platform header selection (2026-12-03): donor MT6853 `mach/pseudo_m4u.h` and `pseudo_m4u_plat.h` explicitly include their MT6877 counterparts when `CONFIG_MACH_MT6877=y`. Factory Image LARB bounds (21 primary, six fake, 0x98-byte fake stride, larb/port bit split) support this selected MT6877-backed path. This closes platform-header selection; exact selected port constants and provider/dependency parity remain open. Updated allocation ABI/caller census; no source/build/test/device/flash.
> Pseudo-M4U allocator helper ABI (2026-12-03): at `pseudo_alloc_mva_sg` → `__pseudo_alloc_mva` (`0xffffff8008b9076c`), factory register arguments are client, module ID, page-aligned VA, page-aligned size, SG table, flags reduced to FIX_MVA/SG_READY, and pointer to aligned MVA output. The wrapper returns `-1` without ION client, clears VA when SG_READY is absent, and on success restores the original VA page offset to MVA. Candidate donor body matches this sequence; `security/cache_coherent` are unused by this wrapper. Full register/field mapping recorded in `early-boot/pseudo-m4u-allocation-direct-caller-census-20261203.md`; provider and dependency closure still open.
> Active ION call-target restoration (2026-12-03): `ion_mm_heap_phys` and `ion_fb_heap_phys` now call `pseudo_alloc_mva_sg()` for `CONFIG_MTK_PSEUDO_M4U`, preserving the old M4U wrapper for `CONFIG_MTK_M4U`. This matches factory Image direct-BL targets and Kconfig mutual-exclusion intent. At the time of that callsite edit the declaration/platform header was absent; it was restored in the following entry. Provider source, Kconfig/Kbuild, and SMI-ext dependencies remain absent. No build/test was run.
> Pseudo-M4U public header/API restoration (2026-12-03): restored the donor MT6853→MT6877 `mach/pseudo_m4u.h` redirect and MT6877 header, MT6877 larb-port DT binding, and `drivers/iommu/mtk_iommu_ext.h` to active reconstruction. Added the Image-backed prototype `pseudo_alloc_mva_sg(port_mva_info_t *, sg_table *)`. Factory Image ION instructions compare port IDs against `0x2e1` UNKNOWN and `0x3ff` GPU; both agree with the selected binding macros, as do the `[9:5]/[4:0]` bit split and `MTK_M4U_ID` encoding. The complete 193-entry binding table and nonobserved header APIs remain candidate content. Provider, Kconfig/Kbuild, pseudo platform tables, SMI-ext closure and full header parity remain open. No build/test/device/flash.
> Pseudo-M4U / SMI source-graph restoration (2026-12-03): copied BL8000 candidate `pseudo_m4u/`, `smi/`, and `mmdvfs/` trees to active reconstruction; restored selected mt6853→mt6877 `mt_iommu*` and pseudo platform headers; wired `MTK_PSEUDO_M4U` and `MTK_SMI_EXT` Kconfig/Kbuild and enabled both in target defconfig. Image-reviewed pseudo probe, allocator, deallocator, client, LARB lookup/clocks and SMI registration/readiness/clock helpers now have source locations in active tree. Whole directories were verified byte-identical to candidate source only, not to Image. Factory `MTK_CMDQ_MBOX_EXT` source/header is still absent; platform EMI/DRAMC compile closure and broad MMDVFS/SMI/pseudo parity remain open. Detailed scope: `early-boot/pseudo-m4u-source-restore-status-20261203.md`. No build/test/device/flash.
> CMDQ source-graph correction (2026-12-03): imported candidate `drivers/misc/mediatek/cmdq/` into active reconstruction, sourced its Kconfig and added parent Kbuild selectors; target defconfig now sets factory `.config` values `MTK_CMDQ=y`, `MTK_CMDQ_MBOX_EXT=y`, and `MTK_CMDQ_MBOX=y`. The direct SMI dependency `<cmdq-util.h>` is now present. Factory initcall table independently contains `cmdq_sec_init`, `cmdq_drv_init`, `cmdq_init`, `cmdq_bwmon_drv_init`, `cmdq_sec_late_init`, `cmdq_util_init`, and `cmdq_core_late_init` at the offsets documented in `pseudo-m4u-source-restore-status-20261203.md`. Active generic `drivers/mailbox/mtk-cmdq-mailbox.c` differs from the BL8000 candidate file; its Image parity remains unaudited. Platform EMI/DRAMC includes and full CMDQ/SMI/provider parity remain open. No build/test/device/flash.
> CMDQ Kbuild/config discrepancy (2026-12-03): retained stock `.config` has `MTK_CMDQ_V3` and `MTK_FB` unset, but factory initcall descriptors name `cmdq_init` at level 4 and `cmdq_core_late_init` at level 7. The candidate only selects `video/mt6853/cmdq/v3` under `MTK_FB`; generic `cmdq/` does not select its v3 subtree for `MTK_PLATFORM=mt6853` with `MTK_CMDQ_V3` unset. The active reconstruction lacks the video/MT6853 CMDQ source. Treat the exact Image object/provider selection as unresolved; do not enable either config option or import that subtree based on these names alone. See the evidence and alternative explanations in `early-boot/pseudo-m4u-source-restore-status-20261203.md` and `early-boot/initcall-descriptor-callbacks-20261201.md`.
> CMDQ MDP path resolution (2026-12-03): the apparent `MTK_CMDQ_V3`/`MTK_FB` mismatch is resolved by the separate MDP owner. Factory `.config` selects `MTK_CMDQ=y` and `MTK_CMDQ_MBOX_EXT=y`; comparison root Kbuild adds `mdp/` under `MTK_CMDQ`, while MDP Kbuild selects `mdp_driver.o` and `cmdq_helper_ext.o` under MBOX_EXT. Factory level-4 `cmdq_init` descriptor line 1452 exactly matches `mdp/mdp_driver.c:1452`; its Image body at `0xffffff8009c69668` follows function registration, MDP/ISP cycle callback setup, `platform_driver_register`, PM notifier, and stock `-ENODEV` error paths (listing SHA `fd34265e26bca38720e659dc435bc34b1e01fcf970d980b672898eba557ec947`). Level-7 `cmdq_core_late_init` points to `0xffffff8009c69798`; its conditional log-level bit test and return match the MDP helper (`cmdq-helper` listing SHA `3a36f9ee46d0c2275340c3ade2b2688d21727ba8e5b54ae4dbfdd790f9cdaae9`). Imported Xiaomi comparison `mdp/` and wired parent Kbuild; whole-file parity remains open. Detailed map: `early-boot/cmdq-mdp-initcalls-image-review-20261203.md`. No build/test/device/flash.
> Factory CMDQ mailbox init correction (2026-12-03): level-3 initcall table entry `__initcall_167_2521_cmdq_drv_init3` points through CFI entry `0xffffff8009271de4` to body `0xffffff8009c844d4`. Exact bounded body registers `cmdq_drv`, returns success/error, and emits the matching enter/failure messages; listing SHA `b57b6f8e40e4e00fef02cc23f9afae07fdf8638492be61ff0f29d77df56bfada`. The BL8000 candidate has `arch_initcall(cmdq_drv_init)` at source line 2521; active upstream code had `subsys_initcall` at line 571 (level 4). Replaced the active file with the BL8000 candidate, matching the Image's initcall level and line marker. Whole-file equivalence remains open. Detailed mapping: `early-boot/cmdq-driver-init-image-review-20261203.md`. No build/test/device/flash.
> Source provenance correction (2026-12-03): `sources/bl8000-linux-4.19/device/blackview/bl8000/README.md` explicitly says this worktree was misidentified and starts at Xiaomi `ruby-s-oss` commit `914ba8403bb3a957ed37b99dcecdbafce9d16121`. Whole-directory comparisons confirm pseudo-M4U, SMI, MMDVFS, CMDQ, and MMP there are byte-identical to `sources/xiaomi-kernel-ruby`; IOMMU v2/ext files and selected MT6853/MT6877 headers also match byte-for-byte. Therefore all those imported trees are cross-device comparison scaffolding, not Blackview source. Only bounded logic/ABI/layout independently confirmed against `vendor-4.19.Image` counts as evidence. The CMDQ `cmdq_drv_init` slice above is such a bounded match; rest of that source file remains unproven. Status and source-restore reports corrected. No build/test/device/flash.
> IOMMU source/config correction (2026-12-03): reinspection of the current active tree found the earlier claim that `MTK_IOMMU_V2` Kconfig was absent is stale. Active `drivers/iommu/Kconfig` defines `MTK_IOMMU_V2` and `MTK_IOMMU_PGTABLE_EXT`; target defconfig already selects V2 and sets extension width 34, matching captured stock `.config`. The active gap is narrower but still boot-critical: `drivers/iommu/Makefile` has no V2/extension object rules, and active `mtk_iommu_v2.c`/`mtk_iommu_ext.c` are absent. Image review and source integration remain open; no build/device/flash.
> IOMMU provider source-graph follow-up (2026-12-03): imported BL8000 candidate `mtk_iommu_v2.c` and `mtk_iommu_ext.c`, wired both under the already-selected V2 Kconfig, and restored include paths. Kept the active `mtk_iommu.h` because it carries separate Image-derived struct offsets; did not replace it with donor layout. Factory `MMPROFILE=y` also needed by `mtk_iommu_ext.c` was restored with candidate `mmp/` source/Kconfig/Kbuild and target defconfig. These source imports make the objects available for continued audit, but do not establish whole-file/Image equivalence. Probe helpers, page-table implementation, extension callbacks, MMP implementation, and init ordering remain open. No Kconfig resolution/build/test/device/flash.
> MTK IOMMU in-order-write predicate audit correction (2026-12-03): the apparent mismatch was a false positive caused by not following the include chain. `mtk_iommu_v2.c` includes `mach/mt_iommu.h`, which reaches `mt6877-larb-port.h` and defines `APU_IOMMU_INDEX=1`; both the active MT6853-selected header and MT6877 comparison header reach that binding. Image uses `m4uid != 0`; the source checks `m4uid >= 1`. Probe accepts IDs 0 and 1, so they are equivalent. Reverted the temporary ternary source edit. Evidence and correction: `early-boot/mtk-iommu-inorder-write-predicate-review-20261203.md`.
> MTK IOMMU main ISR initial audit (2026-12-03): retained exact Image body `mtk_iommu_isr` at `0xffffff800873aae0..0xffffff800873b90c`, ABI `(irq, dev_id)`, CFI thunk `0xffffff800926eee0`, listing SHA `3d9ca8beccdc617e555ca08549cb4126baa46c81fe1e709bc23579da97f18493`. Image-observed bank IRQ matrix lookup, main-IRQ dev_id path, provider-object lookup, base validation, power gate, `isr_ref` increment, secure-debug enable and zero-status common cleanup agree with candidate at the reviewed entry paths. Translation-fault decoding/reporting, complete status-bit branches, all exits/cleanup and helper parity remain open; see `early-boot/mtk-iommu-isr-audit-20261203.md`. No build/test/device/flash.
> MTK IOMMU ISR translation-fault decoder (2026-12-03): exact Image `mtk_iommu_get_larb_port` at `0xffffff800873d6a4` is called from ISR `0xffffff800873b33c` with `(tf_id, m4uid, &larb, &port)`; `F_MMU_INT_TF_VAL` is bits `[11:2]`, matching Image mask `0x0ffc`. For `m4uid != 0`, Image writes larb 21/port 1 and returns `0x2a1`, matching `APU_IOMMU_INDEX=1` / `M4U_PORT_APU`; controller 0 searches `0xc2` packed records at `0xffffff8009e1bf98` with `0x20` stride and returns `(larb<<5)|port` or `-1`. Focused listing SHA `a139054b57545e06ed6a53270ac58ec4b9c09d8d77c86e83d68c664f03b89be9`. Active candidate helper shape agrees; exact table contents/special-range source parity remain open. Details: `early-boot/mtk-iommu-isr-audit-20261203.md`.
> MTK IOMMU ISR translation-fault report path (2026-12-03): Image confirms interrupt ID at `base+0x150+4*slave`, fault status at `base+0x13c+8*slave`, invalid PA at `base+0x140+8*slave`; 34-bit IOVA uses status `[31:12]` plus `[11:9]→[34:32]`, layer/write are bits 0/1, PA high bits use status `[8:6]→[34:32]`. It maps larb/port through `__mtk_iommu_get_domain_id` (`0xffffff8008739bb4`, no-domain sentinel 10), searches the domain list at pgtable `+0x60`, and invokes the CFI-checked `io_pgtable_ops->iova_to_phys` slot `+0x10` under the pgtable lock. It then calls the custom reporter at `0xffffff800873da1c` and generic `report_iommu_fault` at `0xffffff800872c4f4` with access direction from bit 1; bank path adds ATF dump and page-table dump. Bounded arguments/layout agree with candidate; reporter internals and logging helpers remain open. Detailed source review: `early-boot/mtk-iommu-isr-audit-20261203.md`. No build/test/device/flash.
> MTK IOMMU ISR L2 status audit (2026-12-03): Image reads status `base+0x130` and `base+0x134`, then independently checks all nine L2 bits in order (multi-hit, table walk, PFH/MISS DMA overflow, invalid-done, PFH out/in FIFO, MISS out/in FIFO), matching candidate masks/report calls. Table-walk VA at `base+0x138` decodes `[31:12]` plus `(regval>>9)&7` into `[34:32]`, layer bit 0. The selected header's narrower `F_MMU_TBWALK_FAULT_BIT32[10:9]` is not used; Image uses three bits `[11:9]`, as candidate does. Main-status branches and full exits/cleanup/helper parity remain open. See `early-boot/mtk-iommu-isr-audit-20261203.md`.
> MTK IOMMU ISR normal tail pass (2026-12-03, partial): after normal per-slave handling, source checks multi-hit, invalid-PA (only reports if translation-fault bit was absent), entry-replacement, TLB-miss, miss/PFH FIFO, then MAU; MAU dumps status. Normal completion clears via `base+0x120` bit 12, flushes all TLBs, records ISR, sets `IRQ_HANDLED`, decrements `isr_ref`, and disables secure debug. Early bad-port/domain exits still share ref decrement/debug disable but skip the normal clear/flush/record tail. These source branches are queued for exact Image helper/control-flow closure; audit remains open.
> Correction to preceding main-status note (2026-12-03): Image masks are grouped per slave, not by interrupt class: `0x407f` = slave 0 bits 0..6 + MAU bit 14; `0xbf80` = slave 1 bits 7..13 + MAU bit 15. Combined valid mask is `0xffff`, consistent with two slaves. Detailed note corrected in `early-boot/mtk-iommu-isr-audit-20261203.md`.
> MTK IOMMU ISR invalidate/cleanup pass (2026-12-03): Image normal tail sets INT_CLR at `base+0x120`, walks shared `m4ulist` bounded by `total_iommu_cnt`, and for valid powered entries writes `3` to `base+0x2c` (L1|L2 select), `2` to `base+0x20` (invalidate-all), then `dsb st`. Inlined rate limiter disables `base+0x120/+0x124` under each powered controller's reg_lock after five rapid interrupts and sets pause timer to `jiffies+2500` ticks (`10*HZ`, captured HZ=250). Common exit decrements `data+0x88` under reg_lock and disables secure-debug. Source-level helper shapes match; full special branches and helper parity remain open. See `early-boot/mtk-iommu-isr-audit-20261203.md`.
> IOMMU shared-invalidate edge closure (2026-12-03): the exact post-ISR loop stops at the `m4ulist` head or after the global `total_iommu_cnt`, whichever comes first; recovers the owner by list-node offset `0x308`; skips NULL/`IS_ERR` bases and `poweron==0` at data `+0x84`; otherwise writes L1|L2 select then invalidate-all and issues `dsb st`. It takes no per-controller lock in this `lock=false` ISR call path. These conditions/order match the selected `MTK_IOMMU_PAGE_TABLE_SHARE` source helper; active arm64 `barrier.h` defines `wmb()` as `dsb(st)`. See the detailed disassembly/source cross-check in `early-boot/mtk-iommu-isr-audit-20261203.md`. Runtime concurrency/hardware behavior remains unverified.
> IOMMU translation-fault error exits (2026-12-03): exact Image negative-port and no-domain branches WARN, return 0, and jump to common `out` cleanup, skipping interrupt clear, shared TLB flush and ISR-rate record; selected source has matching `WARN_ON`/zero/`goto out` branches. Generic `report_iommu_fault` nonzero return only emits ratelimited error and still falls through to ATF/page-table diagnostics and normal interrupt clear/flush/handled return. See `early-boot/mtk-iommu-isr-audit-20261203.md`; runtime outcomes are unknown.
> MTK IOMMU follow-up (2026-12-03): `MTK_PLATFORM=mt6853` plus `MACH_MT6877=y` selects the MT6877 `mt_iommu_port.h` through the MT6853 header redirect. Compared the Image's 194-entry table at `0xffffff8009e1bf90` (32-byte stride) with all 194 header initializers: ordered names including `UNKNOWN`, packed IDs derived from initializer/`TF_LARB_*`, `enable_tf=1`, and null callback/data pointers all match. Port-name search, CCU fallback, APU-name indexing, packed-port lookup and MAU diagnostic/config reads also match the reviewed source paths. Details and exact addresses are in `early-boot/mtk-iommu-isr-audit-20261203.md`. These checks close only this static IOMMU slice; remaining ISR diagnostics, timer callback, broader provider parity and boot audit remain open. No build/test/device/flash.
> Factory IOMMU custom translation-fault reporter follow-up (2026-12-03): exact Image body at `0xffffff800873da1c` now compared with `drivers/iommu/mtk_iommu_ext.c::report_custom_iommu_fault()`: MM/VPU row lookup, false MM miss, VPU invalid-index boolean `return -1` semantics, global report-disable, optional CFI-checked callback `(port, IOVA, fault_data)`, secure/nonsecure AEE formatting and successful return all align. Runtime callback registration/side effects remain unverified. Details in `early-boot/mtk-iommu-isr-audit-20261203.md`. Static only; no build/test/device/flash.
> ISR restart timer callback follow-up (2026-12-03): `mtk_iommu_isr_restart` at `0xffffff800873c7d4..0xffffff800873c8dc` is bounded and source-matched: valid-base check, per-controller reg_lock, power gate, writes `0x6f`/`0xffffffff`, total-list bound, then `iommu_globals.enable=1`. Listing SHA `d31a886d922430273602fd2a97ed11998b7c854723dd7bf07836f5c5a1408ff7`; timer callback body is no longer open, while runtime scheduling and remaining ISR diagnostics are. No build/test/device/flash.
> MTK IOMMU bank-count source fix (2026-12-03): the active v2 provider and selected platform arrays used `MTK_IOMMU_BANK_NODE_COUNT` but no active header defined it. Restored the count as 3 in `drivers/iommu/mtk_iommu.h`, backed by the Image's 2×3 bank IRQ table, three bank-base slots, and selected three compatible entries. The header is included before `mt_iommu_plat.h`, so the definition covers both provider and platform array uses. No preprocessor/build run; audit gate remains open. Evidence: `early-boot/mtk-iommu-isr-audit-20261203.md`.
> IOMMU ISR early-dispatch review (2026-12-03): compared the factory six-entry bank IRQ scan, controller-list lookup, normal `dev_id` fallback/sentinel, invalid-bank/normal-dev_id/base early returns, power-off unlock path, and nonfatal secure-debug enable warning with the active handler. Platform header enables bank IRQ and power-clock branches, matching Image. Addresses/ABI and residual status are in `early-boot/mtk-iommu-isr-audit-20261203.md`. Source fix not built; no device operation.
> MTK APUSYS selector/source follow-up (2026-12-03): phone `/proc/config.gz` snapshot `sources/bl8000-linux-4.19/device/blackview/bl8000/reference/running-kernel.config` is manifest-tied to the same saved Image and sets `CONFIG_MTK_APUSYS_SUPPORT=y`. The selected MT6877 binding uses this flag to select `MTK_IOMMU_M4U_COUNT=2`; the Image's two IRQ rows and controller IDs 0/1 corroborate it. Factory level-6/7 APUSYS-family initcalls and their CFI pointers are listed in `initcall-descriptor-callbacks-20261201.md`. The active source restores only Image-exact exported `apusys_power_check()` (`0xffffff80089eab6c`, ABI `bool(void)`, returns true) plus header/Kbuild needed by selected IOMMU v2; APUSYS power, Reviser, MNOC, MDW, AMMS, MDLA, VPU, and Device APC bodies remain absent. Xiaomi sources were not imported. Details and listing hash: `early-boot/apusys-source-closure-review-20261203.md`, `apusys-power-check-stock-disassembly-20261203.s`. No build/test/device operation.
> Live vendor-DT cross-check (2026-12-03): the manifest-paired `vendor-live.dtb` decompilation has two IOMMU providers, each with bank1/2/3 and secure compatible nodes; controller 0 IRQ cells `0x13c..0x140`, controller 1 `0x1e1..0x1e5`. This matches the two-row MT6877 arrays and Image IRQ matrix; it does not establish #103's final LK-passed FDT. Exact node data is in `early-boot/mtk-iommu-isr-audit-20261203.md`.
> MTK IOMMU follow-up (2026-12-03): `MTK_PLATFORM=mt6853` plus `MACH_MT6877=y` selects the MT6877 `mt_iommu_port.h` through the MT6853 header redirect. Compared the Image's 194-entry table at `0xffffff8009e1bf90` (32-byte stride) with all 194 header initializers: ordered names including `UNKNOWN`, packed IDs derived from initializer/`TF_LARB_*`, `enable_tf=1`, and null callback/data pointers all match. Bounded `__mau_dump_status` and `mau_get_config_info` register/field flow also matches candidate source; details and exact addresses are in `early-boot/mtk-iommu-isr-audit-20261203.md`. This closes these static table/helper checks only; remaining ISR diagnostics, timer callback, broader provider parity and boot audit remain open. No build/test/device/flash.

> APUSYS initcall entry-flow audit (2026-12-03): revalidated all eight saved callback slices against the exact factory Image listing. `apu_power_drv_init`, `reviser_init`, `mnoc_init`, `mdw_init`, `vpu_init`, `apusys_devapc_init`, `amms_init`, and `mdla_mod_init` retain the documented ABI, driver-object addresses, registration order, and visible return/error edges; raw listing SHA-256 `f95d59d19e5a4f136a0f2eee6c9ed86cf86598228112155d14a5b3543f26ee23`, source Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. A Ghidra decompile request for `apusys_devapc_init` timed out at the client deadline (450 s), with no Evidence; it was not retried. This leaves APUSYS driver implementations/probes/DT and config closure open except the exact helper slice recorded above. No build/test/device operation.

> APUSYS Device APC probe/remove CFG recovery (2026-12-03): resolved `apusys_devapc_driver` callbacks from factory KALLSYMS/CFI and compared exact Image bodies to Xiaomi `dapc.c` only as a structural reference. Probe ABI `int(platform_device *)`, Image body `0xffffff8008a3c480`, CFI `0xffffff800926f2ac`; remove body `0xffffff8008a3c674`, CFI `0xffffff800926f4f4`. Recorded singleton, private-layout offsets, match-data/resource/IRQ index 0, request flags/callback/dev_id, unwind and power-callback ordering in `early-boot/apusys-source-closure-review-20261203.md`. Live stock DTB node `apusys_devapc@19064000` matches `mediatek,mt6877-apusys_devapc` with 0x1000 resource and IRQ 0x1ee/level-high; embedded LK main DTB has the same compatible. Neither is the #103 final FDT or proof of a successful probe. Raw listing SHA-256 `352ab801dc69096c8b0252100c6249d57a0574864ecaea5a0b9706ea13e5c79c`. Active Device APC source remains absent; no donor import/build/test/device operation/flash.

> APUSYS MT6877 Device APC config source restoration (2026-12-03): recovered exact `dapc_cfg_mt6877` fields and callback targets, all 55 slave records plus sentinel, and the three config helper bodies from Image. The 55 records match the comparison candidate record-by-record; Image `slv_cnt=47` versus data rows through index 54 is preserved and flagged, not “fixed”. Added active source `drivers/misc/mediatek/apusys/devapc/dapc_cfg.c`, `dapc_cfg.h`, and `dapc.h` for that bounded slice. It is deliberately not Kbuild-integrated until its consuming APUSYS driver is reconstructed. Exact values/listing hashes and the unresolved count boundary are in `early-boot/apusys-source-closure-review-20261203.md`; raw config helper listing `apusys-devapc-config-helpers-stock-disassembly-20261203.s`. No build/test/device/flash.

> APUSYS power-callback closure slice (2026-12-03): Image shows `apu_power_callback_device_register` allocates a 0x28-byte node (user +0, on/off +8/+0x10, list +0x18), links it under `power_device_list_mtx`, and returns `-1` on allocation failure. Unregister searches by user before locking and has no not-found guard in the observed body. `power_callback_caller(power_on)` traverses the same list without that mutex and invokes the selected non-NULL callback after CFI validation; DEVAPC registers `apusys_devapc_start` as its on callback, so it runs on power-on. Register/unregister and caller listings plus ABI/lifetime findings are in `early-boot/apusys-source-closure-review-20261203.md`; callback registry behavior is Image-derived, surrounding transition context remains under review. No build/test/device/flash.

> APUSYS power transition follow-up (2026-12-03): bounded `apu_device_power_suspend`/`apu_device_power_off` and `apu_device_power_on` call paths from Image. `power_ctl_mtx` is held across callback traversal; on success, power-on invokes callback-on when the count becomes 1, and its error branch also invokes callback-on when the existing count is 1. Last-user off decrements to zero and traverses off callbacks before `apusys_power_off` (HAL operation 2); failed off restores the counter after callbacks. DEVAPC has no off callback. Saved listings `apusys-device-power-suspend-stock-disassembly-20261203.s` (SHA `e3d866d15b9e25283d7673ac271ae6e5b6b5042fb163f7ff6cbd5eaca2f85539`) and `apusys-power-hw-on-off-stock-disassembly-20261203.s` (SHA `2124496bc444cade9530caa786ca2e77345a11c36583e9a6322cb77832d6c000`). HAL dispatcher semantics and exact boot-time APUSYS power state remain open. No build/test/device/flash.

> APUSYS HAL dispatcher route map (2026-12-03): bounded `hal_config_power` ABI `(command,user,param)` at `0xffffff80089efddc..0xffffff80089f1044`; the 14-entry relative switch table is at `0xffffff8009ac61e0`. Image routes command 1 to `0xffffff80089efe54` and command 2 to `0xffffff80089f050c`, matching the values passed by named `apusys_power_on/off` callers. Listing SHA-256 `3ef27dffb704ab6ec9ffe573032cf9f7d73c69a2afcda9b5457cc0c5c51de334`. Hardware subcalls and init prerequisites remain open; no build/test/device/flash.

> APUSYS HAL selector helper census (2026-12-03): traced direct KALLSYMS calls from selector 1 into dump-voltage, buck control, MTCMOS, vcore/conn clocks, ACC init, RPC status, device clocks, PM-QoS and clock preparation; all are conditional in the Image CFG. Selector 2 checks a per-user word at `0xffffff800a21ed64 + 4*user`, has a 50-iteration poll path for user 0..2, then calls disable-device-clock and MTCMOS with a zero parameter; conditional cleanup calls buck control `(user,0)`, and success decrements global `0xffffff800a21eed0`. Exact helper/raw listing hashes and ABI arguments are in `early-boot/apusys-source-closure-review-20261203.md`. No hardware semantics inferred from the Xiaomi comparison; helper internals remain open. No build/test/device/flash.

> APUSYS MTCMOS helper audit (2026-12-03): Image `set_power_mtcmos(user,param)` reads `enable=*param`; user-index table at `0xffffff8009ac621c` decodes `{2,3,6,0}`. Captured `g_APU_RPCTOP_BASE` pointer at `0xffffff800a21ee58`; FIFO status at base+0, FIFO write at base+8. Device path polls bit31-ready up to 50 reads, submits `domain|BIT(4)` on enable or `domain` on disable, then retries `rpc_power_status_check` up to three times. The force connection path includes MTCMOS/clock/SPM/RPC transitions; exact branch/detail map in the closure report and `apusys-hal-set-mtcmos-stock-disassembly-20261203.s` (SHA `ae34875d32760a30df57d5f8aab41cfb7a4444382add0fbcb17b10907b5e35e2`). Static only; no build/device action.

> APUSYS RPC status helper audit (2026-12-03): Image `rpc_power_status_check(domain,mode)` reads SPM base+0x670 and RPC base+0x44; domain 0 with nonzero mode polls SPM, otherwise RPC. Mode 1 waits for the selected bit to clear; other modes wait for set, max 50 rounds with 10-us delay. Domain 0 validates full RPC values 0x2/0x3 in modes 0/1, SPM-vs-RPC bit0 except mode2, and rejects nonzero upper bits under the observed equality condition. Errors call SPM/RPC diagnostics and return -1. `check_if_rpc_alive` toggles/readbacks RPC+4 mask 0xe8000000 and reports the matching upper-bit value; diagnostic helper offsets/hash are in `early-boot/apusys-source-closure-review-20261203.md`. No #103 runtime branch attribution or hardware operation.

> APUSYS MTCMOS clock wrapper (2026-12-03): Image `enable_apu_mtcmos(int)` at `0xffffff80089f3aa8` uses clock pointer object `mtcmos_scp_sys_vpu` (`0xffffff800a21f000`). Enable sequence is `clk_prepare`→`clk_enable`; enable failure unprepares and returns the error. Disable calls `clk_disable`→`clk_unprepare`. Listing SHA `21f87d34711db8235c15cf043307cf6de40df540f4e0e4a9a34624aa265b9032`. Clock-framework behavior only; electrical/regulator closure remains open.

> APUSYS clock-source SMC slice (2026-12-03): exact Image bodies for `enable_apu_vcore_clksrc`, `enable_apu_conn_clksrc`, `enable_apu_device_clksrc(user)`, and `disable_apu_device_clksrc(user)` are bounded in `apusys-source-closure-review-20261203.md`. The secure-call function ID is `0xc2000526`; device user branches map to `x2=0/1/2`, enable uses `x3=1`, disable uses `x3=0`; calls pass a stack result buffer and check/log its result. Connection enable issues `x2=3` then `4` after clock prepare/enable; error unwind and logging remain Image-specific. Listing hashes and exact ABI in the review. These are CPU-visible SMC args only; SIP service semantics, power rail behavior, and #103 reachability remain open. Static; no build/test/device/flash.

> APUSYS buck/voltage helper edge (2026-12-03): KALLSYMS resolves `buck_control` calls at `0xffffff80089f1044` to `set_power_voltage(user,u32_pair*)`. Image pair word 0 is a selector, word 1 a value; selector 2 maps four exact global voltage words to `config_vcore` indices 1..4, while other selectors can call `config_normal_regulator` for nonnegative values followed by `voltage_constraint_check`. `buck_control` also updates SPM `+0xeec` with masks `~0x25`/`0x24` and calls `dump_voltage` with 1000. Raw helper listing SHA `aa5a416e3ae177cf328398aadcde705450a992a13df5e0b55a345e168eb5d16a`; opaque values/rail units and four underlying helper implementations remain open. Static; no build/test/device/flash.

> APUSYS regulator/QoS helper slice (2026-12-03): Image `config_normal_regulator(user,target)` chooses regulator handles only for user 0/-1, applies devinfo[183] bits 20..21 to target, calls `regulator_set_voltage` then `regulator_set_voltage_time`, updates cached per-user state and uses bounded `__udelay`. Image `config_vcore(user,index)` selects a 0x50-byte per-user request and calls `mtk_pm_qos_update_request(request,index)`; it directly computes `base+0x50*user` without a local range check. Follow-up Image reviews bounded `voltage_constraint_check` and `dump_voltage`, and decoded exact `vvpu`/`vsram_apu`/`vcore` strings in regulator acquisition. PM-QoS-to-rail mapping and source restoration remain open. Details/listing hashes in `apusys-source-closure-review-20261203.md`. Static only.

> APUSYS voltage diagnostic helpers (2026-12-03): `dump_voltage(result*)` reads three regulator handles, divides readbacks by result[0] (zero becomes 1), stores values in result[1..3], and logs raw first/second values at elevated level. `voltage_constraint_check()` invokes it with divisor `0x000b71b0`, compares normalized values with the captured threshold/sentinel constants, and can issue ratelimited AEE warning; it returns void. Exact listings/hashes and branch caveat in APUSYS closure review. No rail units assigned.

> APUSYS clock handle initialization (2026-12-03): Image `prepare_apu_clock(dev)` calls `devm_clk_get` for nine exact names and stores handles/error pointers in globals `0xffffff800a21f000..+0x40`; lookup failures log and set `-2` but do not stop later requests. The symbol `unprepare_apu_clock` is only a gated debug log and performs no clock API call. Listings/hashes and ordered names in the APUSYS review. No devres/runtime teardown claim.

> APUSYS ACC init SMC sequence (2026-12-03): Image `acc_init()` issues five `__arm_smccc_smc` calls with ID `0xc2000526`, `x2={3,0,1,2,4}`, all other ordinary args zero, and a stack result word. Each result is checked/logged, but execution continues; return is the final call's `x0`. Listing/hash in APUSYS closure review. Operation names and #103 reachability remain unproven; static only.

> APUSYS device clock gate helpers (2026-12-03): `enable_apu_device_clock(user)` has cases 0..2 that write `0xffffffff` to user-selected MMIO pointer offsets `(base0+0x108, base1+0x108, base2+8)`, then `dsb sy`; invalid user returns -1. `disable_apu_device_clock(user)` contains only validation/logging and no MMIO/CCF/state operation. Exact global addresses, listings and hashes in APUSYS review. Register names and electrical meaning remain unknown.

> APUSYS PM-QoS registration (2026-12-03): Image `pm_qos_register()` conditionally registers three request objects at `0xffffff800a21eee0`, `+0xf30`, `+0xf80` through `mtk_pm_qos_add_request(class=5, value=16)`; one byte gate per request lives at `0xffffff8009e64b88..0x9e64b8a`. This aligns with `config_vcore`'s 0x50-byte request stride, but class enum/source purpose and rail mapping remain unknown. Listing SHA `0e9426e261df114c8f57b50a9f4ef76e5944958f60f7cbf80ce558833f6b3ec3`.

> APUSYS connection-vcore gate helpers (2026-12-03): enable writes `0xffffffff` to three pointer+8 words held in globals `0xffffff800a21ee68/ee80/ee88`, with `dsb sy`; disable is log-only. Listing hashes and bounds in APUSYS closure review; register identities/rail semantics remain unknown.

> APUSYS regulator mode wrapper (2026-12-03): `config_regulator_mode(user,mode)` accepts modes 0/1 only for user 0, calls `regulator_set_mode(handle=global 0xffffff800a21efd0, mode+1)`, then executes a rate-derived `__delay`; invalid modes/users log and return -1. Exact bound/hash in APUSYS closure report; enum/rail meaning remains unknown.

> APUSYS PM-QoS removal (2026-12-03): `pm_qos_unregister()` uses the same three gates/objects as registration; for each enabled gate it restores value 16 with `mtk_pm_qos_update_request` then calls `mtk_pm_qos_remove_request`. It does not clear gates. Listing SHA `100cb8cb0e367472aa1c78447b14fc27c57a3b19129cac3941b30c569355e09c`.

> APUSYS regulator lifecycle (2026-12-03): exact Image strings identify user0=`vvpu`, user-1=`vsram_apu`, user2=`vcore`, stored handles at `0xffffff800a21efd0/eff0/efd8`; user1/other rejected. `prepare_regulator` uses `_regulator_get`, enable/disable use regulator framework and rate-derived `__delay`, unprepare serializes `regulator_put` then clears slot. Four listing hashes and error behavior in APUSYS closure report. Exact dispatcher reachability remains to trace.

> APUSYS dispatcher regulator setup/cleanup blocks (2026-12-03): first-time setup calls `prepare_regulator(2,dev)`, `(-1,dev)`, `(0,dev)`, then PM-QoS registration and clock preparation; it sets `0xffffff800a21ed60=1` only on success. Immediate failures return through the epilogue without local unwind visible. Cleanup is a directly decoded selector-9 target: `buck_control(0,0)`, delay, clock-unprepare log stub, regulator puts 0/-1/2, PM-QoS unregister, clear flag. Exact bounds/table route in APUSYS report; which runtime caller issues selector 9 remains open.

> APUSYS dispatcher selector-12 callers (2026-12-03): two callsites in `power_callback_caller` pass `(12,0,NULL)`; Image jump-table target `0xffffff80089f0424` copies words from `0xffffff800a21edb4`, formats a 128-byte stack buffer with `snprintf`, and logs it. This is diagnostic; exact format-field meaning is open. These audited callers contain no selector-9 invocation.

> APUSYS HAL caller census (2026-12-03): scanned aligned Image words for BL calls to `hal_config_power` (`0xffffff80089efddc`), then validated instructions and enclosing KALLSYMS functions. Found 35 actual direct callsites spanning selectors 1–3 and 5–13; selectors 0/4 have no direct caller in the Image scan. This resolves selector 9's caller as `apusys_power_uninit( user )` with NULL parameter. Selector 3's DVFS callers pass conditional two-word pairs; exact sites, caller contexts, and other ABI arguments are in `early-boot/apusys-source-closure-review-20261203.md` and raw listing `apusys-hal-config-power-callers-stock-disassembly-20261203.s` (SHA-256 `6f10eb37439e97bc54c64d3660f49c697b1c19fd37d856046161a2b000a834ba`). Static reachability does not prove execution in attempt #103; exact DVFS table-to-rail mapping and init local struct fields remain open. No build/test/device/flash.

> APUSYS power init follow-up (2026-12-03): bounded the entire `apusys_power_init` body (`0xffffff80089ee618..0xffffff80089ee8bc`). It first calls HAL selector 11 with a zeroed local, uses the returned word to choose one of three Image pointer constants and stores it at `0xffffff800a21ec60`, then calls selector 13. After that it queries selector 11 for indices 0/1/2, stores returned bytes in a table, conditionally initializes three per-index records plus one global record with observed constants, and calls selector 11 on each. It finishes with selector 0 and forwards its original two arguments. Exact dataflow, unresolved source struct/enum meaning, and raw listing SHA `2fdc743b176a313d300f20faabf2b7fcd11e14a75cf9ad1da1bff926445c9f2f` are in the APUSYS closure report. The init descriptor/caller and #103 reachability remain open. Static only; no build/device action.

> APUSYS deferred-init retry (2026-12-03): `d_work_power_init_func` at `0xffffff80089ec184` calls `apusys_power_init(0,0xffffff800a21ebe8)` and queues a retry only for exact `-EPROBE_DEFER` (`-517`), using `queue_delayed_work_on(cpu=8, wq=*0xffffff800a21eab8, dwork=0xffffff800a21eb58, delay=25)`. Other results do not retry through this callback. Listing SHA `608cff070a4005496a6d8f0faeee20337f352d13685522673491acca36dbb995`; semantics and #103 reachability limits documented in the APUSYS closure report. Static only.

> APUSYS initcall→probe→work chain (2026-12-03): exact descriptor `__initcall_60_922_apu_power_drv_init6` (`0xffffff8009d38fc8`) points through CFI thunk `0xffffff8009271c30` to `apu_power_drv_init`, which calls `__platform_driver_register(&apu_power_driver,NULL)`. Driver object callbacks resolve to `apu_power_probe`, remove, suspend, resume; name is `apusys_power`. On successful resource initialization the probe queues `d_work_power_init` then `d_work_power_info` on CPU 8, workqueue global `0xffffff800a21eab8`; object `.func` slots resolve via CFI to the exact named callbacks. This closes static initial scheduling. Whether platform matching/probe and the callbacks executed during #103 remains unproven. Combined listing SHA `38337f1b58d2403f2afe0b6d422ee7b3fb346b34f037448f4f716b53b9bf259a`; details in APUSYS closure report. Static only.

> #103 cross-check for APUSYS: bounded case-insensitive search of `diagnostics/pstore-after-independent-boot.txt` and `diagnostics/usb103-acm-live-capture.raw.txt` returns no `apu_power`/`apusys` lines. The candidate run differs from factory Image and the successful callback path can be quiet, so this cannot prove probe/work absence or presence. Runtime APUSYS branch attribution remains unknown.

> APUSYS DT/source cross-check (2026-12-03): factory `apu_power_driver` object points to OF table `apu_power_of_match` at `0xffffff8009ac5f18`; exact compatible is `mediatek,apusys_power`. Captured factory live DT node `/apusys_power@0x190f0000` has no `status` property, three named resources, regulator supplies and the same nine clock names requested by the Image probe helpers. Preserved #103 regenerated tree contains the same node/resource/clock names but has no APUSYS config entry, driver directory, or APUSYS symbols in `System.map`; exact flashed image hash differs from that regenerated artifact. Therefore #103 ACM success did not validate the factory APUSYS source chain in the retained build snapshot, while exact flashed-build/FDT equivalence remains unproven. Full caveat and observed facts in APUSYS closure report.

> APUSYS probe resource mapper (2026-12-03): Image `init_platform_resource(pdev,ctx)` maps named resources `apusys_rpc/pcu/vcore` via `platform_get_resource_byname(IORESOURCE_MEM)` + `devm_ioremap_resource`, and 11 global OF nodes via `of_find_compatible_node` + `of_iomap`; exact compatible→ctx offset map is in the APUSYS report. All required compatibles, 3 resource names/ranges exist in captured factory live DT and the regenerated #103 candidate DTB. Missing OF node branches return `-ENODEV`; observed mapping error branches log and clear ctx slots with a zero return accumulator, and `of_iomap` return path has no explicit NULL test. Listing SHA `ab09d2fd2f86d7d414bd5adec79db602a2757557fde461e2650c6d5e406bae51`. Static branch map only; no #103 runtime attribution.

> APUSYS clock-provider correction (2026-12-03): a provider-ID cross-check against exact Image `clock-evidence/tables.json` showed that the previous claim of missing topckgen clocks was wrong: `clock-names` values are consumer aliases. IDs `0x55..0x59` yield provider outputs `dsp_ck`, `dsp1_ck`, `dsp2_ck`, `dsp4_ck`, `dsp7_ck`; all five exist in the active `clk-mt6877.c` and Image table. IDs `0x03`, `0x16`, `0x1d` map to the three matching PLL factors. Only the SCPSYS source gap remains: its Image probe registers onecell outputs from `scp_clks` at `0xffffff8009e067a8`; ID `0x14` is output `PG_APU`. The exact 21-record extraction and bounded probe listing are `early-boot/mt6877-scpsys-clk-table-stock-20261203.txt` and `clk-mt6877-scpsys-probe-stock-disassembly-20261203.s` (SHA-256 `79456812a5d3141b44d2ee75a42810d7b3cfd1d38ffe33a87df2ba3d77c14856`). Platform snapshots in `diagnostics/alpine-stock-20261125/platform.txt` and others show the `clk-mt6877-scpsys` driver bound at `0x10006000`; this corroborates stock binding, not #103 APUSYS callback execution. Corrected analysis is in `early-boot/apusys-source-closure-review-20261203.md`.

> APUSYS SCPSYS power-gate callback map (2026-12-03): `mt_power_gate_ops` at `0xffffff8009a5c0a8` routes CCF prepare/unprepare/is-prepared to `pg_prepare` (`0xffffff80086c753c`), `pg_unprepare` (`0xffffff80086c7cd8`), `pg_is_enabled` (`0xffffff80086c7a4c`). `scp_clks` ID `0x14` is `PG_APU` and selects `syss[10]`, named `SYS_APU`; its ops vector `APU_sys_ops` is at `0xffffff8009e07070`. Vector callbacks are APU prepare `0xffffff80086c97a8`, unprepare `0xffffff80086c97b0`, enable `0xffffff80086c97b8`, disable `0xffffff80086c97d4`, and shared state callback `sys_get_state_op` `0xffffff80086c9160` (CFI `0xffffff800926896c`). `enable_subsys(id,1)` calls the enable vector slot; `disable_subsys(id,0)` calls the unprepare slot. Evidence listing SHA `e710a6049bfb2045c85a818e94122b0598d171a15bb4c1064e170f07807d8bf4`; see APUSYS closure review. The factory source provider remains unrestored; runtime #103 execution unproven.

> MT6877 SCPSYS domain table continuation (2026-12-03): decoded all 21 `syss` rows at `0xffffff8009e06b98` (stride `0x28`) directly from the exact Image, including status offsets/masks, SRAM bits, zero bus masks, and each ops-vector pointer. `SYS_APU` is index 10 with status offset `0x178`, mask `0x20`, and no SRAM controls. A hash-guarded extraction decoded all 105 CFI vector slots to exact body VAs; every domain's slot 4 reaches shared `0xffffff80086c9160`, and `SYS_APU` slots 0–3 reach its bounded callbacks. The same decoder reads `allow[]` at `0xffffff8009e05ad0`; all 21 entries are 1. TSV SHA-256 `8d05cfffd95d83f055eed6c06a6ece7fd1530d4ab59d24cdb040a5c02945df93`; decoder `analysis/scripts/extract_bl8000_scpsys_domains.py`. All other 84 callback targets are named by exact Image KALLSYMS in `early-boot/mt6877-scpsys-domain-callback-kallsyms-20261203.txt` (SHA-256 `4475cff48515ced317348957d98af17afab14c471ce0c02be484e783fc26a0a8`); non-APU function behavior/bounds and provider registration/error paths remain open. Static only; no build/device/flash.

> MT6877 SCPSYS clock constructor (2026-12-03): bounded exact `mt_clk_register_power_gate` at `0xffffff80086c8950..0xffffff80086c8a50`. ABI is `(name, parent_name, pre_clk1, pre_clk2, pd_id)` in `x0..x4`; it allocates a 0x30-byte gate object, stores pre-clock pointers at +0x18/+0x20 and domain index at +0x28, builds stack `clk_init_data` using `mt_power_gate_ops` (`0xffffff8009a5c0a8`), sets `clk_hw.init` at +0x10, and calls `clk_register(NULL, &hw)` at `0xffffff80086b3c48`. Allocation error is `ERR_PTR(-ENOMEM)`; registration error frees the object. Matches comparison `clk-mt6877-pg.c` constructor shape, not full driver parity. Listing SHA-256 `f2454801b15c9bc81879b792a15b516e1e963271346f8a7aca01e016e923910a`.

> MT6877 SCPSYS shared power-state callback (2026-12-03): bounded `sys_get_state_op` at `0xffffff80086c9160..0xffffff80086c91e8`, ABI `int(struct subsys *)`, CFI `0xffffff800926896c`. It reads the row's two status offsets from the SPM base unless either is `-1`, in which case it uses fixed offsets `0xef0/0xef4`; applies the row mask to both words and returns true iff both masked values are nonzero. `SYS_APU` reads offset `0x178` twice and checks mask `0x20`. Listing SHA-256 `c604cdf1fa2167e8706bc3910b3d17c5b5bc6ab4fbe8b4f385d13d86367533`; Image flow matches comparison source.

> MT6877 SCPSYS gate prepare/unprepare order (2026-12-03): Image `pg_prepare`/`pg_unprepare` hold the MTCMOS lock, check domain state, process up to ten names in each normal/low-power `cg_list`, and dispatch power before bus-protection on prepare and reverse callbacks on unprepare. Successful prepare releases temporary low-power clocks but keeps normal prerequisites enabled; unprepare powers down before releasing pre_clk1 normal clocks. Missing lookups log and stop that list; prepare/enable failures exit through unlock with no prior-resource rollback visible. Unprepare's void ABI drops acquisition errors and no rollback is visible. Exact `PG_APU` pre_clk1 list at `0xffffff8009e06708` is `dsp_sel`, `dsp7_sel`, then NULLs; pre_clk2 and all low-power entries are NULL. Thus the static path enables those two prerequisites before APU power-on and releases them after power-down. Full sequence and limits in APUSYS review; no #103 runtime attribution.

> MT6877 SCPSYS domain dispatch callbacks (2026-12-03): `enable_subsys` validates ID 0..20 and `allow[id]`, locks MTCMOS, dispatches action 1 to `ops->enable` or action 0 to `ops->prepare`, unlocks, and for action 0 walks registered `after_on` hooks forward. `disable_subsys` runs action-0 `before_off` hooks in reverse before locking; dispatches action 0 to `ops->unprepare`, or action 1 through software-clock check to `ops->disable`, then unlocks. Factory `allow[]` is all ones. Thus reached APU prepare/unprepare transitions invoke after_on/before_off hook paths despite the APU operation callbacks being no-ops. Runtime hook list and #103 execution remain unknown; details in APUSYS closure review.

> SCPSYS power-callback registration census (2026-12-03): exact Image direct-BL scan found four call-sites to `register_pg_callback` (`0xffffff80086c1e78`), in `mtk_iommu_probe`, `md_cd_get_modem_hw_info`, `smi_register`, and `ISP_probe`. Their static records provide IOMMU before/after/debug hooks; modem debug only; SMI before/after; ISP CAM before/after/debug. Function body addresses and record VAs are tabulated in `early-boot/apusys-source-closure-review-20261203.md`. IOMMU registration is guarded by global `total_iommu_cnt == 1` (VA `0xffffff800a186254`), not a probe-object field; modem call has two bit-2 gates. Static presence/call path does not prove successful driver probes or #103 registration; runtime list order and hook invocation remain open.

> `register_pg_callback` list semantics (2026-12-03): exact body at `0xffffff80086c1e78..0xffffff80086c1ef8` takes `struct pg_callbacks *` in `x0`, locks the callback-list spinlock, initializes its list node, inserts at `pgcb_list` head, unlocks and returns the same pointer. Therefore dispatcher forward `after_on` visits newer registrations first, and reverse `before_off` visits older registrations first; actual registration order remains runtime-dependent. Listing SHA-256 `1b8aa1e7c99d485223ff33d9dc588dcd6e26b89fe3ade8380fcb56f4597867a0`.

> SYS_APU→IOMMU1 hook relation (2026-12-03): exact Image `iommu_mtcmos_subsys` at `0xffffff8009e1ba30` contains `{7,10}`; index 10 is SYS_APU, associating controller 1 with that domain. Its `mtk_iommu_pg_after_on` body at `0xffffff800873cee4` restores state for a matching powered-off controller if data/power controls exist; `mtk_iommu_pg_before_off` at `0xffffff800873c8dc` waits for ISR references, backs up state and clears `poweron`. Hook registration from `mtk_iommu_probe` requires global `total_iommu_cnt == 1` at VA `0xffffff800a186254`, tested after increment; it is the first successfully initialized controller, not a probe-object field. Runtime probe and #103 APU-clock reachability remain unknown. Listing SHA `a7407c87fa57f735c0b79d364d05d0f6faabb700575eaf02faac5a129f69878e`; comparison-source limits recorded in APUSYS review.
> IOMMU probe sequence cross-check (2026-12-03): after optional registration, exact Image calls `mtk_iommu_power_switch(data, false, "iommu_probe")` at callsite `0xffffff800873a4e8` (callee `0xffffff8008736df0`), logs on nonzero result, then prints the probe summary. Active reconstruction under `MTK_IOMMU_LOW_POWER_SUPPORT` has the same sequence at `drivers/iommu/mtk_iommu_v2.c:4562-4568`. Runtime success/power acceptance remains unproven.

> KPD matrix IRQ/tasklet closure (2026-12-03): exact `kpd_irq_handler` disables stored `kp_irqnr`, schedules the keymap tasklet once, and returns IRQ_HANDLED. The tasklet compares five 16-bit hardware rows, reports mapped key transitions for codes <72, updates saved state, and reenables the IRQ. Call-state sysfs is decimal 1/2/3; exact Image suspend/resume do not write `kpd_suspend` or call the standalone wake-source setter, unlike the donor conditional code. `kpd_get_keymap_state` reads `kp_base+4..+0x14` with load barriers and a repeated unexplained instruction idiom. Detailed function ranges, ABI/addresses, donor caveats and listing SHA-256s: `early-boot/kpd-probe-source-recovery-review-20261203.md`. Static KPD scan path is now bounded; KPD init/exit, debugfs/sysfs lifecycle, PMIC register decoding and source recovery remain open. No build/test/device/flash.

> KPD source reconstruction pass (2026-12-03): added primary-tree `drivers/input/keyboard/mediatek/` using MT6853 donor HAL only as a source scaffold because factory config says `MTK_PLATFORM="mt6853"` despite `MACH_MT6877=y`. Added Image-confirmed unconditional PROG1/2 bits, HCT F1 GPIO/IRQ/tasklet reporting, MT6359P numeric PMIC writes, Kconfig/Kbuild wiring, and stock KPD defconfig selectors. Source/recovery limits are in `sources/linux-4.19.191-stock-reconstruction/drivers/input/keyboard/mediatek/RECOVERY_NOTES.md`. Files/config linkage inspected statically; no build, test, boot or flash. The source remains unverified and wider MediaTek headers/config parity remain incomplete.

> Factory IOMMU low-power compile branch restored (2026-12-03): active `mtk_iommu_v2.c` places these callback bodies/registration and probe-time power-off behind `MTK_IOMMU_LOW_POWER_SUPPORT`, and uses the opposite suspend/resume branch when it is absent. The exact Image contains the callbacks, record and guarded registration call; the active tree previously defined this macro nowhere, which would omit the factory path. Added `CFLAGS_mtk_iommu_v2.o += -DMTK_IOMMU_LOW_POWER_SUPPORT` in active `drivers/iommu/Makefile`. Rationale and limitations in `early-boot/arm64-dma-iommu-source-gap-review-20261203.md`. No build/test/device/flash.

> KPD input capability closure (2026-12-03): exact probe disassembly shows unconditional masks `1<<20` and `1<<21` at `input_dev+0x40`; with `keybit` at `+0x30`, these enable KEY_PROG1/2 (148/149) independent of DT map. The donor MT6877 KPD source omits these two Image-confirmed bits. `kpd_init_keymap` separately copies 72 u32 keycodes and the probe sets additional bits from nonzero map entries, power/reset, optional `KPD_KEY_MAP`. Initcall registration is level 6 before extcon level 7; stock runtime `mtk-kpd` capability capture corroborates accepted events. This establishes factory static capability behavior, not #103 KPD probe/runtime. Exact source gap, addresses, listings and hashes: `early-boot/extcon-update-role-source-review-20261203.md`, `early-boot/kpd-probe-stock-disassembly-20261203.s` SHA-256 `84562712c26151406c53d3aa82daf41caf5873c6c7ae9deeb8ca238f825096ae`, and `early-boot/kpd-init-keymap-stock-disassembly-20261203.s` SHA-256 `d7fbf9b823354cb2efd1edb89e5bef9b09138d0122b2f9b9b10633055501f258`. No source integration/build/test/device/flash.

> KPD DT parser follow-up (2026-12-03): exact `kpd_get_dts_info(device_node*)` at `0xffffff8008d07acc..0xffffff8008d07cf4` reads scalar KPD properties into record `0xffffff800a615e2c`, then reads 72-map storage using count `+0x18` and destination `+0x1c`; negative array-read result zeroes 0x120 bytes. MT6877 donor layout and behavior match this bounded span, but the helper is shared by donor MT6893 and cannot identify SoC alone. Exact property names, raw listing hash and source caveat: `early-boot/extcon-update-role-source-review-20261203.md`, `early-boot/kpd-get-dts-info-stock-disassembly-20261203.s` SHA-256 `a29115847e9f5014af088a2732de7b091763c2ab1bab6db508719037410e2b70`.

> #103 exact-image recovery check (2026-12-03): a read-only SHA-256 census of all 285 workspace `.img`, `.bin`, `.fdt` and `.dtb` files found no file matching the recorded flashed-image digest `ec21899ae9b148ab6a5f365d941ba94d8353db0f90f1f43354d12a419696e4bb`. The retained #103 rebuild remains `03407382…`, so its packaged DTB cannot identify the exact LK handoff in the ACM run. The search scope and limits are recorded in `early-boot/boot-dtb-dtbo-provenance-review-20261203.md` and `early-boot/usb103-mtu3-phy-defer-attribution-20261202.md`. The first MTU3 PHY defer cause remains open; no build/test/device/flash operation was performed.

> Active defconfig re-resolution after BinderFS restoration (2026-12-03): the current `stock-reconstruction` `bl8000_initramfs_defconfig` resolves with `ANDROID_BINDER_IPC=y`, `ANDROID_BINDERFS=y`, and the stock Binder device string. The saved output hash is `41c91afc…`; it has 697 enabled symbols versus 1,631 in the captured config, including 672 shared stock-enabled, 770 stock-enabled absent from the target symbol map, 189 present but disabled, and 25 target-only enabled. This supersedes the earlier 695/696-symbol snapshots. Selector resolution only; no kernel compile/test/device/flash. Full details and row evidence are in `early-boot/android-binder-source-closure-review-20261203.md`, `active-bl8000-defconfig-resolved-binderfs-20261203.config`, and `active-defconfig-vs-stock-config-binder-20261203.tsv`.

> Binder allocator correction (2026-12-03): Image-proven offsets exposed the donor-only cached VA delta and confirmed `binder_alloc_new_buf` receives current tgid as arg 6, stored at `binder_buffer+0x60`; restored the layout and argument. Added page-fragment helper APIs and routed transaction input data/offset/SG, object parsing/copyback, parent validation/fixup, complete buffer-release reads, and FD-array translation through copy helpers. Binder core payload reads/writes now use helper APIs; remaining `buffer->data` expressions there are address arithmetic, boundaries, and diagnostics. The candidate allocator now stores the user VMA start at `alloc+0x30`, maps allocated pages into the VMA, and copies through `page_to_virt`; vmalloc and parallel kernel-range mappings have been removed from Binder allocator lifetime paths. Binder allocator parity remains open pending detailed page unwind/shrinker review and verification. No compile/runtime validation. Details and hashes are in `early-boot/android-binder-source-closure-review-20261203.md`.

> Binder page-range unwind continuation (2026-12-03): compared the exact factory `binder_update_page_range` allocation/map error CFG with the active source. Image frees/clears a failed current page, then walks backward and restores earlier allocated pages to Binder LRU before releasing mmap/mm refs; missing VMA returns `-ESRCH`, allocation/map failure with VMA returns `-ENOMEM`. Candidate error labels implement the same sequence. Trace payload parity and other allocator paths remain open. This static CFG finding does not close the overall Binder or boot audit; no compile/test/device/flash.

> Binder shrinker tracepoint continuation (2026-12-03): Image KALLSYMS resolves the four dynamic trace sites in `binder_alloc_free_page` to `binder_unmap_user_start/end` around `zap_page_range`, then `binder_unmap_kernel_start/end` around physical-page free and `page_ptr` clearing. No kernel-range unmap call occurs in that bounded CFG; the kernel-named trace pair is nevertheless present and now restored in active source. Page-range trace branches and remaining allocator APIs remain open; static only, no compile/test/device/flash.

> Binder shrinker count/scan entry audit (2026-12-03): exact Image entries `binder_shrink_count` (`0xffffff8008ecc4ec`) and `binder_shrink_scan` (`0xffffff8008ecc50c`) now have a bounded saved listing. Count calls `list_lru_count_node`; scan passes node 0, NULL callback data, and the `binder_alloc_free_page.cfi_jt` callback to `list_lru_walk_node`, accumulating isolated pages while budget remains. This agrees with the active inline `list_lru_walk` wrapper at the reviewed boundary. Factory node-mask/config resolution and remaining allocator paths stay open. Listing SHA-256 `c8be48ddefd8f164dd6d4a80cc6f1bb9bb22a9a7a96710096721f0e126a0db2b`; static only, no compile/test/device/flash.

> Binder page-range tracepoint audit (2026-12-03): mapped all seven Image tracepoint objects in `binder_update_page_range` and confirmed entry event arguments, page-index arguments, and start/end placement for LRU removal, allocation/map success, free-range, and reverse unwind against the active trace macros. The bounded Image raw-event functions also confirm the update-range payload (`pid`, allocate flag, start offset, byte size) and shared page-class payload (`pid`, page index). Compiler-level static-key/registration parity remains unverified. Listing SHA-256 `9fa0edf3d73133cd381ed3af1403a027c2e2f5bcf9b105aa5c7abdfb7b15b983`; details are in `early-boot/android-binder-source-closure-review-20261203.md`; static only.

> Binder mmap allocator setup/error unwind (2026-12-03): Image entry `binder_alloc_mmap_handler` (`x0=alloc`, `x1=vma`) compared with active source through both allocation failures and common cleanup. Confirmed `-EBUSY` existing-map path, page-array then 0x68-byte buffer allocation, `-ENOMEM` cleanup order, initial free buffer, half-range async quota, mm ref and barrier-before-VMA publication. Exact compiler parity remains unverified. Bounded listing `early-boot/binder-allocator-stock-image-disassembly-20261203.s`; no build/test/device/flash.

> Binder free-buffer/coalescing continuation (2026-12-03): Compared `binder_alloc_free_buf` (`0xffffff8008eca6f4`), internal locked worker (`0xffffff8008eca72c`) and `binder_delete_free_buffer` (`0xffffff8008ecc2d8`) with active code. Confirmed size/alignment and async-credit accounting, full-page release bounds, next-then-previous neighbor coalescing, free-tree/list ordering, and page retention when shared or page-aligned. Listing SHA-256 `6f983bd2897cbb656f97146dfa005ede13b2d65ada1a91df4b8570b80246106c`; semantic CFG only, generated-instruction parity remains open.

> Binder new-buffer allocation/search continuation (2026-12-03): Compared factory entry `binder_alloc_new_buf` (`0xffffff8008ec9f14`, six args) with active allocation logic. Confirmed VMA/overflow/async-quota failures, 8-byte sizing, smallest-fitting free-tree search and diagnostics, clipped page preparation before metadata changes, split-descriptor rollback, allocated/free-tree transition and async quota charge. Listing SHA-256 `85bc86c488c92d83c6d6ed6ff883954a174c744240a2ba61c0d6d9ce24e6ba5a`; semantic CFG only, compiler parity/runtime remain open.

> Binder user-buffer free authorization lookup (2026-12-03): Audited `binder_alloc_prepare_to_free` (`0xffffff8008ec9e7c`, `x0=alloc`, `x1=user_ptr`). The Image locks `alloc->mutex`, searches the free-buffer address tree rooted at `alloc+0x50` using exact `data` pointer at `buffer+0x58`, traps if a free node appears in that tree, returns NULL for no match and `ERR_PTR(-EPERM)` when `allow_user_free` is absent; otherwise clears that permission bit and returns the buffer. Candidate source matches this bounded state transition. Listing SHA-256 `a7bc1e2dd0b586f967c78c9173b06f1528a92c3b8461ea2f306faaef9dbe13b9`; allocator and complete boot audits remain open, no build/test/device/flash.

> Binder process teardown continuation (2026-12-03): Compared factory `binder_alloc_deferred_release` (`0xffffff8008ecac4c`, `x0=alloc`) with the candidate. Confirmed VMA-null invariant under mutex; allocated-tree drain with transaction invariant and locked free; free-descriptor list drain; page-array scan (`alloc+0x60`, size `+0x68`, stride `0x20`, `page_ptr+0x10`) with LRU removal and physical page free; then array free, unlock, retained-mm drop. Candidate follows the observed order. Detailed field map and caveats: `early-boot/android-binder-source-closure-review-20261203.md`; listing SHA-256 `872b1397e93a53c3d2b85f8f24049db81cacf60e6780fede63af44bd01d74723`. Static semantic comparison; Binder and full boot audit remain open.

> T-PHY probe source correction (2026-12-03): Exact Image call `device_rename(dev, of_node->name)` at `0x605854` is followed by a result check and next probe operation, without a store to `platform_device.name`. Removed the reconstruction's unobserved `pdev->name = pdev->dev.kobj.name` write. Evidence and source location: `early-boot/mtk-tphy-probe-review-20261201.md`. Static source correction only; exact #103 FDT/PHY-defer attribution and full boot audit remain open.

> MTU3 probe source correction (2026-12-03): Exact Image at `0xffffff8008ca2cc0..0x8ca2ce0` calls `device_rename`, checks/logs its return, then stores `ssusb` as driver data; there is no write to `platform_device.name`. Removed the candidate's extra `pdev->name` assignment and corrected the prior review statement. Details: `early-boot/mtu3-probe-startup-route-review-20261202.md`. Static correction only; no build/test/device/flash.

> USB composite device helper audit (2026-12-04): Compared exact `composite_dev_prepare` (`0xffffff8008cd39b4..0x8cd3ab4`) and `composite_dev_cleanup` (`0xffffff8008cd3b5c..0x8cd3d14`) with `drivers/usb/gadget/composite.c`. Found two Image-to-source gaps: the 4-KiB ep0 buffer uses GFP `0x006080c0` (`GFP_KERNEL|__GFP_ZERO`), so candidate `kmalloc` was changed to `kzalloc`; cleanup's unconditional INFO diagnostic `"%s os_desc_req[%d]=%p cdev->req[%d]=%p\n"` was missing and is restored as `pr_info()` between string-container cleanup and request teardown. Remaining allocation/error unwind, ep0 request state, device-file handling, request teardown and endpoint disposal follow the Image at bounded CFG level. Full ABI/map and disassembly hashes: `early-boot/composite-dev-prepare-cleanup-source-review-20261204.md`. Static only; no build/test/device/flash; complete USB and boot audit remain open.

> Composite OS descriptor request preparation (2026-12-04): exact `composite_os_desc_req_prepare` (`0xffffff8008cd3ab4..0x8cd3b5c`) uses `GFP_KERNEL` for request and 4-KiB buffer, frees the request on buffer allocation failure, and stores cdev/context plus setup-completion callback on success. Found and restored its Image INFO log `"%s %p\n"` (`__func__`, request pointer) immediately after successful request allocation. Evidence/raw listing hash: `early-boot/composite-dev-prepare-cleanup-source-review-20261204.md`, `composite-os-desc-prepare-stock-disassembly-20261204.s` SHA-256 `a6668e5c08751720f3c4491d52920a6f5ab539d6e1eacac0a723e34bd2d0d159`. Static only; no build/test/device/flash.

> Composite OS-descriptor failure-path defect (2026-12-04): On buffer-allocation failure, the Image frees `cdev->os_desc_req` without clearing `cdev+0x10`, returns `-ENOMEM`, and its `configfs_composite_bind` caller then runs `purge_configs_funcs` followed by `composite_dev_cleanup`; cleanup sees the stale non-NULL request and reads/frees it again. Candidate preserves the same Image behavior; leave it documented rather than silently diverging. This proves a static stale-pointer/double-free path, not a runtime crash or #103 attribution. Callsite chain and limitations: `early-boot/composite-dev-prepare-cleanup-source-review-20261204.md`.

> MTU3 GPD ring allocation correction (2026-12-04): Exact Image `mtu3_gpd_ring_alloc` (`0xffffff8008cab200`) sets ring `end = start + 0x8f0`, and `mtu3_qmu_init` creates pool elements of `0x900` bytes; with 16-byte GPDs this is 144 entries. Candidate had `MAX_GPD_NUM=64`, contradicting its own `0x900` factory pool-size evidence and limiting ring bounds. Changed active `drivers/usb/mtu3/mtu3_qmu.h` to 144 so pool size, allocation bounds and descriptor ring match the Image. `mtu3_gpd_ring_free` (`0xffffff8008cab254`) passes pool/start/DMA handle to the free helper and zeroes all five ring words, matching source. Full ABI, field map, exact flags and listing hashes: `early-boot/mtu3-gpd-ring-allocation-source-review-20261204.md`. This supersedes the size-match assertion in the earlier QMU init review. Static only; no build/test/device/flash; broader MTU3 and boot audit remain open.

> MTU3 GPD address-bound follow-up (2026-12-04): In the exact `mtu3_qmu_isr` completion path the Image computes `(current_dma - ring_dma) >> 4`, accepts indices `0..0x8f`, and returns NULL above 143 (`0xffffff8008cabe14..0x8cabe48`). Both TX and RX inlined next-GPD address calculations similarly bound the enqueue index at `0x8f` (`0xffffff8008cab40c..0x8cab434`, `0xffffff8008cab4ac..0x8cab4d4`). These independently confirm the corrected 144-entry source bound and 16-byte stride. Detailed locations: `early-boot/mtu3-gpd-ring-allocation-source-review-20261204.md`. Static only; malformed alignment behavior and full MTU3/boot audit remain open.

> T-PHY probe slew-property closure (2026-12-04): Exact Image calls at `0x605914` and `0x60592c` resolve to `device_property_read_u32_array` (`0xffffff800888d814`) with `nval=1`. They read `mediatek,src-ref-clk-mhz` into `tphy+0x2c` and `mediatek,src-coef` into `tphy+0x30`, after defaults 26/28 are stored; ignored errors preserve those defaults. The inline `device_property_read_u32()` wrapper and current member layout match this behavior. Details are in `early-boot/mtk-tphy-probe-review-20261201.md`, section “Exact slew-property helper and destination cross-check”. Probe/provider/DT runtime attribution remains open; static only.

> T-PHY managed MMIO-resource closure (2026-12-04): Exact `devm_ioremap_resource` (`0xffffff80086617f4..0x8661984`) now compared with active `lib/devres.c`. Resource type/range/name validation, busy and allocation failures, devres ownership, map-failure release and error returns agree semantically. The Image's runtime PTE_NG choice uses `ARM64_UNMAP_KERNEL_AT_EL0` (cap 23), and candidate `ioremap()` expands through `PROT_DEFAULT/PTE_MAYBE_NG` to the same conditional bit; factory and active configs both set `CONFIG_UNMAP_KERNEL_AT_EL0=y`. Evidence/listing hash: `early-boot/devm-ioremap-resource-source-review-20261204.md`, `devm-ioremap-resource-stock-disassembly-20261204.s` SHA-256 `00fe25afa5e4c761ebb84ff6fd4e541fd0d2b115d804177763f664fb75cb7af5`. Exact runtime cap and #103 resource/FDT success remain unproven; no build/test/device/flash.

> Generic OF-PHY lookup/registration closure (2026-12-04): Rechecked exact Image `_of_phy_get` (`0xffffff8008684998`), `devm_of_phy_get_by_index` (`0xffffff8008685058`), `__of_phy_provider_register` (`0xffffff8008685418`) and `__devm_of_phy_provider_register` (`0xffffff80086854f8`) against active `drivers/phy/phy-core.c`. The direct provider/direct-child scan, `-ENODEV` parse/disabled errors, `-EPROBE_DEFER` absent-provider/owner errors, second PHY-owner ref, node/device refs, registration list locking and managed cleanup agree semantically. T-PHY registers a NULL-children, NULL-owner provider and translator errors are `-EINVAL`, separating them from provider-absence defer. Exact #103 provider-list/FDT state remains unknown. Function ABI and four listing hashes are in `early-boot/usb103-mtu3-phy-defer-attribution-20261202.md`, section “Exact PHY provider lookup source closure”. Static only; no build/test/device/flash.

> T-PHY child-node object association closure (2026-12-04): Exact `devm_phy_create` (`0xffffff80086852b0`) passes the supplied DT child to `phy_create` (`0xffffff8008685110`), which stores `node ?: dev->of_node` at `phy+0x2f8`; this is the `phy->dev.of_node` later compared by `mtk_phy_xlate` with the parsed phandle node. Struct allocation/ID/device/ops setup, optional `phy-supply` defer handling, device add and managed release agree with active `phy-core.c`. This closes the static object-association link for the provider chain; it does not recover attempt #103's unavailable final FDT/provider list. Exact offsets and raw hashes are in `early-boot/usb103-mtu3-phy-defer-attribution-20261202.md`, “T-PHY child-node object creation cross-check”. No build/test/device/flash.

> Watchdog pretimeout-registration gate (2026-12-04): завершён последний вспомогательный gate после `watchdog_cdev_register`: `watchdog_dev_register` вызывает `watchdog_register_pretimeout`, но MTK `watchdog_info.options` не содержит `WDIOF_PRETIMEOUT`, поэтому helper немедленно возвращает 0 до аллокации и не может сорвать регистрацию cdev. Унаследованный watchdog путь теперь закрыт статически до этой точки; всё ещё неизвестны runtime `WDT_MODE.EN` и фактический `handle_boot_enabled` в конкретной попытке #103, а #103 config был без `CONFIG_WATCHDOG`. Запись: `early-boot/watchdog-inherited-handoff-20261201.md`, “Pretimeout registration gate cross-check”. Статически; сборку/тест/устройство/прошивку не выполнял.

> UFS TM response follow-up (2026-12-04): сравнил generic 4.19
> `ufshcd_task_req_compl()` с сохранённой factory abort caller disassembly.
> Generic contract: возвращается OCS; отдельно записывается `resp` из BE
> `task_rsp_upiu.output_param1` по UTMRD `+0x3c`, маска `0xff`, только при
> OCS_SUCCESS (при ошибке OCS `resp` не изменяется). Factory `ufshcd_abort`
> проверяет OCS по UTMRD `+0x08`, service response по `+0x3c`; QUERY_TASK
> трактует `0x08` как pending и `0x00` как not pending, ABORT_TASK требует
> `0x00`; ошибка helper/OCS имеет приоритет. Описание добавлено в
> `early-boot/ufs-crypto-image-source-closure-20261204.md`. Семантика abort
> полей закрыта; vendor OCS-to-errno, reset/raw-UPIU callers и общий аудит
> загрузки остаются открыты. Статическая сверка, без сборки/тестов/устройства/
> прошивки.

> UFS reset/raw response follow-up (2026-12-04): продолжил чтение сохранённых
> caller listings. Device reset (`LOGICAL_RESET`) после helper проверяет OCS
> по UTMRD `+0x08`, затем top byte output_param1 по `+0x3c`; при OCS=0 и
> service response=0 считается успешно, иначе возвращает ошибку (если OCS
> ненулевой, нормализует в `0x0f`, когда helper не вернул собственную ошибку).
> Raw-UPIU API после успешного OCS копирует 32-byte response UPIU из UTMRD
> `+0x30` в выходной буфер; ветви окончательной errno-нормализации ещё
> проверяются. Детали в `early-boot/ufs-crypto-image-source-closure-20261204.md`.

> UFS raw-UPIU parity closure (2026-12-04): завершил full return-path сверку
> `ufshcd_exec_raw_upiu_cmd` по сохранённому Image listing и активному BL8000
> источнику. Исправил ABI аннотацию: x0=hba, x1=req, x2=rsp, w3=msgcode,
> x4=desc_buff, x5=buff_len pointer, w6=desc_op (раньше кратко ошибочно
> подписал x4/x5 как context/length). В task branch OCS!=0 только логируется;
> helper result не меняется, а completed helper возвращает 0, значит API
> возвращает 0 даже при неуспешном OCS и не копирует response. Это одинаково
> в Image и candidate. Timeout даёт `-ETIMEDOUT`, invalid msgcode — `-EINVAL`.
> Воспроизведённый quirk сохранён, не исправлялся, чтобы держать паритет.
> Полная запись: `early-boot/ufs-crypto-image-source-closure-20261204.md`.

> UFS task-management callback parity (2026-12-04): bounded Image helper
> confirms setup vop at `hba+0xd8+0x60`, completion vop at `+0x68`.
> Completion hook receives `(hba, slot, 0)` after success or
> `(hba, slot, -ETIMEDOUT)` on timeout, under host lock after outstanding bit
> clear. Normal path copies UTMRD back before callback; timeout does not.
> Candidate `__ufshcd_issue_tm_cmd` ordering matches. Exact Image KALLSYMS has
> `ufs_mtk_setup_task_mgmt` at `0xbd3534` and `ufs_mtk_compl_task_mgmt` at
> `0xbd35e0`; both are registered in the candidate MTK ops. Actual runtime vop
> pointer and broken-auto-hibern8 quirk state for #103 remain unknown.

> UFS TM timeout source/config parity (2026-12-04): active candidate defines
> `TM_CMD_TIMEOUT=100 ms` and calls `msecs_to_jiffies`; resolved BL8000 config
> sets HZ=250, so candidate budget is 25 jiffies, equal to factory Image's
> literal `schedule_timeout(25)`. Exact Image build HZ remains independently
> unproven; see UFS closure report.


> Block inline-crypto primary-tree checkpoint (2026-12-04): imported the five
> block core sources and three API headers from the same-device candidate,
> wired Kconfig/Kbuild, and added narrow BIO/request-queue fields plus
> allocation lifetime, clone, DUN advance, submit, endio and init hooks. These
> hooks match the already saved factory CFG listings for generic/direct make
> request and bio completion. Candidate body hashes are recorded in
> `early-boot/ufs-blk-crypto-source-closure-20261204.md`. This is only the block
> core slice; fscrypt/F2FS/ext4, DM default-key, UFS crypto callback/core init,
> and config resolution remain open. No build/test/device/flash.


> Inline-crypto ABI/F2FS hold point (2026-12-04): exact Image places
> `bio::bi_crypt_context` at `bio+0x78`; active layout with factory
> `CONFIG_BLK_CGROUP` fields matches, so no padding was introduced. DM default
> key skip state remains absent. No fscrypt/F2FS import: primary has old
> 4-argument `f2fs_grab_read_bio`, lacks factory `f2fs_merge_page_bio` and
> fscrypt merge gates, and candidate fscrypt units have a different ABI.
> Also deferred `ufs_hba::hba_enable_delay_us` despite Image offset `+0x18e`
> because the active and candidate HBA layouts diverge before it. Exact offsets
> and next reconstruction constraints are in
> `early-boot/ufs-blk-crypto-source-closure-20261204.md`. Static only.


> Block merge/bounce continuation (2026-12-04): active primary now gates
> back/front bio merge and request merge through crypto-context/key/DUN
> compatibility helpers; the elevator merge predicate checks context
> compatibility. Low-memory bounce clone now retains the bio crypto context.
> These were the remaining block merge/bounce hooks visible in the same-device
> candidate and agree with Image-recorded bio lifetime semantics. Source closure
> report updated. No build/test/device/flash.


> Reused saved Ghidra project for UFS init (2026-12-04): Ghidra 12.2 headless
> opened the persistent `bl8000-vendor-4.19-corrected.gpr` read-only, without
> analysis. Its `ufshcd_init` pseudocode confirms HBA delay 1000 at +0x18e,
> reset vop after SCSI host registration, crypto init → HBA enable → HPB init
> before async scan. Stored as
> `early-boot/ufshcd-init-stock-pseudocode-20261204.c` (decompiler output, not
> source). Active UFS layout still diverges before that member; no blind port.
> This reused database avoids a full reimport.


> DM default-key staged (2026-12-04): copied the candidate-only target and
> added Kconfig/Kbuild, bio skip-default-key state, and target crypto
> passthrough capability bit. Preserved primary `limit_swap_bios` bit instead
> of reusing it as candidate does. Target source hash and current limits are in
> `early-boot/ufs-blk-crypto-source-closure-20261204.md`. Still missing
> `FS_ENCRYPTION_INLINE_CRYPT` implementation/callers and DM queue KSM setup +
> table capability intersection; no config resolution/build/test/device/flash.


> DM inline-crypto queue/table hooks staged (2026-12-04): active DM now creates
> a passthrough KSM, forwards eviction/wrapped-secret operations to child
> devices, destroys the KSM with its queue, and intersects crypto mode support
> at table restrictions. Linear and default-key targets opt in; unsupported
> targets clear the intersection. Source is candidate-derived and aligns with
> saved factory Image CFG review. Exact dm-37 target and remaining target opt-ins
> unknown; fscrypt/F2FS/ext4 and config closure remain open. No build/test.


> Factory fscrypt key lifecycle/selection audit (2026-12-04): reused the saved
> Ghidra project in read-only/no-analysis mode and resolved xrefs from
> `blk_crypto_init_key`, `blk_crypto_start_using_mode`, mode support and key
> eviction. Image pseudocode now bounds helper VAs `0xffffff8008478024`
> (inline-vs-software selection), `0xffffff8008478324` (prepared block key and
> backing-queue startup), and `0xffffff80084786b4` (per-queue eviction/ref
> release). Artifacts and parameter/field interpretation are in
> `early-boot/ufs-blk-crypto-source-closure-20261204.md` and the three
> `fscrypt-*-pseudocode-20261204.c` files. This closes the factory behavior,
> not the active source port: active 4.19 fscrypt still has only software
> transforms and frees the derived raw key; its mount ops and `fscrypt_info`
> must be adapted while retaining software fallback. F2FS source ABI/merge and
> post-read paths remain incomplete. No source edit/build/test/device/flash.

> Factory fscrypt policy ABI follow-up (2026-12-04): Image policy decoder
> `0x8476428` proves disk context format 1 (0x1c bytes) maps to in-memory
> policy v1/version 0, while format 2 (0x28 bytes) maps to policy v2. Validator
> `0x84761e4` checks mode pairs, version-specific flags, mutually exclusive
> v2 IV/DIRECT_KEY flags and reserved bytes. Master-key lookup and v1 logon-key
> payload checks are exported at `0x8472f8c` and `0x8475eb0`. Source evidence
> and remaining v2 keyring lifecycle gaps are in
> `early-boot/ufs-blk-crypto-source-closure-20261204.md`; no build/test/device/flash.

> Factory prepared-key cache follow-up (2026-12-04): Image `0x8475fcc` hashes
> the first 8 bytes of the policy key-spec area at `ci+0x5d` (v1 descriptor
> or v2 reserved/identifier prefix), then checks mode, inline/software prepared
> key slot and raw key bytes before sharing a cached per-file key; it increments refs and
> destroys duplicate entries. `0x84759bc` unlinks/frees on last reference,
> and `0x8474b64` sets the owned-key state before preparation dispatch. Exact
> pseudocode and current remaining gaps are documented in the block-crypto
> closure report. No source build/test/device/flash.

> Factory master-key ioctl/HKDF closure (2026-12-04): Image export now covers
> v2/v1 add-key path (`0x8473040`), master-key installation and per-user
> rings (`0x84733e8`/`0x8474740`), current/all-user removal
> (`0x8473bd8`/`0x847422c`), and key status (`0x8474270`), with F2FS/ext4
> ioctl dispatchers also traced. HKDF-Extract is `hmac(sha512)` with a
> memory-verified zero 64-byte salt; Expand contexts 1 (identifier) and 7
> (inode hash) are Image-anchored. Wrapped keys reach the exported KSM symbol
> `keyslot_manager_derive_raw_secret`. Function/parameter evidence is in
> `early-boot/ufs-blk-crypto-source-closure-20261204.md`; source restoration,
> active fscrypt, F2FS/ext4 plumbing and runtime USB/boot verification remain
> open. No build/test/device/flash.

> Factory fscrypt v2 inode-hash continuation (2026-12-04): in exact Image
> loader `FUN_ffffff8008474bd8`, the IV_INO_LBLK_32 policy path lazily derives
> a 16-byte key via `FUN_ffffff8008472648(master_key,7,NULL,0,out,16)`, then
> stores low32(SipHash-2-4(i_ino,key)) at `fscrypt_info+0x84`; the v2 DUN
> helper adds the logical block index. Selector 7 is cross-correlated to
> same-device candidate `HKDF_CONTEXT_INODE_HASH_KEY` and the helper's
> counter-based `fscrypt`-domain PRF expansion. This closes the prior hash-key
> derivation uncertainty, but factory v2 policy/keyring setup and the active
> legacy fscrypt adapter remain open. New pseudocode artifacts and precise
> ABI notes are in `early-boot/ufs-blk-crypto-source-closure-20261204.md`.
> Read-only Ghidra export only; no build, test, device interaction or flash.

> Active fscrypt baseline revalidation (2026-12-04): active reconstruction
> copies of `keyinfo.c`, `fscrypt_private.h`, `policy.c`, `bio.c`, and
> `include/linux/fscrypt.h` hash-identically to pristine 4.19.191. Confirmed
> source gap: legacy `fscrypt_operations`, software-only `fscrypt_info`, and
> page-decrypt `bio.c` without factory inline-crypto bio/DUN APIs. Exact hashes
> and contract boundary are recorded in the source-closure report. No source
> changes, build, test, device access or flash.
> Source progress: added the Image-confirmed HKDF primitive (`fs/crypto/hkdf.c`)
> to active 4.19 fscrypt, wired Kbuild and HMAC/SHA512 dependencies, and
> declared contexts 1–7. Its code hash matches the BL8000 donor; Image
> pseudocode/memory evidence independently confirms the algorithm. It remains
> uncalled until v2 keyring/master-key integration. No build/test/device/flash.
> UAPI progress: added v2 policy and factory key ioctl 23–26 structures in a
> separate `include/uapi/linux/fscrypt.h`, keeping legacy policy declarations
> in `linux/fs.h`; fixed layouts match Image ioctl sizes 0x50/0x40/0x80.
> Dispatch handlers and keyring state are still absent. No build/test.
> Further source progress: Image helpers `0x8476d70` and `0x847702c` confirm
> policy-ex ioctl 22 and nonce ioctl 27. Active policy.c now decodes format
> 1/0x1c and format 2/0x28 for 12/24-byte policy output and extracts the
> 16-byte nonce; ext4/F2FS native and compat dispatch call these helpers.
> Loaded-key policy-ex returns v1 policy from legacy fscrypt_info; cached v2
> policy still needs the reconstructed fscrypt_info. V2 writes,
> add/remove/status keyring and master-key lifecycle remain open. No
> build/test/device/flash.
> Added `-EOPNOTSUPP` stubs for policy-ex/nonce after inspecting the
> `CONFIG_FS_ENCRYPTION=n` header path, preserving disabled-fscrypt semantics.
> Source inspection only; no build.
> Policy-set path audit: Image helper `0x84764e4` accepts v1/v2 policy sizes,
> validates and checks existing context, then writes context lengths 0x1c/0x28
> with nonce. V2 calls `0x8473a1c` to require both master-key presence and
> current-user claim (admin override). Active v2 writes remain gated on
> restoring those keyrings; see detailed closure report.
> Keyring lifecycle foundation staged: `s_master_keys` field on super_block,
> cleanup at `__put_super()`, CONFIG_FS_ENCRYPTION made bool for the factory
> built-in path. Keyring creation/population and actual handlers remain open.
> No config/build/test/device/flash.
> Added active private contracts for master-key secret/object, user-ring and
> inode references, three per-mode prepared-key arrays, and spec-length/lookup
> APIs. Image records 0x10-byte slots at +0x118/+0x1b8/+0x258 and 0x310 object
> allocation; compiler/config layout is not yet verified. No keyring code or
> add/remove/status handlers are wired; no build/test.

> UFS generic-init status refresh (2026-12-05): re-read the current primary
> `sources/linux-4.19.191-stock-reconstruction/drivers/scsi/ufs/ufshcd.c`.
> Its `ufshcd_init()` now sets the 1000-us enable delay and contains the
> Image-confirmed order after `scsi_add_host`: variant device reset →
> `ufshcd_hba_init_crypto` → `ufshcd_hba_enable`; after enable it initializes
> HPB/TW/SKHPB state before `ufshcd_async_scan`. This supersedes the older
> entry at the top of this status file saying these steps were absent. The
> Image listing/pseudocode and field-offset caveats are in
> `early-boot/ufs-mtk-probe-image-source-closure-20261204.md` and
> `early-boot/ufs-crypto-image-source-closure-20261204.md`. Source presence
> and order are recovered; complete `ufs_hba` layout, all transitive crypto/
> HPB/feature source parity, config resolution and runtime UFS probe are still
> open. No build/test/device/flash.

> UFS stock runtime probe evidence (2026-12-05): same rooted stock capture
> `bootprof.txt` records `ufshcd-mtk(ufs_mtk_pltform)` probe at 1108.617 ms
> (17.292 ms) and `ufs_mtk_pltform_init` at 1108.813 ms (17.613 ms). Later
> same-capture kernel dmesg records `ufshcd-mtk 11270000.ufshci` and LU 2 HPB
> suspend/resume around 58 s; Android reports `sys.boot_completed=1`. This
> confirms runtime host presence/use in the stock run, but not initcall return
> code in bootprof or reconstructed-source/compiler parity. Evidence/hashes
> added to `early-boot/ufs-mtk-probe-image-source-closure-20261204.md`. No
> build/test/device/flash.

> UFS completion status/reject comparison (2026-12-05): factory pseudocode
> confirms Reject UPIU 0x3f and unexpected transaction types set the fatal
> response latch and return 0xff0000; OCS 0x0f maps DID_REQUEUE, OCS 0x06 maps
> DID_ABORT, success decodes UPIU/SCSI status, remaining OCS values map
> DID_ERROR with host diagnostics. Active primary source represents these
> result classes and previously recovered opcode/UPIU validations. Exact
> diagnostic argument parity/order and final compiled HBA offsets remain open.
> Detailed comparison: `early-boot/ufs-crypto-image-source-closure-20261204.md`.
> No source edits, build/test/device/flash.

> Evidence-label correction (2026-12-05): the compared response-status tree is
> embedded in `__ufshcd_transfer_req_compl` at Image VA
> `0xffffff8008c30310`; it is not a standalone exported factory
> `ufshcd_transfer_rsp_status` function. The comparison is caller-body CFG
> logic versus the active source helper. No behavioral conclusion changed.

> Fatal-latch control-flow correction (2026-12-05): full factory CFG shows the
> pre-existing latch returns early only when `ufshcd_state != RESET`. During
> RESET it completes the command with `DID_REQUEUE<<16`, accumulates its tag,
> then performs common request cleanup and logs the requeue bitmap. Corrected
> the active `ufshcd.c` completion routine accordingly. This supersedes the
> prior unconditional-return checkpoint. Source-only; no build/test/device/
> flash. Details in `early-boot/ufs-crypto-image-source-closure-20261204.md`.

> First-fatal-response control-flow correction (2026-12-05): factory
> `__ufshcd_transfer_req_compl` sets the latch and error/log byte, logs the
> fatal tag, and returns from the whole routine with 0xff0000 before DMA
> unmap, `scsi_done`, release, timestamp, or outstanding-request cleanup.
> Updated the active response helper/caller to preserve that early return and
> original unexpected-response code. Detailed invalid-UPIU reason diagnostics
> were then restored for tag/flag/LUN/residual/reserved[0] from Image strings
> and CFG argument flow. Reject/OCS diagnostic severity and register-print
> ordering remain open. Active `ufshcd.c` SHA-256 is
> `81ae687f5267cb988fac0fa8039c68468ae8c93be438ff46b0a667613d980fee`.
> Static source update only; no build/test/device/flash.

> UFS logger-level closure (2026-12-05): Image KALLSYMS resolves
> `0xffffff800887e1d8` to `_dev_info`, `0xffffff8008882708` to `_dev_err`,
> and `0xffffff80088827e8` to `_dev_warn`. Completion callsites show malformed
> UPIU/invalid-OCS/fatal/requeue logs use `_dev_info`; Reject/unexpected UPIU
> and non-success OCS use `_dev_err`. The reconstructed C was corrected.
> OCS error print order (host regs then host state) matches Image. Earlier
> “severity/order open” and source-hash notes are superseded. Current
> `ufshcd.c` SHA-256: `ecee5f8a094f75d253906ccc237762c772ada03956c369de849152a031a4a726`.
> No build/test/device/flash.

> UFS HBA layout correction (2026-12-05): supersedes the earlier report text
> that called HBA `+0x1038` a `struct completion`. Factory `ufshcd_init`
> stores delayed-work list links at `+0x1038/+0x1040/+0x1048`, callback at
> `+0x1050`, and initializes its embedded timer at `+0x1068`. PM callsites
> independently pass `hba+0x1038` to `__cancel_work_timer`,
> `queue_delayed_work_on`, and `cancel_delayed_work`. Corrected the active
> `ufshcd.h` layout to `struct delayed_work`; the `+0x1031` semantic label
> remains inferred. Worker body and source scheduling are still open. Saved
> Ghidra project: `analysis/vendor-artifacts/bl8000/ghidra-project/`
> `bl8000-vendor-4.19-corrected` (`.rep` 376 MiB); project accessed only with
> `-readOnly -noanalysis`. Worker export lookup missed the target function,
> so the output is explicitly marked as a miss, not treated as evidence. No
> build/test/device/flash.

> UFS runtime-PM flush-recheck path restored (2026-12-05): supersedes the
> preceding “worker body and source scheduling are still open” status. The
> existing read-only Ghidra Listing had instructions at worker VA
> `0xffffff8008c2d4b0` although no FunctionManager object existed; exported
> its exact 0x34-byte range without disassembly or database mutation. It
> loads `hba->dev`, calls `__pm_runtime_resume(dev, RPM_GET_PUT)` then
> `__pm_runtime_idle(dev, RPM_GET_PUT)`. Restored the callback, init, runtime
> predicate, CPU-8/system_wq queue at 0x4e2 jiffies, system-suspend sync
> cancellation and resume clear/non-sync cancellation in primary `ufshcd.c`.
> Factory `ufshcd_suspend` sets HBA +0x1031 from auto-BKOPS, otherwise checks
> `ufstw_need_flush` only for requested HIBERN8 or ACTIVE+AHIT mask paths;
> pending state skips the device-power transition and schedules the recheck.
> Full address/offset evidence, confidence limits, listing hashes and source
> hashes: `early-boot/ufs-crypto-image-source-closure-20261204.md`. Static
> only; no build/test/device/flash.

> UFS delayed runtime-PM recheck CFG cross-check (2026-12-05): exported stock
> `ufshcd_suspend` and adjacent PM wrappers from pre-existing Ghidra Listing
> instructions using `-readOnly -noanalysis`. Confirmed runtime latch at HBA
> `+0x1031`, source gating by `+0x988` auto-BKOPS and TW flush for HIBERN8 or
> ACTIVE+AHIT, common-exit queue on CPU 8/system_wq at `+0x1038` with `0x4e2`
> ticks, synchronous system-suspend cancellation, and resume's conditional
> clear/non-sync cancellation. Updated primary source to condition its resume
> cancellation on the latch as factory does. Exact ranges, addresses and
> hashes in `early-boot/ufs-crypto-image-source-closure-20261204.md`.
> `ufshcd.c` SHA-256: `02ad69df6f02ec173da02b7e957d5ee73b4f5b81e134970046d9bfc80b15c8dd`.
> Remaining UFS layout/compiler/runtime parity and broader boot audit gaps
> remain open. No build/test/device/flash.

> LK state-getter static recovery (2026-12-05): analyzed immutable
> `analysis/lk-a-core.bin` in a separate ephemeral Ghidra session and exported
> the evidence bundle to
> `early-boot/lk-state-getter-rea-evidence-20261205.json`. `FUN_46025990`
> (`0x46025990..0x46025997`) takes no arguments and returns the word read at
> global `0x460bda44` (raw file offset `0xbda44`, initial image value 1).
> The existing SMC/WDT loop uses this getter to gate a log and a branch on a
> loader-local word; this alone does not establish a K32/K64 selector or the
> live #103 value. The complete bounded result and caveats are in
> `early-boot/lk-state-getter-20261205.md`. The raw artifact and saved vendor
> kernel Ghidra project were not modified; the temporary REA analysis was
> closed after export. Need determine semantic source/possible indirect
> writes and retain #103 runtime register/FDT/WDT evidence. No build/test/
> device/flash.

> fscrypt master-key cache-bank lifetime recovery (2026-12-05): object
> allocation path `FUN_0x84733e8` allocates `0x310` bytes and initializes
> secret semaphore +`0x90`, ref state +`0xf8`, list head +`0x100`, and list
> lock +`0x110`. Factory destructor `FUN_0x8474614` tears down 30 prepared
> slots: three banks at +`0x118`, +`0x1b8`, +`0x258`, each ten 16-byte entries;
> then puts key reference +`0xf0` and frees object. Per-inode destructor
> `FUN_0x8475390` releases its global-cache attachment, unlinks under master
> lock +`0x110`, drops master-key reference and frees `0x90` bytes. Global
> cache final put `FUN_0x84759bc` removes the list node and destroys both
> prepared variants. Refcount helper names and one decompiler-ambiguous
> argument remain unresolved. Detailed memory map in
> `early-boot/ufs-blk-crypto-source-closure-20261204.md`. Active legacy
> source still lacks this master-key/keyring architecture. No source/build/
> test/device/flash.

> LK watchdog #103/#104 controlled contrast (2026-12-05): rechecked the
> retained test artifacts, both build scripts/configs, and local watchdog
> core. Same kernel source tree, force-VBUS USB changes, HS ACM/RNDIS and
> delayed-bind initramfs; `.config` diff is LOCALVERSION plus watchdog
> enablement. #103 had watchdog disabled and heartbeat ends at 28.921430 s
> with no terminal cause. #104 enables `WATCHDOG`,
> `WATCHDOG_HANDLE_BOOT_ENABLED`, `MEDIATEK_WATCHDOG`; direct ACM uptime
> reached 140.85 s and `[wdtk]` reload logs continue through 140.196602 s.
> Local `watchdog_dev.c` confirms boot-enabled hardware starts core hrtimer
> pings until userspace takes over. Strong controlled evidence that #103's
> short window was an inherited boot-watchdog handoff gap; still not a direct
> #103 reset-cause record, because its pstore has no terminal cause and LK
> tuple is restored retained state. Full comparison:
> `early-boot/lk-watchdog-103-vs-104-controlled-contrast-20261205.md`.
> No device/build/test/flash this pass.

> fscrypt prepared-key cache control-flow completion (2026-12-05): corrected
> an evidence boundary from the prior pass. The small
> `fscrypt-masterkey-cache-stock-pseudocode-20261204.c` stops midway through
> `FUN_0xffffff8008475508`; the complete function is preserved in
> `early-boot/fscrypt-perfile-callers-stock-pseudocode-20261204.c` and the
> larger range export. Recovered the double-checked per-mode slot flow under
> mutex `0xffffff8009de1308`, selectors/contexts reaching derivation helper
> `0x8472648`, wipe after prepare via `0x847494c`, hardware-wrapped branch,
> and caller-specific v1 DIRECT_KEY tuple: slots master+`0x118`, selector 3,
> flags 0. Global cache helper `0x8475fcc` hashes `ci+0x5d`, compares mode,
> prepared variant and raw key; entry accesses imply links +0/+8, ref state
> +0x10, mode +0x18, prepared pointers +0x20/+0x28, key-spec +0x30, raw bytes
> +0x38. Field names and exact refcount semantics remain inferred/unresolved.
> Active `keyinfo.c` remains software-only and lacks this cache/ownership
> path; do not substitute the donor's distinct `keysetup_v1.c` table. Details
> and next evidence requirements are in
> `early-boot/ufs-blk-crypto-source-closure-20261204.md`. No source code,
> build, test, device or flash operation.

> fscrypt derivation helper stream (2026-12-05): completed the saved factory
> pseudocode review for `FUN_0xffffff8008472648`. ABI: master-key state,
> one-byte purpose selector, context pointer/length, output pointer/length.
> It builds `"fscrypt" || purpose`, processes output in <=64-byte blocks
> using a one-byte counter starting at 1, feeds the prior block after block
> one, then the domain separator and context, finalizes, truncates the last
> block, and wipes scratch/output on errors. Concrete indirect hash API/type
> remains unresolved; do not identify it as HKDF or AES-ECB without further
> evidence. Factory v1 DIRECT_KEY uses selector 3 with a one-byte mode-index
> context, output `mode->keysize`, and x4 flags 0. Detailed constraints in
> `early-boot/ufs-blk-crypto-source-closure-20261204.md`; active source remains
> unmodified and DIRECT_KEY unsupported pending transform/ownership mapping.
> No build/test/device/flash.

> fscrypt transform identity cross-correlation (2026-12-05): supersedes the
> preceding note's unknown-transform caveat. `FUN_0x8472444` allocates
> `hmac(sha512)`, checks 64-byte digest size, initializes keyed state, and
> stores it on the master-key object; `FUN_0x8472568` performs keyed setup.
> Thus `FUN_0x8472648` computes chained HMAC-SHA512 blocks over previous
> block, `"fscrypt" || purpose || context || counter`, counter from 1. This
> is HKDF-Expand-shaped, with no separate Extract observed in this call chain.
> Selector meanings remain callsite-specific/unresolved. Full cross-correlation
> and exact limitations are in
> `early-boot/ufs-blk-crypto-source-closure-20261204.md`. No source/build/test/
> device/flash.

> HKDF formula correction (2026-12-05): supersedes the last two fscrypt
> transform-status notes that said no Extract was observed and omitted the
> NUL in the domain label. Factory chain `FUN_0x8472444` calls `0x8472568`,
> which HMACs the raw secret using the 64-byte all-zero salt at
> `0xffffff8009a1f09c`, then keys the master transform with that PRK. This is
> HKDF-Extract. `FUN_0x8472648` expands with
> `T(i)=HMAC-SHA512(PRK,T(i-1)||"fscrypt\\0"||purpose||context||i)`; the
> little-endian 64-bit literal encodes 8 bytes `fscrypt\\0`, followed by the
> purpose byte as the ninth byte. Exact salt-byte export and callsites are
> preserved in `early-boot/fscrypt-hkdf-extract-salt-bytes-20261204.txt`,
> `fscrypt-masterkey-derivation-stock-pseudocode-20261204.c`, and the detailed
> closure report. No source/build/test/device/flash.

> Newest cross-subsystem checkpoint (2026-12-05): retained #103/#104 run
> artifacts and local watchdog core now support the inherited boot-WDT handoff
> explanation for #103's ~29s cutoff: same USB/kernel source, WDT disabled in
> #103 versus boot-enabled MTK core handoff in #104, which reports WDT kicks
> and ACM uptime 140.85s. No direct #103 reset-cause record, so this remains
> strongly supported rather than observed. Detailed comparison:
> `early-boot/lk-watchdog-103-vs-104-controlled-contrast-20261205.md`.
> Active reconstructed `bl8000_initramfs_defconfig` has all three required
> watchdog options enabled. #103 filtered ACM capture starts heartbeats at
> 2.817487s and ends at 28.921430s; LK's candidate loop sets 30s just before
> handoff, a close timing fit (not direct deadline/reset evidence). Source/
> config audit only; no build/test/device/flash.

> Factory USB role-switch endpoint closure (2026-12-05): joined the saved
> factory runtime DT with the exact-Image extcon probe, MTU3 OTG init, role
> worker/notifiers and generic role-switch review. Factory `/extcon_usb`
> (`mediatek,extcon-usb`) has `dev-conn=<0xcc>`, exactly the SSUSB node's
> phandle; SSUSB has `usb-role-switch`, `dr_mode=otg`. Thus extcon is a BL8000
> factory DT consumer that obtains the MTU3 switch and can request DEVICE/HOST
> through power-supply/TCPC events; it is not merely a Xiaomi reference.
> Factory captured config and active reconstruction defconfig both select the
> reviewed extcon, MTU3 dual-role, role-switch, TCPC/MT6360 and Type-C U3 mux
> components as built-ins; this is only this route's config slice, not whole
> config closure.
> This closes static endpoint attribution, not attempt #103 final-FDT, actual
> provider probe success, role state, ACM attribution, or instruction-level
> parity. Details and artifact digests:
> `early-boot/usb-stock-role-switch-endpoint-closure-20261205.md`. No source,
> build, test, phone, boot or flash operation.

> LK #103 mode-selector closure (2026-12-05): decoded the loader's final
> branch through its indirect selector pointer slot `0x46159a70` to the exact
> same slot written by `FUN_4604bfe8` while parsing `bootopt=`. The retained
> #103 pstore command line contains `bootopt=64S3,32N2,64N2`; parser offset
> `+0x12` selects the third token `64`, writes mode 1, and the loader's
> nonzero branch calls `0x46028354` with the K64 tuple `(fp,r8,0,1)`.
> Together with #103's AArch64 kernel banner this resolves the previously
> open K32/K64 branch choice for #103. It does not expose raw registers,
> numeric `fp/r8`, final FDT bytes, or exact watchdog continuity. Detailed
> address/ABI cross-reference:
> `early-boot/lk-smc-boot-abi-review-20261205.md`. Static+retained-log review;
> no source/build/test/device/boot/flash.

> UFS HBA init-order follow-up (2026-12-05): active reconstructed
> `ufshcd_init()` source now includes factory order reset → crypto init → HCE
> enable → HPB init → async scan, plus the observed SCSI-host/clock/HBA unwind.
> This resolves the prior source-order omission only. Exact Image stores
> `1000` at `hba+0x18e` (`0xbab37c`); later anchors include
> `inv_resp_work+0x1e0` and `ufs_stats.event+0x260`. Active `struct ufs_hba`
> offsets are still unverified against the selected factory CONFIG and those
> Image anchors, so this is a source-port hold point. Details:
> `early-boot/ufs-mtk-probe-image-source-closure-20261204.md`. No source edit,
> build, test, device, boot or flash operation.

> Factory-config resolution follow-up (2026-12-05): ran config-only
> `olddefconfig` in `/tmp` against the primary reconstruction tree. It retains
> all active `ufs_hba` conditional layout gates (UFS_FEATURE, SKHPB, UFS_CRYPTO)
> and UFS/inline-crypto selections. It does not resolve full stock config:
> 303 symbols changed, 248 factory `=y` symbols lost, including
> the absent Kconfig symbol `FS_ENCRYPTION_ALGS`. Focused compare confirms all
> its AES/CBC/CTS/ECB/HMAC/SHA*/XTS/CTR algorithm options and ext4/f2fs inline
> encryption remain `=y` because active `FS_ENCRYPTION` selects them directly;
> this is a Kconfig-model delta, not demonstrated crypto loss. Host config
> metadata is GCC 16.2.1 vs factory Clang 11.
> Preserved derived config `early-boot/stock-config-olddefconfig-20261205.config`
> SHA-256 `c4728a5113e368f8520ffc9a192d35f2a8c6cd6f761410e588294ad73046cf4e`.
> No kernel compile or record-layout extraction; HBA offset anchors remain open.

> Layout extraction correction (2026-12-05): the prior sentence is superseded.
> Syntax-only AArch64 Clang 11 probe, exit 0, confirms active source matches
> factory `hba+0x18e`, `inv_resp_work+0x1e0`, and `ufs_stats.event+0x260`, but
> not the UFSF/crypto tail: current `feature_layout_gap+0xfb8`, `ufsf+0x1058`,
> crypto/KSM `+0x13d0..+0x13f0`; factory Image uses `+0x1030`, `+0x10c0`,
> `+0x1458..+0x1478`. Exact layout/probe retained in
> `early-boot/ufs-hba-layout-clang11-20261205.txt` and
> `early-boot/ufs-hba-layout-probe-20261205.c`; detailed method/deltas in
> `early-boot/ufs-mtk-probe-image-source-closure-20261204.md`. No kernel Image
> build, test, device, boot or flash.

> #103 exact-image evidence boundary tightened (2026-12-05): read-only listing
> and streaming hashes of `independent-kernel103-source.tar.zst`
> (`8dc437e912b1b2036307e84bb12f838125ad24c10e8593bbfc0a643f823350f7`)
> found only the known rebuild image (`03407382…`) and packaged DTB
> (`356fddc0…`); no exact flashed hash `ec21899a…` or alternate DT artifact
> is inside that archive. This removes one plausible recovery source but does
> not resolve numeric #103 `r8` / final FDT. Details in
> `early-boot/boot-dtb-dtbo-provenance-review-20261203.md`. No extraction,
> build, boot, test, device or flash operation.

> UFS ABI follow-up (2026-12-05): restored five missing fields in active
> `struct ufs_dev_info` (`max_lu_supported`, `wmanufacturerid`, `model`,
> `wspecversion`, `clk_gating_wait_us`). Clang 11 layout now places factory
> `auto_bkops_enabled` exactly at `hba+0x988`. Tail remains unresolved:
> gap `+0xfd0` vs `+0x1030`, UFSF `+0x1070` vs `+0x10c0`, crypto/KSM
> `+0x13e8..+0x1408` vs `+0x1458..+0x1478`. Gap compiles to `0xa0`, but
> Image interval is `0x90`; an additional `0x60` before the gap and `0x20`
> between UFSF and crypto need field-level evidence. No speculative padding
> edit, kernel build, test, device, boot or flash. Updated layout file:
> `early-boot/ufs-hba-layout-clang11-after-dev-info-20261205.txt`, SHA-256
> `0974453487a233970818cd93cb61af94eb4edb1ac011b97bb56908b201c276b8`.

> UFS factory-layout progress (2026-12-05; supersedes prior offset table):
> syntax-only Clang 11 now uses autoconf generated directly from the captured
> stock `.config`. Restored opaque HBA span `unknown_fd0[0x60]` from the end of
> `bsg_queue` `+0xfd0` to factory latch `+0x1030`; corrected post-delayed-work
> opaque tail to `0x20`. Compiler confirms latch `+0x1030`, delayed work
> `+0x1038`, timer `+0x1068`, UFSF `+0x10c0`, and auto-BKOPS `+0x988`.
> Crypto/KSM still sit at `+0x1438..+0x1458`, `0x20` early vs factory
> `+0x1458..+0x1478`; leave open until UFSF/SKHPB field evidence is recovered.
> `unknown_fd0` is a size placeholder with unknown semantics. New layout:
> `early-boot/ufs-hba-layout-clang11-after-fd0-gap-restore-20261205.txt`, SHA
> `1f27398a646b3be0248788bf7659e1c1c5a3d04d4d002fa353fcc915c60c317f`.
> No kernel build, test, device, boot or flash.

> UFS SKHPB field correction (2026-12-05; supersedes the earlier issue flag
> placement): factory Image stores `issue_ioctl` at HBA `+0x1390`; `+0x1370`
> to `+0x138f` is still unidentified. Eight LU pointers begin `+0x1398`.
> Factory suspend anchors LU work at `+0x80` delayed, `+0x108` delayed, and
> `+0x190` regular; the compiler-matched source places `lun +0xa40` and
> `hba +0xa48`. Source and disassembly details are in
> `early-boot/ufs-mtk-probe-image-source-closure-20261204.md`, section
> “Superseding correction: issue flag and per-LU work offsets”. Opaque gaps
> remain semantically unknown. Only these UFS structure offsets advanced;
> LK/FDT, full source/config, USB runtime and complete boot audit remain open.

> UFS SKHPB-to-crypto layout supersession (2026-12-05): the preceding two
> UFS entries are historical checkpoints and are superseded on the HBA tail.
> Factory Image references plus exact-config Clang layout place `skhpb_lup`
> at `+0x1398`, `skhpb_eh_work` at `+0x13d8`, `skhpb_quirk` at `+0x1408`,
> `sdev_ufs_lu` at `+0x1418`, and crypto/KSM at `+0x1458..+0x1478`. The
> reconstruction inserts `unknown_1378[0x20]` before the pointer table; its
> semantics remain unknown. Evidence, disassembly and layout hashes are in
> `early-boot/ufs-mtk-probe-image-source-closure-20261204.md`, section
> “Follow-up: SKHPB HBA tail aligned to factory Image”. This closes the
> measured 0x20 size displacement only; full UFS behavior/source parity and
> the overall boot audit remain open. No build, test, device, boot or flash.

> LK timer IRQ correlation correction (2026-12-05): the retained BL8000 FDT
> specifies `sys_timer@10017000` interrupt `<0 0x115 4>`; SPI 277 maps to GIC
> INTID 309, matching the stock `/proc/interrupts` label. LK's IRQ 316 is
> seven higher and its MMIO `+0x78` operation agrees with the channel-7
> interpretation from a cross-chip MTK map. This supports, but does not prove,
> that LK services SYST channel 7. Exact MT6877 channel IRQ mapping and #103
> reachability remain unknown. Evidence/hashes are in
> `early-boot/watchdog-inherited-handoff-20261201.md`, section “BL8000 DT
> interrupt-number correction”.

> Timer binding boundary (2026-12-05): factory `sys_timer` compatible selects
> the stock SYST init path (`+0x40/+0x44`, DT IRQ 309); the generic GPT init is
> gated on `mediatek,mt6577-timer`, absent from this node. Thus LK `+0x78` and
> IRQ 316 remain outside the Linux SYST event path evidence. Channel-7 remains
> a cross-chip-supported hypothesis only. Details in the watchdog handoff
> report, section “Linux timer binding boundary”.

> LK GIC helper tail (2026-12-05): resolved `0x46071a28` as an interworking
> thunk ending at a one-instruction `bx lr` stub (`0x46025140`). Both GIC
> helpers tail-return through it after their MMIO/EOI operation. Saved bounded
> listing: `early-boot/lk-gic-tail-thunk-stock-disassembly-20261205.s`. This
> closes that small control-flow gap only; overall LK handoff/boot audit stays
> open.

> SKHPB opaque-span scan (2026-12-05): bounded stock Image references from
> `skhpb_issue_req_dev_ctx` through `skhpb_pinned_work_handler` touch HBA
> `+0x1390` and `+0x1398`, with no literal field access to `+0x1370..+0x138f`.
> Adjacent `skhpb_prep_fn` accesses `+0x1398` only. This does not identify or
> prove the gap unused. Exact references and scope:
> `early-boot/ufs-skhpb-hba-tail-reference-scan-20261205.txt`.

> SKHPB LU structure boundary correction (2026-12-05): accesses to `+0x170`
> near `0xffffff8008c4208c` were from generic `ufshpb_*`, not SKHPB. Across
> the KALLSYMS-bounded window around the `skhpb_*` range, direct LU work
> references are
> `+0x80`, `+0x108`, `+0x190`; no direct literal `+0xe8` or `+0x170` LU
> access was found in the SKHPB contexts. The window includes adjacent generic
> UFS symbols, so this is not a claim that every instruction was SKHPB. These
> size-only spans remain unnamed. Scan:
> `early-boot/ufs-skhpb-lu-work-gap-reference-scan-20261205.txt`.

> LK/GIC numbering correction (2026-12-05; supersedes both earlier LK timer
> IRQ correlation paragraphs above): LK helper value 316 is a GIC INTID, while
> DT `GIC_SPI N` uses the SPI specifier and maps to INTID N+32. Thus the
> retained DT's IOMMU SPI 316 is INTID 348 and SYST SPI 277 is INTID 309;
> their distance from LK INTID 316 proves nothing about timer channel 7.
> Withdraw the channel-7 attribution. LK writes `1, 0x11, 0` to
> `0x10017078`, but that register, interrupt source and #103 branch reachability
> are unresolved. Corrected analysis:
> `early-boot/watchdog-inherited-handoff-20261201.md`, heading “GIC
> SPI-specifier vs LK INTID correction”. Static only; no build/test/device/
> flash/boot/reboot.

> LK state-getter data correction (2026-12-05): rehashed `analysis/lk-a-core.bin`
> against the retained SHA-256 and recalculated VA `0x460bda44` to raw offset
> `0xbda44`. The word there is `2`; `1` is the adjacent word at `0xbda40`.
> The saved xrefs bundle has one direct read at `0x46025994`, but that does not
> rule out computed/aliased stores. The getter's semantic role, all writers,
> and runtime value in attempt #103 remain open. Details in
> `early-boot/lk-state-getter-20261205.md`. The open REA session remains bound
> to the exact vendor kernel, not LK. Static only; no build/test/device/
> flash/boot/reboot.

> LK bootopt label cross-check (2026-12-05): the selector used by the loader's
> K32/K64 SMC split also selects the exact diagnostic argument `"32Bit"` or
> `"64Bit"` for `lk finished --> jump to linux kernel %s`. Both converge on
> the pre-entry IRQ/MMIO helper and 30-second WDT reload sequence. The #103
> pstore bootopt/parser evidence selects the nonzero K64 case. This corroborates
> branch interpretation, not the last refresh's execution time. Exact literal
> addresses, call arguments and instructions:
> `early-boot/lk-bootopt-arch-log-branch-20261205.s`; ABI/dataflow review:
> `early-boot/lk-smc-boot-abi-review-20261205.md`. No build/test/device/
> flash/boot/reboot.

> ConfigFS-to-ACM callback chain (2026-12-05): joined the #103 ConfigFS
> `acm.usb0` symlink/bind and high-speed configuration evidence to the stock
> Image path: `configfs_composite_bind` walks `cfg->func_list` and calls
> `usb_add_function(c,f)` at `0xffffff8008cd7540`; factory `acm_alloc_func`
> stores CFI thunk `0xffffff800925b0e8` in bind field `+0x50`; the accepted
> thunk branches to factory `acm_bind`, whose body is separately source-flow
> compared. Detailed cross-evidence and limits:
> `early-boot/usb103-runtime-acm-path-20261201.md`, plus
> `early-boot/usb-add-function-cfi-bind-targets-20261205.txt`. This closes the
> factory semantic callback chain and candidate #103's observed ConfigFS ACM
> route; it does not prove #103 binary identity or factory userspace route
> choice (FASTMETA is a separate conditional path). No build/test/device/
> flash/boot/reboot.

> Factory USB route resolution (2026-12-05): same-stock-capture cmdline lacks
> `androidboot.usbconfig=`, properties show `sys.usb.configfs=1`, and dmesg
> reports `configfs-gadget` high-speed SET_CONFIGURATION; bootprof says
> `USB ready`. The exact helper therefore gates to ordinary ConfigFS:
> `gadget_cfs_init` creates the Android state bridge, while FASTMETA
> `meta_usb_init` exits before its legacy composite probe. The `android0`
> uevents are consistent with that ConfigFS bridge and do not imply FASTMETA.
> Route is closed for this retained stock boot; stock composition is `adb`, so
> this is not evidence that factory ACM was enabled. Full evidence and limits:
> `early-boot/factory-stock-usb-route-runtime-crosscheck-20261205.md`. No
> build/test/device/flash/boot/reboot.

> FunctionFS bind prologue (2026-12-05): raw exact-Image instructions and
> KALLSYMS now reconcile `ffs_do_functionfs_bind()` plus inlined
> `functionfs_bind()` through `ffs_data` readiness, ConfigFS-vs-legacy mutex,
> `FFS_ACTIVE`/`FFS_FL_BOUND`, string-ID assignment, ep0 request allocation,
> completion/context pointers, and FFS reference handling. Report:
> `early-boot/functionfs-bind-prologue-source-review-20261205.md`. The
> descriptor-building body and mount/data lifetime remain open. Static only;
> no build/test/device/flash/boot/reboot.

> FunctionFS descriptor callbacks (2026-12-05): exact Image spans and CFI
> thunks for `__ffs_func_bind_do_descs`, `__ffs_func_bind_do_nums`, and
> `__ffs_func_bind_do_os_desc` were decoded and reconciled with active source.
> Covered per-speed descriptor storage, endpoint address lookup/autoconfig,
> descriptor reuse/duplicate errors, interface/string/endpoint renumbering,
> and Microsoft OS compatible-ID/property conversion. Details and raw listings:
> `early-boot/functionfs-descriptor-callback-source-reconciliation-20261205.md`.
> The VLA/caller traversal and cleanup paths remain open. Static only; no
> build/test/device/flash/boot/reboot.

> FunctionFS userspace descriptor entity callback (2026-12-05): exact Image
> body `__ffs_data_do_entity` at `0xffffff8008cee894` and CFI thunk
> `0xffffff80092554a4` (branch word `0x17ea64fc`) now match the active-source
> interface/string high-water counts and endpoint count/address consistency
> checks. The callback rejects endpoint counts >=31 and enforces equal address
> maps across speed descriptor sets. Report/listing:
> `early-boot/functionfs-user-descriptor-entity-callback-review-20261205.md`.
> The inlined descriptor byte walker and full descriptor-write transaction
> remain open. Static only; no build/test/device/flash/boot/reboot.

> FunctionFS runtime subset (2026-12-05): same stock capture enables
> `CONFIG_USB_F_FS` and `CONFIG_USB_CONFIGFS_F_FS`, mounts FunctionFS at
> `/dev/usb-ffs/adb`, `/dev/usb-ffs/mtp`, `/dev/usb-ffs/ptp`, and reports
> `sys.usb.config=adb`. This proves kernel/userspace availability and mount
> state, not the exact ConfigFS function symlinks at SET_CONFIGURATION. Active
> source callback locations (`ffs_func_bind`, `ffs_func_set_alt`,
> `ffs_func_eps_enable`) are recorded in the route cross-check. Exact Image
> KALLSYMS and direct-branch decoding now prove all nine `ffs_alloc()` callback
> pointers and CFI thunk targets match active-source assignments; see
> `early-boot/functionfs-callback-pointer-closure-20261205.md`. Function body
> set-alt/endpoint branch-flow reconciliation has since been completed against
> the raw Image for interface reverse-map errors, disable/deactivated/active
> states, endpoint enable/disable order, and event selection; see
> `early-boot/functionfs-set-alt-source-reconciliation-20261205.md`. FunctionFS
> bind/descriptor and mount/data parity plus exact runtime function links at
> SET_CONFIGURATION remain open. A Ghidra bind-body request timed out at the
> 450-second client deadline; no result was returned. No
> build/test/device/flash/boot/reboot.

> FunctionFS mount/data lifecycle (2026-12-05): reconciled exact Image
> `ffs_fs_mount` (including inlined `ffs_fs_parse_opts`), `ffs_sb_fill`,
> `ffs_data_put`, and `ffs_fs_kill_sb` against the selected
> `sources/linux-4.19.191-stock-reconstruction` source. Matched option parsing
> and default modes/owner, `ffs_acquire_dev`, error paths, `mount_nodev` and
> its `ffs_sb_fill` CFI callback, ownership handoff (`data.ffs_data=NULL`),
> superblock/root/ep0 creation, unmount `ffs_release_dev` + `ffs_data_closed`,
> and final-reference destruction/list invariants. Report and raw listings:
> `early-boot/functionfs-mount-lifecycle-source-review-20261205.md`,
> `ffs-fs-mount-stock-disassembly-20261205.s`,
> `ffs-fs-kill-sb-fill-stock-disassembly-20261205.s`. Supersedes prior status
> that mount/data parity was still open. Remaining FunctionFS work includes
> rare descriptor allocation/unwind paths and exact runtime ConfigFS links at
> SET_CONFIGURATION. Full boot audit remains open. Static only; no
> build/test/device/flash/boot/reboot.

> FunctionFS descriptor-input failure/unwind update (2026-12-05): followed
> `ffs_ep0_write`'s common error exits and inlined parser against the exact
> Image/source. Recorded invalid header/length/count/descriptor failures
> (`-EINVAL`), unsupported flags (`-ENOSYS`), eventfd errno, callback errors,
> copied-buffer/VLA cleanup, partial epfile dentry rollback, `FFS_CLOSING`
> transitions, and early state side effects (`user_flags`, eventfd context,
> entity counters) not rolled back by the source error label. Updated
> `early-boot/functionfs-descriptor-stream-ingest-review-20261205.md`.
> Supersedes the preceding entry's statement that these parser/write unwind
> paths remain open at semantic control-flow level. Exact ConfigFS function
> links at SET_CONFIGURATION and the global boot audit remain open. No
> build/test/device/flash/boot/reboot.

> UFS HCE quirk reachability source pass (2026-12-05): `scsi_host_alloc()`
> zeroes its HBA private allocation; the reconstructed MTK variant keeps
> `UFS_MTK_HOST_QUIRK_BROKEN_AUTO_HIBERN8` in its separate `host->cfg` and
> does not assign generic `hba->quirks`. The source tree has no MTK/generic
> writer for `UFSHCI_QUIRK_BROKEN_HCE` before the normal HCE call. This closes
> active-source reachability, not the factory Image runtime value; exact Image
> writer/xref audit remains open. See
> `early-boot/ufs-crypto-image-source-closure-20261204.md`. Global audit
> remains open. No build/test/device/flash/boot/reboot.

> Exact Image UFS HCE quirk-path disposition (2026-12-05): saved complete
> factory `ufshcd_hba_enable` pseudocode (`0xffffff8008c27e6c..0xffffff8008c28077`)
> contains no `hba->quirks` read or `BROKEN_HCE` alternate route. Factory
> allocation adds `__GFP_ZERO`; bounded allocator/platform/generic/MTK init
> evidence shows no pre-HCE store to HBA `quirks`. The allocator's nearby
> `shost+0x180` bit clear is outside private HBA (`shost+0x958`). The active
> conditional therefore does not change BL8000's normal path. Full
> Image-wide indirect writer census remains open; Ghidra query timed out at
> 450s. See `early-boot/ufs-crypto-image-source-closure-20261204.md`. Global
> audit remains open; no build/test/device/flash/boot/reboot.

> UFS HBA direct-store scan (2026-12-05): a whole exact-Image word-aligned
> encoding scan found 69 `STR W,[Xn,#0x104]` candidates; the four in UFS-linked
> text are all trace-probe wrappers incrementing a shared trace counter, not
> stores through the HBA pointer. This excludes direct word stores to the
> current `hba->quirks` offset, but computed aliases/other access widths remain
> outside this scan. Details and offsets are in
> `early-boot/ufs-crypto-image-source-closure-20261204.md`. Global audit
> remains open. Static only; no build/test/device/flash/boot/reboot.

> FunctionFS EP0 queue/wait helper (2026-12-05): bounded factory Image
> `__ffs_ep0_queue_wait` at `0xffffff8008cee6dc..0xffffff8008cee79b` and
> compared branch/data flow with active `f_fs.c`: short-packet bit, IRQ
> spinlock release, NULL-buffer poison, completion reset, GFP_ATOMIC
> `usb_ep_queue`, interruptible wait, successful setup-state clear, and
> dequeue/`-EINTR` path. Exact Image bytes were revalidated by decompressing
> the retained gzip and matching SHA-256 `d3e99b...`. Listing and field map:
> `early-boot/ffs-ep0-queue-wait-stock-disassembly-20261205.s` and
> `early-boot/functionfs-ep0-queue-wait-source-review-20261205.md`. This closes
> the helper's static source/instruction slice; runtime request handling,
> ConfigFS links and full kernel parity remain open. No build/test/device/
> boot/reboot/flash.

> Factory printk target-defconfig correction (2026-12-05): Image/config review
> confirms `PRINTK_MTK=y`, `PRINTK_MTK_UART_CONSOLE=y`,
> `PRINTK_PREFIX_ENHANCE=y`, and `MTK_ENG_BUILD` unset. Restored source hooks
> and existing mtprintk Kconfig/Kbuild wiring were present, but the active
> `bl8000_initramfs_defconfig` had omitted those three required selections.
> Added them so a fresh target defconfig carries the factory printk behavior;
> no Kconfig resolution/build was run, so resulting `.config` is unverified.
> Exact Image evidence and remaining `printk.disable_uart` consumer uncertainty:
> `early-boot/stock-mtk-printk-control-review-20261201.md`. No
> build/test/device/boot/reboot/flash.

> `printk_disable_uart` literal-pointer cross-check (2026-12-05): an exact
> Image byte scan finds two full 64-bit pointer values for the variable:
> `0x0133be88` inside an unowned pointer-data run and `0x01b94c50` as the
> `arg` word in KALLSYMS `__param_disable_uart` (`+0x20` from descriptor base
> `0x01b94c30`). The unowned run's table/consumer is unresolved; neither
> occurrence proves a code read. This extends, but does not close, the
> bounded negative search. Details:
> `early-boot/stock-printk-disable-uart-reference-sweep-20261201.md`. No
> build/test/device/boot/reboot/flash.

> UART printk parameter semantics (2026-12-05): the retained stock bootargs
> include `mtk_printk_ctrl.disable_uart=1`, which maps to the MTK controller's
> `printk_ctrl` state; the factory call-console gate skips only the primary
> UART console when disabled, while printk records remain in the ring buffer.
> The separate `printk.disable_uart` uses different storage and its consumer
> remains unresolved. Do not equate suppressed UART output with failure of
> the USB gadget/ACM path. Static source behavior and caveats:
> `early-boot/stock-mtk-printk-control-review-20261201.md`. No
> build/test/device/boot/reboot/flash.

> Extcon ordered role-work queue (2026-12-05): exact factory probe call at
> Image offset `0xb275c8` passes format `"%s"`, flags `0x000e000a`,
> `max_active=1`, NULL lockdep arguments and name `"extcon_usb"`, then stores
> the queue at `extcon+0x20`. This exactly matches active
> `create_singlethread_workqueue()` expansion and establishes one-at-a-time,
> FIFO execution for its submissions. It does not serialize notifier-side
> `c_role` reads against pending work; cross-producer interleavings remain
> runtime-unknown. Evidence:
> `early-boot/extcon-ordered-workqueue-image-source-closure-20261205.md`.
> No build/test/device/boot/reboot/flash.

> MTK USB extcon notifier/work lifetime (2026-12-05): followed successful
> probe resource acquisition against the exact probe Image and registered
> remove callback. Factory/source remove only detaches `dev_conn`; it does not
> unregister power-supply/TCPC notifiers, destroy `extcon_usb`, cancel
> ID-pin work, clear `g_extcon` or release the role switch. The source
> reproduces this behavior. If unbind occurs with callbacks/work live, stale
> extcon references are a potential hazard; no ordinary-boot failure or
> runtime unbind is demonstrated. This closes bounded cleanup semantics, not
> runtime reachability/compiler parity. Details:
> `early-boot/extcon-notifier-work-lifetime-source-review-20261205.md`. No
> build/test/device/boot/reboot/flash.

> Stock initrd source/runtime join (2026-12-05): corrected the initrd source
> reference to the `stock-reconstruction` tree. Exact source decode/store is
> compared against Image; the same factory LK capture logs ramdisk base
> `0x51100000` and payload size `0x00ea8594`, whose derived exclusive end is
> `0x51fa8594`. Same-capture `/proc/iomem` reserves through `0x51fa8fff`, the
> expected page-rounded range. This does not directly recover the same-run
> FDT end property or any #103 value. Report:
> `early-boot/early-init-dt-initrd-check-review-20261202.md`. No
> build/test/device/boot/reboot/flash.

> LK #103 final-refresh flow (2026-12-05): combined the captured `bootopt`
> selector/parser join, loop listing, exact WDT helper writes and shipped BL31
> SMC dispatch. Conditional on the identified LK loader candidate being the
> route, each loop traversal reloads the 30-second WDT before its K32/K64 SMC;
> the K64 SMC that successfully transfers #103 to Linux is therefore preceded
> by the final LK loop reload. This supersedes the earlier open question about
> the control-flow relation to the last refresh. The loop ordinal, exact
> reload-to-entry delay, runtime registers and reset cause remain unobserved.
> Evidence is in `early-boot/lk-smc-boot-abi-review-20261205.md`, new section
> “Watchdog reload on the successful #103 K64 handoff path”. No build/test/
> device/boot/flash.

> UFS HBA error-log field identity (2026-12-05): superseded the earlier
> `+0x8e0` source-field candidate. Exact-config Clang 11 layout places
> `silence_err_logs` at `+0x8e0`; factory completion reads this byte before
> suppressing error-request diagnostics, sets it on the fatal-response path,
> and recovery clears it. This confirms the field identity for the active
> layout, not the adjacent recovery latch at `+0x1030` or whole-HBA parity.
> Details/hashes: `early-boot/ufs-crypto-image-source-closure-20261204.md`,
> section “Superseding correction: HBA `+0x8e0` is compiler-measured
> `silence_err_logs`”. No source edit/build/test/device/boot/flash.

> UFS HBA fatal-recovery field map (2026-12-05): supersedes older notes that
> left this region unnamed. Exact-config Clang 11 places the feature gap at
> `+0x1030` and measures `invalid_response_latch +0x1030`, PM/recheck byte
> `+0x1031`, six opaque bytes `+0x1032..+0x1037`, and delayed work at `+0x1038`
> through the factory UFSF base `+0x10c0`. Image sets/reads/clears the fatal
> latch and queues/cancels the PM work at those anchors. This closes only this
> structure span; whole HBA/runtime parity and boot audit remain open. See
> `early-boot/ufs-crypto-image-source-closure-20261204.md`, section
> “Superseding correction: HBA fatal-recovery latch field map”. No build/test/
> device/boot/flash.

> FunctionFS→MTU3 EP0 queue dispatch (2026-12-05): exact Image `usb_ep_queue`
> loads `ep->ops->queue` at `ops+0x28`, checks the CFI type, and makes the
> indirect call. The `mtu3_ep0_ops` data object at `0xffffff8009b146f0` stores
> thunk `0xffffff8009254fa0` in that slot; the thunk branches to
> `mtu3_ep0_queue` at `0xffffff8008ca8910`. This joins the previously audited
> FunctionFS `__ffs_ep0_queue_wait` response/read path to the MTU3 EP0 callback.
> Raw listings/pointer map: `early-boot/usb-ep-queue-stock-disassembly-20261205.s`,
> `usb-ep-queue-cfi-thunks-stock-disassembly-20261205.s`, and
> `functionfs-to-mtu3-ep0-queue-dispatch-20261205.md`. Static path only; no
> runtime request trace, ConfigFS snapshot, build/test/device/boot/flash.

> MTU3 non-control endpoint stall helper (2026-12-05): recovered exact factory
> Image instructions for `mtu3_ep_stall_set` at `0xffffff8008ca5668` from the
> raw Image and compared its register/flag effects with `mtu3_core.c`. IN/OUT
> CSR addressing, SENDSTALL/SENTSTALL W1C handling, endpoint reset bits and
> `MTU3_EP_STALL` tracking agree with source. Evidence/listing:
> `early-boot/mtu3-ep-stall-set-source-review-20261205.md` and
> `early-boot/mtu3-ep-stall-set-stock-disassembly-20261205.s`. Ghidra's
> single-function calls exceeded the 450-second MCP client wait; no Ghidra
> result was assumed. Whole-driver parity and runtime request attribution
> remain open. No build/test/device/boot/reboot/flash.

> ACM IN completion/refill path (2026-12-05): joined the factory QMU TX done
> loop through `mtu3_req_complete`, generic `usb_gadget_giveback_request`,
> request callback pointer `+0x30`, its Image CFI range, and stored
> `gs_write_complete.cfi_jt` (`0xffffff8009261fa8`), then back to
> `gs_start_tx` and `usb_ep_queue`. This closes the bounded static ACM IN
> completion/requeue control path. It does not attribute a request or host
> bytes to attempt #103. Report/listing:
> `early-boot/acm-qmu-tx-giveback-chain-20261205.md` and
> `early-boot/usb-gadget-giveback-stock-disassembly-20261205.s`. Device-tree,
> compiler/trace, runtime, and overall boot audit remain open. No
> build/test/device/boot/reboot/flash.

> Status correction (2026-12-05, supersedes stale `kernel6` wording in the
> watchdog and USB rows above): authoritative active tree is
> `sources/linux-4.19.191-stock-reconstruction`; this is also stated in its
> `RECONSTRUCTION_STATUS.md`. `sources/linux-4.19.191-kernel6` is historical
> experiment #6. The active stock-reconstruction defconfig currently contains
> `WATCHDOG=y`, `WATCHDOG_HANDLE_BOOT_ENABLED=y`, `MEDIATEK_WATCHDOG=y`,
> `USB_MTU3_DUAL_ROLE=y`, `USB_ROLE_SWITCH=y`, `EXTCON_MTK_USB=y`,
> `TCPC_MT6360=y`, and `MTK_USB_TYPEC=y`. The bounded extcon role/state
> corrections are already in this active tree; the #103/#104 experiments used
> the separate `linux-4.19.191-kernel70-usb` tree. Do not schedule migrations
> into `kernel6`. Current-file inspection confirms the vendor two-argument
> Type-C switch/mux API, core implementation, MTK switch provider, and their
> Kconfig/Kbuild files are already present in `stock-reconstruction`; older
> notes that describe them as absent are stale. Remaining gaps are full
> source/compiler parity, exact factory DT/runtime attribution, other USB
> probe/defer closure, and the overall boot audit. No build/test/device/
> boot/flash.

> Type-C mux probe error unwind (2026-12-05): exact Image at
> `0xffffff8008bd18bc` showed that failed `typec_switch_register` returns
> without freeing the allocated 0x20-byte context; failed mux registration
> unregisters the switch and returns the mux error, also without freeing the
> context. Removed both donor-style `kfree(ctx)` calls from active
> `stock-reconstruction/drivers/misc/mediatek/typec/switch/mux_switch.c`.
> Registration order/arguments, rollback and success stores remain aligned.
> The factory leak is intentionally retained for parity. Evidence:
> `early-boot/typec-mux-probe-error-unwind-correction-20261205.md` and the
> existing exact Image listing `early-boot/typec-mux-probe-stock-disassembly-20261203.s`.
> No build/test/device/boot/reboot/flash.

> Extcon probe initial power-supply sample (2026-12-05): extended the exact
> Image/source comparison through the initial ONLINE/AUTHENTIC/USB_TYPE sample
> and role-work queue. Factory uses properties 4/5/`0x3b`, treats failed
> AUTHENTIC as zero, accepts ONLINE with USB-type values 1 or 3 via
> `(value | 2) == 3`, then allocates a `0x98`-byte work record for DEVICE and
> queues on CPU 8. Active source uses the matching enum/helper/layout. This is
> distinct from the notifier's property values 4/6 check. No new source drift
> found; report: `early-boot/extcon-probe-source-closure-20261204.md`. Static
> closure only; runtime provider, #103 execution and full boot audit remain
> open. No build/test/device/boot/reboot/flash.

> Extcon remove/shutdown lifecycle (2026-12-05): resolved the registered
> `platform_driver` object from the `mtk_usb_extcon_init` initcall and matched
> its probe/remove/shutdown callback trampolines to Image bodies. `remove`
> checks `dev_conn.id` at extcon `+0x68`, removes the descriptor at `+0x50`
> when set, then returns 0. `shutdown` acts only for HOST (`c_role=0`), then
> disables charger OTG and emits `mobile_source_handler(0)`. Active source
> matches these bounded paths. Report/listing:
> `early-boot/extcon-lifecycle-source-review-20261205.md` and
> `early-boot/extcon-lifecycle-remove-shutdown-stock-disassembly-20261205.s`.
> Other cleanup, notifier/work lifetime, module unload and runtime invocation
> remain open. No build/test/device/boot/reboot/flash.

> UFS generic-init note correction (2026-12-05): current primary
> `ufshcd_init()` does not call `ufshcd_def_desc_sizes()`; that helper does not
> exist in the active tree. It also has no direct Image call to
> `ufshcd_init_desc_sizes` (`0xffffff8008c30e50`). The Image's observed
> descriptor-size calls are in `ufshcd_probe_hba`, after device init and in
> its async branch; active source has those in corresponding probe/reset
> paths. This removes a stale `ufshcd_init()` parity claim; no source edit was
> warranted. Full generic UFS/config/runtime and boot audit remain open.
> Evidence correction is appended to
> `early-boot/ufs-mtk-probe-image-source-closure-20261204.md`. No
> build/test/device/boot/reboot/flash.

> Watchdog core timer→worker→ping chain (2026-12-05): exact factory Image
> `watchdog_timer_expired`, `watchdog_ping_work` and `__watchdog_ping` now
> reconciled with active `stock-reconstruction/drivers/watchdog/watchdog_dev.c`.
> Confirmed timer `+0x478` queues work `+0x4c0`; worker pings only while
> `WDOG_ACTIVE` or `WDOG_HW_RUNNING`; minimum hardware interval delays early
> reloads; callback selects `.ping` or `.start`; repeat scheduling handles
> both active long-timeout and inherited-running cases. This closes the
> static watchdog-core handoff slice behind the #103/#104 contrast, not the
> historical #103 reset cause or full boot. Evidence:
> `early-boot/watchdog-core-ping-worker-source-review-20261205.md` and
> `early-boot/watchdog-core-registration-and-ping.s`. No build/test/device/
> boot/reboot/flash.

> Extcon worker failed-setter semantics (2026-12-05): exact role-worker Image
> ignores return values from `extcon_set_state_sync()` and
> `usb_role_switch_set_role()`, then unconditionally stores requested
> `c_role`. The generic role-switch cache changes only on callback success, so
> a failed controller callback can leave extcon `c_role` ahead of actual/core
> role. Active source preserves this factory behavior; no runtime failure is
> attributed. Details appended to
> `early-boot/extcon-update-role-source-review-20261203.md`. No source,
> build/test/device/boot/reboot/flash change.

> MTK T-PHY `mtk_phy_set_mode` review (2026-12-05): compared exact factory
> Image USB2 type gating, submode diagnostic/range and six register cases,
> HOST/DEVICE property loads, INVALID/OTG/UART MMIO operation order, and common
> property helper against active reconstruction. No semantic/register-order
> discrepancy found; no source edit needed. Closes this callback slice only.
> Probe/init/config, USB resource/initcall, compiler/runtime parity, #103
> handoff DT, and full boot audit remain open. Report:
> `early-boot/mtk-tphy-set-mode-source-review-20261205.md`. No
> build/test/device/boot/reboot/flash.

> MTU3 QMU exception tail follow-up (2026-12-05): rechecked exact Image
> RX checksum/length, RX ZLP and TX checksum/length exception gates, status
> registers and W1C ordering against active `qmu_exception_isr()`/register
> definitions. Endpoint loops/bit positions and all four diagnostic strings
> plus their dev_err/dev_dbg levels match; no source edit needed. Closes these
> bounded ISR error paths, not full MTU3 inline/compiler parity or #103 runtime
> attribution. Details appended to `early-boot/mtu3-qmu-isr-source-review-20261202.md`.
> No build/test/device/boot/reboot/flash.

> ACM OUT/RX completion chain (2026-12-05): joined the factory QMU RX-done
> path through `mtu3_req_complete`, generic giveback's CFI-checked callback
> pointer, stored `gs_read_complete.cfi_jt`, RX tasklet, partial TTY-buffer
> insertion and OUT request refill. Confirmed source `tty_insert_flip_string()`
> expands to the Image's `tty_insert_flip_string_fixed_flag(..., TTY_NORMAL, ...)`
> call. Static route is closed through the TTY flip buffer; attempt #103 host
> payload/read and endpoint/config attribution remain open. Report:
> `early-boot/acm-qmu-rx-giveback-chain-20261205.md`. No
> build/test/device/boot/reboot/flash.
> ACM RX → TTY/N_TTY static path follow-up (2026-12-05): продолжается
> предыдущая цепочка от QMU до flip buffer через `flush_to_ldisc`, default
> port client, ldisc callback dispatch и CFI-адрес `n_tty_receive_buf2`; в
> N_TTY исходник публикует данные для читателей. Кажущееся отличие `w0=8`
> в штатном `tty_schedule_flip` объясняется `WORK_CPU_UNBOUND=NR_CPUS=8`,
> поэтому соответствие `queue_work(system_unbound_wq, ...)` подтверждено.
> Runtime cross-check raw #103 capture содержит команду, введённую в
> интерактивный `ttyGS0` shell, и вывод маркера/uptime 25.52 s
> (`diagnostics/usb103-acm-live-capture.raw.txt`, lines 10–15, 161–170).
> Это подтверждает двусторонний ACM userspace I/O в этой сессии, но не
> packet/syscall trace и не непрерывную работу до disconnect. Функции, VA,
> роли и статическая разборка: `early-boot/acm-rx-tty-to-ntty-stock-review-20261205.md`.
> Общий аудит загрузки остаётся открытым; без сборки/теста/устройства/flash.

> MTU3 dequeue/set-halt trace follow-up (2026-12-05): точные Image spans
> `mtu3_gadget_dequeue` (`0xc2ad8c..0xc2afa8`) и
> `mtu3_gadget_ep_set_halt` (`0xc2afa8..0xc2b1d8`) показали, что candidate
> ошибочно выдавал set-halt trace на tail dequeue и не выдавал его в set-halt.
> В `mtu3_gadget.c` это исправлено: dequeue теперь проверяет аргументы перед
> чтением `mep->mtu`, выдаёт dequeue trace до debug; set-halt загружает `mtu`
> после NULL guard и выдаёт свой trace до debug. Это также убирает pre-check
> dereference из C. ABI, callback gates, artifact SHA
> и caveats: `early-boot/mtu3-dequeue-set-halt-trace-source-review-20261205.md`.
> Не закрыты остальные MTU3 callbacks, trace config/compiler parity и общий
> USB/boot audit. Без build/test/device/boot/reboot/flash.

> MTU3 set-wedge follow-up (2026-12-05): точный Image callback
> `0xffffff8008cab1d8..0xffffff8008cab200` проверяет NULL, выставляет
> `mep->wedged=1`, вызывает `usb_ep_set_halt(ep)` и возвращает его статус;
> active source совпадает, edit не нужен. SHA/аргумент/связанный helper:
> `early-boot/mtu3-gadget-wedge-source-review-20261205.md`.
> Это закрывает только set-wedge callback; полный MTU3 и boot audit открыты.

> MTU3 endpoint dispatch table (2026-12-05): объект штатного `mtu3_ep_ops`
> по VA `0xffffff8009b14820` / Image offset `0x1a94820` сверен с активным
> `usb_ep_ops`: все восемь ненулевых callback-слотов указывают на ожидаемые
> CFI jump-table символы (`enable`, `disable`, alloc/free, queue/dequeue,
> set_halt, set_wedge), четыре остальных слота NULL. `init_hw_ep` Image также
> выбирает отдельную таблицу для EP0 и эту таблицу для остальных endpoint;
> source совпадает. Полная карта и хеши:
> `early-boot/mtu3-ep-ops-table-source-review-20261205.md` и
> `early-boot/mtu3-ep-ops-registration-stock-disassembly-20261205.s`.
> Закрыта только регистрация dispatch-таблицы; общий MTU3/USB/boot audit
> остаётся открыт. Без сборки/теста/устройства/boot/reboot/flash.

> MTU3 EP0 dispatch (2026-12-05): штатная таблица `mtu3_ep0_ops`
> (`0xffffff8009b146f0`, offset `0x1a946f0`) сверена по слотам с
> `mtu3_gadget_ep0.c`: EP0-specific enable/disable/queue/dequeue/halt и общие
> alloc/free совпали; пять optional slots NULL, в том числе `.set_wedge`.
> `init_hw_ep` направляет EP0 в эту отдельную таблицу. Карта указателей и
> SHA-256 96-байтной таблицы:
> `early-boot/mtu3-ep0-ops-table-source-review-20261205.md`.
> Закрыта только таблица dispatch EP0; runtime enumeration и полный
> MTU3/USB/boot audit остаются открыты. Без build/test/device/flash.

> REA сохранённая сессия (2026-12-05): `binary_session` подтвердил открытую
> Ghidra 12.1.4 сессию и `cleanup_pending=false`; параллельный
> `list_documents` завершился клиентским timeout 450 s без результата.
> Не повторять тот же list-запрос без изменения условий; работать с
> уже сохранёнными локальными Image/listing артефактами. Это timeout вызова,
> не свидетельство закрытия анализа. Без перезапуска, закрытия, build/test,
> устройства или flash.

> Сохранение перед выключением ПК (2026-12-05): завершившийся REA
> `procedure_info(mtu3_gadget_start)` также истёк на клиенте через 450 s.
> По явному запросу сохранить работу `close_binary` записал
> `bl8000-vendor-4.19-analysis-snapshot-20261205.json` (2,238 bytes) и закрыл
> ephemeral Ghidra session; `binary_session` после операции подтвердил
> `open=false`, `cleanup_pending=false`. В snapshot 0 primitive/workflow
> entries и 0 Evidence records: это не сохранённый нативный Ghidra project и
> не содержит функцию-досье. REA export также содержал 0 records. Сохранены
> результаты в локальных review/disassembly/config файлах этого проекта;
> это отдельная temporary-session metadata выгрузка. Постоянная база Ghidra
> остаётся на месте: `ghidra-project/bl8000-vendor-4.19-corrected.gpr` и
> sibling `.rep/` (проверено: ~376 MiB; timestamps 2026-11-24, после close не
> менялись). Resume следует делать из этого постоянного read-only проекта;
> snapshot не является его заменой. Никаких операций над телефоном, сборки
> или flash.

> MTU3 `dr_mode`/Kconfig gate (2026-12-05): штатный captured `.config`, его
> 2026-12-05 active-Kconfig resolution и текущий BL8000 initramfs defconfig
> выбирают `USB_MTU3_DUAL_ROLE=y`; это оставляет DT `dr_mode="otg"` нетронутым
> после `usb_get_dr_mode()`. Существующий `independent-kernel6-reconstructed`
> `.config` вместо этого задаёт `USB_MTU3_GADGET=y`; с текущим `mtu3_probe()`
> он принудительно переводит контроллер в peripheral-only ветку, минуя
> `ssusb_host_init()`/OTG switch. Это существенный config divergence, а не
> допустимая конфигурация целевого штатно-подобного 4.19 образа. Источники,
> SHA и ограничения: `early-boot/mtu3-dr-mode-kconfig-gate-review-20261205.md`.
> `.config` является runtime capture, не metadata заводской сборки; точная
> factory config provenance и #103 role events остаются открыты. Без build/
> test/device/flash.

> ACM RX → tty userspace read dispatch (2026-12-05): продолжена цепочка
> через точные Image pointers `tty_fops.read → tty_read.cfi_jt` и
> `n_tty_ops.read (+0x30) → n_tty_read.cfi_jt`; исходник `n_tty_read`
> подтверждает ожидание read_wait, копирование данных в userspace и возврат
> размера. Это замыкает статический RX→read syscall путь ядра; реальный
> raw capture #103 показывает shell command/output round trip в `ttyGS0` при
> uptime 25.52 s (`diagnostics/usb103-acm-live-capture.raw.txt`, lines 10–15,
> 161–170). Доказан bidirectional userspace I/O, но не syscall/packet trace
> и не непрерывность до отключения. Адреса/CFI-слоты:
> `early-boot/tty-userspace-read-stock-review-20261205.md`.
> Общий аудит загрузки остаётся открытым, без сборки/теста/устройства/flash.

> LK watchdog wording correction (2026-12-05): corrected the #103 runtime
> boundary in `early-boot/watchdog-inherited-handoff-20261201.md`. The exact
> listing shows both K32/K64 selector paths converge at `0x46029f66` before
> the 30-second WDT_LENGTH/WDT_RST calls; #103 bootopt selects K64 but does not
> prove loop execution or WDT enable state. Listing SHA-256
> `5ff33009ac6dc0191000606cd29544fb5bcc844f069552e3caee7877db6357a4`, LK
> payload SHA-256 `be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`.
> This narrows the interpretation and does not establish #103 reset cause.
> Static only; no build/test/device/boot/reboot/flash.

> FDT chosen/bootargs runtime cross-check (2026-12-05): the Image's
> `early_init_dt_scan_chosen()` and stock config route a nonempty FDT
> `/chosen/bootargs` into `boot_command_line`; the captured ordinary stock
> `/proc/cmdline` differs from the built-in CONFIG_CMDLINE and agrees in key
> tokens with LK's assembled `g_cmdline`. This supports the bootloader/FDT
> command-line path for the retained stock boot. Pstore independently bounds
> UART console availability: disabled at 0.523017 s, serial registration at
> 0.543238 s, enabled at 0.545892 s. The `fdt.c` reference now points to the
> stock-reconstruction source tree (file SHA-256
> `5dbecb0a36166d109b28aef8cfb0e0b735f7e5d8900f4239ce8fc7800ebea635`; it
> matches the other tree's file byte-for-byte). No #103 FDT/bootargs are
> inferred. Evidence/hashes and limits:
> `early-boot/early-init-dt-scan-callbacks-review-20261202.md`. No
> build/test/device/boot/reboot/flash.

> Reserved-memory table provenance correction (2026-12-05): the retained #103
> baseline snapshot's `drivers/of/of_reserved_mem.c` has a 32-entry table
> (SHA-256 `d5b117d3e9ed944bb39572a7ebaf72fea2d9be1089a369284c56348fef77ebba`),
> and `diagnostics/pstore-after-independent-boot.txt` (SHA-256
> `2713b07868b5bcd3042c384bf029d31e68d14f1818113908dce19b54f321f2cd`)
> attributes 11 overflow diagnostics to the #103 console. This supports but
> does not prove that the flashed #103 binary used that exact source. The
> factory Image proves capacity 64, and the active
> `stock-reconstruction` source now sets 64 (SHA-256
> `26f92db67523f00c6e7561c922491f5da013bdb551f41c123887a36da80e2c4e`).
> Do not conflate the historical experiment source/tree with the active
> reconstruction. Details:
> `early-boot/arm64-memory-handoff-review-20261201.md`. No build/test/device/
> boot/reboot/flash.

> Scheduler CPU-capacity reconstruction update (2026-12-06): Factory root-domain
> construction initializes `cpudl` at `+0x58`, `cpupri` at `+0xa8`, and
> `max_cpu_capacity` at `+0x710`. Image `cpupri_init` writes 102 16-byte
> records (`0x660`) plus its `cpu_to_pri` pointer (`+0x660`), giving size
> `0x668` and proving mcc immediately follows. This matches the active 4.19
> root-domain member order under factory `SMP+IRQ_WORK`. Added mcc init/update,
> frequency-scaled capacity, RT/DL/IRQ adjustment, and `.val` use in `wake_cap`;
> added `MTK_SCHED_INTEROP` Kconfig/defconfig and the RT-throttle helper. Image
> function/export evidence and residual field-offset note are in
> `early-boot/mt6877-cpu-control-source-recovery-review-20261205.md` and
> `early-boot/rootdomain-init-helper-image-pseudocode-20261206.c` (SHA-256
> `757cb336be4cd9f2c245869801575137bcb88769d56e5bd1589b282f044378e2`). The
> binary reads per-CPU int `+0x68c` in `is_rt_throttle`; exact named field
> mapping and complete caller parity remain open. No build/test/device/boot/
> reboot/flash; overall loading audit remains open.

> Scheduler layout correction (2026-12-06): KALLSYMS puts `runqueues` at
> `0xffffff8009d48380`; `is_rt_throttle` reads from `runqueues +0x280 +0x68c`
> (`+0x90c`). Comparative MTK-build DWARF maps those offsets to `rq.rt` and
> `rt_rq.rt_throttled`, consistent with the Image. Factory config enables
> `UCLAMP_TASK`, bucket count 5, and `UCLAMP_TASK_GROUP`, but the active
> reconstruction has no uclamp Kconfig, task/rq fields or helpers. Therefore
> current runqueue layout parity is not established; restoring uclamp is now a
> required source task. Factory symbols, pseudocode, exact Image evidence and
> the donor limitation are documented in
> `early-boot/uclamp-source-recovery-review-20261206.md`. Ghidra direct xrefs
> also identify nine `is_rt_throttle` calls in six procedures, with target
> branches missing from the active tree; detailed caller ledger is in
> `early-boot/mt6877-cpu-control-source-recovery-review-20261205.md`. No
> build/test/device/boot/reboot/flash; overall boot audit remains open.

> UCLAMP refinement (2026-12-06): re-exported factory helpers from saved Ghidra
> project, read-only. Exact config delta confirms `SCHED_TUNE=y` as well as
> `UCLAMP_TASK`, bucket count 5 and `UCLAMP_TASK_GROUP`. Image
> `uclamp_st_restrict` at `0xffffff8008295470` follows task->schedtune css under
> RCU and applies per-group clamp restrictions; its control flow matches the
> MTK reference helper. `init_uclamp` clears 100 bytes per rq clamp state,
> initializes task min/max requests to 0/1024, system defaults to 1024, then
> initializes root schedtune clamps. Pseudocode SHA
> `73d348982af93878a141798d4b952eefc0987cb9e166034b50ef5e04cfcfc7ba`; detailed
> mapping and evidence limits are in
> `early-boot/uclamp-source-recovery-review-20261206.md`. Active source omits
> the entire interacting SCHED_TUNE/UCLAMP feature; no padding-only ABI fix is
> acceptable. Build/test/device/boot/reboot/flash not run; audit open.

> UCLAMP call-site follow-up (2026-12-06): direct Image xrefs place clamp
> helpers in `task_tick_fair`, `schedutil_cpu_util`, fair selection,
> task-rotation/migration checks, RT CPU fitness and MTK CPU-preference paths.
> Exact address/name mapping and Ghidra export hash are in
> `early-boot/uclamp-source-recovery-review-20261206.md`. The active tree lacks
> the UCLAMP/SCHED_TUNE model and several directly reached scheduler helpers;
> restore those source paths, not just structure offsets. Indirect CFI closure
> remains open. No build/test/device/boot/reboot/flash; audit remains open.

> Factory topology-update work path (2026-12-06): KALLSYMS and bounded Image
> evidence resolve `topology_update_cpu_topology` (`0xffffff80088b1cd4`) as a
> getter for global `update_topology` (`0xffffff800a192dc0`); the only saved
> Ghidra references are its READ and two WRITEs in
> `update_topology_flags_workfn` (`0xffffff80088b1fb8`). That work sets the
> flag, calls `rebuild_sched_domains()`, then clears it. Factory
> `sched_init_domains` and `partition_sched_domains` both call this getter.
> `cpu_capacity_store` and the finishing `init_cpu_capacity_callback` queue
> that work; the latter does so after `topology_normalize_cpu_scale()`. Restored
> these exact source hooks in active `arch_topology.c`, declared the getter,
> and switched the two scheduler call sites from the generic weak no-op.
> Evidence, function ABIs, addresses, pseudocode/listing hashes and remaining
> limits: `early-boot/topology-update-flags-image-source-review-20261206.md`.
> Static source change only; no build/test/device/boot/reboot/flash. Full boot
> audit remains open.

> Factory scheduler-domain initialization entry (2026-12-06): extracted
> `sched_init_domains` from the saved exact-Image Ghidra project using
> `-readOnly -noanalysis` (no Image re-import or full auto-analysis). Its ABI
> is `int sched_init_domains(const struct cpumask *cpu_map)`: it initializes
> the temporary/fallback mask globals, updates topology, sets one partition,
> falls back to the static mask if the 8-byte domain-pointer allocation fails,
> masks the input with `housekeeping_cpumask(0x20)` (`HK_FLAG_DOMAIN`), calls
> `build_sched_domains(mask, NULL)`, registers the scheduler-domain sysctl,
> and returns the builder result. Callee addresses, observed symbols, and
> unresolved identities are recorded in
> `early-boot/sched-init-domains-image-source-review-20261206.md`; pseudocode
> and raw listing are retained alongside it. This matches the active source's
> boot-time path but leaves several callee/global labels and compiled offsets
> unresolved. No source/build/test/device/boot/reboot/flash.

> UCLAMP/SCHED_TUNE source-config correction (2026-12-06): the earlier entries
> above that say these features are still absent from the active reconstruction
> are superseded. Current BL8000 initramfs defconfig enables
> `UCLAMP_TASK=y`, five buckets, `UCLAMP_TASK_GROUP=y`, and `SCHED_TUNE=y`,
> matching the retained factory runtime config; core helpers/fields and the
> SchedTune controller/Kbuild entries are present. This closes the source/config
> omission only. Kconfig-resolved generated config, complete MTK callback and
> consumer parity, and factory task/runqueue object offsets remain unverified.
> The correction is recorded in
> `early-boot/uclamp-source-recovery-review-20261206.md`.

> Factory EAS comparator source pass (2026-12-06): checked active
> `factory_eas_select_cpu()` against Image instructions for the allowed
> previous-CPU baseline, sentinel when previous CPU is unavailable, candidate
> energy/capacity replacement threshold, final energy tie and singleton/empty
> candidate cases. These bounded comparator rules now match the source
> candidate; the candidate scan expressions, ordinary wake fallback and
> compiler-produced layout/object parity remain open. The callback dispatch is
> a restored standard tracepoint; only later runtime probe enablement is
> unobserved, as clarified in the focused review.
> Evidence and current source hash:
> `early-boot/select-task-rq-fair-source-gap-review-20261206.md`.
> No build/test/device/boot/reboot/flash; the full loading audit remains open.

> Factory EAS bit-24 group-scan source pass (2026-12-06): compared active
> `find_best_target()` with the exact inlined Image range for entry state,
> CPU filters, UCLAMP/util-est candidate fit, capacity-margin policy,
> prefer-idle/boosted ranking, cstate ties and target/backup mask roles. The
> bounded control/policy mapping is closed at source level; compiled offsets
> and object parity remain open. The callback dispatch is a standard
> tracepoint; only later probe enablement is unobserved, not an unknown source
> registry. Evidence and limits:
> `early-boot/select-task-rq-fair-source-gap-review-20261206.md`.
> No build/test/device/boot/reboot/flash; the overall audit remains open.
>
> UCLAMP/SCHED_TUNE source-config correction (2026-12-06): the earlier entries
> above that say these features are still absent from the active reconstruction
> are superseded. Current BL8000 initramfs defconfig enables
> `UCLAMP_TASK=y`, five buckets, `UCLAMP_TASK_GROUP=y`, and `SCHED_TUNE=y`,
> matching the retained factory runtime config; core helpers/fields and the
> SchedTune controller/Kbuild entries are present. This closes the source/config
> omission only. Kconfig-resolved generated config, complete MTK callback and
> consumer parity, and factory task/runqueue object offsets remain unverified.
> Correction and file hashes are recorded in
> `early-boot/uclamp-source-recovery-review-20261206.md`. No build/test/device/
> boot/reboot/flash was performed; the loading audit remains open.

## Continuation 2026-12-08 — log-capture path and bounded selector slices

- The analyzed `vendor-4.19.Image` is the kernel-only raw artifact (32,860,160
  bytes, SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`),
  not the 64-MiB `boot_a` container. A fresh REA/Ghidra request imported that
  kernel-only file, then ran default whole-program auto-analysis; Ghidra
  startup completed but the analysis exceeded the configured 330-s deadline.
  No DTBO/ramdisk was imported and no OOM was confirmed. Existing exact Image
  instructions/pseudocode were used for further bounded source comparison;
  the ephemeral REA session has been closed.
- Active config resolves printk/512-KiB ring, MTK 8250 console, gzip support,
  `BLK_DEV_INITRD=y`, and bootloader command-line preservation. Factory
  `mtk_printk_ctrl.disable_uart=1` is now correctly separated from
  `printk.disable_uart`: the former binds to `printk_ctrl` and suppresses
  `CON_CONSDEV` UART writes while leaving the ring buffer active; only the
  latter parameter's consumer is unresolved. USB ACM/pstore remain possible
  log paths. `earlycon` is not present in the stock command line.
- The active config expects an external compressed CPIO (`INITRAMFS_SOURCE` is
  empty); `populate_rootfs()` directly unpacks a bootloader initrd without
  `BLK_DEV_RAM`. The candidate package must carry the CPIO and preserve LK's
  initrd handoff. #103 proves only its own external Alpine CPIO/kernel/DT
  reached PID 1 and bidirectional ACM.
- Refined the #103 package evidence: the retained build recipe passes the gzip
  CPIO as `mkbootimg --ramdisk` and byte-checks that segment after unpacking.
  The retained CPIO/rebuild is reproducible and hashes to
  `383434a51cab688655b3cce2ede1f3ab47846ca0500fe1fc3e707ed249e9319d`, but
  the exact flashed #103 image (`ec21899a…696e4bb`) is absent; the existing
  rebuild has a different hash. Therefore package mechanics are demonstrated,
  while exact successful-run ramdisk/header identity is not. The #103 pstore
  directly records successful `populate_rootfs()`/initrd unpack and freeing
  3936 KiB, followed later by PID 1/ACM evidence. The pstore's `init=/init`
  and bootopt/loglevel tail exactly matches the retained `mkbootimg --cmdline`
  literal, joined to factory `/chosen/bootargs`; this confirms the selector
  reached Linux in #103. The retained CPIO's 4,031,154-byte gzip size also
  floors to 3936 KiB, matching the runtime `Freeing initrd memory: 3936K`.
  These joins corroborate the packaged payload, but do not authenticate the
  rebuilt image as the flashed artifact. Detail:
  `early-boot/external-initramfs-log-path-review-20261208.md`.
- Closed the bounded log-capture path review: the retained #103 init script
  configures ConfigFS ACM/RNDIS, binds the UDC, waits for `ttyGS0`, then starts
  the shell; the matching capture shows host configuration at 2.201799 s and
  shell I/O at 25.52 s. Active resolved config selects ramoops/pstore console
  and inherited-WDT handling. Stock/#103 records demonstrate the ramoops
  region and post-reset recovery; #108 demonstrates ~15.5 s watchdog kicks.
  Candidate-specific ramoops/FDT, WDT probe/runtime state, and ACM bind remain
  open. Review: `early-boot/log-capture-init-acm-pstore-watchdog-review-20261208.md`.
- Found a concrete #103 initramfs defect: the kernel opens `/dev/console`
  before `/init`, but the retained Nov 26 CPIO has no `dev/console` node and
  #103 pstore logs `Warning: unable to open an initial console.` The current
  package recipe's Nov 28 helper fixes this by encoding char 5:1 and validating
  it, but the retained CPIO predates that helper and must be regenerated for a
  future package. This did not stop `/init` or ACM because the script writes
  to `/dev/kmsg` and later uses `ttyGS0`; it did lose initial PID 1 stdout/
  stderr. Finding and limits are in the log-capture review above.
- The historical #103 build script also explicitly disables
  `WATCHDOG`, `WATCHDOG_HANDLE_BOOT_ENABLED`, and `MEDIATEK_WATCHDOG`; do not
  reuse it unchanged for the final candidate. The active target config enables
  all three. This matches the #103 ~29-second cutoff and #108 long-run service
  contrast, though #103's reset cause remains unproven.
- #103's mkbootimg command-line literal omits ramoops parameters; the Linux
  runtime command line contains them and ramoops attaches the reported
  `0x48090000` area. Preserve LK/chosen command-line handoff for that runtime
  region rather than hardcoding one boot's address into a forced kernel
  command line. Exact LK/FDT argument writer is still unresolved.
- Stock UART APDMA is a confirmed parity gap (`DMADEVICES`, 8250 DMA, virtual
  channels and MTK APDMA are absent from the active config/tree), but factory
  `mtk8250_startup()` disables DMA on the selected console UART. It is not a
  demonstrated blocker for polled console setup; full APDMA parity remains
  open.
- The saved idle-pull selector instructions/pseudocode now match the active
  queued-task selector and fastest/slowest domain traversal at source-semantic
  level, including branch-specific running-task fallback. One source read
  ordering was aligned with the Image. Exact C/object layout, locks, unwind,
  runtime behavior and the full boot audit remain open. Reports:
  `early-boot/aggressive-idle-pull-queued-selector-review-20261208.md`,
  `early-boot/uart-apdma-stock-remap-audit-20261208.md`,
  `early-boot/kernel-log-path-config-review-20261208.md`, and
  `early-boot/external-initramfs-log-path-review-20261208.md`.

No build, test, boot, reboot, flash, or device operation was performed.

## Continuation 2026-12-08 — same-run LK-final memory and initrd FDT

- Read the retained 2026-11-25 `diagnostics/alpine-stock-20261125/live.dtb` (LK-final tree, SHA-256 `335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`). Its `/memory/reg` is `<0 0x40000000 3 0>` (12 GiB), `/chosen` has initrd `[0x51100000, 0x5156a30c)`, and `mblock-16-pstore` reserves `[0x48090000, 0x48170000)`. The official offline base-plus-DTBO FDT has only 998 MiB and no initrd start property. This closes the ordinary-stock LK→Linux operational memory/initrd/pstore state and confirms that final LK fixups are essential; do not treat an offline 998-MiB FDT as the Linux handoff.
- #103 independently reports `12228908K` managed memory and successful external initrd unpack, consistent with the observed 12-GiB stock LK-final tree. Exact #103 FDT bytes, its numeric initrd values, dynamic reservation bases, and exact LK writer/caller are still not recovered. LK strings include `/memory`, `fdt_memory_append`, and initrd property names, but Ghidra ARM-mode xrefs are empty and do not prove which Thumb path writes them.
- Added the bounded same-run comparison to `early-boot/arm64-memory-handoff-review-20261201.md` and `early-boot/usb103-memory-handoff-runtime-crosscheck-20261206.md`. This narrows the boot-memory risk; it does not authenticate the retained #103 rebuild or close candidate-specific FDT/runtime parity. No build/test/boot/reboot/flash/device operation was performed.

## Continuation 2026-12-08 — PMIC Wrapper factory binary reconstruction

- Corrected active `pwrap_soc_init` registration to Image-observed
  `postcore_initcall` behavior (level 2); this closes registration timing only.
- Reverse-read the exact stock OF match table: it contains
  `mediatek,mt6877-pwrap` at record address `0xffffff8009a5f598`, bound to
  `pwrap_mt6877` at `0xffffff8009e0adc8`. The corresponding live DT node is
  `pwrap@10026000`, with two MMIO resources and an MT6359 PMIC child.
- The factory MT6877 descriptor is `0x48` bytes and references two distinct
  register objects (`mt6877_regs`, `mt6877_regs1`), with the common clock
  callback at `+0x38`; its raw words and bounded `pwrap_probe`/clock-helper
  disassemblies are recorded in
  `early-boot/pwrap-pmic-initcall-review-20261208.md`. Raw register-table words
  are preserved in `early-boot/pwrap-mt6877-register-tables-20261208.csv`.
- The exact Image slave-match table also contains
  `mediatek,mt6359-pmic`, matching the nested live-DT child. The active source's
  slave-match table now has the exact MT6359 entry and descriptor. Its type is
  3 (factory PMIC values are 0..4); local MT6351/MT6380 records use 5/6. The
  factory slave data points to a 43-word `mt6359_regs` array and
  `pwrap_read16` / `pwrap_write16` CFI entries. KALLSYMS boundaries show the
  next object is `pmic_mt6397` at +0x30, so there is no extra MT6359 field in
  that descriptor.
- Active `struct pmic_wrapper_type` is only `0x30` bytes and cannot represent
  this Image layout. No MT6877 ID was added to active source because doing so
  before recovering the descriptor semantics and register-index mapping would
  select unsafe MMIO behavior. PMIC Wrapper probe/init remains an open blocker
  for candidate boot-to-log closure. No build/test/device/boot/reboot/flash.

## Boot-to-first-log static audit disposition — 2026-12-08

Scope: the chain required to reach a recoverable early Linux log stream on this BL8000, not parity for every factory driver or proof of a new reconstructed candidate's runtime.

| Chain segment | Audit disposition | Evidence-backed requirement |
|---|---|---|
| LK → ARM64 Image | Closed at static/historical bounds. The kernel-only factory Image is the analyzed artifact; LK K64 handoff and ordinary-stock entry address are consistent. | Preserve LK's handoff and final FDT; do not treat an offline merged FDT as the runtime tree. |
| Memory, initrd, reserved areas | Closed operationally for ordinary stock LK and #103 independently reaches initrd/PID 1. | The same-run LK-final FDT carries 12 GiB, `linux,initrd-start/end`, and pstore reservation. #103 logs 12,228,908 KiB total and successful unpack. Exact #103 FDT/image remains absent. |
| External initramfs → PID 1 | Closed for the mechanism and #103 historical run. | Package gzip CPIO externally; retain `init=/init`; regenerate with current helper so `/dev/console` exists as char 5:1. The retained Nov 26 CPIO lacks it and loses only initial PID 1 stdout/stderr. |
| First and persistent logs | Closed as a working historical route. | Ramoops/pstore survives reboot; ACM `ttyGS0` provides live shell after ConfigFS/UDC bind. #103 reaches shell; #104 keeps the ACM session alive with WDT pings. |
| Inherited LK watchdog | Closed as a source/config and control-run requirement, not a #103 reset diagnosis. | Enable `WATCHDOG`, `WATCHDOG_HANDLE_BOOT_ENABLED`, `MEDIATEK_WATCHDOG`; do not reuse the historical #103 script that disables them. #104 observes periodic kicks. |
| Active config / DT binding | Static gates are consistent. | Target defconfig enables MTU3 dual-role, gadget ACM/RNDIS, T-PHY, extcon, ramoops and watchdog. Saved FDT has matching MTU3/T-PHY/extcon/TopRGU compatible strings. Generated `.config` and candidate runtime remain unverified. |

**Disposition:** no remaining static contradiction was found in this bounded boot-to-first-log path. The static audit for preparing a candidate package is closed with the requirements in the table. This does not claim that the active reconstructed tree has been built or booted. The exact flashed #103 image/final FDT is not present, and candidate-specific WDT/ACM/pstore success remains a later validation item. The project README still requires a separate decision before any phone operation; this audit performed none. Full-kernel source/compiler parity remains outside this bounded boot-chain closure.

**Correction, 2026-12-08:** The closure above applies only to the historic LK→Image→initramfs→first/persistent-log mechanism and its required configuration. It is not a closure of the active reconstructed source. The PMIC Wrapper follow-up below/above in this file records an unmatched MT6877 parent and a current driver that lacks its descriptor and alias path. This is a candidate source gap; its effect on reaching PID 1/logs is not yet demonstrated as fatal, so it must not be labeled a proven boot blocker. The source-reconstruction audit remains open, and package build readiness is not established.

## Continuation 2026-12-09 — PWRAP relevance to first-log path

- The exact `pwrap_soc_init` body only registers the platform driver at
  postcore level 2. Device matching/probe occurs later, when the OF population
  path creates the `pwrap@10026000` platform device. An unbound device or
  failed driver probe does not return through `pwrap_soc_init` and therefore
  does not abort kernel initcall execution.
- The audited first-log route uses the early console and ramoops before USB
  ACM bind. Its persistent USB path depends on MTU3/T-PHY/configfs/UDC and the
  independent TopRGU watchdog path; no reviewed call graph or DT dependency
  connects those paths to PMIC Wrapper probe success. The historical #103 log
  explicitly records `vusb33 not found, using dummy regulator`, followed by
  successful T-PHY and MTU3 probe, then gadget configuration. This demonstrates
  that missing PMIC-regulator resolution was tolerated in that run, though it
  does not prove all PMIC functions are unnecessary for every candidate.
- Therefore missing MT6877 PWRAP reconstruction is retained as a device
  functionality/source-parity gap, not a demonstrated blocker to first logs
  or ACM. The bounded boot-to-first-log audit remains closed at historical and
  static mechanism bounds; candidate build readiness still requires resolving
  the active-tree integration/build gates and is not inferred from that audit.

## Continuation 2026-12-08 — PMIC Wrapper read/write alias path

- Confirmed from exact `pwrap_read16/write16` instructions that descriptor flag
  bit 9 chooses alternate WACS2 table entries. For MT6877 (`+0x30 = 0xa00`),
  RDATA/status uses table index 237 (`0x8a8`), CMD index 238 (`0x880`), and
  VLDCLR index 247 (`0x8a4`); normal indices are 35, 34 and 36 respectively.
- Active source now has a feature-gated WACS2 alias selector for these three
  exact read/write aliases. No current master descriptor sets the bit, the
  live MT6877 parent is still unmatched, and the active master structure does
  not represent the factory 0x48-byte object. Exact probe resource/clock/init
  path and full index mapping remain open. No build or device operation was
  run.
- Refined the same probe branch: feature bit 9 also gets/maps the exact second
  resource name `spi_mst` and stores its base at factory wrapper offset `+16`.
  Its later use is not yet resolved. This branch is distinct from selecting
  the WACS2 aliases despite sharing the flag.
- Active source now performs the same feature-gated `spi_mst` resource lookup
  and mapping, alongside the WACS2 alias selection. The target feature flag
  remains unset because the MT6877 master match/descriptor is still absent.
- Active source also performs feature-gated `ulposc` and `ulposc_osc` clock
  lookups and enables for bit 11, and unwinds them on probe failure. The later
  use of `spi_mst` and the full PWRAP register/init path remain unresolved.

## Continuation 2026-12-09 — RT Regmap Type-C dependency

- Confirmed stock `CONFIG_RT_REGMAP=y` and exact Image exports for the
  `device_register_ex`, block read/write, cache reload, register read/write,
  update-bits and unregister APIs. Saved bounded export disassembly and CFI
  addresses in `early-boot/rt-regmap-api-image-review-20261209.md` and
  `early-boot/rt-regmap-core-exports-disassembly-20261209.s`.
- Active MT6360 TCPC uses RT Regmap for its register I/O and registration, but
  the active reconstruction lacks `<mt-plat/rt-regmap.h>`. This is an open
  source/build gate in the Type-C path; its declarations/macros must be
  reconstructed against active callsites and the exact Image, without
  treating another device tree's header as BL8000 evidence.


## Continuation 2026-12-10 — PWRAP disable callback path remains partial

Factory `pwrap_disable` at `0xffffff80086d7e1c` uses master feature bit 9 to
select `mt6877_regs1[295]` (raw offset `0x14`) and writes zero at the second
`spi_mst` base stored in wrapper `+0x10`. The non-bit-9 path writes zero to
primary base `+8` plus primary table index 1. `pwrap_probe` maps the exact
`spi_mst` resource at wrapper `+0x10`. See
`early-boot/pwrap-pmic-initcall-review-20261208.md` and the two bounded
`pwrap-*-20261210.s` artifacts for evidence and hashes. The callback's pointer
slot has a data reference at `0xffffff80092a8ff8`, but its owner/callers and
runtime reachability remain unresolved. Active source still lacks the recovered
`pwrap_disable` behavior; MT6877 must remain unmatched until the wider
PWRAP descriptor/table/init/error audit is complete. Overall boot audit remains
incomplete; no build/test/device/flash action was performed.

### PWRAP registration/callback reachability follow-up — 2026-12-10

`pwrap_soc_init` registers the exact object `pwrap_drv` at
`0xffffff8009e0a948`. Its observed raw words include probe/remove CFI entries,
`mt-pmic-pwrap`, and `of_pwrap_match_tbl`; no `pwrap_disable` pointer is present
in its observed extent. The raw pointer to `pwrap_disable` at
`0xffffff80092a8ff8` is part of a separate ascending function-address sequence
whose owner/consumer is not identified by the saved Ghidra xrefs. Thus callback
ownership and runtime reachability remain unresolved; do not identify it as the
platform driver's PM callback. Evidence:
`early-boot/pwrap-driver-registration-and-disable-xref-review-20261210.md`.
The full boot audit remains incomplete.

### Correction — PWRAP pointer slot is KALLSYMS metadata — 2026-12-10

The earlier PWRAP entries above that describe `0xffffff80092a8ff8` as an
unresolved pointer-table/callback slot are superseded. It is qword 19839 of the
factory Image's validated `kallsyms_addresses` array and decodes to
`pwrap_disable`; the full Image contains this absolute function pointer only
at this KALLSYMS location. A bounded aligned-word direct-`BL` census found no
direct call candidate. This corrects the interpretation of the saved Ghidra
data reference; it does not prove absence of computed/encoded indirect calls.
The observed write behavior is now implemented in the active PWRAP source as
`pwrap_disable()`, including the shared wrapper pointer and confirmed member
ordering. Its call trigger/signature and full MT6877 descriptor/table/probe/
init/error parity remain open. Evidence:
`early-boot/pwrap-disable-absolute-pointer-census-20261210.txt` and
`early-boot/pwrap-driver-registration-and-disable-xref-review-20261210.md`.
No build/test/device/flash operation was performed; the boot audit remains open.

### PWRAP remove callback recovered — 2026-12-10

Factory `pwrap_drv+0x08` points to the `pwrap_remove` CFI entry. The bounded
body at `0xffffff80086d9924` is `mov w0, wzr; ret`, so remove returns success
without side effects. Active `mtk-pmic-wrap.c` now declares this no-op callback
and assigns `.remove = pwrap_remove`. This closes that small callback parity
gap only; `pwrap_disable` ownership/reachability, MT6877 descriptor/table,
probe/init/error parity, and the broader source audit remain open. Evidence is
in `early-boot/pwrap-driver-registration-and-disable-xref-review-20261210.md`.
No build/test/device/flash action was performed.

### Correction — RT Regmap header recovered — 2026-12-10

The 2026-12-09 entry above stating that `mt-plat/rt-regmap.h` is missing is
superseded. The current active tree contains a BL8000 Image/callsite-based
reconstruction at
`sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/include/mt-plat/rt-regmap.h`.
Factory API, consumer and selected internal-field offsets have since been
reviewed; the header is present, while full internal structure/object/compiler
parity remains open. See
`early-boot/rt-regmap-header-recovery-20261210.md` and
`early-boot/rt-regmap-internal-field-offset-map-20261210.md`. No build or
phone operation was performed.

## Continuation 2026-12-11 — PWRAP IRQ3 source parity and remaining alias question

For the captured factory MT6877 descriptor (`features=0xa00`), active
`pwrap_interrupt()` now has a bounded source/control-flow comparison against
factory Image instructions `0xffffff80086d9d80..0xffffff80086da430`. The IRQ3
table indices, CRC → MPU → monitor → WDT branch priority, CRC recovery writes,
MPU valid-bit acknowledgements, helper calls and common IRQ clear match.
ARM64 4.19 `readl`/`writel` expands through `rmb`/`wmb` to `dsb ld`/`dsb st`,
matching factory barriers. Details:
`early-boot/pwrap-mt6877-probe-source-reconstruction-20261210.md`.

Rechecked all local source and exact-device PWRAP evidence for the factory
`wdt_src = 0xffffffff` write. It is conclusively issued through target
`mt6877_regs[54] == 0`, to physical `0x10026000`; that same offset is also the
factory PMIF INIT_DONE read/write alias. No retained exact-device log records
the raw register before and after the write, and the LK callback reads a
different base (`0x10027000`). Thus local evidence does not establish whether
the all-ones write is ignored, tolerated or destructive. Preserve the observed
write in the reconstruction and keep this hardware-effect question open; do
not import donor fix semantics as BL8000 proof. No source change, build, test,
phone operation or flashing occurred. Full static loading/source audit is
still incomplete.

## 2026-12-11 USB dynamic role-switch connection lookup

Checked the active 4.19 implementation for the extcon → MTU3 role-switch
lookup. `extcon-mtk-usb.c` follows DT `dev-conn`, formats endpoint 0 as
`<MTU3 dev_name>-role-switch`, endpoint 1 as the extcon device name, sets
connection id `usb-role-switch`, registers the connection, then calls
`usb_role_switch_get(extcon->dev)`. `device_connection_find_match()` matches
the caller device name against either endpoint, checks the connection id, and
passes the opposite endpoint to the matcher. `usb_role_switch_get()` uses
that id and a matcher which searches the role class by the supplied endpoint.
MTU3's active registration names its role device with the same
`<parent dev_name>-role-switch` format.

If the connection exists but the role-class device is not yet registered,
the matcher returns `ERR_PTR(-EPROBE_DEFER)`; extcon propagates that error.
Factory Image evidence shows `mtk_usb_extcon_probe` constructing/adding this
endpoint and calling `usb_role_switch_get`; the role-switch getter passes
`usb-role-switch` and calls the helper at Image offset `0x8105d8`.
Re-exported that exact function from the persistent Ghidra project in
read-only/no-analysis mode. Body is Image VA
`0xffffff80088905d8..0xffffff8008890707`; saved pseudocode is
`early-boot/device-connection-find-match-stock-pseudocode-20261211.c`
(SHA-256 `ca5e5bf04adc3c4c791f97fcd87788246a4a49bfe7220068e57cd5c5f57a0ea7`).
It uses `dev->init_name` with `kobj.name` fallback, returns NULL for a NULL
matcher, locks the global connection list, checks each two-entry endpoint
array against the device name, filters by connection id when non-NULL, calls
the matcher with the opposite endpoint index and supplied data, stops on a
non-NULL result, unlocks, and returns it. This matches active `devcon.c` at
source/control-flow level. The helper callees at `0xffffff8009235da4`
(`match_string`-like loop returning `-EINVAL` when absent) and
`0xffffff800808c72c` (strcmp byte/word comparison) are separately exported in
`early-boot/device-connection-find-match-stock-helpers-20261211.c` (SHA-256
`67abafea29b08f4bbac1343ed5420c1388cc3a198a3131dd98e3ae1248b28695`).
Initcall levels place MTU3 driver registration at 6 and MTK extcon registration
at 7, but do not prove that a specific boot completed either probe. Runtime
probe success remains open. No build/test/device/flash operation.

## 2026-12-11 MT6877 USB clock provider probe flow

Compared factory `clk_mt6877_probe`, `clk_mt6877_apmixed_probe`,
`clk_mt6877_ifrao_probe`, and `clk_mt6877_top_probe` to the active
reconstruction using the exact bounded Image listing, saved read-only Ghidra
exports where available, and live-DT clock/DRAMC consumers. Match-data dispatch,
LPDDR5 selection for captured `dram_type=8`, IFRAO gate registration, and TOP
resource/118-factor/63-mux/21-composite/provider order match at bounded
source-control-flow level. The detailed table, addresses, pseudocode hash and
the AP-MIXED function-boundary caveat are in
`early-boot/mt6877-clock-init-and-usb-supplier-audit-20261201.md`. This closes
these four probe bodies only. Provider success and per-gate registration at
runtime, PLL/helper parity, and full clock-driver parity remain open. No source
change, build, test, phone operation or flash.

## 2026-12-11 Active MT6877 clock initcall/Kbuild order cross-check

Rechecked active source annotations and Kbuild path against the factory
initcall inventory. All 13 MT6877 block-driver registrations are
`arch_initcall()` (level 3); `clk_mt6877_init()` is
`arch_initcall_sync()` (level 3s); and
`of_platform_default_populate_init()` is also level 3s. Active
`drivers/Makefile` includes `clk/` before `of/`; the MediaTek clock Makefile
includes `clk-mt6877.o` and its block objects in the same order as the factory
descriptors. Therefore the source-level link order places clock root-driver
registration before default platform-device population, as in the factory
descriptor table. `COMMON_CLK_MT6877` is selected in the target defconfig;
its declared architecture/OF prerequisites are selected by active ARM64
Kconfig. Detailed source paths and boundaries are in
`early-boot/mt6877-clock-init-and-usb-supplier-audit-20261201.md`.

This verifies current Kbuild/Kconfig source intent only. It does not prove the
generated active `vmlinux` initcall section order, a freshly resolved
post-edit `.config`, successful clock-provider probes, or the exact final
attempt-#103 FDT. No source change, config generation, build, test, phone
operation or flash; full static audit remains open.

## 2026-12-11 Boot-critical defconfig/Kconfig source closure

Statically compared the active `bl8000_initramfs_defconfig` with the captured
factory config for external gzip initramfs, pstore, USB ACM/role-switch, MT6877
platform/clock/pinctrl, and inherited watchdog selectors. ARM64 selects OF;
`RD_GZIP` defaults on with `BLK_DEV_INITRD`; ConfigFS ACM selects
`USB_F_ACM`/`USB_U_SERIAL`; MT6877 pinctrl has the architecture-dependent
default; and the active watchdog options match the required factory choices.
Found one direct stock pstore delta: `PSTORE_PMSG=y` was absent from the active
defconfig. Added it, which includes `fs/pstore/pmsg.o` under the existing
`PSTORE=y` selection. Detailed selector/dependency map and the explicit
`DEVTMPFS`/`BLK_DEV_RAM` differences are in
`early-boot/boot-critical-config-source-closure-20261211.md`.

This verifies static Kconfig source intent only; no post-edit candidate config
was generated. Driver probe, runtime pmsg, final #103 FDT, ACM and WDT
behavior remain unproven; overall audit is still open. No build/test/device/
boot/reboot/flash was performed.

## 2026-12-11 MTU3 note correction and tree-state recheck

Corrected the stale migration sentence in
`early-boot/ssusb-otg-switch-init-analysis-20261201.md`. The active target is
`sources/linux-4.19.191-stock-reconstruction`; `kernel6` is historical
experiment #6. In `drivers/usb/mtu3/mtu3.h`, the two 16-byte unknown arrays
continue to preserve Image-measured offsets (`+168..+183` and `+248..+263`);
their contents/field meanings remain unresolved. The active IOMMU v2 files
(`mtk_iommu_v2.c`, `mtk_iommu_ext.c` and headers) are present. Earlier
2026-12-03 gap entries are chronological and superseded by later restoration
and parity entries; there is no current missing-IOMMU-source gap. No kernel
code changed, and no build, test, config generation, phone operation or flash
was performed.

Bounded MTU3 scalar-reference census (2026-12-11): scanned analyzed
instructions in the SSUSB OTG Image VA window `0xffffff8008cad000..0xffffff8008cadfff`
for immediate operands `0x48`, `0x98`, `0xa8`, `0xf8`, and `0x108` using the
saved Ghidra 12.2 project in `-readOnly -noanalysis` mode. Three instructions
matched: the OTG init's `stp` to `ssusb+0x98` (the tail of the initialized
`vbus_work`) and two notifier callback stores using first-argument offset
`+0x48`. Follow-up CFI-thunk and init-callsite tracing identifies the
arguments as the VBUS notifier at `ssusb+112` and ID notifier at `ssusb+192`;
the stores therefore land on `vbus_event` at `ssusb+184` and `id_event` at
`ssusb+264`, respectively. The same callback bodies queue `vbus_work` at
`ssusb+136` and `id_work` at `ssusb+216`. No `0xa8`/`0xf8`/`0x108` immediate
was observed in this bounded scan. This is not an exhaustive field-use proof:
aliased/computed pointers and out-of-window callers remain possible. Raw result:
`early-boot/mtu3-otg-offset-scalar-census-20261211.txt` (SHA-256
`56659b7b4dd649f99e7c4425de14de414f5f24ca4c0c054f524a30c2bbfd4d9d`). The
two 16-byte intervals remain unresolved and retained as layout placeholders;
the callback stores do not assign semantics to them. Function exports and
the exact-offset derivation are in
`early-boot/ssusb-otg-switch-init-analysis-20261201.md`. No analysis database
was modified; no build/test/device/flash action.

## 2026-12-11 MTU3 mailbox dispatch and case-order closure

Re-exported exact factory `ssusb_set_mailbox` at VA
`0xffffff8008cacb84` from the saved Ghidra 12.2 project using
`-readOnly -noanalysis`. Its `w1-1` check accepts only values 1..4 and indexes
the four-entry relative jump table; all other values take the invalid-state
logging path without state mutation. The cases map to ID_FLOAT, ID_GROUND,
VBUS_OFF, and VBUS_VALID in values 1, 2, 3, 4. Compared each bounded case's
side-effect order against active `drivers/usb/mtu3/mtu3_dr.c`; all five
valid/default paths match at source/control-flow level, including regulator
error continuation, VBUS_OFF endpoint drain and conditional disconnect, and
ID/VBUS state-bit stores. Detailed mapping and per-case order:
`early-boot/ssusb-role-switch-state-machine-20261201.md`; exact Ghidra
pseudocode and instructions:
`early-boot/ssusb-set-mailbox-stock-pseudocode-20261211.txt` (SHA-256
`dd24efee5d2213b7def978c419cac64de458efe719cdc0668f9c5efe481ed55a`).

This supersedes only the older checklist wording that the mailbox state jump
table itself was not mapped. Full MTU3 instruction/compiler parity, unnamed
delay-guard source identity, remaining trace classes, and full T-PHY/clock/
gadget/config/DT/initcall/defer closure remain open. No database edits, build,
test, phone action or flash.

## 2026-12-11 Boot-critical source-closure inventory

Added `early-boot/boot-critical-source-closure-checklist-20261211.md` to turn
the previously open boot-critical source/Kconfig/Kbuild item into a finite,
evidence-linked chain: LK/ARM64/FDT/initrd, logs/watchdog, clock/PHY, MTU3/role
and extcon, UDC/ConfigFS/ACM, plus candidate attribution. Each row separates
bounded static closure from runtime or compiler-level unknowns and links the
current primary reports. Verified all 27 referenced early-boot artifacts
exist. This is an audit ledger, not closure: T-PHY/clock supplier details,
MTU3 helper/caller parity, fresh resolved config/link order and exact #103
LK/FDT attribution remain open. No build/test/config generation/device/flash.

## 2026-12-11 USB supplier ordering and config/Kbuild follow-up

Separated the fixed-clock provider from the generic PHY provider in
`early-boot/usb-clock-phy-init-order-review-20261202.md`. Exact Image evidence
shows `time_init()` runs `of_clk_init()` before level-6 drivers, while the T-PHY
probe registers the PHY provider only at its success tail. The #103 console
records T-PHY bound, an initial MTU3 `failed to get phy-0` deferred probe, and a
later successful MTU3 bind followed by ACM. The retained evidence narrows the
first failure to the PHY lookup edge under the reviewed code, but does not
identify why the provider list or parsed phandle differed; the exact final
LK-handed-off FDT remains unavailable.

Read-only source inspection also verified that the checked-in active
`bl8000_initramfs_defconfig` selects MT6877 clocks, MTU3 dual-role, and T-PHY,
and the current Kconfig/Kbuild routes these symbols to their objects. This is
source/defconfig wiring evidence, not a resolved candidate `.config`, linked
object order, or probe-success proof. The older T-PHY probe note now states
that its complete static source semantics were closed on 2026-12-05; runtime
FDT/provider attribution and callee parity remain open. No config generation,
build, test, boot, device operation, or flash was performed.

## 2026-12-11 MT6877 PLL callback closure

Added `early-boot/mt6877-pll-ops-image-source-review-20261211.md`. The
factory `mtk_pll_ops` object at Image offset `0x19d62b0` was read as raw
pointers; seven CFI slots were mapped to exact Image bodies and compared with
the active `struct clk_ops` field offsets and MT6877 branch of `clk-pll.c`.
Prepare/unprepare, prepared-state, unprepare-unused, recalc/round/set-rate
semantics match at the bounded source level. This closes those seven callback
bodies and dispatch slots. A follow-up also compared the bounded factory
`clk_mt6877_pll_registration` wrapper and inlined
`mtk_clk_register_plls()`/`mtk_clk_register_pll()` path at Image ranges
`0x641900..0x641a20` and `0x63eeb8..0x63f128`; per-clock error cleanup and
continue behavior match active source. Remaining are generic callee parity,
peripheral-block probe/helper parity, runtime provider/gate success and generated object
order. Full detail is in the PLL review and its link from the clock-source
audit. No build, test, config generation, phone operation or flash.

## 2026-12-11 clock helper and peripheral-parity follow-up

Bounded exact-Image/source reviews now cover `of_clk_add_provider()` and its
rollback, the onecell getter, `of_clk_set_defaults()` outer control flow,
`of_iomap()` protection selection, and the `syscon_regmap_lookup_by_phandle()`
wrapper. Individual reports and hashes are linked from
`early-boot/boot-critical-source-closure-checklist-20261211.md`. A fresh
read-only hash check confirms the existing peripheral-clock parity report
still matches all 163 gate records across 12 providers and all recorded
peripheral source hashes, plus the 13-object/initcall order and Kconfig/Kbuild
wiring. Thus peripheral table parity is closed; full per-block probe/helper
control-flow, lower OF/MMIO/syscon/CCF callees, runtime provider/gate success,
and generated link-order proof remain open. Exact #103 final-FDT/provider
attribution is unresolved. No build/test/config generation/device/flash.

Follow-up: exact `syscon_node_to_regmap()` plus its inlined syscon creation
flow has now been compared with active `drivers/mfd/syscon.c`. Cache lookup,
resource/map errors, endian and width handling, `regmap_init_mmio()` and cache
insert match at bounded control-flow level. The missing Image hwspinlock call
is explained by captured factory `CONFIG_HWSPINLOCK=n` and its inline source
stub. Lower OF/MMIO/regmap callees and runtime regmap success remain open;
details: `early-boot/syscon-node-regmap-image-source-review-20261211.md`.

## 2026-12-11 OF resource translation continuation

Exact Image `of_address_to_resource()` at `0xffffff8008e77930` was compared
with active `drivers/of/address.c`. Address/name/flag flow and the hostless IO
failure match the factory config's `CONFIG_PCI=n` stub
(`pci_address_to_pio() == -1`). However, the Image clears 0x60 bytes at the
resource destination while active ARM64 `struct resource` is 0x40 bytes.
Treat that size/write-footprint difference as unresolved; caller allocation
extent and possible factory-specific layout must be explained before closure.
Lower OF translation and runtime/FDT evidence also remain open. Details and
exact export are in
`early-boot/of-address-to-resource-image-source-review-20261211.md`. No source,
config, build, test, or device action.

Call-site follow-up to the OF resource review (2026-12-11): the `0x60` extent
is independently confirmed by two Image callers. `of_iomap()` passes `sp+8`
in a `0x90` frame with the canary at `sp+0x68`; `syscon_node_to_regmap()` also
passes `sp+8` and starts its next local buffer at `sp+0x68`. Therefore the
factory resource object is 0x60 bytes, versus 0x40 in the active ARM64
`include/linux/ioport.h`. The four additional 8-byte slots at `0x40..0x5f`
and their users are still unknown. Updated the focused report and checklist;
this is now a confirmed ABI reconstruction gap, not an unexplained stack
clear. Static-only; no source/config/build/device action.

Resolution of resource tail (2026-12-11): read-only exact-Image checks show
`__request_region` allocates and zeros all 0x60 bytes, and
`allocate_resource` copies/restores the four qword slots at `+0x40..+0x5f`.
This establishes reserved/preserved storage. Both `bl8000-linux-4.19` and
Xiaomi reference `ioport.h` use four trailing `ANDROID_KABI_RESERVE` macros;
exact Image remains the authority for this device. Added the four reserves to
the active reconstruction's `include/linux/ioport.h`, matching the 0x60-byte
extent statically. Saved exact resource-core exports and
`early-boot/resource-android-kabi-reserve-image-review-20261211.md`. No build
or test; remaining semantic/layout audit continues.

OF property helper continuation (2026-12-11): exact Image
`of_get_address()` at `0xffffff8008e7773c` now matches active
`drivers/of/address.c` at bounded semantic level for parent/bus descriptor
selection, count validation, `reg`/bus address-property lookup, record stride
and index, optional size conversion, and flags callback. The missing parent
put in Image agrees with the captured config having no `CONFIG_OF_DYNAMIC`
definition and the source inline no-op. Lower bus/property/OF translation
callees remain open. Evidence: `early-boot/of-get-address-image-source-review-20261211.md`.

OF translation continuation (2026-12-11): exact Image
`__of_translate_address()` at `0xffffff8008e770b8` matches active parent-walk,
cell validation, PIO host branch, missing/empty/ranged `ranges` handling,
tuple iteration, bus-map/translate dispatch and root conversion. PCI is
disabled, so ISA/default callbacks are the relevant table; exact ISA/default
map and translate bodies were also bounded against source. PPC empty-ranges
quirk and OF node reference calls are compiled inactive under the captured
ARM64 config. Open callees include bus match/count/flags, logical PIO lookup
and translation, and OF property parsing. Details:
`early-boot/of-translate-address-image-source-review-20261211.md`.

OF bus/logical-PIO helper continuation (2026-12-11): exact Image ISA/default
match, count-cell, and flags behavior matches active source; PCI is absent
under captured config. `find_io_range_by_fwnode()` uses the expected RCU list
walk and fwnode offset; `logic_pio_trans_hwaddr()` uses matching
`logic_pio_hwaddr` offsets and rejects missing/CPU-MMIO/undersized ranges
before applying `addr - hw_start + io_start`. The RCU callees resolve to
`__rcu_read_lock`/`__rcu_read_unlock`. Details and saved exports:
`early-boot/of-bus-logic-pio-image-source-review-20261211.md`. FDT/runtime
range existence remains unknown.

OF property-helper closure (2026-12-11): exact Image property lookup, parent
traversal, address/size-cell inheritance, variable-u32-array reads, and string
reads match active OF source at bounded scope. This completes the generic
helper layer below `of_get_address()` / `__of_translate_address()` together
with the bus/PIO review. Updated focused reports and the checklist. Still open:
runtime FDT/range/resource validity, #103 FDT attribution, lower
`of_iomap()`/`__ioremap`, USB supplier chain, and LK watchdog. Static only;
no build/test/device/flash. Audit remains incomplete.

MMIO teardown follow-up (2026-12-11): exact Image `find_vm_area()`,
`remove_vm_area()`, `vunmap_page_range()`, `free_vmap_area_noflush()`, and
`__purge_vmap_area_lazy()` exports now bound the failure cleanup path. RB-tree
lookup, VM_VM_AREA/lazy-free transitions, page-table clear hierarchy, and
lazy-page range aggregation match active `mm/vmalloc.c`; ARM64 uses the same
4-MiB threshold for range versus global TLB invalidation. RB/list deletion,
lazy-list atomic details and remaining page-table TLB/cache helpers are still
open. See `early-boot/ioremap-page-table-image-source-review-20261211.md`.
No build/test/device/flash; audit remains incomplete.

ARM64 MMIO mapping continuation (2026-12-11): exact Image
`__ioremap_caller()`, `pfn_valid()`, `__get_vm_area_node()`,
`ioremap_page_range()`, `vunmap()`, and `memblock_is_map_memory()` now match
active source at bounded scope for PA_BITS=48/4-KiB configuration. The report
records page alignment/range checks, RAM rejection, VM_IOREMAP layout and
guard/alignment, PUD/PMD/PTE walk, failure cleanup and return offset.
`alloc_vmap_area()` internals, page-table allocators, huge-entry/cache/TLB
helpers and `__vunmap()` teardown remain open, as do exact #103 runtime
resource validity and mapping success. Details:
`early-boot/ioremap-page-table-image-source-review-20261211.md`. Static only;
no build/test/device/flash. Audit remains incomplete.

Latest MMIO update (2026-12-11): exact Image `__ioremap_caller()` and bounded
mapping, page-table teardown and lazy purge path now match active source at
static scope. Remaining lower items are underlying RB balancing, RCU/list/
cmpxchg primitives, page-table TLB/cache helpers, and exact #103 runtime
resource/map validity. Exact Image `__insert_vmap_area()`,
`__free_vmap_area()`, `llist_add_batch()`, and atomic page accounting match
active source at bounded scope; the report now distinguishes allocation
`-ENOMEM` from address-space exhaustion `-EBUSY`. See
`early-boot/ioremap-page-table-image-source-review-20261211.md`. Audit remains
open; no build/test/device/flash.
