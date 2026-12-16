# SSUSB OTG switch initialization — stock Image audit

Date: 2026-12-01  
Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Listing: `ssusb-otg-switch-init.s`, Image offsets `0x00c2d190..0x00c2d3b4`.

Current source target (2026-12-04): `sources/linux-4.19.191-stock-reconstruction/`.
Mentions below of the `#103` comparison tree and the 2026-12-02 migration are
historical context; `kernel6` is not the active reconstruction.

## Confirmed binary facts

KALLSYMS names Image offset `0x00c2d190` as `ssusb_otg_switch_init`; its signature in the #103 comparison tree is `int ssusb_otg_switch_init(struct ssusb_mtk *ssusb)`. The function initializes two work items through the calls near `0xc2d218` and then chooses a role-switch, extcon, or no-op path.

At `0xc2d270`, the stock function calls the KALLSYMS-resolved `usb_role_switch_register(dev, desc)`. `x0` is `ssusb->dev`; `x1` points to a stack `usb_role_switch_desc` populated immediately beforehand. The returned pointer is stored at `ssusb+272`; the Linux `ERR_PTR` test branches to the common error return. On success, `0xc2d378..0xc2d380` calls stock `ssusb_role_sw_set(dev, USB_ROLE_NONE)` (arguments `x0=ssusb->dev`, `w1=0`): the `ldur` loads the device pointer from `[ssusb]`. This corrects the earlier uncertainty about whether initial role NONE is invoked from the init function and records the correct callback parameter.

The stack descriptor setup at `0xc2d25c..0xc2d268` writes zero to the three
optional controller-device pointers, stores CFI thunks for `ssusb_role_sw_set`
(`0xffffff8009253774`) and `ssusb_role_sw_get` (`0xffffff800925734c`) at
descriptor offsets `+24` and `+32`, and writes literal `1` to
`allow_userspace_control` at `+40`. The active primary source now sets
`desc.allow_userspace_control = true` in `ssusb_role_switch_register()`, in
addition to those same callbacks. This preserves the Image's userspace role
control gate. No build or runtime check was performed.

The alternate extcon path obtains its edev pointer from `[ssusb+104]` and registers two notifiers via `devm_extcon_register_notifier(dev, edev, cable, notifier)`, with cable IDs 1 and 2 at `0xc2d2ac` and `0xc2d2d4`. It queries `extcon_get_state(edev, 2)` at `0xc2d2f0`; if false, it calls `ssusb_set_mailbox(otg_switch, 1)` (`MTU3_ID_FLOAT`) at `0xc2d300`. It then queries `extcon_get_state(edev, 1)` at `0xc2d30c`. If true, stock open-codes `ssusb_set_force_vbus(ssusb, true)` (`0xc2d350`), `pm_stay_awake(dev)` (`0xc2d358`) and `mtu3_start(ssusb)` (`0xc2d360`), and sets bit 1 in the word at `[ssusb+284]`.

The direct call to `ssusb_role_sw_set` at `0xc2d380` is distinct from the direct `ssusb_set_force_vbus` extcon-initial-state sequence at `0xc2d350`. The former initializes NONE; the latter handles an already asserted extcon VBUS state.

## Branch fields and active stock DT path

The exact field meanings are recoverable by following the stock probe's property reads and stores in `early-boot/mtu3-probe.s` (symbol `mtu3_probe`, Image offsets `0xc22b8c..0xc235c8`):

| Stock probe code | Result stored in `ssusb` | Property | Cross-check |
|---|---:|---|---|
| `0xc233e8` then `0xc23404` | byte `+281` | `mediatek,usb3-drd` | String address resolves to Image offset `0x1737c4a`; `mtu3_probe` reads it from node and stores `!!result`. |
| `0xc23408` then `0xc23424` | byte `+282` | `enable-manual-drd` | String address resolves to `0x1737c5c`; init checks same byte at `0xc2d234`. |
| `0xc23428` then `0xc23434` | byte `+280` | `usb-role-switch` | String address resolves to `0x17e265b`; init checks same byte at `0xc2d23c`. |
| `0xc23178` then `0xc231a4` | byte `+328` (`+0x148`) | `mediatek,force-vbus` | String address resolves to `0x174abf7`; this is the gate read by `ssusb_set_force_vbus` at `ssusb+0x148`. |

Therefore the init path is resolved: after work initialization, `manual-drd` true branches directly to the successful epilogue and preempts the other modes; otherwise `usb-role-switch` true registers the role switch and applies NONE; otherwise the driver optionally queries `extcon` and registers notifiers. The exact Image has no debugfs-init call on the manual branch within this function. The active stock Android DT has `usb-role-switch` and omits `enable-manual-drd`, so static probe/init flow selects the role-switch path. This is a direct property→store→read control-flow proof, not an assumption based on DT alone.

The previous C structs lacked two 16-byte regions in `otg_switch_mtk`. Static reconstruction is below. The old sentence in this note claiming the reviewed slice migrated to `sources/linux-4.19.191-kernel6` was incorrect and is superseded: the only active reconstruction target is `sources/linux-4.19.191-stock-reconstruction/`. The `kernel6` tree is historical experiment #6, not the primary target. The two unresolved 16-byte spans at `+168..+183` and `+248..+263` remain represented as unknown byte arrays in the active `drivers/usb/mtu3/mtu3.h` solely to preserve the measured offsets; their field meanings still require Image-backed recovery. The Xiaomi tree remains comparison evidence only.

The live stock Android DT has `/usb0@11201000` with `dr_mode="otg"`, `maximum-speed="super-speed"`, `mediatek,usb3-drd`, `usb-role-switch`, and `mediatek,force-vbus`; it has no `extcon` property. Together with the direct probe property→store mapping and init's reads, this proves the statically selected role-switch path for this DT: manual mode is false and role-switch is true, so extcon initialization is skipped.

## Recovered BL8000 `ssusb_mtk` layout

`otg_switch` begins at `ssusb+96` (init computes that at `0xc2d240`). The notifier callbacks, work handlers, and probe disassembly (`early-boot/ssusb-otg-work-notifiers.s`, `mtu3-probe.s`) establish these offsets:

| Member / evidence | `ssusb` offset | Confidence |
|---|---:|---|
| `otg_switch.vbus_nb` / `vbus_work` | `+112` / `+136` | Direct extcon notifier registration and work initialization |
| Unidentified 16-byte gap after `vbus_work` | `+168..+183` | Required by event address `+184`; contents unresolved |
| `otg_switch.vbus_event` | `+184` | Callback stores event at notifier-relative `+72`; worker reads at work-relative `+48` |
| `otg_switch.id_nb` / `id_work` | `+192` / `+216` | Direct notifier registration and `container_of(work, ..., 120)` |
| Unidentified 16-byte gap after `id_work` | `+248..+263` | Required by event address `+264`; contents unresolved |
| `otg_switch.id_event` | `+264` | Callback stores event at notifier-relative `+72`; worker reads at work-relative `+48` |
| `otg_switch.role_sw` | `+272` | Role-register result store and unregister load |
| `role_sw_used`, `is_u3_drd`, `manual_drd_enabled` | `+280`, `+281`, `+282` | Direct property stores and init reads |
| `sw_state`, `latest_role`, `op_mode` | `+284`, `+288`, `+292` | State-bit update and role-callback state writes/reads; names align with BL8000 tree |
| `ssusb.dr_mode` / `u3p_dis_msk` | `+296` / `+312` | Probe stores `usb_get_dr_mode`; probe log passes both |
| `force_vbus`, `noise_still_tr`, `uwk_en` | `+328`, `+329`, `+330` | Probe property stores and source member order |
| `uwk`, `uwk_reg_base`, `uwk_vers` | `+336`, `+344`, `+348` | Source member order plus stock accesses |
| `clk_on`, `clk_mgr`, `spm_mgr` | `+352`, `+353`, `+354` | Probe stores `clk-mgr`/`spm-mgr` at `+353/+354` |
| `dp_work` | `+360` | `ssusb_dp_pullup_work` subtracts `0x168` from work pointer to recover `ssusb` |

The two gaps are measured and represented as explicit unknown 16-byte arrays in the separate reconstruction header. `sources/bl8000-linux-4.19` is a Xiaomi reference worktree and remains unmodified; the #103 tree is a clean control and also remains unmodified. This representation is provisional: the bytes may contain fields, and their semantics still need recovery. No build was run.

## Role callback state machine

The stock symbol `ssusb_role_sw_set` is at `0xc2d678`; its arguments are `x0=struct device *`, `w1=enum usb_role`. It reads `ssusb` from device driver data, stores requested role at `ssusb+288`, then checks `ssusb+292` (operation mode). Value `1` takes the normal path; any other value returns without switching. This is consistent with `op_mode` being initialized to NORMAL at `+292` in `ssusb_otg_switch_init`.

The machine code handles VBUS first, then ID/host state:

1. Compare role `USB_ROLE_DEVICE` (`2`) with bit 1 of `sw_state` at `ssusb+284`. If they differ, DEVICE enters the VBUS-valid path. Its inline machine sequence calls `ssusb_set_force_vbus(ssusb, true)` at `0xc2d818`, `pm_stay_awake(dev)` at `0xc2d820`, `mtu3_start(ssusb->u3d)` at `0xc2d828`, and sets bit 1 at `0xc2d82c..0xc2d834`. The reverse transition calls the `MTU3_VBUS_OFF` mailbox path and performs clock/PHY/resource shutdown when the corresponding manager flags are set.
2. Compare role `USB_ROLE_HOST` (`1`) with bit 0 of `sw_state` at `ssusb+284`. If they differ, HOST enters the host-enable path and sends `MTU3_ID_GROUND`; leaving HOST sends `MTU3_ID_FLOAT` after the one-time/delayed transition path. The callback uses `clk_mgr`/`spm_mgr` gates for optional clock, PHY, host, and power-resource operations.

This matches the state names/order in the BL8000 comparison source, but the claims above come from stock instructions and values, not from the Xiaomi worktree. `ssusb_set_mailbox` is partially inlined at constant-state callsites, so absence of a call instruction to that symbol does not imply that the mailbox branch is absent. The complete callback listing is `early-boot/ssusb-role-switch.s`; the bounded notifier/work/cleanup functions are `early-boot/ssusb-otg-work-notifiers.s`.

## Comparison source (not source of truth)

The #103 comparison tree implements `ssusb_role_switch_register()` by installing `ssusb_role_switch_set/get`, calling `usb_role_switch_register`, checking `IS_ERR`, and then invoking setter with `USB_ROLE_NONE`. Its setter first sends `MTU3_VBUS_OFF`, then sends `MTU3_ID_FLOAT` for NONE, `ID_FLOAT` plus `VBUS_VALID` for DEVICE, or `ID_GROUND` for HOST. The factory binary confirms init's role-switch branch and initial NONE call, but the role callback is not stock-equivalent to this simple mailbox sequence: its actual transition flow and outstanding control-flow gaps are recorded in `early-boot/ssusb-role-switch-state-machine-20261201.md`. The #103 source remains comparison evidence only.

## Symbols / arguments added to reconstruction ledger

| Symbol | Image offset | Observed arguments / effect |
|---|---:|---|
| `ssusb_otg_switch_init` | `0xc2d190` | `x0=ssusb`; registers works; branches based on bytes `+282`, `+280` |
| `usb_role_switch_register` | `0xc7f088` | `x0=ssusb->dev`, `x1=&stack_desc`; result stored `[ssusb+272]` |
| `ssusb_role_sw_set` | `0xc2d678` | Prototype `int (struct device *, enum usb_role)`; init caller at `0xc2d380`: `x0=ssusb->dev`, `w1=USB_ROLE_NONE(0)` |
| `devm_extcon_register_notifier` | `0xe2c29c` | `x0=dev`, `x1=edev`, `w2=cable id (1,2)`, `x3=notifier` |
| `extcon_get_state` | `0xe2a7a4` | `x0=edev`, `w1=cable id (2 then 1)` |
| `ssusb_set_mailbox` | `0xc2cb84` | Extcon init path `x0=otg_switch`, `w1=1` (`ID_FLOAT`) |
| `ssusb_set_force_vbus` | `0xc226e8` | Extcon VBUS path `x0=ssusb`, `w1=1` |
| `mtu3_start` | `0xc25a14` | Extcon VBUS path `x0=ssusb` |

## Extcon notifier callback exact-offset closure (2026-12-11)

The saved Ghidra 12.2 project was reopened with `-readOnly -noanalysis`; no
Image import or auto-analysis was performed. Exact init stores connect the two
CFI thunks to their notifier blocks:

| Path | Init store / notifier base | CFI thunk → callback body | Callback writes event | Queued work |
|---|---:|---|---:|---:|
| VBUS (cable 1) | `0xc2d29c`, `ssusb+112` | `0xffffff8009265d0c` → `0xffffff8008cade1c` | `x0+0x48 = ssusb+184` (`vbus_event`) | `queue_work_on(8, system_power_efficient_wq, x0+0x18)` = `ssusb+136` (`vbus_work`) |
| ID (cable 2) | `0xc2d2c4`, `ssusb+192` | `0xffffff8009265ca0` → `0xffffff8008cade48` | `x0+0x48 = ssusb+264` (`id_event`) | `queue_work_on(8, system_power_efficient_wq, x0+0x18)` = `ssusb+216` (`id_work`) |

Both callback bodies have signature-compatible behavior for
`notifier_call(nb, event, data)`: `x0=notifier_block *`, `x1=event`, the third
argument is unused; they store `x1` at `nb+72`, queue the corresponding work
at `nb+24` through stock `queue_work_on` (`0xffffff800824e1b8`), and return
zero. The exact CFI branch targets and decompiler/listing exports are saved in
`early-boot/ssusb-extcon-notifier-pseudocode-20261211.txt` (SHA-256
`357e757fbcb3688f3537c6d776fa4e4af6cde36d98ee11f115e08129e20e16d8`). The
bounded scalar census is
`early-boot/mtu3-otg-offset-scalar-census-20261211.txt` (SHA-256
`56659b7b4dd649f99e7c4425de14de414f5f24ca4c0c054f524a30c2bbfd4d9d`).

This establishes that the two `+0x48` stores are event writes relative to
notifier-block pointers, not accesses to either 16-byte unknown interval.
The remaining intervals at `ssusb+168..+183` and `ssusb+248..+263` remain
unresolved; these callbacks do not prove that the bytes are merely padding or
that no other caller accesses them. No source field names were inferred for
those intervals. No build/test/device/flash operation.

All symbol offsets above are Image-relative; with the established kernel virtual base, VA is `0xffffff8008080000 + offset`. The underlying listing and KALLSYMS extraction should be retained alongside this note. No device interaction, build, or flash was performed.

Layout status update (2026-12-11): the two spans described above as
unresolved are `ANDROID_KABI_RESERVE(1/2)` at the end of each embedded
`work_struct`, not standalone OTG members. The active `mtu3.h` duplicate
placeholders have been removed. See the later
`ssusb-otg-gap-work-layout-review-20261211.md` and its saved Image export.

## Work-item adjacency follow-up (2026-12-11)

Exact read-only Image exports now cover `ssusb_otg_switch_init`, both work
handlers, and `ssusb_otg_switch_exit`; see
`ssusb-otg-gap-work-layout-review-20261211.md`. Init fully initializes the
32-byte VBUS/ID `work_struct` ranges (`ssusb+0x88..0xa7` and
`ssusb+0xd8..0xf7`); event fields remain at `+0xb8` and `+0x108`. None of
those four functions explicitly accesses the intervening intervals
`+0xa8..0xb7` or `+0xf8..0x107`. These remain semantically unresolved; no
padding/unused claim is made. The all-Image immediate census is only a
candidate generator because it does not resolve register-base provenance.
Continue by narrowing it to the exact MTU3 function set and tracing each base
register. No source layout change, build, test, or device operation.
