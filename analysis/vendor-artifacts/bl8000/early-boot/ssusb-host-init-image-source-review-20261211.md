# SSUSB host-init Image/source review

Factory `vendor-4.19.Image` SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
`ssusb_host_init` begins at VA `0xffffff8008ca533c`, Image offset
`0x00c2533c`; next KALLSYMS symbol `ssusb_host_exit` begins at
`0xffffff8008ca5450`, giving a `0x114`-byte function span. Exact AArch64
listing: `ssusb-host-init-image-disassembly-20261211.s`, SHA-256
`023306acc3c7cc73cede144ead99ebe302abb37af90c01a089043f94c861079e`.
Listing is decoded from raw Image bytes wrapped as an AArch64 ELF and passed
to LLVM objdump; it is not a Ghidra export.

Comparison source `drivers/usb/mtu3/mtu3_host.c` SHA-256:
`8a741e7b432181a9fd45ab334655811ffc5d726d1eb5cdd132066452ac95bb77`.
The current source matches the bounded Image control flow and call sequence;
no source change was needed.

## ABI, fields and call targets

Arguments at entry are `x0=struct ssusb_mtk *ssusb` and
`x1=struct device_node *parent_dn`. Image loads `parent_dev=ssusb->dev` from
`ssusb+0`, `ippc_base` from `ssusb+0x18`, reads IPPC capability register
`ippc_base+0x24` (`U3D_SSUSB_IP_XHCI_CAP`), extracts U2 count from bits `[15:8]`
and U3 count from bits `[7:0]`, then stores them at `ssusb+0x130` and
`ssusb+0x134`, respectively. This is the inlined
`host_ports_num_get()`; the capability masks match
`mtu3_hw_regs.h` (`SSUSB_IP_XHCI_U2_PORT_NUM` and
`SSUSB_IP_XHCI_U3_PORT_NUM`). `otg_switch` is passed as `ssusb+0x60`.

The direct calls resolved by factory KALLSYMS / existing focused reviews are:

| VA / Image offset | Target | Observed use |
|---|---|---|
| `0xffffff8008ca5084` / `0x00c25084` | `ssusb_host_enable` | `x0=ssusb`; return value is ignored |
| `0xffffff8008cacb28` / `0x00c2cb28` | `ssusb_set_force_mode` | Conditional on `manual_drd_enabled` byte at `ssusb+0x11a`; `w1=1` (HOST) |
| `0xffffff8008ca26e8` / `0x00c226e8` | `ssusb_set_force_vbus` | Unconditionally called with `w1=0`; helper itself gates writes on `force_vbus` |
| `0xffffff8008cac980` / `0x00c2c980` | `ssusb_set_vbus` | Called with `x0=&ssusb->otg_switch`, `w1=1`; return value is ignored |
| `0xffffff8008e73320` / `0x00df3320` | `of_platform_populate` | `(parent_dn, NULL, NULL, parent_dev)` |
| `0xffffff800867405c` | logging thunk | Debug-only diagnostics; target's generic helper name not inferred here |
| `0xffffff800887e1d8` | `_dev_info` | Success diagnostic |

## Control flow and error handling

1. Read XHCI capability counts and store them for later host-port operations.
2. Emit the optional `host - u2_ports:%d, u3_ports:%d` debug message.
3. Call `ssusb_host_enable(ssusb)`. Its clock-check error is discarded; setup
   continues regardless.
4. If `otg_switch.manual_drd_enabled` is set, force host mode.
5. Clear forced VBUS, then request VBUS on through `ssusb_set_vbus`. That
   regulator helper can return an enable error, but this caller discards it.
6. Populate the supplied child DT node under `parent_dev` with default match
   and lookup tables. On a nonzero result, optionally emit the debug failure
   and return that error. This function performs no local host/VBUS rollback
   on this branch.
7. On success, emit `xHCI platform device register success...` and return 0.

This matches active `ssusb_host_setup()` / `ssusb_host_init()` in
`mtu3_host.c`. It establishes only source-to-Image parity for this function.
It does not prove that the capability register read was valid, VBUS regulator
was present/enabled, `of_platform_populate` succeeded, or that host init ran
on attempt #103. The caller's handling of an `of_platform_populate` error is
part of the next probe/error-unwind audit. No build, test, config generation,
device operation or flash was performed.
