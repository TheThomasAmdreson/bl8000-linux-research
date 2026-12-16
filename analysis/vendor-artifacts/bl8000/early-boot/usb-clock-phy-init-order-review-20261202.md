# USB clock and PHY init order: fixed-clock correction

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Captured device-tree inputs

The saved live Android tree (`diagnostics/hardware/device-tree-live.dts`, SHA-256
`98929fe92be126321e4df6bd0e2ec4c9d674beabf5ff1b0a57bb6930d2e4e9e4`) has
`/clocks/clk26m` as a `fixed-clock` provider, phandle `0x38`, frequency
26 MHz. The T-PHY node `/usb-phy0@11e40000` requests exactly that phandle under
`clock-names = "u3phya_ref"`. MTU3 `/usb0@11201000` requests clock IDs from
infracfg_ao and apmixedsys under names `sys_ck`, `ref_ck`, `dma_ck`, and
`host_ck` (the mapping is detailed in
`mt6877-clock-init-and-usb-supplier-audit-20261201.md`).

This DT capture is not tied to the final FDT supplied to attempt #103.

## Why T-PHY does not inherently race the fixed-clock platform initcall

The initcall table shows `mtk_tphy_driver_init` at level 6, descriptor
`0x01cb8ca8`; `of_fixed_clk_driver_init` is later at level 6, descriptor
`0x01cb8cd0`. Looking only at those registrations suggests the T-PHY consumer
could run first. That inference is incomplete: `drivers/clk/clk-fixed-rate.c`
also declares `CLK_OF_DECLARE(fixed_clk, "fixed-clock", of_fixed_clk_setup)`,
and the factory Image's exact `time_init` body at offset `0x1bad770` calls
`of_clk_init(NULL)` at `0x1bad780` before `timer_probe()` at `0x1bad784`.
Exact KALLSYMS resolves those call targets to `of_clk_init` at runtime VA
`0xffffff8009c5adb0` and `timer_probe` at `0xffffff8009c808c8`. The retained
Image listing is `time-init-stock-disassembly-20261202.s`.
`of_clk_init()` scans the DT clock table and runs this fixed-clock setup before
the level-6 platform-driver initcalls. The later fixed-clock platform probe
explicitly documents that it is not executed when `of_fixed_clk_setup` already
succeeded. The same factory KALLSYMS table contains `of_fixed_clk_setup` at
Image offset `0x1bdb030` and `__of_table_fixed_clk` at `0x1cb5608`, in addition
to the later platform callback/descriptor. This confirms the early OF clock
declaration is present in the exact Image, rather than inferred solely from
the reconstruction source. Raw bytes at the table show `fixed-clock` at
record offset `+0x40` and callback pointer `0xffffff800925e694` at `+0xc0`;
exact KALLSYMS resolves that pointer to `of_fixed_clk_setup.cfi_jt`. Its thunk
reaches the setup body at Image offset `0x1bdb030`. Together these establish
the compatible-to-setup registration in the factory Image itself.

Therefore, for the saved DT, the 26-MHz `u3phya_ref` provider is intended to
exist before `mtk_tphy_probe` gets the optional clock. The later platform
registration is a fallback for nodes not initialized by the early clock
declaration; its position after T-PHY is not by itself evidence of a defer.
The current T-PHY reconstruction's `devm_clk_get_optional()` behavior remains
consistent with this path. The exact runtime execution and successful clock
registration on #103 are not proven.

## Separate clock-provider and PHY-provider edges

Do not conflate early registration of the 26-MHz fixed clock with
registration of the generic PHY provider. In the reconstructed T-PHY probe,
`devm_clk_get_optional(dev, "u3phya_ref")` is only the first supplier lookup;
the generic PHY provider is registered separately at the successful tail of
`mtk_tphy_probe()` by `devm_of_phy_provider_register()`. MTU3's later
`devm_of_phy_get_by_index()` depends on that provider registration and on the
handed-off `phys` phandle resolving to an instantiated direct child.

The saved #103 console records the T-PHY probe as returned `1` (bound), then
the first MTU3 probe logs `failed to get phy-0` and is deferred; the retry later
binds and ACM enumerates. The bounded Image/source analysis in
`usb103-mtu3-phy-defer-attribution-20261202.md` narrows this to a missing
provider match for that first lookup if the reviewed code/config path applies.
It does not identify why the provider list or parsed phandle differed at that
moment. In particular, late level-6 fixed-clock platform registration is not
a valid standalone explanation for this distinct first MTU3 failure, and the
saved live/candidate DT must not be substituted for #103's exact LK FDT.

This closes only the static distinction and supplier ordering for the saved
DT/Image. Exact #103 final-FDT identity, first lookup's provider-list state,
and complete source-to-instruction parity of every clock supplier remain
open.

## MTU3 clock-provider ordering

Factory initcall inventory places 13 MT6877 peripheral clock platform-driver
registrations at level 3 (`0x01cb82a0..0x01cb8300`), then the root
`clk_mt6877_init` registration at level 3s (`0x01cb8368`), followed by OF
default population at level 3s (`0x01cb8388`). This ordering makes the clock
driver registrations available before OF-created MTU3 and PHY devices are
populated. The registrations are not the same as successful provider probes;
individual provider probe and registration error results remain possible.

At level 6, `mtk_tphy_driver_init` precedes `mtu3_driver_init`
(`0x01cb93e0`). Thus the static registration order permits T-PHY bind/probe to
complete before MTU3 attempts to acquire the two PHYs. This is the intended
dependency direction, not proof that either probe succeeded in #103.

## Source and artifact references

- Exact initcall entries: `initcall-descriptor-callbacks-20261201.md`.
- MT6877 provider and DT clock mapping: `mt6877-clock-init-and-usb-supplier-audit-20261201.md`.
- T-PHY probe contract: `mtk-tphy-probe-review-20261201.md`.
- Candidate early clock implementation: `sources/linux-4.19.191-stock-reconstruction/arch/arm64/kernel/time.c`, `drivers/clk/clk.c`, and `drivers/clk/clk-fixed-rate.c`.

This review corrects the assumption that the fixed-clock provider necessarily
waits until its later platform-driver initcall. It does not close final-FDT
identity, provider runtime success, complete clock/PHY source-to-Image parity,
or the #103 bind/defer trace. No build, test, boot, flash, or device operation
was performed.
