# MTU3 `mtu3_config_ep()` custom endpoint-mask writes — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS symbol: `mtu3_config_ep`, VA `0xffffff8008ca6030`, Image
offset `0x00c26030`.  
Ghidra body: `0xffffff8008ca6030..0xffffff8008ca6517`, 314 instructions.  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_core.c`.

## Evidence

The saved raw listing `mtu3-config-ep-stock-disassembly-20261202.s` has SHA-256
`291b6d5dee07cd1b67aef9e7c93ed02dd5adb3c90590b59af49ab98190104ccb`.
Because its pseudocode and Ghidra entry references were not address-indexed, a
single-function export was made from the saved project
`bl8000-vendor-4.19-corrected` with `-readOnly -noanalysis`; no Image import,
analysis or project write was requested. The export
`mtu3-config-ep-image-evidence-20261213.json` has SHA-256
`5b9ffbcdf8a9df8cf041f492ff4e126bbb123da3291e3f993423eec62510769e` and
contains all 314 instructions, decompiler pseudocode and two recorded entry
references: call at `0xffffff8008caa628` and data reference at
`0xffffff80092cdee8`. Factory KALLSYMS independently names the entry
`mtu3_config_ep`.

## Recovered branch and fields

The function receives `(mtu, mep, interval, burst, mult)` in AArch64 argument
registers `x0..x4`. In this endpoint layout, Image loads `epnum` from
`mep+0x68`, transfer `type` from `mep+0x69`, `is_in` from `mep+0x6a`, and
`mtu->mac_base` from `mtu+0x18`. The ordinary FIFO allocation and direction-
specific TX/RX CSR programming precede the custom writes.

At `0xffffff8008ca6314..0xffffff8008ca6390`, the factory branch is:

- Write MAC `+0x828` unless the endpoint is isochronous OUT (`type == 1` and
  `is_in == 0`). The mask is `1 << epnum` for IN, otherwise
  `0x10000 << epnum`.
- For every OUT endpoint, write MAC `+0x860` with mask
  `0x10000 << epnum`.
- IN endpoints do not write `+0x860`.

The offsets already exist as `MTU3_BL8000_MAC_REG_0828` and
`MTU3_BL8000_MAC_REG_0860` in `mtu3_hw_regs.h`; their hardware names/functions
remain unknown. The Image performs read/OR/write with load/store barriers.
Active `mtu3_setbits()` performs the corresponding read-modify-write through
Linux MMIO accessors.

## Source correction

Before this review, active `mtu3_config_ep()` returned after generic CSR
programming and omitted both custom endpoint-mask updates. Added the two
Image-derived conditional `mtu3_setbits()` operations at
`mtu3_core.c:405–414`, preserving the raw offsets and exact branch/mask
conditions without assigning unsupported register names. This is a confirmed
factory-Image/source discrepancy; Xiaomi sources were not used to justify the
device-specific behavior.

Updated active `mtu3_core.c` SHA-256:
`6cab94282cf13456593e9997fb8e3f80a41000deac8294a4f073a0adfc0d337d`.

## Limits

This closes only the reviewed `mtu3_config_ep()` custom-register branch.
Register semantics, dynamic/indirect references beyond the two saved entry
references, hardware effects, endpoint runtime values and compiled object
parity remain unverified. The separate deconfiguration body was subsequently
exported and compared: it does not access `+0x828` or `+0x860`, and active
teardown likewise leaves these masks set; see
`mtu3-deconfig-ep-reset-image-source-review-20261213.md`. MTU3 probe/start and
the boot-critical checklist remain partial. No configuration generation,
build, test, device operation, boot or flash was performed.
