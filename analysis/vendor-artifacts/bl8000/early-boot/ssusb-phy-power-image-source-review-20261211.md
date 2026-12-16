# SSUSB PHY power helper Image/source review

Factory Image: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Exact byte-derived listing:
`ssusb-phy-power-image-disassembly-20261211.s`, SHA-256
`0c183c0484d0e93b27f2da609fb57fbdb0a8fee0945716dac51418121ceb3943`.
The listing covers Image offsets `0x00c22768..0x00c22837`; raw Image bytes
were wrapped in a temporary AArch64 ELF section and decoded by LLVM objdump.
The source under comparison is active
`drivers/usb/mtu3/mtu3_plat.c`, SHA-256
`a6cc3eab71a7c060e9db3fb5e1a29408732a9ccfc4221cd81142bcd19c6cfead`.

## `ssusb_phy_power_on`

KALLSYMS/call-site mapping identifies Image VA `0xffffff8008ca2768` (offset
`0x00c22768`). ABI is `(struct ssusb_mtk *ssusb)` in `x0`; observed fields
are `phys` at `ssusb+0x20` and signed `num_phys` at `ssusb+0x28`. Each pointer
is 8 bytes. The callback at `0xffffff8008684440` is `phy_power_on(phy)`; the
rollback callback at `0xffffff8008684580` is `phy_power_off(phy)`.

The exact path checks for a positive `num_phys`, then iterates `i=0..n-1`.
On the first nonzero `phy_power_on()` return it saves and later returns that
same error. It does not power off the failing PHY. If earlier PHYs succeeded,
it calls `phy_power_off()` for indices `i-1` down through 0. No PHYs, or all
successful PHYs, returns zero. This matches the active source loop and
`power_off_phy` label, including rollback order and preservation of the
original error.

## `ssusb_phy_power_off`

The adjacent body starts at Image VA `0xffffff8008ca27f4` (offset
`0x00c227f4`) and ends at `0x00c22837`. It receives the same `ssusb` pointer,
uses `num_phys` at `+0x28`, and calls `phy_power_off(phys[i])` in ascending
index order for `i=0..n-1`. Zero count returns immediately. The active source
uses the same forward loop and generic callback; its return value is ignored,
as in the Image. No error is returned by this `void` helper.

The source semantic comparison is closed for these two helper bodies. It
does not establish that the generic PHY provider succeeded on #103, which
instances were present on that attempt, instruction/compiler identity, or
the exact #103 handoff FDT. It also does not close the remaining MTU3
probe/helper/defer, USB gadget, watchdog, or overall loading audit. No source
edit, build, test, config generation, device action, or flash was performed.

## HOST-role caller return policy (2026-12-15)

The saved `ssusb_role_sw_set()` instructions at Image offsets
`0x00c2d918..0x00c2d940` show the HOST-entry call to
`ssusb_phy_power_on(ssusb)` at VA `0xffffff8008cad91c`. The next instructions
reload `ssusb` as the argument for `ssusb_ip_sw_reset()`; there is no test or
branch on the power helper's returned `w0`. The callback then continues to
`ssusb_host_enable()` and `of_platform_populate()` and eventually returns
zero. The corrected active caller at `drivers/usb/mtu3/mtu3_dr.c:506–509`
likewise ignores `ssusb_phy_power_on()`'s integer result and continues to
reset/host setup.

Combined with the helper body above, a PHY power-on failure in this role
callback is returned by the helper only to an ignored callsite; the helper
itself powers off earlier successful PHYs in reverse order, while the role
callback continues its later HOST effects. This caller policy is distinct
from the probe-time `ssusb_rscs_init()` path, which checks and propagates the
helper result. This is static error-flow parity only; no role transition or
PHY failure is claimed to have occurred. Current active `mtu3_plat.c` SHA-256:
`b91e0a04ad13b4e4a34c59d2acbc172b92cc58f6a014134f9fbecd96419c9f8d`;
current active `mtu3_dr.c` SHA-256:
`d566b31bc59961505252365abbe10b005f93763b181d3c24d4766babb8e7f586`. No
Ghidra export or source patch was needed.
