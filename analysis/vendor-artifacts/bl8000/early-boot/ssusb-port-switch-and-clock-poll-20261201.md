# SSUSB port switching and clock poll: stock Image review

Image under review: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Offsets below are Image offsets, not kernel virtual addresses.

## `ssusb_check_clocks`

KALLSYMS identifies the function at Image `0x00c2257c`; source is
`drivers/usb/mtu3/mtu3_plat.c`, exported prototype takes `ssusb` in `x0` and
extra required-clock mask in `w1`.

Direct instruction facts:

- `ssusb->ippc_base` is loaded from structure offset `+0x18`; status base is
  `ippc_base + 0x10` (`U3D_SSUSB_IP_PW_STS1`).
- The function loads `ssusb->u3d` from `ssusb+8`, then `u3d->max_speed` from
  `u3d+0x5a8`. This field identity is independently established by the stock
  MTU3 layout and `mtu3_start` listings. When `max_speed < 4`
  (`USB_SPEED_SUPER`), the STS1 check is skipped; USB2-only modes still run
  the STS2 poll below.
- For `max_speed >= USB_SPEED_SUPER`, the first required mask is
  `ex_clks | 0x501` (bits 10, 8, 0: SYS125 reset, reference reset, SYSPLL
  stable).
- For `max_speed >= USB_SPEED_SUPER`, the routine waits for all requested
  bits in STS1, with a 20 ms deadline and 100 us sleep interval. For lower
  speeds it skips STS1 entirely. The deadline loop and timeout path are
  visible at `0xc225b4..0xc22630`.
- It then polls `ippc_base + 0x14` (`U3D_SSUSB_IP_PW_STS2`) for bit 0, the U2
  MAC system reset status. Timeout is 10 ms with 100 us interval. Failure
  returns `-ETIMEDOUT` (`-110`); success returns 0.

The source was corrected to gate only the STS1 poll on
`ssusb->u3d->max_speed >= USB_SPEED_SUPER`; STS2 remains unconditional. The
mailbox inlines shown below call this helper for both U2 and U3 paths. The
caller wrappers in `mtu3_dr.c` discard its return, matching the observed
mailbox behavior: a clock timeout does not abort that transition.

## Port switching: register semantics recovered

`ssusb_port0_switch()`, `switch_port_to_host()`, `switch_port_to_device()`,
and `toggle_opstate()` do not appear as named functions in the selected stock
KALLSYMS extract. Their stock logic is inlined into the mailbox state cases.

The mailbox dispatcher at `0xc2cb84` contains inlined IPPC writes. In the
`ID_FLOAT` path (`0xc2cbcc`), U2 control at `ippc_base+0x50` is first ORed with
`0x3`, then ANDed with `~0x207` (the instruction immediate is `-0x208`, whose
zero bits include low bits 0..2 and bit 9). This powers/enables the port and
clears U2 host-select bits 9 and 2. If the U3 dual-role flag at `ssusb+0x119`
is set, U3 control at `ippc_base+0x30` is ORed with `0x3`, then low bits 0..2
are cleared, selecting device mode. It then calls `ssusb_check_clocks(x0=ssusb,
w1=0x10000)`; without U3-DRD it calls with `w1=0`.

In `ID_GROUND` (`0xc2cd1c`), U2 control is ORed with `0x3`, then low bits
0..2 are replaced with `0x204` (PDN/DIS clear; host select bits 9 and 2 set).
With U3-DRD, U3 control is ORed with `0x3`, then low bits 0..2 are replaced
with `0x4` (port enabled, host selected); clock check receives `0x10000`.
Without U3-DRD, clock check receives zero, then MAC `+0x240c` bit 0 and
`+0x2404` bit 6 are set. Those two writes match the current `toggle_opstate()`
semantics for non-U3-DRD. After that branch, stock enables the optional VBUS
regulator, calls `ssusb_set_noise_still_tr`, sets `is_host`, and sets sw_state
bit 0.

Thus the current generic port-switch helpers match the observed stock final
register values and direction for U2/U3 host and device. They express the
updates as separate RMWs; stock combines some masks. The newly checked clock
arguments also agree with the source (`SSUSB_U3_MAC_RST_B_STS` only for U3
DRD), and host opstate writes are gated to non-U3-DRD. This is a semantic
register-sequence match, not proof of exact helper instruction parity.

The MAC base used for opstate writes is `ssusb+0x10`; stock sets bit 0 at
`mac_base+0x240c` and bit 6 at `mac_base+0x2404`. Source register definitions
map these to `U3D_DEVICE_CONTROL.DC_SESSION` and
`U3D_POWER_MANAGEMENT.SOFT_CONN`, respectively. This confirms both the helper
effects and the `!is_u3_drd` gate in the `ID_GROUND` case.

## Superseding mailbox and caller review (2026-12-11)

The original open work above is superseded by later exact-Image reviews. The
full mailbox dispatcher pseudocode is retained in
`ssusb-set-mailbox-stock-pseudocode-20261211.txt`; its DEVICE/HOST/NONE cases,
IPPC register writes, call order and role-state updates were checked against
the active source and recorded in
`ssusb-role-sw-set-image-source-review-20261211.md`. The callback ignores the
clock/PHY/reset helper return values on the reviewed role transitions, and
the 200-iteration later HOST-exit delay is also mapped. The force-mode helper
was separately re-decoded from raw Image bytes in
`ssusb-set-force-mode-image-source-review-20261211.md`.

These close the earlier mailbox branch/register-map and callback-return
questions at bounded semantic scope. They do not resolve the original identity
of the HOST-exit delay guard global, compiler-byte parity, all lower helper
implementations, or which transitions ran on #103. The overall boot/USB audit
remains open. No build, test, reboot, or flash was performed.

No build, test, reboot, or flash was performed.

## Exact Image branch cross-check (2026-12-11 continuation)

Rechecked the function bytes at Image offset `0x00c2257c` against the
recorded branch summary. At `0xc225a0`, `max_speed` is compared with 4, and
the `b.lo` at `0xc225a4` jumps past the entire STS1 poll to the common STS2
check at `0xc22634`. At or above speed 4, the mask `w1 | 0x501` is polled
against STS1 (`ippc_base+0x10`) with a 20 ms deadline. Both paths then
unconditionally poll bit 0 of STS2 (`ippc_base+0x14`) with a 10 ms deadline.
The polling sleep arguments are 26/100, corresponding to the source's
100-microsecond range. Timeout returns `-110`; success returns zero.

This confirms active `mtu3_plat.c::ssusb_check_clocks()` behavior. The prior
sentence that said “Otherwise” the routine always waits for STS1 was
ambiguous and is corrected above. The bounded branch result is closed; the
mailbox caller/return and remaining helper audit items listed earlier remain
open. Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
