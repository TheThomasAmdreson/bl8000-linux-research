# Factory SSUSB host-entry caller: `clk_mgr` gate and ignored returns

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `ssusb_role_sw_set`: VA `0xffffff8008cad678`; retained raw listing
  `ssusb-role-sw-set-image-disassembly-20261211.s`, SHA-256
  `da34154bd47ab580758940b4e7551ee70435221495bc9cdb6b7e6c1c2f5ac6cb`.
- Relevant host-entry instructions: `0xffffff8008cad918–0xffffff8008cad944`.
- Active source after correction: `drivers/usb/mtu3/mtu3_dr.c`, SHA-256
  `d566b31bc59961505252365abbe10b005f93763b181d3c24d4766babb8e7f586`.

## Factory branch and source comparison

On the HOST-entry branch, Image conditionally calls
`ssusb_set_power_resource(ssusb, 1)` when `spm_mgr` is set and conditionally
calls `ssusb_clks_enable(ssusb)` when `clk_mgr` is set. It then proceeds
unconditionally through the PHY-mode loop (`PHY_MODE_USB_HOST`, submode 0),
`ssusb_phy_power_on(ssusb)`, `ssusb_ip_sw_reset(ssusb)`,
`ssusb_host_enable(ssusb)`, and `of_platform_populate(dev->of_node, NULL,
NULL, dev)`. The continuation at `0xcad930` does not test the return in `w0`
from `ssusb_host_enable`; the population call's return is likewise not tested.
It then updates IPPC U2 control bits and sends the ID_GROUND mailbox state.
The role callback's common epilogue returns zero.

Before this correction, active source placed PHY mode/power, reset,
`ssusb_host_enable()` and `of_platform_populate()` inside the `clk_mgr` block.
That changed the Image branch when `clk_mgr` is false. The confirmed gate was
narrowed to `ssusb_clks_enable()` only. Active source now matches the checked
host-entry order. The shared `ssusb_phy_set_mode()` helper retains the Image's
per-PHY error-log-and-continue behavior.

The same erroneous gate grouping was present in the other role transitions
and was corrected from the same retained setter listing:

- DEVICE entry: `clk_mgr` gates only `ssusb_clks_enable()`. The PHY mode loop,
  PHY power-on, IP reset and `mtu3_device_enable()` continue outside it, before
  the VBUS_VALID mailbox effects.
- DEVICE exit: `clk_mgr` gates `mtu3_device_disable()` only. IP sleep, PHY
  power-off and clock-disable calls follow regardless; the SPM request remains
  separately gated by `spm_mgr`.
- HOST exit: `clk_mgr` gates `of_platform_depopulate()` only. ID_FLOAT mailbox,
  IP sleep, PHY power-off and clock-disable calls follow regardless; SPM stays
  independently gated.

These are source/control-flow corrections in the same function, not claims
that the corresponding roles occurred at runtime. The factory CFG/call order
is detailed in `ssusb-role-switch-state-machine-20261201.md` and the original
setter review; the active source after all four gate corrections has the hash
given above.

## Error-return boundary

This HOST-entry role callback ignores the `ssusb_host_enable()` and
`of_platform_populate()` results and returns zero from its epilogue. It is
distinct from `mtu3_probe()`'s earlier `ssusb_host_init()` path, where the
return of `of_platform_populate()` is tested. For the authenticated factory
non-NULL MTU3 OF node, that wrapper ignores child-creation returns and returns
zero; see `mtu3-host-init-populate-return-reachability-image-review-20261214.md`.
Thus neither child error nor the host-enable helper's status, through these
reviewed role-entry edges, explains the probe-time `failed to initialize
host` branch.

This correction is source-level control-flow parity, not a claim that the
HOST-entry callback or xHCI child ran. No build, test, generated config,
device operation, boot, or flash was performed.
