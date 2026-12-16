# Factory MTU3 OTG initial `USB_ROLE_NONE` transition with stock FDT flags

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Authenticated stock base-plus-overlay FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.  
Active sources: `drivers/usb/mtu3/mtu3_plat.c` SHA-256 `dc10f5918fffe63d9b73f45a9cbbf17b7982d5e82e0526601b1c87d01b04c35a`; `drivers/usb/mtu3/mtu3_dr.c` SHA-256 `ee9bfdd1e5823bc1a23470fb5404141f5aaf242edc4d9919197aecc024bdab51`.

## Evidence used

Reused the retained Image raw listing/pseudocode for `mtu3_probe()` and
`ssusb_otg_switch_init()`, the full raw listing for `ssusb_role_sw_set()`, the
saved pseudocode plus instructions for `ssusb_set_mailbox()`, and the
authenticated merged FDT/DTS. No Ghidra export was needed for this bounded
composition.

Relevant Image entries/call:

| Factory symbol | Image VA | What the retained evidence establishes |
|---|---:|---|
| `mtu3_probe` | `0xffffff8008ca2b8c` | For `dr_mode=otg`, gadget init → host init → role-switch init; `is_host=true` because only peripheral mode sets false |
| `ssusb_otg_switch_init` | `0xffffff8008cad190` | Initializes `op_mode=1`, seeds `sw_state` from `is_host`, registers role switch, then calls `ssusb_role_sw_set(dev, USB_ROLE_NONE)` at `0xffffff8008cad380` on successful registration |
| `ssusb_role_sw_set` | `0xffffff8008cad678` | Stores requested role, requires `op_mode==1`, tests DEVICE state before HOST state; HOST-exit path depopulates child devices if `clk_mgr`, sends ID_FLOAT, then sleeps PHYs/clocks and optionally requests SPM mode 0 |
| `ssusb_set_mailbox` | `0xffffff8008cacb84` | ID_FLOAT sets `is_host=false`, calls the VBUS-off operation, switches the port to device and clears the ID_GROUND state bit |

## FDT-selected branch inputs and composed result

The authenticated `/usb0@11201000` node has `dr_mode="otg"` and the empty
boolean properties `mediatek,clk-mgr`, `mediatek,spm-mgr`,
`mediatek,noise-still-tr`, `mediatek,force-vbus`, and `usb-role-switch`.
The Image's probe property stores map `clk-mgr` to `ssusb+0x161`, `spm-mgr` to
`+0x162`, `noise-still-tr` to `+0x149`, and `force-vbus` to `+0x148` (the
three vendor-property mappings are independently checked in
`mtu3-probe-property-store-image-source-correction-20261213.md`). The node has
no `extcon` or `vbus-supply` property.

Under successful MTU3 probe and successful role-switch registration, the
factory path is statically determined as follows:

1. `dr_mode=otg` sets `is_host=true`; `ssusb_otg_switch_init()` seeds
   `sw_state=MTU3_SW_ID_GROUND`, sets normal operation mode (`1`), then
   invokes the setter with `USB_ROLE_NONE` (`0`).
2. The setter's DEVICE comparison is false and matches the clear
   `MTU3_SW_VBUS_VALID` bit, so the DEVICE transition block is skipped. Its
   HOST comparison differs from the set ID_GROUND bit, selecting HOST exit.
3. Since `clk_mgr` is present, the Image calls
   `of_platform_depopulate(dev)` before the ID_FLOAT mailbox transition.
   Whether this removes a bound xHCI child depends on child population/binding
   and is not inferred here.
4. ID_FLOAT marks `is_host=false`, invokes the VBUS-off operation, switches
   the IP port to device, and clears the ID_GROUND bit. This case does not call
   `ssusb_set_noise_still_tr()`; that helper belongs to ID_GROUND. The
   `force-vbus` flag is not consulted on this ID_FLOAT case.
5. The setter then calls `ssusb_ip_sleep()` and powers off PHYs and clocks.
   Because `spm_mgr` is present, it calls `ssusb_set_power_resource(ssusb,0)`;
   the reviewed helper treats mode 0 as unsupported and returns without an
   SMC request. No `mtu3_start()` call occurs in the initial NONE transition.

This composes existing exact-Image control-flow reviews with the authenticated
stock FDT values and current active-source hashes. It establishes the
selected static branch and its conditional helper arguments; it does not
establish that probe/provider registration succeeds at runtime, whether
`of_platform_depopulate()` has a child to remove, regulator state, later role
events, ACM enumeration, or watchdog behavior. It does not use attempt #103
logs or its candidate FDT. No source discrepancy or patch was found. Static
only; no build, test, config generation, device action, boot, or flash.

## Index facet inventory for this chain

| Address | Raw instructions | Xrefs | Pseudocode | Data table |
|---|---|---|---|---|
| `0xffffff8008ca2b8c` `mtu3_probe` | Present | Partial direct-call evidence in listing/report; no complete entry-xref inventory required for this composition | Present in saved Ghidra export | Not required |
| `0xffffff8008cad190` `ssusb_otg_switch_init` | Present in combined saved Ghidra export | No standalone complete xref export indexed | Present | Not required for the selected branch |
| `0xffffff8008cad678` `ssusb_role_sw_set` | Present in exact saved Image disassembly | No standalone complete xref export indexed | Missing: Ghidra Function/pseudocode facet not retained; raw CFG is sufficient for the checked comparisons/call order | Not required |
| `0xffffff8008cacb84` `ssusb_set_mailbox` | Present in combined saved Ghidra export | No standalone complete xref export indexed | Present | Inline jump-table dispatch is in the saved body; separate table dump not needed |
