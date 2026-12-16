# MTU3 mandatory `sys_ck` lookup — factory Image/source review (2026-12-12)

## Scope and artifact identity

This closes the ordered MTU3 mandatory `sys_ck` request from its Image call
site through the devres wrapper and CCF OF-provider lookup at bounded static
scope. It checks whether absence of the registered phandle provider can
produce an MTU3 probe defer before either PHY request. It does not claim that
the clock provider bound, that ID 36's runtime slot is populated, or that the
clock was enabled during any boot.

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved Ghidra project was read-only/no-analysis; only missing wrapper
`devm_clk_get` was exported. New export:
`devm-clk-get-ghidra-readonly-export-20261212.txt`, SHA-256
`409a6be7168492c6d2d4afcfd88a9899687c2c6d3485a0e101ec74b8f49eccf0`;
its xref log is `devm-clk-get-ghidra-readonly-export-log-20261212.txt`.

## Factory consumer call and error branch

The Image's inlined MTU3 resource parser calls `devm_clk_get` at VA
`0xffffff8008ca2d4c` (saved `.data`-relative listing coordinate `0xc22d4c`) with `dev` in `x0` and
`"sys_ck"` in `x1`; the string resolves to VA `0xffffff80098439bf`. The exact
callee is `devm_clk_get` at `0xffffff80086ae0dc` (saved `.data`-relative listing coordinate `0x62e0dc`),
independently mapped by the saved Image KALLSYMS inventory. The call stores the
result at `ssusb + 0x38`, tests the error-pointer range, logs on error and
returns that error. It executes after the `vusb33` request and before all four
optional clock lookups and PHY counting/acquisition. The saved Ghidra xref
export confirms the MTU3 call-site reference.

The wrapper body at `0xffffff80086ae0dc` allocates an 8-byte devres record,
calls `clk_get(dev, id)`, registers the record only for a non-error result,
frees it for an error result, and returns that result unchanged. Allocation
failure returns `-ENOMEM`. This agrees with active
`drivers/clk/clk-devres.c::devm_clk_get()`.

`clk_get()` at `0xffffff80086aea40` first uses
`__of_clk_get_by_name()` when `dev->of_node` is present. It returns a valid
clock or `-EPROBE_DEFER` directly; other errors fall back to `clk_get_sys()`.
The named stock `sys_ck` property is present, so the lookup follows the OF
specifier branch. In `__of_clk_get_from_provider()` the initial result is
`-EPROBE_DEFER`; if no registered clock-provider entry matches the phandle,
the list walk leaves that defer unchanged. This behavior matches active
`clkdev.c` and `clk.c` and the saved Image/source review
`clock-consumer-provider-lookup-image-source-review-20261211.md`.

## Authenticated FDT edge and provider mapping

The authenticated merged stock FDT
(`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`)
declares on `/usb0@11201000`:

- `clock-names` entry `sys_ck`;
- corresponding first specifier `<0x45 0x24>`;
- phandle `0x45` resolves to `infracfg_ao_clk`, with one clock cell;
- argument `0x24` is decimal ID 36, table entry `ifrao_ssusb`.

The FDT graph and table identity are recorded in
`factory-usb-fdt-resource-closure-20261211.md` and
`mt6877-clock-init-and-usb-supplier-audit-20261201.md`. The active MT6877
table source retains ID 36, and the bounded Image table-parity review matches
it. Factory initcall inventory places the MT6877 provider-driver registrations
at level 3/3s before the level-6 USB drivers, with OF platform population
between driver registration and the USB attach order. This is a static
registration opportunity/order; it does not prove that the MT6877 node's
platform probe ran successfully or that the OF-provider list contained it
when MTU3 requested `sys_ck`.

The onecell getter returns the in-range slot without checking for NULL. The
saved Image/source review shows a NULL slot can therefore yield a NULL clock
handle without an error, which passes MTU3's `IS_ERR()` check. The table
identity supports the intended ID 36 mapping, but actual runtime slot
population and gate state remain unobserved.

## Active-source comparison

The active `get_ssusb_rscs()` has the same order and mandatory error return.
`devm_clk_get()` preserves `clk_get()` errors while managing its successful
handle. `clk_get()` prioritizes named OF lookup and preserves `-EPROBE_DEFER`;
the OF provider list starts from that error and only replaces it after a
matching provider is found. The factory selected phandle/ID matches the active
MT6877 clock descriptor. No source discrepancy was found; no kernel source
edit was made.

Source SHA-256: `drivers/usb/mtu3/mtu3_plat.c`
`956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953`;
`drivers/clk/clk-devres.c`
`63d7705c93c2e54144cc9036be5cd402bf4bf37748cd69a76050d79a956fedc1`;
`drivers/clk/clkdev.c`
`cc6fa2bcd46c71ed754f3174882d913f1288024c5f73980d80f5643d007bd556`;
`drivers/clk/clk.c`
`984476566ec133fb7aac3ace37609a4a9bcb1530d1763fd9fc687d0703c1d5bb`.

## Finding and limits

**Confirmed:** `sys_ck` is a mandatory resource requested before optional
clocks and PHYs. If the matching OF clock provider has not registered when
MTU3 probes, the factory lookup chain can return `-EPROBE_DEFER`; the devres
wrapper and MTU3 caller preserve and return it, and the already-reviewed
platform wrapper permits deferred retry. The stock FDT edge names
`infracfg_ao_clk` ID 36 (`ifrao_ssusb`).

**Not established:** whether the provider was registered/bound for a particular
boot, whether slot 36 contained a non-NULL clock, whether its gate was enabled,
or whether `sys_ck` actually caused a defer. The next ordered request is
optional `ref_ck`; its wrapper maps only `-ENOENT` to NULL and preserves
provider defer/errors. Later optional clock requests also precede PHY lookup.
Runtime attempt #103, pstore, LK final-FDT state, builds, tests, device
operations, boots and flashes were not used.

## IFRAO registered-provider versus failed-slot distinction (2026-12-14)

The exact factory IFRAO registration helpers now have a focused Image/source
review in
`mt6877-ifrao-gate-onecell-slot-error-image-source-review-20261214.md`.
For `sys_ck` ID 36, `mtk_alloc_clk_data()` initializes the slot to
`ERR_PTR(-ENOENT)`. If the per-entry gate constructor fails, the loop logs
and continues without replacing that sentinel; if the shared
`syscon_node_to_regmap()` step fails, the table-registration helper returns
that errno before entering the loop. The already reviewed factory
`clk_mt6877_ifrao_probe` ignores the helper result and then calls
`of_clk_add_provider()`. Conditional on that provider-add call succeeding,
lookup through the registered IFRAO provider returns the stored slot error
(`-ENOENT`) rather than successful NULL or `-EPROBE_DEFER`. The separate
no-matching-provider path still begins and returns `-EPROBE_DEFER`.

This distinguishes static error classes for the selected stock provider; it
does not establish which path was taken in any boot, whether provider-add
succeeded, or an exact #103 errno. No source discrepancy or patch.

## Active-tree revalidation (2026-12-15)

Rechecked the selected chain against the current active tree after later
source edits. The factory request remains the mandatory `devm_clk_get(dev,
"sys_ck")` at VA `0xffffff8008ca2d4c`; source `get_ssusb_rscs()` still
requests `vusb33`, then `sys_ck`, before optional clocks and PHYs, and returns
the exact `PTR_ERR` on failure. The authenticated stock FDT still maps
`sys_ck` to `<0x45 0x24>`: IFRAO phandle `0x45`, ID 36, `ifrao_ssusb`.

The generic CCF source path still initializes an unmatched-provider result to
`-EPROBE_DEFER`; a matched onecell provider returns the selected slot. Factory
IFRAO registration initializes ID 36 to `ERR_PTR(-ENOENT)` and, if its gate
constructor fails, the table loop logs/continues without replacing that
sentinel. Consequently the reviewed static branches are distinct: absent
provider → `-EPROBE_DEFER`; published provider with failed ID 36 →
`-ENOENT`; successful slot → handle. MTU3 propagates either error. No branch
is assigned to a specific boot.

Current active-source SHA-256 values:

- `drivers/usb/mtu3/mtu3_plat.c`:
  `b91e0a04ad13b4e4a34c59d2acbc172b92cc58f6a014134f9fbecd96419c9f8d`;
- `drivers/clk/clk-devres.c`:
  `63d7705c93c2e54144cc9036be5cd402bf4bf37748cd69a76050d79a956fedc1`;
- `drivers/clk/clkdev.c`:
  `cc6fa2bcd46c71ed754f3174882d913f1288024c5f73980d80f5643d007bd556`;
- `drivers/clk/clk.c`:
  `7a3699dda6d9a6dba34844ff8179055a7612cae51ba76b4281aee2171d87ec12`;
- `drivers/clk/mediatek/clk-mt6877.c`:
  `33baf331dbf65439e1900308aa87fa8742fd0db200846e8ac800555270235f98`;
- `drivers/clk/mediatek/clk-mtk.c`:
  `b456c4d7ed69dc13510ce0d058dc4264cdfa468015882ca4fa7207c009fc2c5c`;
- `drivers/clk/mediatek/clk-gate.c`:
  `c4f7cb871fe9808724ea07422fd45f59e380d3f4b1aade5feb11adc784e9e303`.

`mtu3_plat.c` changed outside this lookup block (clock-enable state,
property-store corrections, logging, and suspend flow); the `get_ssusb_rscs`
clock/PHY request block is unchanged. `clk.c` has later handoff-related
changes, while the checked provider lookup/onecell flow remains as described
above. Existing Image exports were sufficient; no Ghidra request was needed.
No source patch. The missing provider-list/slot state and final LK FDT for
#103 remain runtime-attribution gaps and are not source-parity gates.
