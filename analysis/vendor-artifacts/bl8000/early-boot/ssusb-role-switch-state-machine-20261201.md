# Stock `ssusb_role_sw_set` state machine

Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Symbol: `ssusb_role_sw_set`, Image offset `0x00c2d678`, end `0x00c2da3c`  
Raw bounded listing: `ssusb-role-switch.s`.

This note records what the stock instructions prove and the source-reconstruction limits. It is not a claim of source-level parity.

## Entry contract and common state

- `x0 = struct device *dev`, `w1 = enum usb_role role`.
- `ssusb = dev_get_drvdata(dev)`; `u3d = ssusb->u3d`.
- `latest_role` at `ssusb+288` is written before the operation-mode check.
- `op_mode` at `ssusb+292` must equal `1`; otherwise the callback returns success without mode changes.
- The entry log resolves to `_dev_info(dev, "role_sw_set role %d", role)`; the non-OTG path logs `"op_mode %d, skip set role"` before returning.
- On DEVICE entry, the callback emits `_dev_info(dev, "mailbox %s", "VBUS_VALID")` and then calls `mtu3_dbg_trace(dev, "mailbox %s", "VBUS_VALID")` at `0xc2d80c`. Both calls are now represented in source. A binary-derived `mtu3_log` trace event and varargs wrapper were added to the reconstruction tree; stock kallsyms also exposes setup/request/GPD/endpoint trace classes, which are not yet restored, so full MTU3 trace parity remains open.
- `sw_state` at `ssusb+284`: bit 0 is ID_GROUND/host, bit 1 is VBUS_VALID/device. A transition block is skipped when its requested boolean matches the respective bit.
- The callback checks/applies device/VBUS state before checking host/ID state. This ordering is visible in control flow and must be preserved.
- During `ssusb_otg_switch_init`, stock seeds `sw_state` from `is_host` at `ssusb+300`: host gives bit 0; non-host gives bit 1. This is the instruction sequence at `0xc2d1dc..0xc2d208`.
- Getter `ssusb_role_sw_get` is at `0xc2de04`: with `x0=dev`, it reads `is_host`; returns `USB_ROLE_HOST (1)` when true and `USB_ROLE_DEVICE (2)` when false. It does not return `latest_role` and does not expose `USB_ROLE_NONE` via this getter.

## Device state transition

The callback compares `(role == USB_ROLE_DEVICE)` to `sw_state & BIT(1)`.

On transition into DEVICE, machine code proves this order:

1. If byte `ssusb+354` (`spm_mgr`) is nonzero, call `ssusb_set_power_resource(ssusb, 1)` at `0xc2d6f4`. The helper at `0xc22478` only accepts modes 2/3; mode 1 takes the stock unsupported-mode log path and does not issue an SMC.
2. If byte `ssusb+353` (`clk_mgr`) is nonzero, call `ssusb_clks_enable(ssusb)` at `0xc2d704`.
3. For configured PHYs, iterate over the pointer array at `ssusb+32`, bounded by `num_phys` at `ssusb+40`. Each element is passed to stock `phy_set_mode_ext` (`0x604678`) with `w1=6`, `w2=0`; a nonzero return emits an error log. The helper dispatches through `phy->ops->set_mode` at ops offset `+0x20`, passes `(phy, mode, submode)` to the callback, and stores the mode in `phy->attrs` on success. It is a mode operation, not `phy_init` or `phy_power_on`; see `generic-phy-core-callback-review-20261201.md` for the full generic wrapper/counter behavior.
4. The no-PHY/loop-complete path calls `ssusb_phy_power_on(ssusb)` (`0xc2d7cc`), then `ssusb_ip_sw_reset(ssusb)` (`0xc2d7d4`), then `mtu3_device_enable(u3d)` (`0xc2d7dc`).
5. If `force_vbus` at `ssusb+328` is set, call `ssusb_set_force_vbus(ssusb, true)` (`0xc2d818`). Then call `pm_stay_awake(dev)` (`0xc2d820`), `mtu3_start(u3d)` (`0xc2d828`), and set `sw_state` bit 1 (`0xc2d82c..0xc2d834`).

On leaving DEVICE, the callback sends mailbox state `3` (`MTU3_VBUS_OFF`) at `0xc2d784`; this common path stops the gadget and releases its stay-awake reference. When `clk_mgr` is set it next calls `mtu3_device_disable(u3d)`. It then calls `ssusb_ip_sleep(ssusb)`, `ssusb_phy_power_off(ssusb)`, and `ssusb_clks_disable(ssusb)` in that order, followed by `ssusb_set_power_resource(ssusb, 0)` when `spm_mgr` is set. Mode 0 is also unsupported by the helper, so stock logs and returns without an SMC. The device-state bit is set on entry at `0xc2d82c..0xc2d834`; its clear is part of the mailbox/state machinery and is not an explicit store in this callback.

## Host state transition

The callback compares `(role == USB_ROLE_HOST)` to `sw_state & BIT(0)`. On HOST entry it conditionally calls `ssusb_set_power_resource(ssusb, 1)` (unsupported mode; no SMC), enables clocks, iterates PHYs through `0x604678` with `(mode=1, submode=0)`, then calls `ssusb_phy_power_on`, `ssusb_ip_sw_reset`, and `ssusb_host_enable`. It next calls `of_platform_populate(dev->of_node, NULL, NULL, dev)`, updates `ippc_base+0x50` by clearing bits 12:11 then setting bit 11, and sends mailbox state `2` (`MTU3_ID_GROUND`) at `0xc2d980`.

On HOST exit, the callback evaluates the guard byte at `0x258c038`: the first exit sets it without delay; later exits perform the approximately 200 ms wait. It then sets bits 12:11 at `ippc_base+0x50`; when `clk_mgr` is enabled it calls `of_platform_depopulate(dev)`. It sends mailbox state `1` (`MTU3_ID_FLOAT`), calls `ssusb_ip_sleep`, powers off PHYs and clocks, then calls `ssusb_set_power_resource(ssusb, 0)` when configured; mode 0 is unsupported by the helper. The branch structure is annotated in the saved listing; mailbox side effects still need full source parity.

### Return-value policy confirmed from the CFG

The callback has only one error-sensitive helper call: each PHY mode callback
(`0x604678`, DEVICE at `0xc2d74c`, HOST at `0xc2d8c0`) is tested immediately;
nonzero causes an informational failure log, then the loop continues. Stock
does not abort the role transition.

The return values from `ssusb_set_power_resource` (`0xc22478`),
`ssusb_clks_enable` (`0xc22880`), `ssusb_phy_power_on` (`0xc22768`),
`ssusb_ip_sw_reset` (`0xc22ae4`), `mtu3_device_enable` (`0xc25494`),
`ssusb_host_enable` (`0xc25084`), `of_platform_populate` (`0xdf3320`), and
`mtu3_start` (`0xc25a14`) are not tested before the next action. In exit
paths, `ssusb_ip_sleep`, `ssusb_phy_power_off`, `ssusb_clks_disable`,
`mtu3_device_disable`, `of_platform_depopulate`, and the final power-resource
call likewise do not create callback error returns. The epilogue at
`0xc2da18..0xc2da20` unconditionally returns zero. The current reconstruction
preserves this behavior; do not add early returns based on those helper
results.

The HOST-exit guard is a byte load/store at absolute Image address
`0xffffff800a58c038` (Image-relative `0x0258c038` in the listing's address
space). The first observed value other than 1 stores 1 and skips delay;
value 1 enters a 200-iteration `__delay` loop. It is a shared global, not a
member of `ssusb_mtk`. The current function-static boolean has the required
shared lifetime across controller instances, but exact source storage/linkage
identity is not recoverable from this stripped symbol evidence alone.

### `ssusb_ip_sleep` helper

Exact kallsyms names the helper at Image `0xc2da3c` as `ssusb_ip_sleep`; listing: `ssusb-ip-sleep.s`. Its arguments are `x0=ssusb`. It loops over `u3_ports`, then `u2_ports`, updating each IPPC port control register at `+0x30 + 8*i` or `+0x50 + 8*i`: set bits `[1:0]`, then clear bit 7. It sets bit 0 in `IP_PW_CTRL2` then `IP_PW_CTRL1`, and polls `IP_PW_STS1[30]`. The deadline is `ktime_get()+100 ms`; each delay is `usleep_range(26,100)`. If the status bit remains clear at timeout, it logs a failure and returns. The exact timeout arithmetic and port register formulas follow the machine code.

### `ssusb_set_power_resource` helper

Exact kallsyms identifies Image `0xc22478` as `ssusb_set_power_resource`; listing: `ssusb-power-resource.s`. ABI is `(struct ssusb_mtk *ssusb, int mode)`, always returns 0. Mode 2 maps to SMC argument 0; mode 3 maps to SMC argument 1. Both invoke `__arm_smccc_smc(0xc2000527, request, 0,0,0,0,0,0, &result)`; the result is ignored. Other values log `"%s not support mode\n"` using `_dev_info` and return without SMC. Notably, the role-switch callback passes mode 1 on resource-on branches and mode 0 on resource-off branches, so these particular calls are no-ops apart from the unsupported-mode log. The reconstructed source now preserves this observed interface rather than coercing it to a boolean.

### Mailbox side effects refined

Kallsyms identifies `ssusb_set_noise_still_tr` at Image `0xc22544`; its body is in `ssusb-noise-still-tr.s`. It checks `ssusb+0x149` (`noise_still_tr`) and, when true, sets bit 21 at `mac_base+0x2420` (`U3D_USB20_MISC_CONTROL`). The mailbox ID_GROUND path calls it immediately before setting `is_host=true` and `sw_state` bit 0; the reconstructed mailbox now follows this. Each status case selects its literal name and emits both `dev_info(dev, "mailbox %s", name)` and `mtu3_dbg_trace(dev, "mailbox %s", name)` before case actions; ID_FLOAT, ID_GROUND, VBUS_OFF, VBUS_VALID and UNKNOWN are restored in source. DEVICE role entry separately emits a second VBUS_VALID message/trace before `pm_stay_awake()` and `mtu3_start()`, as visible in the distinct role callback callsite. The earlier conclusion that ID_FLOAT/ID_GROUND had no regulator action was incorrect. The mailbox machine code has inlined `ssusb_set_vbus()` behavior: ID_FLOAT stores `ssusb->is_host=false`, then calls `regulator_disable(vbus)` at `0x66fa90` when the optional regulator exists (return ignored). ID_GROUND switches the port and checks clocks, then calls `regulator_enable(vbus)` at `0x66f8ac`; a nonzero result emits the same VBUS-enable failure message as standalone `ssusb_set_vbus` at `0xc2c980`. It then calls `ssusb_set_noise_still_tr`, stores `is_host=true`, and sets state bit 0. The reconstruction now calls `ssusb_set_vbus(otg_sx, 0/1)` at these points. The direct call targets do not name the helper because the compiler inlined its body; compiler-level source equivalence remains open.

The HOST-exit branch reads an unnamed guard byte at kernel-relative offset `0x258c038`. If it is already `1`, it executes 200 iterations of `__delay((loops_per_jiffy * 0x40001ff0) >> 32)`; if it is `0`, it skips the delay and stores `1`. Thus the 200 ms delay happens on subsequent HOST exits, not on the first one. Kallsyms resolves the data at `0x1d2f4b0` to `loops_per_jiffy` and the call at `0x11a4ee8` to `__delay`. The captured stock config (`diagnostics/android-stock-boot-20261130/kernel-config.txt`) has `CONFIG_HZ=250`; this multiplier produces a 1 ms delay per iteration. The guard address remains an unnamed binary global, but its timing and control flow are resolved.

The VBUS_OFF CFG is now further resolved from `0xc2ce14..0xc2ced0`. After its case log/trace, stock saves IRQ flags and locks `mtu->lock`, calls `mtu3_nuke_all_ep(mtu)` (`0xc29398`) to abort EP0 and each IN/OUT endpoint request with `-ESHUTDOWN`, then unlocks/restores flags. It calls `mtu3_stop` (`0xc25f40`), `pm_relax` (`0x81dc88`), and `ssusb_set_force_vbus(ssusb, false)` (`0xc226e8`) in that order. If `mtu->g.speed` at `+0xf8` is not `USB_SPEED_UNKNOWN`, stock calls the gadget driver's optional `disconnect(&mtu->g)`, clears `g.speed`, and calls `usb_gadget_set_state(&mtu->g, USB_STATE_NOTATTACHED)` at `0xc5ca54`; it then clears `sw_state` bit 1. The source now includes the locked endpoint drain and this conditional disconnect/state update. This is open-coded in stock mailbox rather than a call to `mtu3_gadget_disconnect()`; the latter has extra lock and state-reset operations not present in this CFG. Callee addresses/names are recorded in `ssusb-mailbox-gadget-symbols-20261201.txt` and regulator targets in `ssusb-mailbox-regulator-symbols-20261201.txt`.

## Function references / arguments

| Image offset | Resolved symbol | Argument/effect visible at callsite |
|---:|---|---|
| `0xc22478` | `ssusb_set_power_resource` | `x0=ssusb`, `w1=mode`; only 2/3 accepted (`0/1` SMC request), while role callback passes unsupported 1/0 |
| `0xc226e8` | `ssusb_set_force_vbus` | `x0=ssusb`, `w1=1` |
| `0xc22768` | `ssusb_phy_power_on` | `x0=ssusb` |
| `0xc227f4` | `ssusb_phy_power_off` | `x0=ssusb` |
| `0xc22880` | `ssusb_clks_enable` | `x0=ssusb` |
| `0xc22a60` | `ssusb_clks_disable` | `x0=ssusb` |
| `0xc22ae4` | `ssusb_ip_sw_reset` | `x0=ssusb` |
| `0xc25084` | `ssusb_host_enable` | `x0=ssusb` |
| `0xc25494` | `mtu3_device_enable` | `x0=u3d` |
| `0xc25590` | `mtu3_device_disable` | `x0=u3d` |
| `0xc25a14` | `mtu3_start` | `x0=u3d` |
| `0xc25f40` | `mtu3_stop` | `x0=u3d`; VBUS_OFF call after endpoint request drain |
| `0xc29398` | `mtu3_nuke_all_ep` | `x0=u3d`; drains EP0 then IN/OUT endpoints 1..`num_eps-1`, status `-ESHUTDOWN`, while the caller holds `mtu->lock` |
| `0x66f8ac` | `regulator_enable` | ID_GROUND: `x0=otg_sx->vbus`; nonzero return logs failure; caller continues |
| `0x66fa90` | `regulator_disable` | ID_FLOAT: `x0=otg_sx->vbus`; return ignored |
| `0x81dc88` | `pm_relax` | VBUS_OFF: `x0=dev` |
| `0xc5ca54` | `usb_gadget_set_state` | VBUS_OFF connected-gadget cleanup: `x0=&u3d->g`, `w1=USB_STATE_NOTATTACHED(0)` |
| `0xc2cb84` | `ssusb_set_mailbox` | `x0=&ssusb->otg_switch`, `w1=1/2/3` (`ID_FLOAT`/`ID_GROUND`/`VBUS_OFF`) |
| `0xc2de04` | `ssusb_role_sw_get` | `x0=dev`; returns role 1 if `ssusb->is_host`, otherwise role 2 |
| `0xc2da3c` | `ssusb_ip_sleep` | `x0=ssusb`; sets port PDN/DIS controls and IP power-down bits, polls `IP_PW_STS1[30]` for up to 100 ms |
| `0xdf3320` | `of_platform_populate` | HOST entry: `node=dev->of_node`, `matches=NULL`, `lookup=NULL`, `parent=dev` |
| `0xdf34f0` | `of_platform_depopulate` | HOST exit: `x0=dev` |
| `0x251468` | `ktime_get` | Reads monotonic time for the `ssusb_ip_sleep` deadline |
| `0x11c1574` | `usleep_range` | `min=26`, `max=100` µs while polling IP sleep |
| `0x11a4ee8` | `__delay` | 200 intervals on HOST exits after the guard byte is already set; argument is `(loops_per_jiffy * 0x40001ff0) >> 32` |
| `0x1d2f4b0` | `loops_per_jiffy` | Input to the host-exit delay conversion |
| `0xc2496c` | `mtu3_dbg_trace` | `x0=dev`, `x1="mailbox %s"`, `x2="VBUS_VALID"`; vendor trace-event emitter, source header missing from reconstruction |
| `0xc22544` | `ssusb_set_noise_still_tr` | `x0=ssusb`; if `noise_still_tr` byte at `+0x149` is set, set `mac_base+0x2420[21]` |
| `0x604678` | inferred `phy_set_mode_ext` helper | `x0=phy`, `w1=PHY_MODE_USB_DEVICE(6)` or `PHY_MODE_USB_HOST(1)`, `w2=0`; indirect call through `phy->ops->set_mode` |
| `0x607410` | `mtk_phy_set_mode` | `x0=phy`, `w1=mode`, `w2=submode`; only dispatches this mode code for T-PHY instance type `3` (USB2) |
| `0x607b14` | `mtk_phy_get_mode_ext` | `x0=phy`; for USB2 reads `com+0x68`, returns `12` if bits `[31:30]` are nonzero and `11` otherwise |

### String and trace data references

The following string addresses are Image-relative offsets recovered from the `ADRP`/`ADD` pairs in the callback and mailbox listings and checked against the Image string bytes:

| Image string offset | Text / use |
|---:|---|
| `0x190367a` | `role_sw_set role %d` — role callback entry `_dev_info` |
| `0x18cac56` | `op_mode %d, skip set role` — non-OTG early return |
| `0x18f0500` | `in %s, phy_set_mode_ext fail` — PHY error `_dev_info`; `%s` argument points to `0x174acf4` |
| `0x174acf4` | `ssusb_phy_set_mode` — PHY error context string |
| `0x16d91d9` | `mailbox %s` — mailbox `_dev_info` and `mtu3_dbg_trace` format |
| `0x18f04f7` | `ID_FLOAT` — mailbox name argument |
| `0x18576da` | `ID_GROUND` — mailbox name argument |
| `0x18cac4d` | `VBUS_OFF` — mailbox name argument |
| `0x187dd01` | `VBUS_VALID` — mailbox name argument and role callback trace |
| `0x178b014` | `UNKNOWN` — invalid mailbox state name |

`mtu3_dbg_trace` at `0xc2496c` is a variadic wrapper around the `mtu3_log` trace event: it forms `struct va_format { .fmt, .va }` and emits `(dev, &vaf)`. The stock raw event path has a 256-byte formatted message buffer and prints `"%s: %s"`; this matches the new `mtu3_trace.c/.h` reconstruction. Other stock events (`mtu3_log_setup`, `mtu3_log_request`, `mtu3_log_gpd`, `mtu3_log_ep`) are evidenced by exact KALLSYMS names but remain to be reconstructed.

The helper listing in `early-boot/phy-mode-api.s` also shows the stock `phy_ops` slot offsets: `set_mode` at `+0x20` with three arguments, `get_mode_ext` at `+0x28`, `reset` at `+0x30`, and `calibrate` at `+0x38`. The T-PHY get callback resolves enum values `11/12` to `PHY_MODE_USB_OTG`/`PHY_MODE_UART` when using the matching Linux 4.19 enum order. The callback listing is `early-boot/mtk-tphy-mode-callbacks.s`; its mode table and submode register operations are reconstructed and documented in `early-boot/phy-mode-api-analysis-20261201.md`. Full source-to-instruction review of the callback remains open.

## Reconstruction decision

The reconstruction tree's `ssusb_role_switch_set()` now follows the two stock state comparisons, DEVICE-before-HOST ordering, resource/clock/PHY/IP sequencing, host child populate/depopulate, IPPC bits 12:11, mailbox calls and guard-controlled HOST-exit delay. The implementation is in `drivers/usb/mtu3/mtu3_dr.c`; shared helpers were made non-static and declared in `mtu3.h` so this translation unit can call the stock-resolved operations. The mailbox source also updates `sw_state` ID/VBUS bits and invokes `ssusb_set_noise_still_tr` at the proven ID_GROUND point. The return-value paragraph above closes the callback's helper policy at the CFG level: PHY mode errors are logged and ignored; other helper returns are not tested; the callback returns zero. This is not instruction-byte parity: the unnamed delay-guard global is modeled as a static boolean and trace/log call parity remains incomplete. Broader MTU3/T-PHY/config closure remains open. The reconstruction tree has not been built or booted.

## Factory mailbox dispatch/source control-flow closure (2026-12-11)

Re-exported the exact factory `ssusb_set_mailbox` body at VA
`0xffffff8008cacb84` from the saved Ghidra 12.2 project using
`-readOnly -noanalysis`. Its prologue recovers `ssusb` by subtracting `0x60`
from `otg_sx`; `w1-1` is range-checked against 3, then used as the four-entry
relative jump-table index. Thus valid states are exactly 1..4 and all other
values reach the `UNKNOWN` log/trace plus `invalid state` error path without
changing state.

The jump-table cases map in order to ID_FLOAT (1), ID_GROUND (2), VBUS_OFF
(3), VBUS_VALID (4). Compared with active
`drivers/usb/mtu3/mtu3_dr.c::ssusb_set_mailbox()`, the stock and source CFGs
agree on the bounded effects and ordering:

| State | Factory Image order | Active source order |
|---|---|---|
| ID_FLOAT | log/trace → `is_host=false` → optional regulator disable → port-to-device → clear `sw_state` bit 0 | Same |
| ID_GROUND | log/trace → port-to-host → optional regulator enable (error logged, continue) → noise-still-tr helper → `is_host=true` → set bit 0 | Same |
| VBUS_OFF | log/trace → IRQ-save/lock → drain EP0 and endpoint requests → unlock/restore → `mtu3_stop` → `pm_relax` → force-VBUS false → conditional gadget disconnect/speed reset/state NOTATTACHED → clear bit 1 | Same |
| VBUS_VALID | log/trace → force-VBUS true → `pm_stay_awake` → `mtu3_start` → set bit 1 | Same |
| Invalid state | `UNKNOWN` log/trace and error; no state store | Same |

The exact factory decompiler output and instruction body are retained at
`early-boot/ssusb-set-mailbox-stock-pseudocode-20261211.txt` (SHA-256
`dd24efee5d2213b7def978c419cac64de458efe719cdc0668f9c5efe481ed55a`). This
closes the mailbox enum/jump-table-to-case mapping and source control-flow
ordering. It does not claim instruction/compiler parity, settle the unnamed
host-delay guard's original source identifier, or close the remaining MTU3 trace-event,
T-PHY, clock, gadget/config, DT, and initcall/defer audits. No database edit,
build, test, phone operation, or flash.

### Return-policy stale-note correction (2026-12-04)

The preceding reconstruction-decision paragraph had said helper return-value
handling still needed a CFG comparison. That statement was stale: the earlier
“Return-value policy confirmed from the CFG” section already lists every
error-sensitive PHY call, the ignored return values for the other role helpers,
and the unconditional zero epilogue. Rechecked against active
`drivers/usb/mtu3/mtu3_dr.c::ssusb_role_switch_set()`: the `phy_set_mode_ext()`
results are only logged, all other helper returns are ignored, and the role
callback returns 0. Return-policy semantic coverage is closed for this
function; instruction/compiler parity, the original guard's C identifier and
arbitrary computed references,
trace coverage and broader USB boot audit remain open.

### Operation-mode enum correction (2026-12-02)

The Image writes literal `1` to `otg_switch.op_mode` during init and the role
callback compares that field to literal `1`. The initial migrated C mistakenly
compared it to `USB_DR_MODE_OTG` (Linux enum value 3), which would make the
callback skip every role transition. Corrected the primary reconstruction to
use a separate `enum mtu3_dr_operation_mode` with `NORMAL=1`, distinct from
`enum usb_dr_mode`; the donor enum names provide the labels, while the binary
proves the relevant numeric value and branch behavior.

### OTG initialization branch order correction (2026-12-02)

The complete `ssusb_otg_switch_init` body extends through `0xc2d42c` (the
earlier saved listing stopped at `0xc2d3b4`). Instructions at `0xc2d234`
check `manual_drd_enabled` first and branch straight to the successful common
return. Only when that byte is clear does `0xc2d23c` check `role_sw_used`;
true takes role-switch registration and false takes extcon. Corrected the
primary source to preserve this priority and the manual-mode no-op in this
function. The factory DT snapshot has manual=false and role_sw_used=true, so
its selected route is unchanged.

The listing is now extended through `0xc2d42c`, the canary-failure call
immediately before the next symbol. The full extcon path exposes both notifier
registration error edges: failure registering `EXTCON_USB` at `0xc2d2ac` logs
and returns that error; failure registering `EXTCON_USB_HOST` at `0xc2d2d4`
does the same. Neither failure proceeds to extcon state queries. The primary
`ssusb_extcon_register` now returns immediately on either negative result
instead of merely logging and continuing.

The adjacent exact `ssusb_otg_switch_exit` body (`0xc2d4f0..0xc2d540`) further
shows teardown order: cancel `id_work` (`ssusb+0xd8`), cancel `vbus_work`
(`ssusb+0x88`), then unconditionally call `usb_role_switch_unregister` with
the pointer at `ssusb+0x110`. The primary C now follows that order and no
longer performs a manual-mode debugfs removal from this function, which the
Image body does not contain.
