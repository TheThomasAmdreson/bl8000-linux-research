# MTU3 wakeup register update review

## Evidence

- Factory `vendor-4.19.Image` SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; load base `0xffffff8008080000`.
- KALLSYMS function `ssusb_wakeup_set`: `0xffffff8008ca4ff4..0xffffff8008ca5084`; exact bounded listing: `ssusb-wakeup-set-stock-disassembly-20261202.s`.
- Candidate: primary reconstruction `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_host.c`, `ssusb_wakeup_ip_sleep_set()` and `ssusb_wakeup_set()`.

## Image findings and source correction

`ssusb_wakeup_set(ssusb, enable)` first checks `uwk_en` at `ssusb+0x14a`; if false, it returns without touching regmap. It switches on `uwk_vers` at `+0x15c` and sends one `regmap_update_bits(uwk, reg, mask, value)` call for versions 1, 2, or 101. The enable argument selects the value; disable selects zero. Other version values return without a register update.

Version 1 uses register `uwk_reg_base+4`, mask `0x3e000040`, enable value `0x22000000`. Version 2 uses `uwk_reg_base`, mask/value `0x12`. Version 101 uses `uwk_reg_base`, mask `0xf0001040`, enable value `0x80000040`.

The initially reviewed historical `linux-4.19.191-kernel6` tree had versions 1, 2 and 101 after its earlier correction, but the active primary reconstruction still had only versions 1 and 2. The Image directly proves the missing third branch and its exact register/mask/value. Restored the V1.1 constants and switch branch in the primary `mtu3_host.c`; its field values follow the donor formula (`PERI_WK_CTRL0=0`, `WC0_IS_C=bits 31:28`, `WC0_IS_P=bit 12`, `WC0_IS_EN=bit 6`), and their ORs match the disassembled immediates. Xiaomi is only a candidate for names/formula; the Image is the authority for behavior.

## Limits

The binary proves the version-101 register transaction but not the #103 DT version value, syscon mapping, or whether a suspend/resume path invoked it. The generic regmap implementation and hardware side effect are outside this bounded comparison. Static only; no build/test/device/flash operation.

## Primary-tree scope correction — 2026-12-04

`linux-4.19.191-stock-reconstruction` is the active target tree; `kernel6` is
historical experiment #6. Rechecking the active file found the V1.1 branch was
absent there despite being present in that historical tree. Added enum value
101 and the Image-matched update-bits branch to the primary source. The branch
uses `reg=uwk_reg_base`, `mask=0xf0001040`, enable `value=0x80000040`, and
disable `value=0`; disabled wakeup and unknown versions still perform no
regmap write. This closes the source-presence/constant gap for this helper,
not generated-code or runtime parity. Listing SHA-256:
`ae647a8651b198c342e8bc69e231d0a7ec88e6afef0ff4ba76be25c2c86e1c63`.
No build, tests, device access, or flash.
