# SSUSB HOST-entry IPPC update and ID_GROUND mailbox handoff

## Evidence identity

- Factory Image: `vendor-4.19.Image`, SHA-256
  `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- Caller: `ssusb_role_sw_set`, VA `0xffffff8008cad678`.
- Checked caller instructions: `0xffffff8008cad940–0xffffff8008cad980` in
  `ssusb-role-sw-set-image-disassembly-20261211.s`.
- Mailbox helper: `ssusb_set_mailbox`, VA `0xffffff8008cacb84`; retained
  read-only Ghidra pseudocode is `ssusb-set-mailbox-stock-pseudocode-20261211.txt`.
- Active source: `drivers/usb/mtu3/mtu3_dr.c`, SHA-256
  `d566b31bc59961505252365abbe10b005f93763b181d3c24d4766babb8e7f586`.

## Factory branch and source comparison

On HOST entry, after `of_platform_populate()` at `0xffffff8008cad940`, the
Image reads IPPC `U2_CTRL_0P` (`ippc_base + 0x50`), clears bits 12:11
(`and #0xffffe7ff`), sets bit 11 (`orr #0x800`), and writes the value back.
It then calls `ssusb_set_mailbox(&ssusb->otg_switch, MTU3_ID_GROUND)` at
`0xffffff8008cad980`. Active `ssusb_role_sw_set()` in `mtu3_dr.c` has the
same read/clear/set/write/call order.

The mailbox case is value 2. The factory body switches the port to host and
performs its IPPC/clock-check path, then calls regulator enable only when the
optional VBUS regulator pointer is non-NULL. A nonzero regulator result is
logged but not returned; execution continues to the noise-still-tr helper,
stores `is_host = true`, and sets `MTU3_SW_ID_GROUND`. Active source has the
same order. `ssusb_set_vbus()` returns an enable error, but this mailbox caller
discards it, matching the Image's inlined error branch.

## Bounded conclusion and limits

This verifies the source/control-flow edge from the HOST role callback's
post-population IPPC update into ID_GROUND state handling, including the
ignored VBUS-enable error. It does not show that the role callback ran, that
the regulator existed or enabled successfully, that xHCI bound, or that host
traffic worked. Child-creation/probe results remain governed by the separately
reviewed `of_platform_populate()` and driver-core paths. No source discrepancy
or patch was found. No new Ghidra export was needed because the exact caller
listing and mailbox pseudocode were retained.
