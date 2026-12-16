# SSUSB IP software-reset helper: factory Image/source review

Factory Image: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Image function: `ssusb_ip_sw_reset`, VA `0xffffff8008ca2ae4`, file offset
`0x00c22ae4`; next KALLSYMS function `mtu3_probe` begins at `0x00c22b8c`.
Exact byte-derived listing:
`ssusb-ip-sw-reset-image-disassembly-20261211.s`, SHA-256
`88cd79cb423f86d730b29ebe667b6bee9b095a22b3e30db39ff950ca1c7d536f`.
Candidate source:
`sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_plat.c`,
current SHA-256 `b91e0a04ad13b4e4a34c59d2acbc172b92cc58f6a014134f9fbecd96419c9f8d`.

## ABI, fields, and exact order

The helper takes `struct ssusb_mtk *` in `x0`; Image loads `ippc_base` from
`ssusb+0x18`. It performs this ordered sequence, retaining unrelated bits:

1. Read `ippc_base+0x00` (`U3D_SSUSB_IP_PW_CTRL0`), set bit 0, and write it
   back (`0xc22af0..0xc22b14`).
2. Delay for 1 microsecond (`0xc22b18..0xc22b30`).
3. Read the same `CTRL0`, clear bit 0, and write it back
   (`0xc22b34..0xc22b54`).
4. Read `ippc_base+0x08` (`U3D_SSUSB_IP_PW_CTRL2`), set bit 0, and write it
   back (`0xc22b58..0xc22b7c`). The active header defines this as
   `SSUSB_IP_DEV_PDN`.

This exposed a source mismatch: active `ssusb_ip_sw_reset()` already pulsed
`SSUSB_IP_SW_RST` with the 1-microsecond delay, but omitted the final
`CTRL2.DEV_PDN` set. Restored that exact write after reset deassertion in
`mtu3_plat.c`. It is consistent with the separate device-enable helper
clearing `DEV_PDN` when the device block is enabled.

The bounded source semantics now match the factory helper. No instruction or
compiler-byte parity is claimed. The change has not been built or tested;
exact #103 execution/FDT, remaining MTU3 supplier and role paths, USB ACM
runtime, LK watchdog attribution, and overall loading audit remain open. No
device operation or flash was performed.


## Revalidation after MTU3 caller edits (2026-12-15)

Recomputed both hashes from the current files. The byte-derived Image listing
remains `88cd79cb423f86d730b29ebe667b6bee9b095a22b3e30db39ff950ca1c7d536f`;
active `mtu3_plat.c` is now
`b91e0a04ad13b4e4a34c59d2acbc172b92cc58f6a014134f9fbecd96419c9f8d`. The
source helper still preserves unrelated bits while setting reset, delaying
1 microsecond, clearing reset, and setting `CTRL2.DEV_PDN`, matching the
retained listing. No additional discrepancy was found in this helper.
