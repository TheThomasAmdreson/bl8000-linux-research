# MTU3 USB 3.x D+ pull-up work path

## Exact factory Image evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The raw listings are saved in `ssusb-dp-pullup-helper-20261201.s` and
`mtu3-irq-and-dp-pullup-call-20261201.s`.

| Image offset | KALLSYMS symbol | Recovered behavior |
|---:|---|---|
| `0xc22838` | `ssusb_phy_dp_pullup` | Logs through `_dev_info`, then calls `queue_work_on(8, system_power_efficient_wq, ssusb + 0x168)`; `8` is `WORK_CPU_UNBOUND`. |
| `0xc235c8` | `ssusb_dp_pullup_work$3b0e3d99929c94bf1a9222bcb8a5e054` | `container_of(work, ssusb_mtk, dp_work)`; selects `ssusb->phys[0]`, calls `phy_set_mode_ext(phy, PHY_MODE_USB_DEVICE, 5)`, waits 50 ms, then calls the same API with submode 6. |
| `0x11e842c` | `ssusb_dp_pullup_work...cfi_jt` | CFI jump-table address stored as the work callback by probe initialization. |
| `0xc272d0` | inside `mtu3_irq` | Calls `ssusb_phy_dp_pullup(mtu->ssusb)` when `udev_speed >= MTU3_SPEED_SUPER` (constant 4); then continues to link setup. |

Call targets resolve in exact factory KALLSYMS: `phy_set_mode_ext` at raw
`0x604678`; `queue_work_on` at raw `0x1ce1b8`; global
`system_power_efficient_wq` at raw `0x1cf31f8`. The worker's function-pointer
CFI thunk is named in the table and the stored pointer is exactly
`ssusb_dp_pullup_work`'s thunk.

## Source restoration

The stock reconstruction lacked the worker, queueing helper, probe-time
`INIT_WORK`, declaration and SuperSpeed callsite. Restored in:

- `drivers/usb/mtu3/mtu3_plat.c`: submodes 5/6, 50 ms delay, info log and
  `queue_work(system_power_efficient_wq, ...)`; initialize `dp_work` only on
  successful probe completion.
- `drivers/usb/mtu3/mtu3.h`: declare `ssusb_phy_dp_pullup`.
- `drivers/usb/mtu3/mtu3_core.c`: queue the work for negotiated
  `udev_speed >= MTU3_SPEED_SUPER` (value 4), at the Image-confirmed IRQ point before
  EP0/link setup.

This is a later USB enumeration path, not a prerequisite for initial probe or
USB ACM enumeration. It is included because the source reconstruction must
match stock behavior beyond the first boot handoff.

## Remaining

The complete MTU3 IRQ and probe CFG/source parity, all worker lifetime and
shutdown interactions, and the broader boot/USB ACM/watchdog audit remain
open. No build, phone operation, reboot or flash was performed.
