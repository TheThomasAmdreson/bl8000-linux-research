# SSUSB host-disable helper Image/source review

Factory Image: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Function `ssusb_host_disable`: VA `0xffffff8008ca5194`, Image offset
`0x00c25194`, next KALLSYMS entry `ssusb_host_init` at `0x00c2533c`.
Raw instruction listing:
`ssusb-host-disable-image-disassembly-20261211.s`, SHA-256
`b8ceca0640d3416e5488d59f00f91e91b7593fe1586e3980c16f437b3ae4c70f`.
Active comparison source:
`drivers/usb/mtu3/mtu3_host.c`, SHA-256
`8a741e7b432181a9fd45ab334655811ffc5d726d1eb5cdd132066452ac95bb77`.

## ABI, fields, and disable behavior

ABI is `(struct ssusb_mtk *ssusb, bool suspend)` in `x0/w1`. The Image reads
`num_u3p` at `ssusb+0x134`, `ippc_base` at `+0x18`, `num_u2p` at `+0x130`,
and `u3p_dis_msk` at `+0x138`; these agree with the active source/header.

For enabled U3 ports, in ascending index order, stock sets `PDN` bit 1 and
sets `DIS` bit 0 only when `suspend == false`; masked-out ports receive no
write. Every U2 port is treated the same way, without the U3 skip mask. It
then sets `HOST_PDN` bit 0 in `IP_PW_CTRL1` (`ippc_base+4`). When not
suspending, it returns zero immediately after those writes.

For suspend, it polls `IP_PW_STS1` (`ippc_base+0x10`) bit 30. The Image
computes a 100 ms deadline, sleeps with the 26–100 µs range, performs the
final status read, logs `ip sleep failed!!!` on timeout and returns
`-ETIMEDOUT` (`-110`). The active source's `readl_poll_timeout(..., 100,
100000)` expands through this tree's `readx_poll_timeout()` to
`usleep_range((100 >> 2) + 1, 100)`, the same interval. Its conditional `DIS`
bits, U3 skip behavior, host-IP power-down, final poll/read, error log and
return value match the Image.

No source semantic mismatch was found in this helper. The review does not
prove that host suspend or any host role occurred on #103, provider success,
exact handoff FDT, or complete USB/boot closure. No build, test, config
generation, device action or flash was performed.
