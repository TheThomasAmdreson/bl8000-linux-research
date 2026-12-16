# SSUSB `ssusb_set_force_mode()` Image/source review

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Function VA `0xffffff8008cacb28`, Image offset `0x00c2cb28`, bounded by
`ssusb_set_mailbox` at `0x00c2cb84` (length `0x5c`). Raw listing:
`ssusb-set-force-mode-image-disassembly-20261211.s`, SHA-256
`bc416a54e34ad32bd7e0a40c1b845e40560c0dd7fa3369b74d0c221600ca2c54`.
Active source `drivers/usb/mtu3/mtu3_dr.c` SHA-256:
`ee9bfdd1e5823bc1a23470fb5404141f5aaf242edc4d9919197aecc024bdab51`.

ABI: `x0=ssusb`, `w1=enum mtu3_dr_force_mode`. The function reads and later
writes IPPC `U2_CTRL0` at `ssusb->ippc_base+0x50`, preserving unrelated bits.
Exact mode effects:

| `w1` | Image update to U2_CTRL0[12:11] | Source case |
|---:|---|---|
| 0 (`NONE`) | clear both bits | clear FORCE_IDDIG and RG_IDDIG |
| 1 (`HOST`) | clear both, then set bit 11 | FORCE_IDDIG=1, RG_IDDIG=0 |
| 2 (`DEVICE`) | set both bits | FORCE_IDDIG=1, RG_IDDIG=1 |
| other | return without a write | default returns |

This matches active `ssusb_set_force_mode()` at bounded control-flow and
register-semantic scope, including the invalid-enum no-write path. It supports
the manual-DRD calls from host setup and debugfs role switching; it does not
prove either path was used on #103. No source change, build, test, config
generation, device action or flash was performed.
