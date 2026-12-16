# SSUSB host-enable helper Image/source review

Factory Image: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Function `ssusb_host_enable`: VA `0xffffff8008ca5084`, Image offset
`0x00c25084`, next KALLSYMS entry `ssusb_host_disable` at `0x00c25194`.
Raw instruction listing:
`ssusb-host-enable-image-disassembly-20261211.s`, SHA-256
`0a79e76df373b1984e1bc18cfec1c4ce43c8eb9a30337270b91160af256f2fa8`.
Active comparison source:
`drivers/usb/mtu3/mtu3_host.c`, SHA-256
`8a741e7b432181a9fd45ab334655811ffc5d726d1eb5cdd132066452ac95bb77`.

## Parameters, layout and register sequence

ABI is `(struct ssusb_mtk *ssusb)` in `x0`. The Image reads `ippc_base` at
`ssusb+0x18`, `num_u2p` at `+0x130`, `num_u3p` at `+0x134`, and
`u3p_dis_msk` at `+0x138`; these agree with the active structure and source.
The ordered behavior is:

1. Clear bit 0 `SSUSB_IP_HOST_PDN` in IPPC `IP_PW_CTRL1` (`ippc_base+4`).
2. Walk U3 port indices ascending. For each index whose disable-mask bit is
   clear, clear `PDN|DIS` (bits 1:0) and set `HOST_SEL` (bit 2) in
   `U3_CTRL_0P + 8*i` (`ippc_base+0x30+8*i`). Skipped indices increment the
   disabled-port count and receive no port write.
3. Walk all U2 indices ascending. Clear `PDN|DIS` and set host-select bits
   9 and 2 (`0x204`) in `U2_CTRL_0P + 8*i`
   (`ippc_base+0x50+8*i`). Other bits are preserved.
4. Choose required-clock mask `SSUSB_XHCI_RST_B_STS` (`0x800`) when every U3
   port is disabled or absent; choose `SSUSB_U3_MAC_RST_B_STS` (`0x10000`)
   when at least one U3 port remains enabled. Call
   `ssusb_check_clocks(ssusb, mask)` and return its value unchanged.

The active `ssusb_host_enable()` matches the Image's port loops, masks,
skip accounting, required-clock selection, and return propagation. The
cross-referenced `ssusb_check_clocks()` review records its speed-dependent
STS1 poll and unconditional STS2 poll. No source semantic mismatch was found
in this helper. It has no local rollback on a clock timeout. This closes only
the bounded host-enable helper; it does not prove a host role occurred on
#103, provider success, exact handoff FDT, or full MTU3/loading closure. No
build, test, config generation, device action or flash was performed.
