# Factory USB role-switch endpoint closure

Date: 2026-12-05  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Live factory DTB SHA-256: `44f29a20fca188932955bf6db6ec6699462e32cd5aaf40ea0cc809b2f254d854`  
Active reconstruction: `sources/linux-4.19.191-stock-reconstruction/`

## Factory DT binding

The saved factory runtime DT, `diagnostics/hardware/device-tree-live.dtb`,
contains:

- `/usb0@11201000`, `compatible = "mediatek,mtu3"`, `dr_mode = "otg"`,
  `usb-role-switch`, and phandle `0xcc`.
- `/extcon_usb`, `compatible = "mediatek,extcon-usb"`, `dev-conn = <0xcc>`,
  `charger = <0xca>`, and `mediatek,bypss-typec-sink = <1>`.

The DTB-to-DTS conversion is saved as `diagnostics/hardware/device-tree-live.dts`
(SHA-256 `98929fe92be126321e4df6bd0e2ec4c9d674beabf5ff1b0a57bb6930d2e4e9e4`).
The existing factory main-DTB/DTBO review establishes the static SSUSB
description against the official firmware and identifies the difference
between that static pair and runtime fixups. Thus the factory runtime DT
directly binds the extcon driver's `dev-conn` to the MTU3 role-switch device;
this endpoint relationship is observed, not borrowed from the Xiaomi DTS.

## Built-in selection cross-check

The captured factory config (`diagnostics/android-stock-boot-20261130/kernel-config.txt`,
SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`)
sets `EXTCON_MTK_USB=y`, `USB_MTU3=y`, `USB_MTU3_DUAL_ROLE=y`,
`USB_ROLE_SWITCH=y`, `TCPC_CLASS=y`, `TCPC_MT6360=y`,
`MTK_USB_TYPEC=y`, and `MTK_USB_TYPEC_U3_MUX=y`. These are built-in, not
module-only, selections for the route above. The active reconstruction
`bl8000_initramfs_defconfig` (SHA-256
`8a8b52fbfa8ff786305aa2309df3d50da13d7d82657ccb4df9ec3fbb2e5d822c`)
selects the same route symbols. This compares only the listed USB role path
selectors; it does not close the full stock/candidate configuration delta or
the complete UFS/boot dependency closure.

## Image-to-source control flow

The exact Image and already-saved bounded listings establish this chain:

1. `mtu3_probe` parses `usb-role-switch=true` and `manual-drd=false`. Its
   OTG route calls `ssusb_gadget_init`, then `ssusb_otg_switch_init`.
2. `ssusb_otg_switch_init` registers `usb_role_switch` with callbacks
   `ssusb_role_sw_set/get`, permits userspace control, and invokes the setter
   once with `USB_ROLE_NONE`. The factory DT selects this registration branch.
3. `mtk_usb_extcon_probe` follows its `dev-conn` phandle to the SSUSB platform
   device, builds the `"usb0-role-switch"` device-connection endpoint, calls
   `device_connection_add`, and obtains the handle with
   `usb_role_switch_get`. Probe then initializes its extcon, VBUS, charger,
   ID-pin and TCPC paths. The bounded Image review records error and
   nonfatal-init policy.
4. The MTK extcon role worker updates the cable state and calls
   `usb_role_switch_set_role` for DEVICE/HOST/NONE. Power-supply and TCPC
   notifier callbacks feed that worker. The worker's exact state transitions,
   notifier argument layouts and the role-switch core's callback/cache/uevent
   behavior are documented in the linked reports below.
5. On DEVICE, `ssusb_role_sw_set` performs its factory sequence including PHY
   mode, PHY/IP power, optional force-VBUS, wake reference and `mtu3_start`.
   OTG gadget setup initially stopping the UDC is therefore expected; later
   role activation is driven through the extcon→role-switch path.

## Function/address/ABI ledger

| Factory Image offset / VA | Symbol | Observed ABI and role in chain |
|---|---|---|
| VA `0xffffff8008ca2b8c` | `mtu3_probe` | `x0=platform_device *`; parses SSUSB DT fields and chooses OTG initialization. |
| VA `0xffffff8008ca67dc` | `ssusb_gadget_init` | `x0=ssusb_mtk *`; allocates/initializes gadget controller and stops it for OTG. |
| Image `0xc2d190` | `ssusb_otg_switch_init` | `x0=ssusb_mtk *`; initializes work, registers role switch or selects alternate route. |
| Image `0xc2d678` | `ssusb_role_sw_set` | `x0=device *`, `w1=enum usb_role`; DEVICE/HOST/NONE state transition callback. |
| Image `0xc7ee68` | `usb_role_switch_set_role` | `x0=usb_role_switch *`, `w1=enum usb_role`; mutex, callback, role cache and success uevent. |
| VA `0xffffff8008ba7354` | `mtk_usb_extcon_probe` | `x0=platform_device *`; parses `dev-conn`, registers endpoint and initializes charger/TCPC paths. |
| Image `0xb2722c` | `mtk_usb_extcon_update_role` | `x0=work_struct *`; derives role work, updates extcon cable state, requests USB role and stores `c_role`. |
| Image `0xb27dd8` | power-supply notifier | `x0=notifier_block *`, `w1=event`, `x2=power_supply *`; queues DEVICE for accepted charger properties. |
| Image `0xb27f84` | TCPC notifier | `x0=notifier_block *`, `w1=event`, `x2=tcp_notify *`; handles VBUS, Type-C state, and DR_SWAP. |

`Image` values above are offsets from the factory Image base `0xffffff8008080000`
unless explicitly marked VA. They are retained alongside the exact bounded
assembly in the referenced reports; the table is a navigation/index aid, not
a replacement for those listings.

## Role-work queue ordering boundary

The role worker is not run inline by the TCPC notifier: `mtk_usb_extcon_set_role`
allocates a work record and queues it on `extcon_wq`; the factory probe creates
that queue as `extcon_usb`. In the active 4.19 headers,
`create_singlethread_workqueue(name)` expands to `alloc_ordered_workqueue`, so
one worker processes its queued role records serially. This preserves the
explicit `NONE` then `DEVICE`/`HOST` enqueue order in a DR_SWAP callback and
prevents simultaneous execution of two role workers on that queue.

It does not prove complete race freedom: TCPC/PSY notifiers can enqueue from
different contexts, and their checks of `extcon->c_role` occur before the
worker updates it. A new notification may therefore make a decision using a
role whose preceding work is still queued. Image-to-source equivalence of
that concurrency behavior and event timing remains open; no locking or
coalescing has been inferred or added.

Image review paths and hashes:

- `extcon-probe.s`, SHA-256
  `0946056a5283d3bd6b227843bbba53fb11151f8d9822655eb64589fc97144115`;
  source closure: `extcon-probe-source-closure-20261204.md`.
- `ssusb-otg-switch-init.s`, SHA-256
  `a00f712a3d20f80b1d597ca0b4634e573bfdf4d2a33b85261c6e189a5b23215d`;
  source route: `ssusb-otg-switch-init-analysis-20261201.md`.
- Role worker and notifier paths: `extcon-update-role-source-review-20261203.md`.
- MTU3 role state machine: `ssusb-role-switch-state-machine-20261201.md`.
- Generic role-switch API: `usb-role-switch-core-source-closure-20261204.md`.
- Initial MTU3/gadget dispatch: `mtu3-probe-startup-route-review-20261202.md`
  and `ssusb-gadget-init-source-review-20261202.md`.

## What this closes and what remains open

Closed at static source/DT level: the factory DT contains a concrete extcon
consumer and links it to the MTU3 role-switch endpoint; the Image contains the
matching provider/consumer registrations and the later DEVICE activation
callback. The previously open question “is MTK extcon merely a Xiaomi
reference, or part of the BL8000 factory DT path?” is answered: it is part of
that factory path.

Still open: exact LK-final DT bytes and role-producer state on attempt #103;
whether all factory extcon/TCPC providers probed successfully in that run;
complete instruction/compiler parity of extcon, T-PHY and MTU3 callers;
factory config/provider/initcall closure; and proof of ACM function bind,
enumeration and watchdog handoff for a factory-equivalent reconstructed
Image. #103's observed configfs ACM+RNDIS session is evidence for that
reconstructed test image only, not for factory FASTMETA or factory role state.

This is static evidence integration only. No source code, build, test, phone,
boot or flash operation was performed.
