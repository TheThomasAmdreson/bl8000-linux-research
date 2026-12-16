# MT6360 I2C probe source reconstruction — 2026-12-10

## Scope and evidence

Factory authority: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory `mt6360_i2c_probe` KALLSYMS entry is `0xffffff8008badc7c`; its next
function is `mt6360_i2c_remove` at `0xffffff8008baea8c`, bounding a `0xe10`
byte body. Code VA maps to Image file offset by subtracting
`0xffffff8008080000`, so probe starts at offset `0xb2dc7c`.

Saved evidence:

- `mt6360-i2c-probe-factory-disassembly-20261210.s` — full raw AArch64
  instruction listing for the bounded body; SHA-256
  `259b0a4360efa45c4611bfdca7d578edb1042a1a29896f5689cf3d26d6d61912`.
- `mt6360-schedule-symbol-lookup-20261210.txt` — decoded factory KALLSYMS
  around `tcpc_schedule_init_work` and the error-path unregister target.
- Active implementation: `sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/typec/tcpc/tcpc_mt6360.c`, lines 2538–2652.
- The saved project cannot be opened with installed Ghidra 12.1.4 because the
  project database was made by a newer version. This report uses only bounded
  raw Image instructions and the validated KALLSYMS decoder, not pseudocode.

## `tcpc_schedule_init_work` discrepancy

Active `mt6360_i2c_probe()` calls `tcpc_schedule_init_work(chip->tcpc)` after
`mt6360_init_alert()` succeeds (line 2638). In active `tcpci_core.c`, lines
608–620, `CONFIG_TCPC_NOTIFIER_LATE_SYNC` guards the function's entire body;
the symbol therefore returns zero without reading the argument or scheduling
work. This define is active in `drivers/misc/mediatek/typec/tcpc/inc/tcpci_config.h`
line 103.

The captured factory config enables `CONFIG_LTO`, `CONFIG_THINLTO`,
`CONFIG_LTO_CLANG`, and `CONFIG_CFI_CLANG` in
`stock-config-exact-autoconf-20261205.h` lines 328–335. The factory KALLSYMS
symbol is `tcpc_schedule_init_work` at `0xffffff8008bb34cc`; bounded raw
disassembly at Image offset `0xb334cc` is only `mov w0, wzr; ret`. The function
has no observable effect under this config.

In the complete factory probe body there is no direct `bl` to
`0xffffff8008bb34cc`. The only `blr` in the body is at `0xffffff8008badcf0`,
well before device registration and initialization; the later success path
contains no indirect call corresponding to the source line. The one nearby
direct call at `0xffffff8008bae9b4` targets `tcpc_device_unregister`
(`0xffffff8008bb37e4`), in an error path, not the schedule helper.

**Conclusion:** source and factory behavior agree for this operation: the
schedule helper is a no-op in the selected config. The likely explanation for
the absent call instruction is ThinLTO inlining/dead-call elimination. The
semantic no-op is established by the guard and factory helper body; attributing
the precise call-elimination decision to ThinLTO is an inference, since no
matching factory build IR/object or compiler optimization record is available.
Do not treat the missing `bl` as a source mismatch.

## Probe comparison status

### TCPC descriptor registration and flag writes

Factory `tcpc_device_register` is called at `0xffffff8008bae4e8`, following
the descriptor string duplication (`strlen`, zero allocation, `strlcpy`). The
argument setup immediately before the call is:

| Register | Value at call | Active source correspondence |
|---|---|---|
| `x0` | device (`x20`) | `dev` passed to `tcpc_device_register()` |
| `x1` | descriptor (`x22`) | `desc` |
| `x2` | address of MT6360 TCPC ops | `&mt6360_tcpc_ops` |
| `x3` | chip private data (`x19`) | `chip` |

This matches active `mt6360_tcpcdev_init()` line 2442. The returned pointer is
stored at `chip+0x50`; null and error-pointer checks follow. Factory then
writes a 32-bit value at `tcpc+0x2064`, beginning with `0x9`, and ORs the
following flag masks in source order: `0x1`, `0x80`, `0x40`, `0x100`, `0x200`,
`0x400` (instructions `0x8bae538..0x8bae5c0`). Active lines 2451–2474 compose
the same flags: LPM watchdog + CRC discard; optional CRC discard; PD Rev 3.0;
disable legacy; watchdog; water detection; cable type detection. The header
values are bits 3, 0, 7, 6, 8, 9 and 10 respectively; final mask is `0x7c9`.
`CONFIG_USB_PD_REV30` and CRC retry are enabled in `tcpci_config.h`; the
factory's PD-version log branch checks bit 7 and selects its Rev30/Rev20
string accordingly.

This is direct evidence of operation/order/value parity for the flag setup.
The field offset `+0x2064` is an Image observation; matching the reconstructed
`struct tcpc_device` binary layout still requires a compiler record-layout or
other independent structure-size/offset check.

### Software reset and initial alert clearing

The probe's inlined software-reset sequence is visible at
`0xffffff8008bae5cc..0xffffff8008bae648`:

- obtains the TCPC private data and takes the chip I/O semaphore;
- calls factory `rt_regmap_block_write` (`0xffffff8008b9cc04`) with register
  `0xa0`, length 1, data byte 1;
- on negative RT Regmap status, logs the `mt6360_reg_write` error, then
  releases the semaphore; the sequence continues to cache reload and
  `usleep_range(1000, 2000)`;
- reloads the chip's RT Regmap cache (`0xffffff8008b9cef0`) before sleeping.

This apparently surprising continuation matches active wrappers: source
`mt6360_reg_write()` lines 394–407 logs a negative low-level status but always
returns 0. Therefore `mt6360_i2c_write8()` returns 0 even after a logged
hardware write failure; the later negative check in
`mt6360_software_reset()` cannot trigger with this implementation. Factory's
branch/log followed by `up`, cache reload and delay agrees with that behavior.
This documents the existing source semantics; it is not a recommendation to
change error handling.

Next, factory instructions implement `mt6360_mask_clear_alert()` (active lines
784–793) in source order:

| Factory site | Operation | Active source |
|---|---|---|
| `0x8bae698` | block write `0x91`, length 5, vendor mask-all bytes | line 787 |
| `0x8bae6f8` | block write `0x96`, length 5, vendor clear-all bytes | line 789 |
| `0x8bae758` | 16-bit write `0x12 = 0` | line 791 |
| `0x8bae7bc` | 16-bit write `0x10 = 0xffff` | line 792 |

The code logs a low-level negative RT Regmap result and continues after each
write. That matches the active low-level write wrappers, which log and return
zero; callers in `mt6360_mask_clear_alert()` ignore the block-write results.
After this sequence the factory proceeds to alert-IRQ GPIO setup. The PMU
water-detect IRQ descriptor table is empty under the resolved stock config
because `CONFIG_MTK_TYPEC_WATER_DETECT` is unset, consistent with no
`devm_request_threaded_irq` call in the factory probe.

### Alert GPIO, worker and IRQ registration

The remaining normal `mt6360_init_alert()` path (source lines 989–1045) is
present in factory instructions, with Linux GPIO compatibility wrappers
lowered to descriptor APIs:

1. `strlen(desc->name)`; allocate `len + 5` bytes with `devm_kmalloc`;
   `snprintf(name, 0x1000 /* PAGE_SIZE */, "%s-IRQ", desc->name)`. Factory
   checks allocation and negative formatting results.
2. Log name/GPIO, call `devm_gpio_request(dev, irq_gpio, name)`, then
   `gpio_direction_input(irq_gpio)`. Factory resolves the latter to
   `gpio_to_desc` + `gpiod_direction_input`, checking negative returns.
3. Convert with `gpio_to_desc` + `gpiod_to_irq`, store the IRQ, and reject
   non-positive values, matching the source's `chip->irq <= 0` check.
4. `kthread_init_worker(&chip->irq_worker)`; `kthread_run()` lowers to
   `kthread_create_on_node(kthread_worker_fn, &irq_worker, -1, "%s", name)`
   followed by `wake_up_process`. The `IS_ERR` failure path logs and returns
   `-EINVAL`. On success, the worker task is stored and passed to
   `sched_setscheduler(task, SCHED_FIFO=1, &param)`; source initializes
   `param.sched_priority = MAX_RT_PRIO - 1` (99).
5. Factory calls `request_threaded_irq` with the GPIO IRQ, the MT6360 interrupt
   handler, null thread handler, flags `0x10002` (`IRQF_TRIGGER_FALLING |
   IRQF_NO_THREAD`), allocated name, and chip dev_id. This is the expansion of
   source `request_irq()` at line 1037. A negative result logs and routes to
   `-EINVAL`; success calls `irq_set_irq_wake(irq, 1)`, matching
   `enable_irq_wake()` at line 1044.

The inspected factory success/error branches correspond to source checks for
allocation, `snprintf`, GPIO request/direction, non-positive GPIO IRQ,
kthread error pointer, and IRQ request failure. This closes the high-level
`mt6360_init_alert` normal path and its local error returns at
operation/argument level; exact structure-layout and instruction/compiler
parity remain open.

At the caller level, failure from alert initialization reaches common cleanup:
factory calls `tcpc_device_unregister` at `0xffffff8008bae9b4`, then
`rt_regmap_device_unregister` at `0xffffff8008bae948`, before returning the
saved error through the probe epilogue. This matches source labels
`err_sw_reset`/`err_tcpc_reg` at lines 2645–2650. A separate complete audit of
all earlier acquisition failures and reverse-order unwind remains necessary.

The following active source order is identified at lines 2613–2643:
TCPC device registration; cable-detect init; software reset; alert
initialization; no-op schedule helper; success log/return. The cable-detect
initializer at lines 2222–2247 returns its initial `ret = 0` when
`CONFIG_CABLE_TYPE_DETECTION` is disabled; the option is explicitly commented
out at `inc/tcpci_config.h:427`. The factory probe has no call to a CTD helper
and no separate cable-detect routine in its direct-call target census, which
is consistent with that selected no-op. Water detection is also gated by
`CONFIG_MTK_TYPEC_WATER_DETECT`, which is not selected in the resolved stock
config; the `CONFIG_WATER_DETECTION` branches and subsequent
`mt6360_water_calibration()` call are therefore excluded for the target
configuration. Error labels unregister TCPC on reset or alert failure and
deinitialize RT Regmap on the common registration error path.

The full probe's control flow and callsites have not yet been exhaustively
matched to all source operations, arguments, structure offsets, and error
edges. This is a partial checkpoint, not closure of MT6360 probe parity or the
boot audit. Continue by mapping remaining descriptor-parsing and register-field
behavior against active `mt6360_tcpcdev_init()`, then compare all early
acquisition errors and unwind paths, structure offsets, and pointer ownership.
A first direct-call target census is saved in
`mt6360-i2c-probe-direct-call-targets-20261210.txt`; it resolves 44 unique
`bl` targets including TCPC and RT Regmap lifecycle functions, GPIO/IRQ setup,
and the OF property helpers. Keep generated source/object parity open until a
matching compiler build is available.

### Newly found probe/source mismatch: U3 pinctrl setup

The bounded factory `mt6360_i2c_probe` body performs platform-specific U3 pinctrl acquisition that is absent from the current reconstructed `tcpc_mt6360.c` source. At `0xffffff8008badfe4`, the probe calls `devm_pinctrl_get(dev)`, checks the returned pointer/error, then calls `pinctrl_lookup_state()` for the exact strings `state_u3_pos`, `state_u3_neg`, `state_u3_en`, and `state_u3_dis` at `0xffffff8008bae020`, `...e044`, `...e068`, and `...e08c`. The four returned states are written to global `pinctrl_u3` (`0xffffff800a462f20`) at offsets `+0x8`, `+0x10`, `+0x18`, and `+0x20`. A bounded trace of the failure blocks corrects the preliminary interpretation: null/ERR_PTR from `devm_pinctrl_get()` is logged and bypasses state lookup; null/ERR_PTR from an individual `pinctrl_lookup_state()` is logged and continues to the next lookup. None of these failures aborts the probe; control continues into `of_irq_count()` / resource-table parsing. The resource parsing matches the tail of active `mt6360_parse_dt()`.

The factory helper symbols immediately preceding the probe are `select_pins_u3_pos_gpio` (`0xffffff8008bad888`), `select_pins_u3_neg_gpio` (`0xffffff8008bad914`), `select_pins_u3_en_gpio` (`0xffffff8008bad9a0`), `select_pins_u3_dis_gpio` (`0xffffff8008bada2c`), and `mt_u3_pinctrl_set` (`0xffffff8008badab8`). The latter uses `pinctrl_u3` and the four saved state slots, confirming this is an operational U3 pin-control path rather than incidental generic driver behavior. Their factory disassembly is preserved in `mt-u3-pinctrl-related-factory-disassembly-20261210.s`.

The matching live/reference DTS binds these four states to the MT6360 TCPC node (`vendor-live.dts:8976`): `u3_pos` drives pinmux `0x1d00` high, `u3_neg` drives `0x1d00` low, `u3_en` drives `0x1c00` high, and `u3_dis` drives `0x1c00` low (DTS lines 1911–1946). `tcpc_mt6360.c` currently has no pinctrl setup, so this is an explicit reconstruction gap. The exact setter behavior and CC-change callsites are now mapped below; remaining reconstruction work is exact source provenance, struct-layout parity, and full probe acquisition/unwind comparison. This gap is especially relevant to USB behavior but does not by itself establish the cause of the ACM/watchdog outcome.

Evidence checkpoint: factory probe listing, direct-call target map, U3 helper listing, symbol lookup files, and DTS paths listed above. Full probe error-edge and structure-offset comparison remains unfinished; overall static boot audit is open.

### U3 pinctrl is also a Type-C state-machine dependency

A whole-Image AArch64 immediate-`BL` scan found three direct calls to
`mt_u3_pinctrl_set` from factory `tcpc_typec_handle_cc_change` (body
`0xffffff8008bb4570..0xffffff8008bb51c8`, size `0xc58`):

| Call VA | Arguments (`w0`, `w1`) | Caller branch/evidence |
|---|---:|---|
| `0xffffff8008bb463c` | `(1, 0)` | the disassembly has an `x19==0` defensive branch and a common no-attach branch when both CC values are `TYPEC_CC_DRP_TOGGLING` (15) or both are `TYPEC_CC_VOLT_OPEN` (0); setter selects `state_u3_dis` |
| `0xffffff8008bb46d0` | `(1, 1)` | after detecting a non-open/nonzero CC combination; setter selects `state_u3_en` |
| `0xffffff8008bb46fc` | `(0, 0)` | when cached CC1 is nonzero and CC2 is zero; setter selects `state_u3_neg` |

A neighboring conditional call at `0xffffff8008bb46ec` is a branch target to
`0xffffff8008bb46fc` with arguments `(0,1)`; that selects `state_u3_pos` when
CC1 is zero and CC2 is nonzero. Thus factory Type-C CC-change handling
disables the U3 path when both values are DRP_TOGGLING (15) or both are VOLT_OPEN (0), and enables it for the other observed CC combinations,
and sets the polarity state for the one-sided CC result. The cache bytes read
by the factory are at `tcpc+0x2047` and `tcpc+0x2048`; their correspondence to
`typec_remote_cc[0/1]` is consistent with the C handler/macros but exact field
layout parity still needs an independent struct-offset check.

The setter's first argument selects a pair of state slots: `1` addresses the
enable/disable pair, `0` the positive/negative pair; its second argument
selects the second state in each pair. The state pointers are loaded from
`pinctrl_u3 + 0x20` (dis), `+0x18` (en), `+0x10` (neg), and `+0x8` (pos).
The function checks the global pinctrl/state pointers for null or ERR_PTR,
calls `pinctrl_select_state`, logs failures, and returns zero on every shown
path (selection failures do not propagate to Type-C CC-change handling).

This confirms the omission is broader than probe-time state acquisition:
active `tcpci_typec.c` around `tcpc_typec_handle_cc_change()` lacks the factory
U3 selection calls, and current `tcpc_mt6360.c` lacks the corresponding global
pinctrl setup. This is a confirmed behavior/source gap against the factory
Image. The exact modified source provenance and whether surrounding layouts or
configuration gates differ remain unresolved; do not treat Xiaomi source as
proof for this device. The saved bounded disassemblies are
`tcpc-typec-handle-cc-change-u3-calls-factory-disassembly-20261210.s` and
`mt-u3-pinctrl-set-factory-disassembly-20261210.s` (SHA-256 values recorded in
the shutdown/session notes).

The direct-call scan found no immediate `BL` references to the four small
`select_pins_u3_*_gpio` helpers; this does not exclude indirect/function-pointer
callers. Do not confuse raw Image occurrences of those code addresses at
`0x1202400+` with code references: that range is the embedded KALLSYMS address
table. The CC-change function's three direct setter calls are observed code
references.

In active source, `tcpci_alert_cc_changed()` in `tcpci_alert.c:24–27` forwards
the CC alert to `tcpc_typec_handle_cc_change()`. The reconstructed handler in
`tcpci_typec.c:2018+` calls `tcpci_get_cc()` and then goes through low-power,
debounce/attach/detach processing, but has no factory U3 setter calls. This
anchors the missing pin state transitions to the normal TCPC CC-alert path;
whether a particular historical USB/ACM attempt reached that event is not
established by this static evidence.

### U3 source reconstruction candidate added

Added the factory-observed U3 state holder and devm pinctrl acquisition to the active reconstructed MT6360 source, preserving the factory nonfatal get/lookup failures and order before OF IRQ counting. Added `mt_u3_pinctrl_set()` with the four observed mode/value-to-state mappings and the factory's non-propagating selection-error behavior. Added the factory CC-change transitions immediately after successful `tcpci_get_cc()` in `tcpc_typec_handle_cc_change()`, guarded by `CONFIG_TCPC_MT6360` (enabled in the captured stock config), plus the cross-object prototype.

This is source-level reconstruction from bounded factory instructions and DTS, not proven generated parity. No build or test was run. The code has not been booted/flashed. The four factory-named `select_pins_u3_*_gpio()` helpers are now represented as separate source functions: each selects its matching state, logs the return code, returns 0 on success and -1 on missing pinctrl/state or selection error. No direct BL caller was found; indirect/data references remain unresolved. Independent C structure-offset parity for the CC bytes/global object, complete MT6360 probe acquisitions/error-unwinds, and overall loading audit remain open. Current source SHA-256 values:

- `tcpc_mt6360.c`: `a0b93a5d1a2f84cb19ff293d9af044a6ca5a520b2f8370155d300dcaa61e4fcf`
- `tcpci_typec.c`: `491c22ac029b10638f67ef2b15bdd9ececd0037e0f3836d2384d22281274dbb0`
- `inc/tcpci_typec.h`: `91ce21bbe5eb3df987f791e1746d389512cd97cdc418783b635800916c78a582`

## 2026-12-11 continuation: revision check, DT resources, and probe unwind

Rechecked the probe prefix and current source against the saved complete instruction range. The factory I2C functionality mask `0x0c180000` equals `I2C_FUNC_SMBUS_I2C_BLOCK | I2C_FUNC_SMBUS_BYTE_DATA` in this tree: `I2C_BLOCK` is `0x0c000000` and `BYTE_DATA` is `0x00180000`. Both factory and active code only log the capability result and continue into chip-ID reads. Factory reads two bytes at VID/PID/DID registers `0x00/0x02/0x04`, rejects VID other than `0x29cf` and PID other than `0x6360`, propagates negative reads, and returns DID without validating its value. This matches the active `mt6360_check_revision()` and register/ID constants.

For the captured stock configuration, `CONFIG_RT_REGMAP=y` and `CONFIG_MTK_TYPEC_WATER_DETECT` is unset. The standard GPIO path is selected because `CONFIG_MTK_GPIO` and `CONFIG_MTK_GPIOLIB_STAND` are not defined in the captured exact autoconf header. Thus the active `of_get_named_gpio()` call is expected to lower to factory `of_get_named_gpio_flags()` with a null flags pointer. The PCB/water-detection GPIO, wake source, SBU polling and cable-type conditional paths are not part of this stock probe. The factory node lookup (`type_c_port0`, falling back to the device's existing OF node), interrupt GPIO parse, nonfatal U3 state lookups, `of_irq_count()`, allocation of `count * sizeof(struct resource)`, and `of_irq_to_resource_table()` correspond to active `mt6360_parse_dt()` in order. A zero IRQ count returns successful parse with an empty resource table; GPIO parse, resource allocation, and property errors return through the probe's pre-registration failure path.

The probe's current source-level failure graph also matches the observed factory cleanup structure: chip/pdata allocation and DT parsing fail before device registration; RT Regmap init failure returns before TCPC registration; TCPC registration failure deinitializes RT Regmap; reset or alert-init failure first unregisters the TCPC object and then deinitializes RT Regmap; success returns zero. The DT parser returns `-EINVAL` at the probe boundary on any negative parser status, matching the factory's collapsed parser error. The factory U3 pinctrl get/lookup error path remains nonfatal and continues into IRQ resource parsing, as documented above. This closes the missing high-level acquisition/unwind comparison for the selected stock configuration at control-flow level.

### 2026-12-11 correction: U3 source candidate and CC layout follow-up

The earlier paragraphs in this report that call the U3 probe setup and
`tcpc_typec_handle_cc_change()` calls a current-source omission are historical
checkpoints and are superseded by the source reconstruction candidate described
below. The active reconstruction now includes the pinctrl acquisition/state
lookups, setter, and CC-change transitions. This remains a source candidate
based on factory instructions, not compiled parity or runtime confirmation.

The factory handler reads the cached CC bytes at `tcpc+0x2047` and `+0x2048`.
Those offsets now agree with `typec_remote_cc[0/1]` in the candidate declaration
under DWARF from the available comparison-tree vmlinux: byte offset `0x2047`,
size 2. That vmlinux is Xiaomi comparison output, not a factory build, so this
corroborates candidate layout only. Original BL8000 source provenance, exact
compiler parity, and whether the CC event occurred during attempt #103 remain
open. See `tcpc-remote-cc-layout-dwarf-crosscheck-20261211.md` and the current
continuation state in `RESUME-20261211.md`.

Remaining limits for this unit are independent compiler-derived layout checks for `mt6360_chip` and `tcpc_device` fields touched at factory offsets, exact generated-code/compiler parity, and any indirect references to the four U3 GPIO-named wrappers. Do not treat this unit-level progress as completion of the full static loading audit; no build, test, or device/flash operation was run.

### Factory-observed MT6360 object offsets

The probe disassembly also yields useful field anchors for the source recovery:
`devm_kzalloc` receives `0x170` bytes for the chip object; factory code loads
its client pointer at `+0x00`, device pointer at `+0x08`, RT Regmap pointer at
`+0x10`, TCPC descriptor pointer at `+0x48`, TCPC device pointer at `+0x50`,
IRQ GPIO at `+0x160`, IRQ number at `+0x164`, and chip/DID value at `+0x168`.
The current `struct mt6360_chip` declaration, with `CONFIG_RT_REGMAP=y` and
the optional water/cable fields excluded by the stock profile, has the same
member ordering and terminal scalar fields. This is a direct Image offset map
and a source-order consistency check; the existing build artifacts have no
DWARF/BTF type data, so it is not an independent compiler record-layout proof.
The `tcpc_device` field at observed `+0x2064` likewise remains an Image offset
whose C layout still needs independent validation.
