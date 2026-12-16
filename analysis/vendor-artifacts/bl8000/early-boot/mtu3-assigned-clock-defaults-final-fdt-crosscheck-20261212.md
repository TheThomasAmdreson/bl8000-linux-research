# MTU3 assigned-clock defaults on the same-run final FDT (2026-12-12)

## Question and evidence

Does the common `of_clk_set_defaults()` path apply parent/rate overrides to
MTU3 or its T-PHY nodes before their drivers run in the available post-LK
factory-kernel capture?

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory Image `of_clk_set_defaults()` is at VA
  `0xffffff80086bdda8`; its bounded Image/source review is
  `of-clk-set-defaults-image-source-review-20261211.md`. The function checks
  `assigned-clock-parents`, then `assigned-clock-rates`/`assigned-clocks`, and
  returns success when those lists are empty.
- Same-run post-LK FDT:
  `diagnostics/alpine-stock-20261125/live.dtb`, SHA-256
  `335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`.
  Direct `fdtget -p` property inventories for `/usb0@11201000`,
  `/usb-phy0@11e40000`, `/usb-phy0@11e40000/usb2-phy0@11e40000`, and
  `/usb-phy0@11e40000/usb3-phy0@11e40700` contain none of
  `assigned-clock-parents`, `assigned-clock-rates`, or `assigned-clocks`.
- The authenticated official merged base-plus-DTBO FDT is
  `analysis/vendor-artifacts/bl8000/lk-main-dtb-overlay0-20261130.fdt`,
  SHA-256 `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
  The earlier property-wide inventory in the Image/source report found no
  assigned-clock properties anywhere in that official tree.

## Checked result

For the listed nodes in the same-run final FDT, the platform probe's
`of_clk_set_defaults(node, false)` takes its no-parent/no-rate-entry path.
That caller therefore does not reparent or set rates on the MTU3/T-PHY
consumer nodes before their probes. This is consistent with the earlier
authenticated pre-LK base-plus-DTBO result. It narrows the MTU3 path: its
`sys_ck`, optional clocks and PHYs are acquired according to the probe order
in `mtu3-stock-resource-provider-defer-graph-20261211.md`, without a
consumer-node assigned-clock operation inserted by the platform wrapper.

## Limits

This does not exclude assigned-clock properties on other provider nodes, LK
mutations in other boots, or any runtime provider/clock state. It does not
prove probe success or the FDT handed to attempt #103. No kernel source change
or Ghidra export was needed: the Image control-flow report already closed the
routine, and the missing fact was exact FDT property presence. No build,
test, config generation, device operation, boot, or flash was performed.
