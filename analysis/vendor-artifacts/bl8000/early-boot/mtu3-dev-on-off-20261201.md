# Stock `mtu3_dev_on_off()` pull-up behavior

Source of truth: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Entry and arguments

- Image offset: `0xc257e4` (called by `mtu3_start` at `0xc25b18` with `(mtu, 1)`).
- `x0 = struct mtu3 *mtu`; `w1 = is_on`, retained in `w19`.
- `mac_base = *(mtu+0x18)`; `max_speed = *(u32 *)(mtu+0x5a8)`; `is_u3_ip = packed bit 7 at mtu+0x5ac`.
- For an on request, `mtu3_dev_on_off()` selects the SuperSpeed pull-up only when `is_u3_ip` and `max_speed >= 5` (`USB_SPEED_SUPER_PLUS`). For speed 4 (`USB_SPEED_SUPER`) and below, it uses the USB2 soft-connect path. Every off request follows the USB2 path after clearing the USB3 enable bit, regardless of speed. This differs from the previous candidate condition `>= USB_SPEED_SUPER`; the source condition and off-path behavior have been corrected.

## Exact state effects

For an on request with U3 IP at speed 5 or higher, set MAC `+0x141c` bit 0 (`USB3_EN`) and return through the SuperSpeed path.

For every other case, including all off requests, clear MAC `+0x141c` bit 0, then update MAC `+0x2404` (USB2 power-management register):

- `is_on != 0`: OR `0x41` (bits 6 and 0: soft-connect and suspend-mask/enable).
- `is_on == 0`: AND `0xffffffbe`, clearing the same bits.

The helper then logs `gadget (%s) pullup D%s`, where `%s` is `usb_speed_string(max_speed)` and the suffix is `+` when `is_on` is nonzero, otherwise `-`.

## Logging evidence

- `USB3_EN = %d`, string offset `0x1725354`, dynamic-debug key byte `0x1f1c8ca`, bit 2.
- `SOFTCONN = %d`, string offset `0x17124fa`, dynamic-debug key byte `0x1f1c8f2`, bit 2.
- `gadget (%s) pullup D%s`, string offset `0x17ab2ad`.

The two helper debug messages are independent dynamic-debug sites. Their branch conditions skip logging only; they do not gate register changes. The candidate's `dev_dbg()` sites model this behavior at source level; final compiler/instruction parity remains unverified.

## Source reconstruction status

The on-path condition `is_on && is_u3_ip && max_speed >= USB_SPEED_SUPER_PLUS` now matches the stock branch at `0xc257fc..0xc25810`; the source also clears `USB3_EN` before either USB2 soft-connect operation, including off requests. The existing helpers and final gadget log express the observed register state changes and argument-dependent suffix. This is static comparison only; no build or device run was performed.
