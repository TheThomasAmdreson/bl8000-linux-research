# MTK USB extcon notifier callbacks: bounded Image/source closure

Date: 2026-12-04  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Exact listing: `extcon-notifiers-stock-disassembly-20261203.s`, SHA-256 `be8c02131e674d55b856da6a405d7b168ccd7611a418dcf0b470e950aad2fc2a`  
Compared active source: `sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/extcon/extcon-mtk-usb.c`, SHA-256 `0f83dfc5910c7a80a0f992e2c0db977df9183af10cb97a0f7248d7fa14ca5456`.

## Power-supply callback

Image body starts at file offset `0xb27dd8` (VMA `0xffffff8008ba7dd8`). ABI: `x0=notifier_block *`, `w1=event`, `x2=power_supply *`; extcon is `nb-0x88`, with `usb_psy` at `+0x80`, notifier at `+0x88`, current role at `+0x18`. The Image returns 0 (`NOTIFY_DONE`) for event mismatch, supply mismatch, property failures and all normal paths.

The Image requests property IDs 4 (ONLINE), 5 (AUTHENTIC), and 58 (`0x3a`, USB_TYPE), in that order. ONLINE failure stops. AUTHENTIC failure stores zero and continues. USB_TYPE failure stops. It logs all three, returns for nonzero AUTHENTIC, then returns unless role is NONE (numeric 2), ONLINE is true, and `(USB_TYPE | 2) == 6`. On acceptance it allocates 0x98 bytes, stores extcon at allocation `+0`, initializes delayed work at `+8` (timer at `+0x38`), stores desired DEVICE role 1 at `+0x90`, and queues on CPU 8 using extcon workqueue `+0x20` with delay 0.

The active source requests the same properties and follows the same error/authenticity/online/role/type decision and DEVICE queue shape. Its USB/CDP equality test uses `POWER_SUPPLY_TYPE_USB`/`POWER_SUPPLY_TYPE_USB_CDP`; in this vendor API these constants are 4/6, exactly the two values selected by the Image bit test. This property-value convention is distinct from the `POWER_SUPPLY_USB_TYPE_SDP/CDP` enum used by the probe's initial sample, whose Image comparison is `(value | 2) == 3`; the separate probe behavior is covered in `extcon-probe-source-closure-20261204.md`.

## TCPC callback

The callback's main body begins at Image offset `0xb27f84` (VMA `0xffffff8008ba7f84`); out-of-line switch targets extend through `0xb283a8`. ABI: `x0=notifier_block *`, `w1=event`, `x2=tcp_notify *`; extcon is `nb-0x130`, `dev` is at extcon `+0`, current role `+0x18`, workqueue `+0x20`, bypass-sink flag `+0x148`. The callback returns 1 (`NOTIFY_OK`) through its common return for all events.

Image event IDs and active `tcpm.h` enum agree: SOURCE_VBUS=9, TYPEC_STATE=14, DR_SWAP=17. The probe passes notifier mask `0x0e`, matching `TCP_NOTIFY_TYPE_VBUS | TCP_NOTIFY_TYPE_USB | TCP_NOTIFY_TYPE_MISC` (2|4|8).

- SOURCE_VBUS logs millivolts and calls `mtk_usb_extcon_set_vbus(bool)` with `mv != 0`; the active V1 adapter has that one-boolean ABI.
- TYPEC_STATE reads old/new/polarity bytes at offsets `+3/+4/+2`. The Image dispatches orientation for recognized new states and calls the mux helper with REVERSE for polarity 0, NORMAL otherwise, and NONE on detach. With factory `CONFIG_MTK_USB_TYPEC_U3_MUX=y`, the active callback selects the corresponding source branch.
- UNATTACHED→ATTACHED_SRC queues HOST. UNATTACHED→SINK (`ATTACHED_SNK`, `ATTACHED_NORP_SRC`, or `ATTACHED_CUSTOM_SRC`) queues DEVICE only when `bypss_typec_sink` is false. An attached old state in `{1,2,6,7}`→UNATTACHED queues NONE. The active comparisons use the same enum values and gate.
- DR_SWAP UFP (0) queues NONE then DEVICE unless current role is already DEVICE (1); DFP (1) queues NONE then HOST unless already HOST (0). The active code uses `c_role` and the same sequencing.

The Image's source, Type-C, and DR_SWAP branches and the active C callbacks therefore agree at the reviewed semantic CFG/API boundary. The initcall/probe order and worker implementation have separate reports. This closure does not establish compiler instruction parity, all surrounding notifier-chain internals, mux hardware success, #103 runtime execution, final FDT identity, or complete extcon driver parity. No build, test, phone operation, or flash was performed.
