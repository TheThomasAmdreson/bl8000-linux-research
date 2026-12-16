# Factory MTU3 initial NONE transition — active-tree revalidation

## Evidence identity and facets

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- Authenticated merged base+overlay FDT SHA-256:
  `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
- Role setter: `ssusb_role_sw_set`, VA `0xffffff8008cad678`; retained exact
  raw listing is `ssusb-role-sw-set-image-disassembly-20261211.s` (SHA-256
  `da34154bd47ab580758940b4e7551ee70435221495bc9cdb6b7e6c1c2f5ac6cb`).
  This saved Ghidra project has no Function/pseudocode object for the setter;
  the raw CFG contains the checked comparisons, gates and call order. No
  standalone xref export is needed for this bounded caller branch.
- Role initializer: `ssusb_otg_switch_init`, VA `0xffffff8008cad190`, with
  raw/pseudocode in the retained combined export; no standalone xref export
  is needed for the direct registration/setter edge.
- Mailbox helper: `ssusb_set_mailbox`, VA `0xffffff8008cacb84`, with raw and
  pseudocode retained in `ssusb-set-mailbox-stock-pseudocode-20261211.txt`.
- Current active `drivers/usb/mtu3/mtu3_dr.c` SHA-256:
  `d566b31bc59961505252365abbe10b005f93763b181d3c24d4766babb8e7f586`.
  No new Ghidra export was required.

## Factory-selected branch

The authenticated MTU3 FDT node sets `dr_mode = "otg"`,
`mediatek,clk-mgr`, `mediatek,spm-mgr`, and `usb-role-switch`. The prior
Image/FDT property-store review establishes these booleans as the
`clk_mgr`/`spm_mgr` inputs. For the OTG probe branch, the Image initializes
`is_host = true`, then `ssusb_otg_switch_init()` seeds the role state with
ID_GROUND, registers the role switch, and calls the setter with
`USB_ROLE_NONE` only after successful registration.

That initial NONE request skips the DEVICE transition because VBUS_VALID is
clear, then takes HOST exit because ID_GROUND is set. In the exact setter
listing, the checked HOST-exit sequence at
`0xffffff8008cad990–0xffffff8008cada04` is:

1. Set IPPC U2_CTRL_0P bits 12:11 (`ippc_base + 0x50`).
2. Since `clk_mgr` is true on this FDT, call
   `of_platform_depopulate(dev)` at `0xffffff8008cad9cc`.
3. Call `ssusb_set_mailbox(..., MTU3_ID_FLOAT)` at
   `0xffffff8008cad9d8`.
4. Call `ssusb_ip_sleep()`, `ssusb_phy_power_off()`, and
   `ssusb_clks_disable()` in that order.
5. Since `spm_mgr` is true, call `ssusb_set_power_resource(ssusb, 0)`.
   The separately reviewed helper treats mode 0 as unsupported and returns
   without an SMC.

The current active `mtu3_dr.c` has the same branch and order. The HOST-exit
`clk_mgr` gate correction made on 2026-12-15 is included in the hash above;
this explicitly revalidates the initial-NONE composition against the corrected
active tree rather than the older source hash in the 2026-12-14 report.

## Bounded conclusion and limits

On the authenticated FDT, successful OTG probe and successful role-switch
registration select a HOST-exit path that attempts to depopulate the MTU3
child tree before ID_FLOAT and PHY/clock shutdown. This is a source/FDT
control-flow result. It does not prove that the xHCI child was created, bound,
or removed; that regulator/clock callbacks succeeded; or that a later HOST
event occurred. No `mtu3_start()` call occurs in this initial NONE transition.
No source discrepancy or patch was found. Static only; no build, test,
config generation, device access, boot, or flash.
