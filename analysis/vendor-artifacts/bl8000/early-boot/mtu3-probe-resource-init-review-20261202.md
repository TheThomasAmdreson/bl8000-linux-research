# MTU3 probe shared-resource initialization and unwind

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- The relevant emitted body is inlined into `mtu3_probe` at Image `0xffffff8008ca2b8c`; full bounded listing: `mtu3-probe.s`.
- Candidate source: `drivers/usb/mtu3/mtu3_plat.c`, `ssusb_rscs_init()`, `ssusb_clks_enable()`, `ssusb_phy_init()`, and `ssusb_phy_power_on()`.

## Observed successful sequence

The Image performs the regulator-enable call first (`regulator_enable`, VA `0xffffff80086ef8ac`), then calls `ssusb_clks_enable` (`0xffffff8008ca2880`). That helper's source enables `sys_clk`, `ref_clk`, `mcu_clk`, `dma_clk`, then `host_clk`. The probe next loops over `ssusb->phys[]` and calls generic `phy_init` (`0xffffff80086841fc`) for each item; after all succeed it loops over the same array and calls generic `phy_power_on` (`0xffffff8008684440`). It then continues to the IP reset and mode dispatch covered by `mtu3-probe-startup-route-review-20261202.md`.

This ordering matches `ssusb_rscs_init()` and its callees in the active source. A zero-physical-PHY configuration skips both loops; the captured V2 DT has two PHYs, but that live capture is not tied to attempt #103.

## Error unwind observed

- Regulator-enable failure logs and returns through the common probe epilogue; no later resource is released because none was acquired.
- Clock-enable failure reaches `ssusb_clks_enable()`'s own reverse unwind of clocks already prepared, then disables the regulator in `ssusb_rscs_init()`.
- A PHY-init failure first exits only previously initialized PHYs in reverse order (the failing PHY is not exited), then the outer helper disables clocks and regulator.
- A PHY-power-on failure first powers off only previously powered PHYs in reverse order, then exits the initialized PHY set, disables clocks, and disables the regulator.

The call loops, reverse iteration on partial failure, and outer cleanup stages agree with the active source labels. The actual helper calls to `phy_init`, `phy_exit`, `phy_power_on`, and `phy_power_off` are generic PHY core functions whose callback/error behavior is separately covered by `generic-phy-core-callback-review-20261201.md`; successful probe is still not established for #103.

## Scope limit

This review covers the shared-resource portion of the inlined MTU3 probe only. Regulator/clock provider internals, PHY driver probe/bind, all exact compiler output, and runtime error occurrence remain outside this comparison. No build or device operation was performed.

The separate `vusb33` concern is resolved for #103's recorded USB startup in
`mtu3-vusb33-dummy-regulator-review-20261202.md`: the #103 serial log explicitly
uses the dummy regulator, then shows T-PHY/controller probe success and ACM
enumeration. It does not prove the physical rail was Linux-controlled or
establish #103's exact final FDT.

## `mtu3_remove()` and shared-resource teardown (2026-12-11)

The saved `mtu3-probe.s` also contains the exact `mtu3_remove()` body at Image
offset `0x00c234d8`. It reads `ssusb` from `pdev+0xc8` and dispatches on
`ssusb->dr_mode` (`ssusb+0x128`): PERIPHERAL (2) calls gadget exit; HOST (1)
calls host exit; OTG (3) calls OTG-switch exit, gadget exit, then host exit.
All three valid modes join the same resource teardown. Any other mode returns
`-EINVAL` before shared cleanup.

The exact common teardown order is:

1. `ssusb_clks_disable(ssusb)` at Image offset `0x00c23534`.
2. `regulator_disable(ssusb->vusb33)` at `0x00c2353c` (`vusb33` pointer at
   `ssusb+0x30`).
3. Forward loop over `num_phys` (`ssusb+0x28`) and `phys[]` (`ssusb+0x20`),
   calling `phy_power_off()` for indices `0..num_phys-1`.
4. A second forward loop over the same array calling `phy_exit()` for
   indices `0..num_phys-1`.
5. Call `0xffffff8008894320` with `(dev, 4)` (`__pm_runtime_idle` / the
   `pm_runtime_put_sync()` source operation), then call
   `0xffffff8008895600` with `dev` (`pm_runtime_disable()` source operation),
   then return zero.

This confirms the apparently unusual order in active `ssusb_rscs_exit()`;
do not reorder it to a conventional reverse-acquisition sequence. The
peripheral/host/OTG dispatch and common cleanup in current `mtu3_remove()`
match the exact Image at bounded control-flow level. This adds teardown
coverage beyond the earlier `ssusb_rscs_init()` failure-unwind review. No
source change, build, test, or device operation was made.
