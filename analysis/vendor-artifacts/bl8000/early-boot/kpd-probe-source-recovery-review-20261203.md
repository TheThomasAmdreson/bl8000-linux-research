# Factory KPD probe: source recovery comparison

Date: 2026-12-03  
Authority: exact BL8000 factory Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Scope: bounded `kpd_pdrv_probe`, its registration/error paths, and comparison
to the MT6877 Xiaomi donor. This is static review; no build/device operation.

## Exact function identity and ABI

Factory KALLSYMS gives `kpd_pdrv_probe$7d5efc6a6b51209a32ab6c86a3ed13d7`
at `0xffffff8008d07cf4..0xffffff8008d0827c` and its CFI entry at
`0xffffff800926f458`. ABI: `int probe(struct platform_device *pdev)`,
`x0=pdev`; `pdev->dev.of_node` is read from `pdev+0x308`. Full bounded Image
listing: `kpd-probe-stock-disassembly-20261203.s`, SHA-256
`84562712c26151406c53d3aa82daf41caf5873c6c7ae9deeb8ca238f825096ae`.

## Recovered control-flow/source correspondence

The Image's success path follows the MT6877 donor's major probe sequence:

1. Print probe entry; missing OF node returns `-ENODEV`.
2. `devm_clk_get(dev,"kpd-clk")`; a valid clock is passed to
   `clk_prepare_enable`. A prepare failure is logged but does not abort probe;
   an error pointer takes the default-clock log path and continues.
3. `of_iomap(node,0)` failure returns `-ENODEV`; `irq_of_parse_and_map` zero
   likewise returns `-ENODEV`.
4. Run the pinctrl default-state helper; an error is logged, not returned.
   Then parse DT through `kpd_get_dts_info(node)`, initialize keymap and
   keymap-state through the two bounded HAL helpers, and allocate a managed
   input device. Allocation failure returns `-ENOMEM`.
5. Populate the same input identity visible in the Image and donor:
   BUS_HOST, vendor `0x2454`, product `0x6500`, version `0x0010`, name/open
   callbacks, and `EV_KEY`. The `CONFIG_KPD_PWRKEY_USE_PMIC` branch adds the
   configured software power key and clears map entry 8. The Image's 72-entry
   map loop sets each nonzero keycode; configured software reset key is added
   separately.
6. Register the input device. The Image's `request_threaded_irq` call has a
   null thread function and matches donor `request_irq` wrapper usage. On IRQ
   request failure, Image unregisters the input device and returns the IRQ
   error. `irq_set_irq_wake` failure only logs and probe continues.
7. With captured stock config `CONFIG_MTK_PMIC_NEW_ARCH=y`, the Image calls
   `long_press_reboot_function_setting()`. It also calls the separate
   `hct_customkey_f1_init()` path; then adds KEY_F1 to `input_dev->keybit`.
   Those operations have no counterpart in the donor's `kpd_pdrv_probe`.
8. The remaining driver-attribute registration returns its error after cleanup;
   successful probe returns 0. The exact no-MRDUMP stock config means the
   donor's `CONFIG_MTK_MRDUMP_KEY` / KEY_RESTART path is not selected for this
   target. `CONFIG_MTK_ENG_BUILD` is also off.

The `KEY_F1` capability insertion is the direct instruction at
`0xffffff8008d08104..0xffffff8008d0810c`: load qword at `input_dev+0x30`, OR
`0x0800000000000000` (key code 59), store it back. It occurs after the call to
`hct_customkey_f1_init` and after IRQ wake setup. This ordering is directly
visible in Image; do not silently move it earlier when writing the recovered
version unless the surrounding registration semantics are deliberately
changed and documented.

## Proven donor deltas

The donor's probe matches the broad clock/MMIO/IRQ/DT/input-registration flow,
but it is not a complete factory source replacement. At least these target
deltas are established:

- Factory unconditionally enables KEY_PROG1 and KEY_PROG2 by ORing
  `0x100000` and `0x200000` into the third `keybit` word at
  `input_dev+0x40` (`0xffffff8008d08018..0xffffff8008d08034`). The active
  Linux 4.19 `input_dev` layout puts keybit at `+0x30`; the bits are key codes
  148 and 149. The donor only enables map, power/reset, optional
  `KPD_KEY_MAP`, and optional `KEY_RESTART`; it does not set these two bits.
- Factory calls `hct_customkey_f1_init` at `0xffffff8008d080fc` and then adds
  KEY_F1. No definition of this helper was found in the active reconstruction,
  Xiaomi donor, or mislabeled BL8000 donor tree. Its bounded Image listing is
  `hct-customkey-f1-init-stock-disassembly-20261203.s`, SHA-256
  `4c6c857b87f5b2c1b8200699fb231e6b63a49826256327df3b3f7bffb3360e7b`; body
  semantics and exact cross-driver ownership still need analysis.
- The probe's optional compile-time branches must follow the captured factory
  config rather than blindly following donor defaults: `KPD_PWRKEY_USE_PMIC`
  and `MTK_PMIC_NEW_ARCH` are enabled; `MTK_MRDUMP_KEY` and `MTK_ENG_BUILD`
  are disabled. The captured values are in
  `diagnostics/android-stock-boot-20261130/kernel-config.txt`.

The F1 addition alone is not proof that F1 has any particular product meaning;
the source-level name and exported capability are evidence only. Likewise,
stock `input-devices.txt` shows F1 and PROG1/2, corroborating the advertised
capabilities, not the handler's runtime use.

## Relation to extcon synthetic events

Factory `mobile_source_handler()` calls `input_event(kpd_input_dev, EV_KEY,
148/149, press/release)` for USB source on/off. The unconditional PROG1/2
capability bits in `kpd_pdrv_probe` satisfy the input-core event capability
gate. Therefore KPD registration and exact keybits are part of restoring the
factory extcon side effect. This does not show that #103 registered KPD: its
retained rebuilt `.config` has `CONFIG_INPUT` unset, and the rebuilt boot
image differs from the image recorded as actually flashed in #103.

## Status and next source-recovery slice

Probe major control flow, argument shape, keymap application, key capability
bits, error exits, and factory-relevant config gates are now bounded. Donor
MT6877 is suitable as a comparison scaffold for the reviewed shared flow, not
as final factory source. At the time of this initial section, normal matrix,
sysfs/debugfs, PM and init/exit review was still open; the bounded follow-up
sections below supersede that checklist. Source integration remains open. No
build, test, boot, or flash was run.

## HCT F1 GPIO/IRQ chain recovered (2026-12-03)

The helper slice can now be resolved through its named callees and data:

- `hct_customkey_f1_init` is at `0xffffff8008d086bc..0xffffff8008d08944`.
  It searches OF with `(from=NULL,type=NULL,compatible="mediatek,hct_customkey")`.
  If a node is found, it maps IRQ index 0 and stores it in global
  `hct_customkey_f1_irqnum` at `0xffffff800a6160c8`.
- It reads GPIO property `customkey_f1_gpio` using
  `of_get_named_gpio_flags(node,property,NULL,NULL)`, logs the number, converts
  it with `gpio_to_desc`, requests it by the same label, and switches it to
  input. The observed acceptance branch rejects negative GPIO results and
  also rejects values above `0xff` before request.
- It reads `of_property_read_u32_index(node,"debounce",1,&value)`, multiplies
  the returned value by 1000, and passes it to `gpiod_set_debounce`. It records
  the selected GPIO at `0xffffff800a6160cc`
  (`hct_customkey_f1_gpio_num`). The exact numeric/property behavior is
  observed; the DT author's intended unit is not independently established.
- It requests the IRQ with primary handler
  `hct_customkey_f1_isr` (`0xffffff8008d08944`, CFI entry
  `0xffffff800926ee54`), NULL thread/dev_id, flags `2`, and IRQ name
  `customkeyf1`; on success it calls `irq_set_irq_wake(irq,1)`. The helper
  logs failure paths and ends; full GPIO cleanup on all failures is not
  apparent in the bounded body.

The ISR disables that IRQ with `disable_irq_nosync`, then schedules global
`kpd_customkey_f1_tasklet` at `0xffffff8009ea2480` through its tasklet state
bit and `__tasklet_schedule`; it returns IRQ_HANDLED (1). The tasklet callback
`kpd_customkey_f1_handler` at `0xffffff8008d089b4..0xffffff8008d08a98` reads
the saved GPIO using `gpio_to_desc`/`gpiod_get_raw_value`. A low level maps to
pressed and high to released. It calls `customkey_handler(pressed,59)`, then
changes IRQ trigger type to 1 when low and 2 when high, and reenables the IRQ.
Together with initial request flags 2, this is the exact falling→rising after
press, rising→falling after release sequence.

`customkey_handler(bool pressed, u32 code)` is bounded at
`0xffffff8008d07854..0xffffff8008d078d4`. It sends `input_event` with
`EV_KEY`, the passed keycode and normalized boolean through `kpd_input_dev`,
then sends `EV_SYN/SYN_REPORT`. The HCT tasklet passes key code 59 (`KEY_F1`).
This supplies the handler semantics missing from the donor probe comparison
and shows why the Image sets KEY_F1 in the input capability bitmap.

New listings and SHA-256:

- `hct-customkey-f1-isr-stock-disassembly-20261203.s`:
  `c23599cfde76ba83ec1d55fabcc85e68c065d5cff066c7a270271d4982e90fbf`
- `kpd-customkey-f1-handler-stock-disassembly-20261203.s`:
  `3a55e3e0ef38ebc19b54315a55dc0ae5df0667155babd99493891c8ffc2da43b`
- `customkey-handler-stock-disassembly-20261203.s`:
  `44638d0223fcb02bd7cd167dead5db61a0c21ad8671f3dad90ea4a73cde86fe3`

These bounded bodies close the HCT F1 event path from OF/GPIO to input
events. They do not prove that `/hct_customkey` exists in the final #103 FDT
or that the probe/helper ran in #103; they also do not supply original source
text. The donor trees do not contain these three functions, so factory source
recovery must add this adjacent helper/ISR/tasklet logic rather than only
patching the two capability bits.

## Matrix scan, input reporting, and KPD PM/sysfs callbacks (2026-12-03)

The normal matrix IRQ path is now bounded against the same exact Image:

- `kpd_irq_handler` (`0xffffff8008d08314..0xffffff8008d08370`, ABI
  `irqreturn_t(int irq, void *dev_id)`; visible use is stored `kp_irqnr`)
  calls `disable_irq_nosync(kp_irqnr)`, tests the tasklet state word, and
  schedules `kpd_keymap_tasklet` at `0xffffff8009ea2438` only if not already
  pending. It returns `IRQ_HANDLED` (1).
- `kpd_keymap_handler` (`0xffffff8008d08370..0xffffff8008d0854c`, tasklet ABI
  `void(unsigned long data)`) calls the Image's `kpd_get_keymap_state()` into
  a 10-byte stack array and, when PM_SLEEP support is present, calls
  `__pm_wakeup_event(kpd_suspend_lock,500)`. It compares five u16 rows against
  `kpd_keymap_state` at `0xffffff800a6160bc`, scans 16 bits per row, ignores
  computed hardware indices >=72, treats a zero bit as pressed, looks up
  `kpd_keymap` at `0xffffff800a615f9c`, skips zero mappings, emits EV_KEY and
  SYN_REPORT, then copies the new five-row state and reenables `kp_irqnr`.
  This matches the MT6877 donor tasklet's algorithm at the source level.
- `kpd_get_keymap_state` (`0xffffff8008d08aa0..0xffffff8008d08b9c`, `x0`
  destination) reads 16-bit values from `kp_base + {4,8,c,10,14}` into five
  consecutive u16 slots. Each MMIO read is followed by `dsb ld`; Image also
  contains a repeated `and/eor-same-register/cbnz-to-self` instruction idiom,
  whose intended purpose is not inferred here. A byte-pattern census finds
  the exact `eor x10,x10,x10; cbnz x10,<same instruction>` encoding 804 times
  across the 32,860,160-byte Image, including unrelated MMIO/register-read
  paths. This is a whole-image build/vendor-codegen phenomenon rather than a
  KPD-only construct. It is consistent with donor `KP_MEM1..5` layout, but the
  exact barrier/sequence must be preserved or explained when reconstructing
  the helper.
- The probe directly calls an unlabelled Image function at
  `0xffffff8008d08b9c..0xffffff8008d08c28`, semantically identified as
  `long_press_reboot_function_setting` by callsite, operation shape, and
  donor correspondence. It calls `pmic_set_register_value(0x543,0x4729)`,
  performs the three writes `(0x4b7,0)`, `(0x4b9,0)`, `(0x4b8,1)`, then relocks
  with `(0x543,0)`. In the MT6877/MT6359P donor enum these IDs name
  `PMIC_RG_CPS_W_KEY`, `PMIC_RG_PWRKEY_KEY_MODE`, `PMIC_RG_PWRKEY_RST_TD`,
  and `PMIC_RG_PWRKEY_RST_EN`, respectively. The captured factory config
  selects `CONFIG_MTK_PMIC_CHIP_MT6359P=y`, so the MT6359P enum mapping applies
  to this Image. It also selects `CONFIG_MTK_PLATFORM="mt6853"` alongside
  `CONFIG_MACH_MT6877=y`; the platform string, not the SoC symbol, selects the
  vendor KPD HAL subdirectory in the donor's Kbuild. The MT6853 donor HAL's
  `get_boot_mode()` stub returns 0, and `NORMAL_BOOT=0`; this can account for
  the Image's constant-folded path without a runtime boot-mode call. It is a
  source comparison hypothesis, supported by the exact config and donor
  source, not proof that Blackview used Xiaomi's HAL unchanged. Factory config has
  `CONFIG_MTK_PMIC_NEW_ARCH=y`, `CONFIG_ONEKEY_REBOOT_NORMAL_MODE=y`, and
  `CONFIG_KPD_PMIC_LPRST_TD=0` (defined, so the donor's `#ifdef` branch is
  enabled). Image values match key mode 0, reset delay 0, reset enable 1.
  The Image contains no `get_boot_mode()` call/branch and applies these writes
  unconditionally after the unlock. This differs from the MT6877 donor's
  runtime gate, but is compatible with MT6853 donor's constant-zero boot-mode
  stub after optimization. The visible Image branch around the writes only
  controls diagnostic printing through `kpd_klog_en`. Preserve the observed
  unconditional Image behavior in reconstruction.
  The local kallsyms dump does not name this body, so the semantic label is a
  call-graph/source-correlated identification, not an exported symbol proof.
- `kpd_call_state_store` (`0xffffff8008d0857c..0xffffff8008d086bc`, ABI
  `(device_driver *ddri,const char *buf,size_t count)`) parses base-10 unsigned
  `call_status` at `0xffffff800a615f88`; parse failure returns `-EINVAL`.
  Values 1, 2, and 3 select idle, ringing, and active/hold log cases; other
  values follow the invalid-value case. Successful stores return `count`.
  `kpd_call_state_show` prints that global as decimal plus newline.
- `kpd_pdrv_suspend`/`resume` are bounded at `0xffffff8008d0827c..82c4` and
  `82c4..830c`. They return 0. The exact Image bodies contain no call to
  `kpd_wakeup_src_setting()` and no store to a `kpd_suspend` flag; their
  optional instructions are logging gated by `kpd_klog_en`. Thus the donor's
  `MTK_KP_WAKESOURCE` suspend/resume branch and `kpd_suspend` assignments are
  absent from this factory build. The standalone `kpd_wakeup_src_setting`
  function exists and writes the enable register, but its runtime caller has
  not been established in this slice.
- `kpd_wakeup_src_setting(enable)` at `0xffffff8008d08c28` writes a 16-bit
  value to `kp_base+0x24` and issues `dsb sy`; the Image's separate setter
  `kpd_set_debounce(val)` masks to `0x3fff`, writes `kp_base+0x18`, then issues
  `dsb sy`. These match the MT6877 register map.
- `kpd_pdrv_init` at `0xffffff8009c7b884` passes the platform-driver object
  at `0xffffff8009ea2358` and NULL owner to `__platform_driver_register`,
  returning its result. Its initcall object is `__initcall_85_1028_kpd_pdrv_init6`
  at `0xffffff8009d394e0`, i.e. level 6 (`device_initcall`).
  `kpd_pdrv_exit` at `0xffffff8009ca334c` calls
  `platform_driver_unregister(&kpd_pdrv)` and returns; this only describes the
  module-exit path, not runtime unbind behavior.
- The probe's call at `0xffffff8008d08138` passes `kpd_pdrv.driver` and the
  exact global `driver_attr_kpd_call_state` (`0xffffff8009ea2460`) to the
  driver-file creation path. Its failure path reports the error and removes
  the already attempted attribute before returning the error. This confirms
  the single `kpd_call_state` attribute in the donor list. Across the bounded
  full probe and matrix tasklet bodies there is no effective debugfs-creation
  call sequence; likewise the Image tasklet has no trailing donor
  `mt_kpd_debugfs()`/`kpd_probe OK` sequence. The captured factory config has
  `CONFIG_DEBUG_FS` unset, consistent with debugfs API stubs/dead-code removal;
  do not infer that the original C source necessarily removed the helper.
  The machine-code behavior is no KPD debugfs node in these paths.

Listing inventory (all derived from the exact Image SHA stated above):

- `kpd-keymap-irq-handler-stock-disassembly-20261203.s`, SHA-256
  `619c5a9f83d1d112c7cd04ef1dbcaebbd5d881016beced905900233abaea0167`.
- `kpd-keymap-tasklet-handler-stock-disassembly-20261203.s`, SHA-256
  `6a945451da4281fccac7fd48680b43b98807f2244a869961bab7396ec2358fdb`.
- `kpd-get-keymap-state-stock-disassembly-20261203.s`, SHA-256
  `4158965568daae226d444b003cccdaa06d20413f3372ca63149b92f169a297d4`;
  `long-press-reboot-setting-stock-disassembly-20261203.s`, SHA-256
  `6ac822446253b81601108951c1b2c4fcb475848e87250dcc6abebcddf2b7b50b`.
- Sysfs show/store listings: `kpd-call-state-show-stock-disassembly-20261203.s`
  SHA-256 `760a40154ee2a9dd22dd13f9197b1d90c183b8cd04b95fccbf51ed4affa65dd1`,
  `kpd-call-state-store-stock-disassembly-20261203.s` SHA-256
  `9b2282df3997a37bd4e0a890b899c8429af4272792c8c5063961d91fb85dfedf`.
- PM/debounce/wakeup listings: `kpd-suspend-resume-stock-disassembly-20261203.s`
  SHA-256 `f4585a46306fcf49944f33017ce979ebe895edeffd2b148faa2cfc0b5d0cb453`,
  `kpd-set-debounce-stock-disassembly-20261203.s` SHA-256
  `864aa61b1a8dc98ab3cc9d43362898080f0f5436abc5299e7a48faaf5716e335`,
  `kpd-wakeup-source-stock-disassembly-20261203.s` SHA-256
  `ed487782967debbe74efdeb7d794366e2d3130274014c16564cd459df302fd81`.
- Init/exit and the attr-registration callsite: `kpd-platform-driver-init-stock-disassembly-20261203.s`
  SHA-256 `4f661a7f40096d9d7d0b2ce990d86d21ddaadfd06eb0f58a08df3a8dd308f4cf`,
  `kpd-platform-driver-exit-stock-disassembly-20261203.s` SHA-256
  `cb1b2a39d2e732df2852f41f10491c27ae112702c5cf1b2321d7c06bfb42a234`,
  and `kpd-debugfs-probe-registration-stock-disassembly-20261203.s` SHA-256
  `c7dc8db2ce912f2aa6ddab19465d6de23b63d3932b57f2c443afbc4a240e32b5`.

This closes the principal matrix input path and bounded driver registration/
exit wrappers, recovers the call-state interface, and maps PMIC IDs against
the factory's selected MT6359P. A first reconstructed KPD subtree is now in
`sources/linux-4.19.191-stock-reconstruction/drivers/input/keyboard/mediatek/`
with HCT F1 code, Image-confirmed keybits/PMIC writes, root Kconfig/Kbuild
wiring, and stock KPD defconfig selections. The implementation is not source
parity and has not been built; wider MediaTek header/config gaps still prevent
claiming compile/link integration. Recovery notes are in that subtree's
`RECOVERY_NOTES.md`. No build, test, boot, or flash was run.
