# MTU3 optional-clock error semantics

## Exact Image evidence

The MTU3 resource path calls `devm_clk_get_optional` for `ref_ck`, `mcu_ck`,
`dma_ck`, and `host_ck` (call sites in `mtu3-probe.s` around `0xc22d80`,
`0xc22d98`, `0xc22db4`, and `0xc22dd0`). Factory KALLSYMS resolves target
`0x62e180` to `devm_clk_get_optional`; its implementation is also saved in
`devm-clk-get-optional-stock-20261201.s`.

The wrapper calls `clk_get` at `0x62ea40`. For an `ERR_PTR` return it compares
against `-ENOENT` (`cmn x20, #2` at `0x62e1f8`) and returns NULL only for that
case. Every other error pointer is preserved. The mandatory `sys_ck` lookup
uses `devm_clk_get` at `0x62e0dc` and is checked separately. The later MTU3
branches return a failed optional-clock error; they do not turn arbitrary
provider errors into absence.

Factory Image call target mapping was checked with the decoded KALLSYMS for
Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`:

| Raw offset | VA | Symbol |
|---:|---:|---|
| `0x62e0dc` | `0xffffff80086ae0dc` | `devm_clk_get` |
| `0x62e180` | `0xffffff80086ae180` | `devm_clk_get_optional` |
| `0x62ea40` | `0xffffff80086aea40` | `clk_get` |

## Reconstruction correction

The stock reconstruction had `get_optional_clk()`, which changed every error
except `-EPROBE_DEFER` into NULL. That is broader than stock behavior and could
hide errors such as `-EINVAL` or `-EIO`. The reconstructed 4.19 tree lacked
`devm_clk_get_optional`, so the matching API was added to `include/linux/clk.h`
and `drivers/clk/clk-devres.c`; MTU3 now calls it directly for the four optional
clocks and returns any remaining `IS_ERR()` code. This matches the Image's
missing-clock-vs-provider-error distinction.

## Follow-up status (2026-12-11)

The earlier remaining-check wording above is superseded for the consumer-side
resource parser by `mtu3-get-ssusb-rscs-source-review-20261205.md`,
`mtu3-probe-startup-route-review-20261202.md`, and
`mtu3-stock-resource-provider-defer-graph-20261211.md`. These compare the
getter order, PHY count/allocation and indexed lookups, IPPC mapping, boolean
property stores, mode-specific VBUS/extcon/role-switch branches, and probe
startup/error route against the factory Image. Exact provider implementation
and runtime success, remaining caller/helper/compiler-output closure, exact
#103 final FDT/provider-list state, and the overall audit are still open. No
build, phone operation, or flashing was performed.

No build, phone operation, or flashing was performed.
