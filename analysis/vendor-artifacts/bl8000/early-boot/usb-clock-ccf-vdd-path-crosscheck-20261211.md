# USB clock CCF VDD-path cross-check — 2026-12-11

## Scope and evidence

This checks whether the reconstructed BL8000 USB supplier route enters the
vendor CCF voltage-vote extension during its observed prepare/enable sequence.
It is a composition of factory Image/source reports, not a runtime observation
of #103.

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Active CCF source: `drivers/clk/clk.c`, SHA-256
  `984476566ec133fb7aac3ace37609a4a9bcb1530d1763fd9fc687d0703c1d5bb`.
- Active MT6877 provider source: `drivers/clk/mediatek/clk-mt6877.c`, SHA-256
  `33baf331dbf65439e1900308aa87fa8742fd0db200846e8ac800555270235f98`.
- Active PLL source: `drivers/clk/mediatek/clk-pll.c`, SHA-256
  `78ba87523848dbb84180a87cd30d0a81a0555b2f4dcc3183ed6a54a209def793`.
- Active MTU3 source: `drivers/usb/mtu3/mtu3_plat.c`, SHA-256
  `956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953`.
- Active T-PHY source: `drivers/phy/mediatek/phy-mtk-tphy.c`, SHA-256
  `45dbe6ba85d5c1615b7c64019eb9b7a95e0e3d263e8e8c91b4c9d0672e3fc34d`.
- Supporting Image evidence: `mt6877-pll-ops-image-source-review-20261211.md`,
  `clk-vdd-provider-source-gap-20261202.md`,
  `of-fixed-clk-setup-image-source-review-20261211.md`, and
  `clk-consumer-prepare-enable-image-source-review-20261211.md`.

## Reconstructed supplier route

The saved factory USB DT mapping selects four MTU3 supplies: IFRAO gates
`sys_ck` (ID 36), `dma_ck` (ID 45) and `host_ck` (ID 51), plus APMIXED PLL
`ref_ck` (`usbpll`, ID 12). The T-PHY uses the fixed 26 MHz `clk26m` root for
`u3phya_ref` and per-instance references. MTU3/T-PHY consumer source uses
`clk_prepare_enable()` / `clk_disable_unprepare()` for these handles; the
reviewed consumer paths contain no `clk_set_rate()` or `clk_set_parent()` call.

The selected MT6877 registration constructors (PLL, gate, fixed-factor, mux,
and composite) initialize the extended `clk_init_data` fields with zero and
do not later store into `vdd_class` (`+0x28`), `rate_max` (`+0x30`) or
`num_rate_max` (`+0x38`). For `clk26m`, the factory fixed-clock setup registers
a parentless fixed-rate clock from `clock-frequency`; the factory
`clk_fixed_rate_ops` object has no prepare/enable hooks. The selected
`usbpll` PLL constructor likewise passes NULL/NULL/0 VDD metadata. The
provider-constructor instructions and selected PLL descriptor are the basis;
the donor MT6877 source is not used as device-specific proof.

## Consequence for CCF prepare/enable

Factory `clk_core_prepare()` and the active source both guard the voltage
vote with `core->vdd_class`. With a NULL class on the selected USB supplier
cores, the rate-to-VDD lookup and `clk_vote_rate_vdd()` path are skipped during
prepare. The CCF prepare recursion/counters, runtime-PM handling and the
provider-specific PLL `.prepare` remain active; this finding does not remove
the need to audit those operations. During enable, the IFRAO gate callbacks
and CCF enable counters remain relevant. No rate-changing operation is in the
reviewed MTU3/T-PHY USB route, and the selected USB mux/factor operation tables
do not supply rate-determination callbacks.

This narrows the CCF VDD question for the reconstructed USB clock route: an
unknown non-USB VDD-class client elsewhere in the factory Image is not needed
to explain MTU3/T-PHY `clk_prepare_enable()` based on the recovered USB
provider metadata. It does **not** prove successful provider/resource mapping,
non-NULL handles, correct gate register state, runtime prepare/enable success,
or that #103 used the captured DT/provider graph. Those remain open elsewhere
in the boot-closure checklist. No build, test, config generation, device,
boot, or flash operation was performed.
