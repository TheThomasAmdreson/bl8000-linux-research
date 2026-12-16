# MTU3 probe `device_enable_async_suspend()` flag — factory Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Caller: `mtu3_probe()` at `0xffffff8008ca2b8c`; checked sequence
`0xffffff8008ca2ec8..0xffffff8008ca2ee0`.  
Active source: `drivers/usb/mtu3/mtu3_plat.c`, `include/linux/device.h`,
`include/linux/pm.h`.

## Checked branch

After the ignored return from `__pm_runtime_resume(dev, 4)` at
`0xffffff8008ca2ec8`, the Image reads the 16-bit flags halfword at
`pdev+0x13c` (`dev+0x12c`). At `0xffffff8008ca2ed0` it tests bit 3; if set,
it leaves the field unchanged. If clear, `0xffffff8008ca2ed4..0xffffff8008ca2ed8`
OR bit 1 and stores the halfword. Execution then continues to the first
resource-enable call at `0xffffff8008ca2ee0` (`regulator_enable(vusb33)`).
This is the inlined `device_enable_async_suspend(dev)` call.

Active `include/linux/device.h:1179–1183` performs exactly
`if (!dev->power.is_prepared) dev->power.async_suspend = true`. In active
`include/linux/pm.h:585–595`, the first packed flags order places
`async_suspend` at bit 1 and `is_prepared` at bit 3 after `power_state` and
`can_wakeup`; the bits match the Image read/test/OR sequence. This call follows
`pm_runtime_get_sync()` and precedes `ssusb_rscs_init()` in active
`mtu3_plat.c:505–512`, matching the Image order. No source discrepancy or
patch is indicated.

The caller listing used is `mtu3-probe.s`, SHA-256
`f993ea37dc75de5623361ac4fb948022a6acc7f039c2eea7e15b1dc6b43df07d`; the
relevant instructions are also preserved in
`mtu3-probe-image-refs-pseudo-20261213.json`. Active `device.h` SHA-256:
`8d2513a1ee3e516a0702077a31104027ab92bb6f209f0d5a90a9a9071ba0efe9`;
active `pm.h` SHA-256:
`da4f57b8558a566e2c13b810b3ea00245099e1dd04a2ffabd25b42ccd209658c`.

## Limits

This proves the inline test-and-set source semantics and call order. It does
not establish the runtime `is_prepared` value at MTU3 probe, nor any later
system-suspend scheduling behavior. It does not change the finding that the
PM-get return is ignored and `ssusb_rscs_init()` is entered at the next call
site. Row 66 remains Partial. Static only; no build, test, config generation,
device operation, boot, or flash was performed.
