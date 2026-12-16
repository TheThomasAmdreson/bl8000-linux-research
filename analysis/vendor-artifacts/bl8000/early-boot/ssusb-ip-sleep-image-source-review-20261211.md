# `ssusb_ip_sleep()` factory Image/source review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Function: `ssusb_ip_sleep`, Image offset `0x00c2da3c`, runtime VA `0xffffff8008cada3c`.  
Raw listing: `ssusb-ip-sleep.s`, SHA-256 `d0363e0b7e25a5cbdcb1ab2834cd2b047867a79b325b00fe787fa9dbce27833d`.

## Interface and register map

The function accepts `x0 = struct ssusb_mtk *` and returns `void`. It obtains the IPPC mapping from `ssusb+0x18`, U3-port count from `ssusb+0x134`, and U2-port count from `ssusb+0x130`. Active structure declarations and the probe field census agree with these offsets.

| Register | IPPC offset | Action |
|---|---:|---|
| `U3_CTRL_0P + 8*i` | `0x30 + 8*i` | Set bits 1:0, then clear bit 7 |
| `U2_CTRL_0P + 8*i` | `0x50 + 8*i` | Set bits 1:0, then clear bit 7 |
| `IP_PW_CTRL2` | `0x08` | Set bit 0 (device power-down) |
| `IP_PW_CTRL1` | `0x04` | Set bit 0 (host power-down) |
| `IP_PW_STS1` | `0x10` | Poll bit 30 (IP sleep status) |

The symbolic offsets and bit values are in `drivers/usb/mtu3/mtu3_hw_regs.h` and resolve to the immediate offsets/masks in the raw listing.

## Observed control flow

The Image iterates U3 ports first and U2 ports second. For each port it read-modify-writes the control word to set PDN and DIS, reads it back, then clears the role-selection bit while preserving other bits. It powers down the device block before the host block. If status bit 30 is already set, it returns immediately. Otherwise it obtains a monotonic deadline 100 ms ahead, checks the deadline and sleeps with `usleep_range(26, 100)` while polling the status. If the bit remains clear on exit, it emits `"ip sleep failed!!!"` through the stock informational logger; it has no error return.

The source in `drivers/usb/mtu3/mtu3_plat.c::ssusb_ip_sleep()` expresses the same port order, offsets, masks, power-down order, initial status fast path, deadline/poll loop, and nonfatal diagnostic. Register bit definitions are in `mtu3_hw_regs.h`. Source SHA-256 values at review time: `mtu3_plat.c` `b50e531adfcc4def582a4f76de03668648c5af91e5ae5a7a9d5c009170b9ad9f`; `mtu3_hw_regs.h` `39eee406ee646021bb66e6cab218d6576d61e8f638e51e975b35c2d8c13d479f`.

## Result and limits

No bounded semantic mismatch was found. This closes the helper's behavior at source-semantic scope, not compiler-byte parity of inline MMIO/barrier primitives, proof of its runtime status result on #103, or proof that the exact #103 final FDT selected the same port counts. It is called by the initial OTG role-NONE reconciliation documented in `mtu3-stock-otg-initial-role-none-path-review-20261211.md` and by other shutdown/suspend paths. Overall MTU3 provider/defer, exact #103 handoff, ACM, and watchdog attribution remain open.

No source change, build, test, config generation, phone operation, or flash was performed.
