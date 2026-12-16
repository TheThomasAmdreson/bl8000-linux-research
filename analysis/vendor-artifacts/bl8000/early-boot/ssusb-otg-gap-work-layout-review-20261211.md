# SSUSB OTG work-item adjacency and Image-backed layout recovery

Date: 2026-12-11  
Authority: factory `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Ghidra project: `analysis/vendor-artifacts/bl8000/ghidra-project/`
(`bl8000-vendor-4.19-corrected`, program `vendor-4.19.Image`), read-only,
`-noanalysis`; no import, auto-analysis, device operation, build, or flash.

## Exact Image exports

| Function | VA / Image offset | Saved export | SHA-256 |
|---|---|---|---|
| `ssusb_otg_switch_init` | `0xffffff8008cad190` / `0x00c2d190` | `ssusb-otg-switch-init-image-export-20261211.txt` | `be61175db0ead6388805e4d832a5d100b9cdb8f73feab1d6c55ed8769f5ce6fc` |
| `ssusb_id_work` | `0xffffff8008cad430` / `0x00c2d430` | `ssusb-otg-work-exit-image-export-20261211.txt` | `1f43fba12154da381b13a4b10821e8558f420fa8c3f325b88e693cadd67d2f75` |
| `ssusb_vbus_work` | `0xffffff8008cad458` / `0x00c2d458` | same range export | same hash |
| `ssusb_otg_switch_exit` | `0xffffff8008cad4f0` / `0x00c2d4f0` | same range export | same hash |

The saved offsets are also named in `vendor-kallsyms-usb-20261130.txt`.
Ghidra's database function labels are unnamed `FUN_*`; names above are the
KALLSYMS identity cross-reference, not names invented by decompilation.

## Confirmed initialization and work layout

`ssusb_otg_switch_init(ssusb)` receives the `ssusb` pointer in `x0`. Its exact
stores initialize two complete 32-byte `work_struct` objects:

* VBUS work at `ssusb+0x88..0xa7` (`+136..+167`): pending data, list links,
  and callback pointer. The callback pointer is the CFI thunk for
  `ssusb_vbus_work`.
* ID work at `ssusb+0xd8..0xf7` (`+216..+247`): the same `work_struct`
  components, with callback pointer for `ssusb_id_work`.

This fits the independently established notifier/event fields: VBUS notifier
at `ssusb+112`, VBUS event at `+184`; ID notifier at `+192`, ID event at
`+264`. The notifier callbacks store the event at notifier-relative `+72`,
and the workers consume it at work-relative `+48`.

The exact work handlers recover the expected containing structures and call
the mailbox with the expected event values. `ssusb_otg_switch_exit()` cancels
work at `ssusb+0xd8` and `ssusb+0x88`, unregisters the role switch, and removes
the device attribute group. In these four exact function bodies, no access
treats either reserve interval as an independent `otg_switch_mtk` field:

* `ssusb+0xa8..0xb7` (`+168..+183`), between VBUS `work_struct` and
  `vbus_event`;
* `ssusb+0xf8..0x107` (`+248..+263`), between ID `work_struct` and
  `id_event`.

The 16-byte spans are now explained by the embedded `struct work_struct`, not
by extra `otg_switch_mtk` fields. In this Linux 4.19 tree,
`include/linux/workqueue.h` appends `ANDROID_KABI_RESERVE(1)` and
`ANDROID_KABI_RESERVE(2)` to `struct work_struct`; each expands to a `u64` in
`include/linux/android_kabi.h`. With factory `CONFIG_LOCKDEP` disabled, the
work layout is 8-byte atomic data + 16-byte list head + 8-byte callback +
16-byte KABI reserve = `0x30` bytes. That exactly spans `ssusb+0x88..0xb7`
and `ssusb+0xd8..0x107`, placing `vbus_event` at `+0xb8` and `id_event` at
`+0x108`. The two former `u64[2]` fields in `mtu3.h` duplicated those reserve
slots and have been removed. The reserve slots have ABI-preservation meaning,
not MTU3-specific runtime semantics.

Pointer provenance also resolves the apparent mailbox `+0xf8` accesses:
`ssusb_set_mailbox` receives `otg_switch_mtk *` (`ssusb+0x60`), recovers the
`ssusb` base as `param_1-0xc`, and obtains `u3d` from `param_1[-0xb]`; the
case-3 `+0xf8`, `+0x508`, and `+0xa0` accesses are therefore relative to
`struct mtu3 *`, not either work item or the `ssusb` gaps. The role callback
and the exact notifier/work/exit bodies likewise contain no accesses to the
reserve bytes as independent `otg_switch_mtk` fields. This closes the two
layout questions while leaving the broader MTU3 source/caller and loading
audit open.

The focused read-only Ghidra export covering probe/remove, mailbox, role,
notifier, work, sysfs callbacks, and teardown is retained at
`ssusb-otg-layout-provenance-image-export-20261211.txt` (SHA-256
`1ff32ea2887c97b1311f64a24d5bf3bd1b6a854ccae7d54faeecf8f5f56711b0`). The
mailbox entry is `0xffffff8008cacb84`; its first parameter is the OTG-switch
pointer, `param_1[-0xc]` recovers the containing `ssusb_mtk`, and
`param_1[-0xb]` loads `ssusb_mtk.u3d`. Its `u3d+0xf8`, `u3d+0x508`, and
`u3d+0xa0` references therefore cannot name the two work-item reserve slots.
The active header after removing the duplicated arrays has SHA-256
`a9c4796b2c580c3da8de534aebcf713c8b8347c33a78fee958d69c4cc5a6560b`.

## `mtu3_remove()` teardown parity

The same export closes the exact remove branch at
`0xffffff8008ca34d8` (`mtu3_remove` in KALLSYMS). Image loads the platform
driver data from `pdev+0xc8`, then dispatches the `ssusb->dr_mode` value at
`ssusb+0x128`: PERIPHERAL (`2`) calls gadget exit; HOST (`1`) calls host exit;
OTG (`3`) calls OTG-switch exit, gadget exit, then host exit. Any other value
returns `-EINVAL` immediately. Successful branches converge on shared-resource
exit, synchronous runtime-PM put, runtime-PM disable, and return zero. The
active `mtu3_plat.c::mtu3_remove()` has the same branch values and ordering,
including the invalid-mode early return. This is bounded Image/source parity
for remove; it does not close probe-success, deferred suppliers, or boot-time
role/ACM behavior.

## Source mismatch corrected from notifier Image

The exact VBUS and ID notifier bodies at `0xffffff8008cade1c` and
`0xffffff8008cade48` both perform, in order: store event `x1` at `nb+0x48`,
load `system_power_efficient_wq`, set `w0=8`, pass work at `nb+0x18`, and call
the exact Image target `queue_work_on` at `0xffffff800824e1b8`; return value is
ignored and callback returns zero. The active reconstruction previously used
`schedule_work()`, which queues on `system_wq` and does not preserve the
observed workqueue/CPU selection. Corrected
`drivers/usb/mtu3/mtu3_dr.c::ssusb_id_notifier()` and
`ssusb_vbus_notifier()` to call
`queue_work_on(8, system_power_efficient_wq, &..._work)` and added the direct
`linux/workqueue.h` include. This is an Image-backed source correction; it is
not compiled or runtime-tested because builds/tests are disallowed before the
loading audit completes.

## Wide immediate census and limitation

`mtu3-gap-offset-access-census-20261211.txt` is a read-only all-instruction
census of candidate immediates (`0xa8..0xb7`, `0xf8..0x107`, and the equivalent
`otg_switch`-relative candidate ranges `0x48..0x57`, `0x98..0xa7`). SHA-256:
`3261f653f808753927ce5ee1d093dc4948431bbc12e818153c0e4bfb285a48c0`.
It is a candidate generator only: scalar values can be stack offsets,
constants, or fields of unrelated objects, and register base provenance is not
resolved by this census. For example, the mailbox's `0xf8` and `0xa0` accesses
are through the `u3d`/gadget pointer, not evidence about the `ssusb` gaps.

The script used to produce it is
`analysis/scripts/InspectMtu3GapAccesses.java`. Do not interpret raw match
counts as field references. Next, constrain candidate instructions to the
stock MTU3 function set and prove base-pointer provenance (including
container-of adjustments); then continue the full probe/defer and exact #103
FDT/LK watchdog attribution. Overall boot-loading audit remains incomplete.

## Factory sysfs group and endpoint-slot mode follow-up (2026-12-11)

The saved init export `ssusb-otg-switch-init-image-export-20261211.txt`
confirms a call to the generic sysfs group creator with `(dev->kobj, 0,
`&ssusb_dr_group)` before the manual-DRD/role-switch/extcon selection. The
call target is `0xffffff80084b337c`; the group is
`0xffffff8009b14890` and the attrs array is `0xffffff8009e968e0`. A
nonzero return only produces `error creating sysfs attributes`; initialization
continues. The exact group descriptor, attrs array, three attribute objects,
and their CFI callback targets are retained in the `ssusb-dr-group-*-image-20261211.txt`
and `ssusb-dr-group-cfi-targets-image-20261211.txt` files. The attributes are
`mode`, `max_speed`, and `saving`, each mode 0644. The exit export removes the
group after canceling ID/VBUS work and unregistering the role switch.

Callback pointer/entry ledger (all callback ABIs are the standard sysfs
`show(dev, attr, buf)` / `store(dev, attr, buf, count)`):

| Attribute | Attr object / name pointer | Callback | CFI thunk → Image body |
|---|---|---|---|
| `mode` | `0xffffff8009e84940` / `0xffffff8009798e96` | show | `0xffffff80092741f0` → `0xffffff8008cad540` |
| `mode` | same | store | `0xffffff8009267430` → `0xffffff8008cad570` |
| `max_speed` | `0xffffff8009e96900` / `0xffffff80097b7d53` | show | `0xffffff8009274bf4` → `0xffffff8008cadc10` |
| `max_speed` | same | store | `0xffffff8009267724` → `0xffffff8008cadc54` |
| `saving` | `0xffffff8009e96920` / `0xffffff80098c4e44` | show | `0xffffff8009274b8c` → `0xffffff8008cadd34` |
| `saving` | same | store | `0xffffff8009267520` → `0xffffff8008cadd68` |

The group and attrs pointers are directly decoded from Image data; thunk-to-
body pairs are confirmed by the retained CFI target map and branch
instructions. Attribute object bytes independently encode mode `0644`.

The exact callback bodies in `ssusb-dr-sysfs-callbacks-image-export-20261211.txt`
establish:

* `mode` reads `ssusb->otg_switch.op_mode`. Store parses base-10 signed int,
  returns `-EINVAL` on parse/invalid value, and accepts enum values 0..3.
  Values map to NONE / preserve current role / HOST / DEVICE. It temporarily
  sets operation mode NORMAL, applies `ssusb_role_switch_set()`, then restores
  the old latest role and requested mode. Writing the current mode returns
  `count` without switching.
* `max_speed` reads `mtu+0x5a8` through `usb_speed_string()`. Store recognizes
  the exact prefixes `super-speed-plus` (16 bytes), `super-speed` (11),
  `high-speed` (10), and `full-speed` (10), maps them to USB speed values
  6/5/3/2, and writes both `mtu+0x5a8` and `gadget+0xfc`; other input returns
  `-EFAULT`.
* `saving` reads/writes a 32-bit value at `mtu+0x5b8`, formats decimal, and
  accepts only 0..2. Store uses base-10 parsing and emits `slot mode %d`.

The endpoint enable disassembly at Image offset `0x00c2a5d4` independently
reads `mtu+0x5b8`, but only after the initial slot is nonzero and the speed
field compares unsigned >= 4 (`cmp #4; b.lo` skips the path). Value 1 forces
`mep->slot=0`; value 2 forces `mep->slot=4`; other values leave the prior
controller slot intact. This is equivalent to `g.speed > USB_SPEED_HIGH` for
the Linux 4.19 enum (including its otherwise unused WIRELESS value 4), not a
strict `>= USB_SPEED_SUPER` test. The active source now applies that exact
numeric condition. This section corrects the earlier endpoint review's
incomplete statement that slot simply derives from the controller slot; the
prior bounded endpoint register/configuration conclusions remain unchanged.

Source restoration now adds the three sysfs callbacks/group and init/exit
operations to `mtu3_dr.c`, plus `ep_slot_mode` after the independently
established gadget-ready bit in `mtu3.h`, and the mode-dependent slot override
in `mtu3_gadget.c`. This is a static source correspondence only; no compile,
test, config generation, runtime boot, or flash was performed. Other MTU3 and
overall boot-loading gaps remain open.

## Role callback, notifier and mailbox pointer provenance (2026-12-11)

The role-switch callback receives `dev`, loads `ssusb` from `dev->driver_data`,
and directly accesses `ssusb+0x11c` (`sw_state`), `+0x120` (`latest_role`),
`+0x124` (`op_mode`), `+0x128` (`dr_mode`), and manager flags at `+0x161` and
`+0x162`. Its bounded instruction body has no accesses to either candidate
interval `ssusb+0xa8..0xb7` or `ssusb+0xf8..0x107`.

Notifier/work container provenance: the VBUS notifier is at `otg+0x10`, its
work object at `otg+0x28` (`ssusb+0x88`), and its event at `otg+0x58`
(`ssusb+0xb8`). The ID notifier is at `otg+0x60`, its work at `otg+0x78`
(`ssusb+0xd8`), and its event at `otg+0xa8` (`ssusb+0x108`). Each notifier
stores at `nb+0x48` and queues `nb+0x18`; each worker reads event at
`work+0x30` and subtracts its work offset to recover the containing
`otg_switch`. The mailbox's apparent `+0xf8` and `+0xa0` references are based
on `u3d`/gadget pointers, not `ssusb` or `otg_switch`.

This closes the concrete candidate references in these examined bodies.
The final member interpretation comes from the exact containing `work_struct`
layout and KABI declarations above, not from broad-census match counts.
Broad-census counts remain candidate-only and must not be used as a
field-reference count.
