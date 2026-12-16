# MTK USB extcon role worker — bounded Image/source review

Date: 2026-12-03  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Instruction listing: `extcon-update-role.s`, SHA-256 `f3262e30f02f03a273d288fc46b67ce3f4508491ffc19907c647645d81ba98d`  
Compared C candidate: `sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/extcon/extcon-mtk-usb.c`, SHA-256 `3cd6a4aad6634645bfd36a9437685525ea035aa80cc04d09ec3fe3a1669c8fe5` (after VBUS and power-supply notifier corrections)

## Image observations

The static callback body occupies Image offsets `0x00b2722c..0x00b27354` (last instruction at `0x00b27350`). Its AArch64 callback argument is `x0 = &work_struct`. The callback recovers the `usb_role_info` base at `work-8`; the first qword there is the `mtk_extcon_info *`, and the desired role is at `role_info+0x90`. The observed `mtk_extcon_info` fields used by this routine are `dev +0`, `edev +8`, `role_sw +0x10`, and `c_role +0x18`.

The Image loads current role from `extcon+0x18`, desired role from `role_info+0x90`, and logs both. It implements the six state transitions in the candidate source:

- NONE→DEVICE: `extcon_set_state_sync(edev, EXTCON_USB, true)`.
- NONE→HOST: `extcon_set_state_sync(edev, EXTCON_USB_HOST, true)`.
- DEVICE→NONE and HOST→NONE: clear the corresponding cable state.
- DEVICE→HOST and HOST→DEVICE: clear the old cable, then set the new cable.

When `role_sw` (`extcon+0x10`) is non-null, the Image calls `usb_role_switch_set_role`: desired role 1 maps to USB device role 2, desired role 0 maps to host role 1, and all other values map to `USB_ROLE_NONE` 0. It then stores the desired role at `extcon+0x18`, logs completion, and frees the `usb_role_info` allocation. These offsets, predicates, calls, and state-store order agree with `mtk_usb_extcon_update_role()` in the compared C candidate.

## Confirmed discrepancy


At the first review pass, the compared C assigned `global_role = new_dr` immediately after reading `new_dr`. The complete saved Image body has no store to a global: its only non-stack store is `str w20,[x22,#0x18]` at Image offset `0x00b272c0`, which updates `extcon->c_role`. The unsupported global bookkeeping and its guards have since been removed from the active reconstruction; see the later notifier/role-state correction below. The exact Image body remains the evidence for the decision.

## Corrected raw-offset to VMA mapping and `set_vbus` target

The two calls to raw Image offset `0x00b27b7c` in the probe and notifier listings
were previously treated as VMA `0xffffff8008bd7b7c`. That arithmetic was wrong:
the Image base is `0xffffff8008080000`, so the correct VMA is
`0xffffff8008ba7b7c`. The exact Image KALLSYMS entry at that VMA names
`mtk_usb_extcon_set_vbus`; the next symbol is the notifier-local
`mtk_usb_extcon_detect_cable` at `0xffffff8008ba7c20`. Thus the call target is a
real function start, not the middle of `ccu_open`, and the earlier boundary
anomaly is resolved. The exact 0xa4-byte function listing is
`extcon-set-vbus-stock-disassembly-20261203.s` (SHA-256
`fad0b24483328cab341c6419529a54fd0c387ed3b194c8357e74a9f0215fa2e2`).

Both call sites pass the boolean as `w0` (`mov w0,#1` in probe; `cset w0,ne`
in the notifier) and do not set `x1`, establishing Image ABI
`mtk_usb_extcon_set_vbus(bool is_on)`. Its body reads/writes global
`primary_charger` at `0xffffff800a462d90`, lazily calls
`get_charger_by_name("primary_chg")`, and logs/returns through the epilogue if
no charger is obtained. For `is_on != 0`, it calls
`charger_dev_enable_otg(primary_charger, true)`, then
`charger_dev_set_boost_current_limit(primary_charger, 0x1e8480)` (2,000,000 in
the API's current-limit units), then `mobile_source_handler(1)`. For off, it
calls `charger_dev_enable_otg(primary_charger, false)` then
`mobile_source_handler(0)`. The additional handler is Image symbol
`mobile_source_handler` at `0xffffff8008d078d4`; its bounded listing is
`mobile-source-handler-stock-disassembly-20261203.s` (SHA-256
`75f76178bba90c3ae15c1d2814753617af604827770b8506a9b2d0bd1e51f4a5`). It
reads `kpd_input_dev` at `0xffffff800a615e20` and, if non-null, emits an
`EV_KEY` (`type=1`) press/release pair through `input_event` followed by
`input_sync`: keycode 148 for `is_on`, 149 for off. The Image call setup proves
the event arguments; the higher-level meaning of these two keycodes is left
unassigned. `mobile_source_handler` has no explicit status assignment on its
normal event path, so the caller's post-call `w0` must not be interpreted as a
reliable handler return value. These conclusions are from exact Image
instructions and KALLSYMS, not runtime observation.

An aligned whole-Image AArch64 `BL` scan finds exactly four direct callers of
`mobile_source_handler`: `mtk_usb_extcon_probe` at file offset `0xb276f0`
passes 0; `mtk_usb_extcon_shutdown` at `0xb27b74` passes 0;
`mtk_usb_extcon_set_vbus` at `0xb27c10` passes the selected on/off value; and
`mtk_usb_extcon_detect_cable` at `0xb27d38` passes 0. The three explicit zero
arguments occur on cleanup/disable paths. Indirect references, if any, are not
covered by a direct-BL census.

## Cable-detection worker

The exact Image function `mtk_usb_extcon_detect_cable` spans
`0xffffff8008ba7c20..0xffffff8008ba7dd8`; listing SHA-256
`059c2fd9a4e6694cc5cdbd3c2ce97702cae13f6eb7882f1383d62227d01266f0`.
Its callback argument is `work_struct *` in `x0`; the enclosing extcon pointer
is recovered as `work-0xa0`. The candidate source also uses a delayed-work
container, but the Image's observed ID GPIO descriptor load is at
`extcon+0x38` (instruction `ldur x0,[work,#-0x68]`) and its workqueue is at
`extcon+0x20`; reconcile these fields against the complete factory probe/object
layout before relying on the donor header.

If the GPIO descriptor exists, the worker calls
`gpiod_get_value_cansleep`; a zero result takes the host path: it calls the
Image `set_vbus(true)`, allocates a 0x98-byte role-work object, stores extcon
at `+0`, initializes delayed-work timer at object `+0x38`, stores desired role
`0` at `+0x90`, and calls `queue_delayed_work_on(8, extcon->workqueue,
object+8, 0)`. Missing GPIO or a nonzero GPIO result takes the no-role path:
it lazily obtains `primary_charger` if needed; if a charger is available, it
disables OTG and emits `mobile_source_handler(0)`, then queues the same work
object with desired role `2` (NONE). If charger lookup fails, the Image logs
and skips those two calls but still queues NONE. Thus zero ID means HOST/OTG-on,
while high or absent ID means NONE/OTG-off when a charger is available.
Allocation failure returns without queueing; GPIO helper errors are treated as
nonzero by the observed branch.

The Image probe has a separate first-ID sample: it reads the same descriptor
from `extcon+0x38` at offset `0xb2779c`, calls `gpiod_get_value_cansleep` at
`0xb277a4`, and when the result is zero calls `set_vbus(true)` at `0xb277cc`,
then allocates/initializes the same role-work shape with desired HOST role 0
and queues it on CPU 8 with zero delay. A nonzero sample skips this initial
HOST/VBUS-on queue in the observed CFG. This is static probe flow; it does not
show whether the sampled GPIO was present or low on #103.

The compared candidate has the same high-level ID polarity and desired roles,
but the initial candidate version used a different VBUS helper ABI and placed
`id_gpiod` at `+0x30`. Both statements are superseded by later active-tree
corrections: selected `ADAPT_CHARGER_V1` now supplies the Image-shaped
one-argument helper, and the corrected header places `id_gpiod` at `+0x38`.
The current candidate allocates the same 0x98-byte role object, initializes
its delayed-work timer at `+0x38`, stores the desired role at `+0x90`, and
queues on CPU 8. This closes the bounded worker's observed field/API/queue
operations at source level; helper internals outside the reviewed body,
probe/init lifecycle, compiler parity and execution during #103 remain open.

This does not match the active candidate's API/body in
`drivers/misc/mediatek/extcon/extcon-mtk-usb.c`: its helper takes
`(struct mtk_extcon_info *, bool)`, accesses per-instance VBUS/regulator state
or delegates to `mtk_usb_extcon_set_vbus_v1`, and the V1 path has extra
power-supply/product-selection and different charger-name/current-limit
branches. That warning described the candidate at the first review pass; the
target V1 charger body and one-argument helper ABI have since been restored as
documented in the later VBUS ABI correction. The four direct Image callers are
now represented by the target adapter callsites. This static closure says
nothing about whether those callbacks ran in attempt #103.

The active reconstruction now has a first-pass KPD subtree at
`sources/linux-4.19.191-stock-reconstruction/drivers/input/keyboard/mediatek/`:
it defines `kpd_input_dev`, restores PROG1/2 capability bits, and now includes
an Image-shaped `mobile_source_handler(int)` implementation in `kpd.c`. The
handler uses low bit of `w0`, emits a KEY_PROG1/KEY_PROG2 press-release pair,
then EV_SYN/SYN_REPORT, and returns without events when `kpd_input_dev` is
NULL. This implements the bounded handler body. The four direct Image
`set_vbus` callsites now route through the selected target helper, which calls
this handler after successful charger operations; the callsite mapping is
static and does not prove runtime execution during #103.
The selected donor HAL scaffold is
MT6853 because captured factory config has `MTK_PLATFORM="mt6853"` despite
`MACH_MT6877=y`; this KPD addition does not certify Xiaomi source as target
source. The cross-driver handler, key-capability prerequisite, and target VBUS
helper/caller integration are now represented in source. Remaining extcon
probe/init registration and complete notifier parity, plus runtime attribution,
remain open. A duplicate
`kp_irqnr`/`kpd_input_dev` definition
in the imported KPD file was also removed during this pass; no build was run.
REA Ghidra completed whole-Image analysis (748 seconds),
but the CLI rejected its first pseudocode selector because the VMA was encoded
as an out-of-range JSON integer. The corrected REA pseudocode request by symbol
and a later `procedure_info` request each hit the MCP client's 450-second
deadline. This report's ABI and behavior claims use exact KALLSYMS and saved
instruction listings, not Ghidra pseudocode/metadata.

## KPD input-key capability closure (static path)

Factory KALLSYMS resolves `kpd_init_keymap` at
`0xffffff8008d08d30..0xffffff8008d08d70`, `kpd_keymap` at
`0xffffff800a615f9c`, and `kpd_input_dev` at `0xffffff800a615e20`. The bounded
listing `kpd-init-keymap-stock-disassembly-20261203.s` (SHA-256
`d7fbf9b823354cb2efd1edb89e5bef9b09138d0122b2f9b9b10633055501f258`) shows
that `kpd_init_keymap(dst)` copies 0x120 bytes (72 u32 Linux keycodes) from
the factory's `kpd_dts_data.kpd_hw_init_map` storage into the destination
array. In the probe, the loop over those 72 entries sets `input_dev->keybit`
for each nonzero keycode; it also adds the software power/reset keys when
configured, and has a conditional single `KPD_KEY_MAP` bit. Independently,
the exact probe instructions at `0xffffff8008d08018..0xffffff8008d08034`
unconditionally OR `0x100000` and `0x200000` into the qword at
`input_dev+0x40`. In the Linux 4.19 `struct input_dev`, `keybit` begins at
`+0x30`; `+0x40` is its third 64-bit word for codes 128–191. These two masks
therefore set codes 148 and 149, which the matching UAPI names `KEY_PROG1`
and `KEY_PROG2`. This is independent of the DT keymap and is the exact gate
that allows `mobile_source_handler`'s press/release events through
`input_event()`.

This is a confirmed source gap in donor `drivers/input/keyboard/mediatek/kpd.c`:
that candidate sets bits from the DT map, power/reset, one optional
`KPD_KEY_MAP`, and optional `KEY_RESTART`, but contains no `KEY_PROG1/2`
capability setup. The two unconditional Image bits cannot be explained by its
one conditional macro. Add the two explicit capability bits when restoring
the factory KPD probe; do not depend on inferred DT map contents.

The donor MT6877 `hal_kpd.c` matches both map helpers at the reviewed
semantic boundary. Both have `void` return ABI and destination pointer in
`x0`. `kpd_init_keymap` conditionally sets state slot 4 to
`0xffff` when extended-key mode is enabled, then copies 72 u32 DT map entries;
the Image emits this as one conditional halfword store followed by a 72-item
copy loop. `kpd_init_keymap_state` copies five u16 entries from the Image
global `kpd_keymap_state` (`0xffffff8009ea24a8`) and emits the five-value log
only when `kpd_klog_en` (`0xffffff800a615e28`) is nonzero, matching the donor
function. Its bounded Image listing is
`kpd-init-keymap-state-stock-disassembly-20261203.s` (SHA-256
`0a79afd60f595b9171b4fd1c4d1ceaea83517d859a874144014439639e40adca`). The
same helper source is also present under MT6893, so this match corroborates
the implementation shape but does not identify the silicon target by itself.

The exact Image `kpd_get_dts_info` body (`0xffffff8008d07acc..0xffffff8008d07cf4`)
further corroborates the donor parser. ABI is `void(device_node *)` with node
in `x0`. It calls the one-cell u32 reader for debounce, SW/HW power key, SW/HW
reset key, extended-type flag, HW download keys 1–3, recovery/factory keys,
HW-map count and boot mode. The global data record begins at
`0xffffff800a615e2c`; its layout agrees with donor `struct keypad_dts_data`:
scalar fields at `+0x00..+0x18`, 72-entry u32 map at `+0x1c..+0x13b`, and
remaining keys/boot mode at `+0x13c..+0x150`. It then calls the u32-array
reader with count from record `+0x18` and destination `+0x1c`; on a negative
return it zeroes exactly 0x120 bytes of map storage. The bounded listing is
`kpd-get-dts-info-stock-disassembly-20261203.s` (SHA-256
`a29115847e9f5014af088a2732de7b091763c2ab1bab6db508719037410e2b70`). The
retained #103 package DTB's KPD node omits these optional properties, but that
package artifact is not the exact flashed image and not the proven LK-final
FDT, as qualified below.

The built-in initcall descriptor order places `kpd_pdrv_init` at level 6
(`0x01cb94e0`) before `mtk_usb_extcon_init` at level 7 (`0x01cb9e40`). This
proves registration order only. It does not prove that a matching KPD device
was present or that its probe succeeded before extcon invoked
`mobile_source_handler`.

The saved stock `hardware/input-devices.txt` lists `mtk-kpd` capabilities
including F1, VOLUME DOWN/UP, POWER, PROG1 and PROG2. The saved `vendor-live.dts`
KPD node shows only volume codes in its visible `kpd-hw-init-map`, plus POWER,
but that is no longer a contradiction: the Image itself sets PROG1/2
capabilities outside the map. The stock runtime capture corroborates that the
probe registered an input device with both codes. This proves the static event
acceptance policy and supports it on that captured factory boot; it does not
establish KPD probe success on #103. The exact #103 final FDT and flashed
image's KPD config remain unverified. Donor `KPD_KEY_MAP` is still only
conditionally referenced and undefined in the available donor trees, but it
does not account for or replace the two required Image bits.

Additional #103 snapshot evidence narrows the runtime question: the retained
post-run rebuild's packaged `dtb-usb2-only.fdt` contains `/kp@10010000` with
`compatible = "mediatek,kp"`, reg/IRQ/clock/boot_mode and phandle, but no
`status`, keymap, power-key or reset-key properties. Its retained `.config`
has `# CONFIG_INPUT is not set`, so this rebuilt kernel does not compile the
input core or MTK KPD consumer. The package DTB SHA-256 is
`356fddc0fad696845234905d74e5858b247eb1209282598f56b19d2b7f463272`.
However, the saved post-run rebuild boot image SHA (`03407382…`) differs from
the hash recorded for the image actually flashed in #103 (`ec21899a…`). The
DTB and config are therefore strong evidence about the retained rebuild, not
cryptographic proof of the exact flashed image or LK-final handoff tree. They
do establish that adding the stock KPD/extcon synthetic-key side effect to a
future factory-faithful source cannot be inferred from #103's ACM success.

KPD is therefore closed for static map parsing, the unconditional PROG1/2
capability bits, and initcall registration order. #103 runtime presence,
final-FDT identity and exact flashed-image config remain open. The active
reconstruction still lacks the MTK KPD driver/global and extcon handler
source. No source integration or build was made.

## Whole probe / F1 follow-up (2026-12-03)

The complete bounded `kpd_pdrv_probe` comparison is now in
`kpd-probe-source-recovery-review-20261203.md`. Besides the already recorded
unconditional PROG1/2 keybits, the factory Image calls
`hct_customkey_f1_init()` (`0xffffff8008d086bc..0xffffff8008d08944`) and then
unconditionally sets KEY_F1 (code 59) at probe `0xffffff8008d08104..0x...810c`.
No implementation of that HCT helper was found in the active tree or either
candidate donor tree. Its exact Image listing is
`hct-customkey-f1-init-stock-disassembly-20261203.s` (SHA-256
`4c6c857b87f5b2c1b8200699fb231e6b63a49826256327df3b3f7bffb3360e7b`). Thus
the donor probe is structurally useful but incomplete for factory capabilities
and the HCT F1 path. The probe's captured factory config has
`KPD_PWRKEY_USE_PMIC=y`, `MTK_PMIC_NEW_ARCH=y`, `MTK_MRDUMP_KEY=n`, and
`MTK_ENG_BUILD=n`; exact call/order/error correspondence is in the new review.
The helper's full semantic recovery and KPD IRQ/tasklet/sysfs/PM parity remain
open; static only, no source integration/build/device/flash.

## Notifier reader-path follow-up

The exact Image range `0x00b27dd8..0x00b283a8` is saved in
`extcon-notifiers-stock-disassembly-20261203.s` (SHA-256
`be8c02131e674d55b856da6a405d7b168ccd7611a418dcf0b470e950aad2fc2a`). The
callback bodies map by their argument/field layout and distinctive log strings
to the candidate's `mtk_usb_extcon_psy_notifier()` and
`mtk_extcon_tcpc_notifier()`; they are local functions rather than exported
KALLSYMS entries.

For the power-supply notifier, AArch64 inputs are `x0=notifier_block *`,
`w1=event`, `x2=power_supply *`; `container_of` yields extcon at `nb-0x88`.
The Image compares `extcon->usb_psy` at `+0x80` against `x2`, reads property
IDs 4, 5 and `0x3a` (ONLINE, AUTHENTIC, USB_TYPE), then checks the role,
authenticity, online and type gates before allocating a role-work item. ONLINE
read failure logs and returns; AUTHENTIC read failure defaults its value to
zero; USB_TYPE read failure logs and returns. After the combined property log,
a nonzero AUTHENTIC value returns without scheduling. The role-specific tail
requires `c_role==DUAL_PROP_DR_NONE`, online true, and `(usb_type | 2)==6`,
then queues desired role 1 (DEVICE). The active source now requests
`POWER_SUPPLY_PROP_USB_TYPE` (the prior code used `POWER_SUPPLY_PROP_TYPE`) and
returns when `ival.intval` is nonzero, matching these Image gates. The source's
USB/CDP equality check accepts numeric values 4/6, equivalent to the Image's
bit expression. No load from a separate `global_role` appears in this body.
The first-pass candidate had an additional `global_role != c_role` guard and
the `"Remain HOST mode or usb_type not sdp or cdp"` log; both have since been
removed because they are absent from the Image. The active source now contains
the Image's `"Type-C SINK plug in"` literal and no donor-only sink-attach log.

For the TCPC notifier, inputs are `x0=notifier_block *`, `w1=event`,
`x2=tcp_notify *`; the extcon object is recovered as `nb-0x130`. The Image
dispatches event 9 to source-VBUS handling, event 14 to Type-C state handling,
and event 17 to DR_SWAP handling (the recovered `tcpm.h` enum agrees with these
numeric values). Type-C state uses old/new bytes at `noti+3/+4`. The Image's
state masks show attached states `{1,2,6,7}`: old UNATTACHED 0→new SRC 2 queues
HOST; old UNATTACHED→new sink-like `{1,6,7}` queues DEVICE unless
`extcon->bypss_typec_sink` at `extcon+0x148` is set; attached `{1,2,6,7}`→new
UNATTACHED 0 queues NONE. The first-pass candidate parsed
`bypss_typec_sink` in probe but did not use it in the notifier; active source
now applies the Image-observed gate and literal.

In DR_SWAP, new role 0 (UFP) returns only when current `c_role` is DEVICE 1;
otherwise it queues NONE then DEVICE. New role 1 (DFP) returns only when
current `c_role` is HOST 0; otherwise it queues NONE then HOST. The compared
Image body reads `extcon->c_role` at `+0x18` and has no separate
`global_role` load. The first-pass candidate's global-role bookkeeping and
guards have been removed; its active DR_SWAP conditions use `c_role` and
match the observed current-role early returns and NONE-then-new-role queue
order. These bounded corrections did not by themselves close complete TCPC
compiler/source parity or probe lifecycle. A later exact callback/registration
mask comparison closes the bounded semantic CFG for both notifier bodies; see
`extcon-notifier-callback-source-closure-20261204.md`. Compiler parity,
whole-driver parity and #103 runtime attribution remain open.

## USB 3.x orientation-mux follow-up

The TCPC callback calls helper at Image offset `0xb51798` (kernel VA `0xffffff8008bd1798`) for the state-switch arm at Image offsets `0xb28144..0xb28154`. The helper checks the global mux-device pointer and returns if it is null; otherwise it forwards the orientation argument to `0xb517c0`. That callback gets a context pointer from the incoming object at `+0xb8`, logs old and requested orientation, and compares requested orientation with context `+0x18`. Its log call at Image offset `0xb517f8` references the exact Image literal `mtk_typec_switch_set %d %d\n` at file offset `0x18c9b10`. If unchanged, it returns without taking the mutex. If changed, it calls `mutex_lock` at VA `0xffffff800923e594`, walks the registered-switch list and invokes each non-null callback, stores the new orientation at context `+0x18`, then calls `mutex_unlock` at VA `0xffffff800923e5e0`. These list/state actions resemble the separate candidate `drivers/misc/mediatek/typec/switch/mux_switch.c`, but the context owner/layout is not reconciled with that candidate's file-static state/list.

At the first comparison pass, the candidate's `usb3_switch_set()` ordering differed: Image logs before comparing, checks equality before locking, and logs duplicate requests. The current active implementation now follows that ordering: `mtk_typec_switch_set()` logs, returns on equal orientation before locking, then fans out callbacks, stores state, and unlocks; `usb3_switch_set()` null-checks the singleton before forwarding. The Image also validates callback pointers through its indirect-call CFI path; compiler-level CFI parity remains unverified. Disassembly was regenerated with the correct Image VMA base `0xffffff8008080000`; listing SHA-256 `ebeca7a3ba867bc8566e50bd585da153d52dcd909041340d9fe5644015ffd68f`.

At the TCPC callsite, `noti->typec_state.polarity` is loaded from byte `+2`. The Image computes argument 2 when polarity is zero and 1 when nonzero, matching the candidate's `REVERSE`/`NORMAL` mapping and the Type-C orientation enum values. The helper is called only from the Type-C state dispatch paths represented in this callback; this finding does not establish mux probe/registration or hardware lane-switch success. Saved exact listing: `typec-mux-orientation-stock-disassembly-20261203.s`.

## Type-C mux probe and lifecycle

Exact KALLSYMS resolves the local functions: `typec_mux_switch_probe` at Image offset `0xb518bc` / VA `0xffffff8008bd18bc`, the remove callback at `0xb51a14` / `0xffffff8008bd1a14`, `mtk_typec_mux_set` at `0xb51a1c` / `0xffffff8008bd1a1c`, and `mtk_typec_switch_set` at `0xb517c0` / `0xffffff8008bd17c0`. Callback CFI entries are `mtk_typec_mux_set$...cfi_jt` at `0xffffff80092522e8` and `mtk_typec_switch_set$...cfi_jt` at `0xffffff80092542c4`; both hashes agree with the `typec_mux_switch_driver` local-function suffix in KALLSYMS.

The Image `typec_mux_switch_ids` table at VA `0xffffff8009afe890` contains `mediatek,typec_switch` (file offset `0x1a7e8d0`) and `mediatek,typec_mux_switch` (`0x1a7e998`), matching the donor candidate's OF table. This confirms the two compatible strings compiled into this Image, not a successful probe or an exact #103 runtime DT. The saved candidate DT inventories disagree on this node's status (`okay` in `kernel110-candidate-dtb-nodes`, `disabled` in `kernel110-platform-base-active-dt`); neither is attributed here to the factory run.

The separately extracted LK-embedded main FDT `/typec_mux_switch` reports compatible `mediatek,typec_switch`, status `okay`, phandle `0x1e1`; the extracted LK overlay entry 0 also reports compatible `mediatek,typec_switch`, status `okay`. This supports that the factory boot inputs contain an enabled node matching the Image driver, but it does not prove that this was the final FDT pointer/content passed to Linux on #103; LK main-DTB and vendor_boot merge routes remain distinct and #103 handoff identity remains open.

| Function | Observed ABI / object | Factory evidence |
|---|---|---|
| `typec_mux_switch_probe$41fcfc3f...` | `x0=platform_device *`, returns probe status | Allocates private context and registers switch then mux child endpoints. |
| `mtk_typec_switch_set$41fcfc3f...` | `x0=registered switch child device`, `w1=orientation` | Loads context via child `device+0xb8`, uses context orientation `+0x18`. |
| `mtk_typec_mux_set$41fcfc3f...` | `x0=registered mux child device`, `w1=mux state` | Loads context via child `device+0xb8`, uses context state `+0x1c`. |
| `typec_mux_switch_remove$41fcfc3f...` | `x0=platform_device *`, returns 0 | Body is only `mov w0,#0; ret`; no visible cleanup. |
| `typec_switch_register` | `x0=device *`, `x1=descriptor *` | Returns registration handle or error pointer; descriptor callback is at `+8`, context at `+16`. |
| `typec_mux_register` | `x0=device *`, `x1=descriptor *` | Same two-argument vendor API shape; returns handle or error pointer. |

Probe takes `platform_device *` in `x0`, derives `struct device *` at `pdev+0x10`, allocates a zeroed `0x20`-byte private object, and stores the device at object `+0`. It constructs two three-qword descriptors on the stack. Both descriptor word 0 values come from `pdev+0x310`; word 1 is respectively the switch or mux CFI callback; word 2 is the private-object pointer. It calls Image `typec_switch_register` at `0xffffff8008cfe008` and `typec_mux_register` at `0xffffff8008cfe324`, each with `(device, descriptor)`. On success, returned switch/mux registration handles are stored at private-object `+8` and `+16`. It then writes the private-object pointer to singleton slot VA `0xffffff800a5631c8` and to `pdev+0xc8` (driver data). The singleton slot is outside the file-backed Image range, in kernel data/BSS. The role helper's `incoming_object+0xb8` load reaches this private object through the registered child-device `driver_data`. The private object's remaining words are current orientation at `+0x18` and current mux state at `+0x1c`, as read/written by the two callbacks.

The two factory `typec_*_register` callees are vendor-specific two-argument APIs: they require a descriptor callback at descriptor `+8`, copy its callback and data into their allocated registration object, and return a registration handle or error pointer. Exact Image field stores are parent device at child-object `+0`, descriptor qword 0 at `+0x300`, class at `+0x78`, device type at `+0x348`, descriptor context at `+0xb8`, and callback at `+0x3b8`. Probe supplies descriptor qword 0 from `pdev+0x310`; since the embedded `struct device` begins at `pdev+0x10`, this is its `fwnode` field at `dev+0x300`. The descriptor layout is therefore strongly identified as `{ fwnode, set callback, drvdata }`, consistent with the exact 3-qword stack construction and callback/device fields.

As an architecture cross-check only, the Xiaomi Ruby source declares `struct typec_switch_desc` and `struct typec_mux_desc` with `{ fwnode, set, drvdata }` and two-argument register APIs. The active reconstruction has since migrated to those Image-observed descriptors and APIs; its core registration bodies initialize the child device, copy parent/fwnode/class/type/drvdata/callback, set the name, add the device, and release it on failure. The active provider's remove callback is now the Image-matching success-only stub. Function listings: `typec-switch-register-stock-disassembly-20261203.s`, SHA-256 `0b7043247db41178ba32c5003d46fd05bc2b67dd8d9ee1d1e8e8c2796390a3d4`; `typec-mux-register-stock-disassembly-20261203.s`, SHA-256 `c2e4255debdf0437be7876b7ff8d82ea734081c4e8b1dbe2576122797e6a83cd`. Exact #103 probe success and CFI/compiler parity remain unverified.

The `mtk_typec_mux_set` callback uses the private object's `+0x1c` state and its own CFI callback type; its bounded listing is `typec-mux-set-stock-disassembly-20261203.s`, SHA-256 `75ea3f4a6b0ecf0080a76cf0c59083bc7c15093dc1a3b36ccd48992a224d2a2b`. Probe/remove listing: `typec-mux-probe-stock-disassembly-20261203.s`, SHA-256 `d09aacf620026dff6a7675e2448427cdeed77345e2c65fdf5744dce3be1367b2`. These observations close static registration and field-layout slices only; exact descriptor word-0 meaning, complete teardown, and driver parity remain open.

## Scope and primary-tree status

This review closes only bounded control-flow/API slices; it does not establish complete `extcon-mtk-usb.c` parity, caller/notifier parity, compiler identity, probe success, or runtime role attribution. Project status and `sources/linux-4.19.191-stock-reconstruction/RECONSTRUCTION_STATUS.md` identify `stock-reconstruction` as the active reconstruction tree. `sources/linux-4.19.191-kernel6` is a historical independent-kernel experiment/source snapshot (Linux 4.19.191, not Linux 6.x); it is not the active primary tree. The active Type-C API migration is now present in `stock-reconstruction`; the remaining concrete matcher corrections are recorded in `typec-mux-core-get-put-review-20261203.md`. No build or device operation was performed in this review.

## ID-pin threaded IRQ callback

Exact-base KALLSYMS places `mtk_usb_idpin_handle` at
`0xffffff8008ba7da8`; its 0x30-byte Image body loads
`system_power_efficient_wq`, forms the delayed-work pointer at extcon `+0xa0`,
sets delay to zero, and calls `queue_delayed_work_on` with CPU 8. Its ABI is
`irqreturn_t (int irq, void *dev_id)`; `dev_id` is the enclosing extcon object,
and the callback returns `IRQ_HANDLED`. The active source previously used
`queue_delayed_work()`, which does not encode the observed CPU argument. It
now uses `queue_delayed_work_on(8, system_power_efficient_wq, ...)` to match
the Image call. Evidence is the exact Image disassembly at
`0xffffff8008ba7da8..0xffffff8008ba7dd8`; no build or runtime check has been
performed.

## Active-tree consumer impact inventory

Read-only inventory on 2026-12-03 confirms the active `stock-reconstruction` tree has the same upstream one-argument core API as the historical `kernel6` copy. Its in-tree direct users are `drivers/usb/typec/class.c` and `drivers/usb/typec/mux/pi3usb30532.c`; the vendor donor updates both to use fwnode-based lookup, descriptor registration, and driver-data accessors. The active tree also has an MTK FUSB304 bridge using the separate `mtk_typec_switch_register()` list API (`drivers/misc/mediatek/typec/switch/{mux_switch.c,fusb304.c}`); that bridge is a separate implementation and must be reconciled with the factory Image's registered child-device model rather than assumed to be interchangeable. Thus a correct restoration unit is at least the core header/`mux.c`, Type-C class callers/init of `typec_mux_class`, and affected provider drivers; the Image's own provider/probe source and lifecycle still need reconstruction. This inventory establishes call-site scope only, not source parity or a finished port.

## Active reconstruction correction (2026-12-03)

Applied bounded Image-confirmed corrections to active `stock-reconstruction`
`drivers/misc/mediatek/extcon/extcon-mtk-usb.c`:

- Removed `global_role` storage from the role worker and its unsupported guards
  from the power-supply and DR_SWAP notifiers. The Image decisions use
  `extcon->c_role` directly: UFP requests NONE→DEVICE unless already DEVICE;
  DFP requests NONE→HOST unless already HOST.
- Restored the Image's `!bypss_typec_sink` gate on unattached→sink-like Type-C
  transitions and its exact `Type-C SINK plug in` message.
- Removed the power-supply notifier's candidate-only global-role guard and
  extra log; retained the Image-supported HOST/online-invalid-type rejection.

These are local branch corrections, not full source parity. Notifier event
masks, role-work races/order, probe/remove registration, and boot reachability
remain open. No build, test, device operation or flash was performed.

The next Type-C core slice is now mapped separately: stock `typec_switch_get`,
`typec_mux_get`, matchers, put paths, drvdata accessors and unregister guards
are recorded in `early-boot/typec-mux-core-get-put-review-20261203.md`. This
confirms the broader migration boundary (device-backed fwnode children and
SVID/accessory-aware `mode-switch` lookup); it does not yet establish all
indirect class predicates or a completed source port.

The active Type-C API/FUSB bridge has since been migrated in
`stock-reconstruction`: generic switch/mux descriptors and child devices,
Type-C class lookup/init, PI3USB30532 API use, MTK wrapper lists, FUSB304
handles/callback drvdata, and the platform mux-switch child provider. The exact
FUSB/MTK callback evidence and the still-unverified class/provider edges are
ledgered in `early-boot/fusb304-typec-bridge-source-review-20261203.md`.

## Image-confirmed KPD event and VBUS helper source pass (2026-12-03)

Added `mobile_source_handler(int)` to the active KPD `kpd.c` and its prototype
to `kpd.h`. The source maps `state & 1` to KEY_PROG1/KEY_PROG2, emits EV_KEY
press/release and EV_SYN/SYN_REPORT when `kpd_input_dev` exists, and otherwise
returns. Removed duplicate `kp_irqnr` and `kpd_input_dev` definitions in the
imported KPD file. This matches the bounded Image event sequence and its
`kpd_input_dev` global; no build has been run.

Replaced the selected MT6877 `ADAPT_CHARGER_V1` candidate VBUS implementation
with the bounded factory behavior: lazily resolve `get_charger_by_name("primary_chg")`,
return `-ENODEV` when unavailable, enable/disable OTG, set the Image's
`2,000,000` boost-current limit only on enable, then call
`mobile_source_handler(is_on)`. The existing `(extcon, bool)` wrapper remains
for candidate callers, but the target Kbuild selects this V1 body when
`MACH_MT6877=y`; the wrapper argument is unused in that branch just as the
factory function is global-state based. The Image calls handler on three
additional paths (probe, shutdown and no-role detect); candidate probe,
shutdown and detect currently reach the V1 helper through `set_vbus(false)`
when those paths execute. This is only side-effect convergence: the factory
detect worker uses a separate allocated role-work object and `extcon+0x38`
GPIO layout, while candidate detect uses `extcon->wq_detcable` and its header
places `id_gpiod` at `+0x30`. Probe error paths, object layout, workqueue/CPU
affinity, direct call graph and notifier interactions still need Image-level
reconstruction. The non-V1 regulator branch is not the captured target
configuration. No build, test, device operation or flash.

## Extcon probe field-layout correction (2026-12-03)

The full saved factory probe listing provides direct field anchors and names
the byte previously misattributed as `bypss_typec_sink`:

- The string at Image offset `0x17aa159` is `not_support_u3`; its boolean is
  stored at `extcon+0x28` (`0xb275f4`) and logs `platform does not support U3`
  when true. `bypss_typec_sink` is a different field at `extcon+0x148`, as
  independently read by the bounded TCPC notifier body above.
- VBUS regulator result is stored at `extcon+0x30` (`0xb274f8`).
- ID GPIO descriptor is stored at `extcon+0x38` (`0xb27710`).
- VBUS voltage/current output pointers are `extcon+0x40` and `+0x44`
  (`0xb27518`, `0xb27550`).
- ID IRQ result is stored at `extcon+0x48` (`0xb2772c`).
- `device_connection_add()` receives `extcon+0x50` (`0xb2745c`).

Added a `not_support_u3` member at `+0x28` and made the active probe read the
same DT boolean and emit the same log. The VBUS regulator, ID GPIO, voltage,
current and IRQ members now fall at the directly observed `+0x30`, `+0x38`,
`+0x40`, `+0x44`, and `+0x48` offsets under ARM64 layout; `device_connection`
starts at `+0x50`. This supersedes the earlier candidate-header statement
that placed ID GPIO at `+0x30`, and corrects the first-pass claim that
`bypss_typec_sink` lived at `+0x28`. Later Image-offset reconstruction added
the delayed-work gap and TCPC tail so active `extcon-mtk-usb.h` now places
`bypss_typec_sink` at `+0x148` and accounts for all observed probe stores.
The four u64 gap slots are offset-derived; their original identities remain
unknown. Evidence is the exact Image probe listing `extcon-probe.s` and the
combined map below; no build/test/device/flash.

### Device-connection descriptor ABI follow-up

The probe passes `extcon+0x50` to `device_connection_add()` at Image offset
`0xb27478`. Immediately before the call it stores endpoint 0 at `+0x58`,
endpoint 1 at `+0x60`, and id at `+0x68`; the Image function itself computes
the list node as `descriptor+0x20` at VMA `0xffffff8008890894`, then performs
the locked list-tail insertion. Listing:
`device-connection-add-stock-disassembly-20261203.s`. This matches the layout
`struct device_connection { fwnode; endpoint[2]; id; list; }`: the leading
fwnode pointer is zero from extcon `kzalloc`, followed by endpoints at
`+8/+0x10`, id at `+0x18`, and list at `+0x20`. Added that Image-confirmed
leading `fwnode` member to active `include/linux/device.h`; it also makes the
descriptor size 0x30 and places the following `usb_psy` field at extcon
`+0x80`, matching the Image. Xiaomi has the same field, but target authority is
the Image probe stores and `device_connection_add` offset. Later work-structure
and enclosing-object reviews close the observed offsets through the TCPC tail;
they do not recover the names or semantics of the two reserved 0x20-byte
regions. Static only; no build/test/device/flash.

### Role-work queueing correction

The exact probe, ID-detect worker, power-supply notifier and TCPC notifier all
prepare the same `usb_role_info` shape: extcon at +0, delayed work at +8,
four inferred u64 slots at +0x70..+0x8f, desired role at +0x90, total
allocation 0x98. They call
`queue_delayed_work_on(8, extcon->workqueue, &info->dwork, 0)`. The active
`mtk_usb_extcon_set_role()` now uses this CPU and layout. Under the active
headers, delayed work is 0x68 bytes; the 0x20-byte gap is in the enclosing
role object, not inside delayed work. The gap's original member identities
remain unknown.

### Combined extcon object map after descriptor correction

The now Image-aligned prefix is `dev+0x00`, `edev+0x08`, `role_sw+0x10`,
`c_role+0x18`, workqueue `+0x20`, `not_support_u3+0x28`, regulator `+0x30`,
ID GPIO `+0x38`, VBUS values `+0x40/+0x44`, ID IRQ `+0x48`, and the
fwnode-prefixed connection descriptor `+0x50..+0x7f`. Image probe and notifier
listings then anchor `usb_psy+0x80`, power-supply notifier `+0x88`, delayed
work `+0xa0`, TCPC device `+0x128`, TCPC notifier `+0x130`, and
`bypss_typec_sink+0x148`; probe allocates exactly `0x150` bytes. Current
active header arithmetic reaches these anchors with the restored 0x30-byte
`work_struct`, 0x68-byte delayed work, four u64 slots after the embedded
detect work, and the Image-anchored `device_connection` layout. The four
slots' names/semantics remain inferred; all observed offsets are represented.

The exact work-item initialization confirms timer offset `+0x30`: extcon's
embedded detect work starts at `extcon+0xa0`, and timer-init receives
`extcon+0xd0`; the separate role-work allocation starts delayed work at
object `+8` and timer at `+0x38`. Although captured lockdep options are off,
active `include/linux/workqueue.h` now restores the two unconditional Android
KABI reserve slots observed in the historical 4.19 comparison tree. The
normal fields (0x20) plus reserves (0x10) produce the Image-observed 0x30
work size and timer offset. The old claim that current source lacked this
extension is superseded. The captured config still is not proven to be the
exact config used to build the Image.

### Work-structure ABI resolution follow-up

An earlier pass treated the `+0x30` timer offset and extcon tail as unresolved.
The active header now restores the two unconditional `ANDROID_KABI_RESERVE()`
members in `struct work_struct`, as observed in the historical 4.19 comparison
tree and required by the Image timer-init argument (`extcon+0xd0` for work at
`extcon+0xa0`). With lockdep options off, the base work fields occupy `0x20`
bytes and the two ABI slots add `0x10`, giving the observed 0x30-byte work
size. Delayed work is 0x68 bytes; the role and extcon objects each contain a
separate offset-derived 0x20-byte gap before their later anchored members.
Active source now represents all observed extcon offsets through the TCPC
tail. Gap identities and whole-object Image/source parity remain unproven.
No build or runtime validation was performed.

### Enclosing-structure gaps recovered from Image offsets

With the restored 0x30-byte `work_struct`, and the captured config's disabled
lockdep options, the Linux 4.19 fields yield `sizeof(struct timer_list)=0x28`
and `sizeof(struct delayed_work)=0x68` (`work 0x30 + timer 0x28 + wq 8 + cpu 4,
rounded to 8-byte alignment`). Thus the Image's role member at allocation
`+0x90` is not evidence for an 0x88-byte delayed_work: the role object starts
with an extcon pointer, then a 0x68-byte delayed_work, followed by a directly
observed 0x20-byte gap and the role at `+0x90`. Added four 64-bit reserved
slots to that enclosing reconstructed structure.

The same arithmetic places the extcon delayed work at `+0xa0..+0x107`; the
Image places `tcpc_dev` at `+0x128` and its notifier at `+0x130`, leaving a
0x20-byte gap at `+0x108..+0x127`. Added four reserved 64-bit slots there as
well. Both gaps are inferred from Image field anchors plus the 4.19 structure
definitions; they do not identify the original vendor member names or prove
that the bytes were explicit reserved members rather than unused fields.
Active source is now laid out to those anchors. The earlier statement that
these offsets require `sizeof(struct delayed_work)==0x88` is superseded. This
is static reconstruction only; no build or runtime check was run.

### VBUS helper ABI correction

The exact Image function at `0xffffff8008ba7b7c` takes its on/off value in
`w0`; its callers in probe, ID detection, and TCPC notifier set `w0` and do not
prepare an extcon pointer in `x0` plus a boolean in `x1`. The active candidate
previously wrapped the matching charger body in
`mtk_usb_extcon_set_vbus_v1(bool)` and exposed a two-argument
`mtk_usb_extcon_set_vbus(extcon, bool)`, so the target-named helper had the
wrong source ABI. Reworked the `ADAPT_CHARGER_V1` branch to define
`mtk_usb_extcon_set_vbus(bool)` directly and route all callsites through a
compile-time adapter; the non-V1 regulator path retains its per-instance
argument. The extcon Makefile enables `ADAPT_CHARGER_V1` for `MACH_MT6877`,
which is selected by the captured stock config. Therefore the target branch
now emits the Image-supported one-argument signature. The return type cannot
be recovered from these callsites: none consumes `w0`, and the Image has no
explicit status assignment after the failure log or source-handler call. The
target reconstruction now uses `void` and removes the donor-derived `-ENODEV`
result, which had no Image evidence. This preserves observed control flow while
leaving the original C return declaration unknown. No build or device
operation was run.

## Setter return handling and state divergence — 2026-12-05

The exact worker instructions make the error behavior explicit. Each
`extcon_set_state_sync()` call returns into `w0`, but the Image does not branch
on that result before continuing. When `role_sw` is non-NULL, it calls
`usb_role_switch_set_role()` at Image offset `0xc7ee68`; that helper's result
is likewise discarded. The worker then unconditionally stores the requested
role to `extcon->c_role` at `0xb272c0` and frees the request. The active
`mtk_usb_extcon_update_role()` has the same ignored call results and
unconditional store.

The generic role-switch core only commits its cached `sw->role` and emits the
change uevent when the controller callback returns zero, as recorded in
`usb-role-switch-core-source-closure-20261204.md`. Therefore, if a role-switch
callback returns an error, the extcon driver's `c_role` can advance to the
requested role while the generic role-switch cache and controller remain at
their earlier state. A failed extcon-state update is also not propagated by
this worker. This is a statically derived failure-state divergence, not
evidence that either helper failed during the retained factory boot. The
reconstruction currently preserves the factory behavior; no corrective source
change is justified for this stock-parity task.

## 2026-12-14 TCPC DR_SWAP queue/read-state recheck

Factory Image SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. The
retained raw listing `extcon-notifiers-stock-disassembly-20261203.s` has
SHA-256 `be8c02131e674d55b856da6a405d7b168ccd7611a418dcf0b470e950aad2fc2a`
and contains the local callback body beginning at Image offset `0xb27f84`
(VA `0xffffff8008ba7f84`). No standalone Ghidra xref or pseudocode export for
this local callback is retained; the existing raw instructions are sufficient
for the selected direct branch and are cross-referenced by the preserved probe
callback-registration review. No Ghidra query was needed. Active source hash
at this recheck is `0f83dfc5910c7a80a0f992e2c0db977df9183af10cb97a0f7248d7fa14ca5456`.

For `TCP_NOTIFY_DR_SWAP` (event 17), the Image reads `new_role` from the
notifier payload and `extcon->c_role` at `extcon+0x18`. New role UFP (`0`)
returns early only if the stored role is DEVICE (`1`); otherwise it allocates
one `usb_role_info`, initializes its delayed work, stores desired role NONE
(`2`), and calls `queue_delayed_work_on(8, extcon->extcon_wq, ..., 0)`. It
then separately allocates and queues desired DEVICE (`1`). New role DFP (`1`)
returns early only if the stored role is HOST (`0`); otherwise the same
NONE-then-HOST (`0`) queue sequence is emitted. Both queue calls use the same
extcon queue pointer and CPU/delay arguments. The ordinary
`mtk_usb_extcon_update_role()` worker updates `c_role` only after extcon and
role-switch callbacks, at the end of the worker body (`0xb272c0`).

Active `mtk_extcon_tcpc_notifier()` at `extcon-mtk-usb.c:389–405` has the same
current-role early returns and NONE-then-new-role calls. Active
`mtk_usb_extcon_set_role()` allocates a separate request per call and queues
each on `extcon->extcon_wq`; the worker writes `c_role` at line 93 only after
its state and role-switch calls. Thus the Image and active source agree that
the notifier checks committed worker state, not pending requests, and does not
update `c_role` synchronously. There is no `c_role` lock in either checked
callback path. A second notification arriving before queued work updates
`c_role` can therefore make its branch decision from the older state; this is
a static concurrency possibility, not evidence that it occurred in a factory
boot. The ordered-workqueue source setup serializes its worker bodies, but
does not serialize the notifier's read/check/queue section with those workers.

No source discrepancy or patch was found. This closes the bounded DR_SWAP
read/check/enqueue ordering edge only. Notification timing, callback success,
actual extcon role, provider registration and USB enumeration remain runtime
unknowns. Static only; no build, test, config generation, device run, boot or
flash.

## 2026-12-14 Type-C mux state CFI callback

The saved `typec-mux-set-stock-disassembly-20261203.s` shows factory
`mtk_typec_mux_set` at `0xffffff8008bd1a1c` getting its context through mux
driver data, checking old versus requested state, and, on a change, locking
and traversing the mux list. It loads each registered callback from mux
object `+0x3b8`, accepts exact canonical CFI address `0xffffff80092522e8`,
and calls through `blr x8`; it then commits state at context `+0x1c`, unlocks
and returns zero. The typec-mux provider probe passes that same pointer in its
descriptor to generic `typec_mux_register()`.

Factory KALLSYMS names the canonical entry as
`mtk_typec_mux_set$41fcfc3faa26ef912a07705e64b1e370.cfi_jt` and the matching
`int(typec_mux *, int)` type-id. The entry's Image branch word resolves to
the body at `0xffffff8008bd1a1c`. Active `mux_switch.c` and `drivers/usb/typec/mux.c`
match the bounded descriptor, dispatch and state-update behavior. Full
addresses, hashes, direct byte decode and limits are in
`mtk-typec-mux-set-cfi-dispatch-image-source-review-20261214.md`, with the
focused symbol range in `mtk-typec-mux-set-cfi-target-kallsyms-20261214.txt`.
No source patch or Ghidra export was needed. Physical mux success, provider
probe reachability and compiler parity remain unknown/outside this branch.
Static only; no build/test/config/device/boot/flash.
