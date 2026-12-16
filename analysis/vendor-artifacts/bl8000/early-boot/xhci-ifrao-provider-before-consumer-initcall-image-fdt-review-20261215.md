# IFRAO ID 51 provider ordering before xHCI consumer registration

Date: 2026-12-15  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Authenticated merged base+DTBO FDT SHA-256:
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.

## Evidence used

- Exact initcall inventory:
  `initcall-descriptor-callbacks-20261201.md` (SHA-256
  `e20a92bb181356806e0b8b30ed81c2c46c3f6182d1ddbe2b183a383acc7d9dc1`).
  The factory `clk_mt6877_init` descriptor is level `3s` at Image offset
  `0x01cb8368`; `of_platform_default_populate_init` follows at level `3s` at
  `0x01cb8388`. Both precede level-6 `mtu3_driver_init` and `xhci_mtk_init`.
- Factory `clk_mt6877_init` raw instructions:
  `clk-mt6877-init-stock-disassembly-20261201.txt` (SHA-256
  `38186913d81bd4faf0bcb8ba41a90b9fb12c103db36ea90c284aab15354cffbe`).
  KALLSYMS entry is `clk_mt6877_init` at VA `0xffffff8009c5b1d4`. The body
  forms `&clk_mt6877_drv`, passes NULL as owner, calls
  `platform_driver_register()`, and returns its status. No standalone
  pseudocode or complete xref inventory is retained; raw instructions plus
  the exact initcall descriptor are sufficient for this registration edge.
- The authenticated merged FDT's
  `analysis/vendor-artifacts/bl8000/early-boot/factory-stock-merged-fdt-dtc-20261213.dts`
  is SHA-256
  `46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`.
  Node `/syscon@10001000` is a direct child of the root (not a child of
  `/soc`), has compatible `mediatek,mt6877-infracfg_ao`,
  `#clock-cells = <1>` and phandle `0x45` (lines 886–895). The authenticated
  xHCI child requests
  `sys_ck = <0x45 0x33>`; ID `0x33` is IFRAO ID 51,
  `ifrao_ssusb_xhci`.
- Active `drivers/clk/mediatek/clk-mt6877.c` SHA-256
  `33baf331dbf65439e1900308aa87fa8742fd0db200846e8ac800555270235f98`:
  the match table selects `clk_mt6877_ifrao_probe` for the FDT compatible
  (lines 2509–2520); `clk_mt6877_drv` uses `clk_mt6877_probe`, whose selected
  callback is the IFRAO provider probe (2524–2540); the built-in init uses
  `platform_driver_register()` (2542–2555). Embedded factory config enables
  `CONFIG_COMMON_CLK_MT6877=y` and has `CONFIG_MODULES=y`; the Image init
  call passes a NULL owner, and omitted `probe_type` is default/zero.
- Active `drivers/of/platform.c` SHA-256
  `78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`:
  default population walks compatible bus nodes and creates child platform
  devices (`of_platform_bus_create()`, lines 344–410); its initcall is
  `arch_initcall_sync` (line 540). The factory driver-core synchronous attach
  policy for built-in drivers with NULL owner/default probe type is covered
  in `usb-driver-registration-sync-probe-order-image-source-review-20261212.md`
  (SHA-256
  `6744290ab7bc91d310f42add00239b063fb84ef876ef6b256dcfb5a7c4f27f7a`).

## Static chronology and what it establishes

The source/initcall ordering offers the IFRAO clock driver for registration
before default OF population begins. The population pass then creates the
enabled phandle-`0x45` provider device. Both clock provider nodes are direct
root children in the authenticated merged FDT: `/syscon@10000000` (TOP,
lines 873–878) precedes `/syscon@10001000` (IFRAO, lines 886–895). The active
`of_platform_populate(root=NULL, matches=of_default_bus_match_table, ...)`
walks every direct root child in order and calls `of_platform_bus_create()`;
that helper creates/registers a platform device for each available child and
uses the default-bus match only to decide whether to recurse into that node's
children. Thus the clock providers do not need a `/soc` wrapper or a
`simple-bus` compatible to be instantiated. This matches the root-child
`/usb0@11201000` behavior already documented in the OF population review.

With successful clock-driver registration and the reviewed default
synchronous platform attach policy, `clk_mt6877_top_probe()` is attempted
during device creation for `/syscon@10000000`, before the population loop
reaches `/syscon@10001000` and attempts `clk_mt6877_ifrao_probe()`. This is
before the later level-6 MTU3 and MTK xHCI driver-registration callbacks can
initiate their consumer probes. Therefore initcall timing alone does not
explain a missing TOP or IFRAO provider. The order is conditional on the
captured FDT order, successful device creation/driver registration, and the
reviewed synchronous attach path; probe success is not implied.

The result is conditional. Factory `clk_mt6877_ifrao_probe()` can fail while
allocating its clock data or while adding the OF provider; a failed top-level
driver registration, missing/unpopulated provider node, or a failure before
the probe reaches publication can also leave no provider for the consumer.
The IFRAO gate-loop error behavior is separately corrected and documented in
`mt6877-ifrao-gate-onecell-slot-error-image-source-review-20261214.md`:
an individual failed gate constructor leaves its slot as
`ERR_PTR(-ENOENT)` while the provider path can continue. That is distinct
from an absent provider causing `-EPROBE_DEFER`.

## Provider-probe error does not abort OF population

The provider failure return has a separate consumer-visible consequence.
`clk_mt6877_probe()` returns the selected IFRAO callback's status, including
an `of_clk_add_provider()` error. In the active driver core,
`device_add()` calls `bus_probe_device()` after registering the device, but
that dispatch is `void`; its probe result is not copied into `device_add()`'s
registration return. `of_platform_bus_create()` therefore receives a
successfully registered platform-device pointer even if the synchronous
driver probe returned an error. The clock syscon node does not match the
default bus-match table, so the helper returns at its
`!of_match_node(matches, bus)` check: it does not recurse into that clock
node's children or set `OF_POPULATED_BUS` on that node. The caller's
root-child loop ignores this helper's return and advances to the next sibling
(IFRAO after TOP in the captured FDT). The outer
`of_platform_default_populate_init()` ignores the populate result and returns
zero after the attempt. Factory/source behavior for these boundaries is
covered by `of-platform-device-create-add-failure-image-source-review-20261214.md`,
`bus-probe-device-image-source-review-20261213.md`, and
`of-platform-population-bl8000-usb-static-closure-review-20261214.md`; the
current `core.c`, `of/platform.c` and `clk-mt6877.c` hashes are respectively
`6d6d986d5c6cc92e1cbdc39d9a7e53bd28e85680a9633753802c5e3d7d24c21a`,
`78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`, and
`33baf331dbf65439e1900308aa87fa8742fd0db200846e8ac800555270235f98`.

Consequently, a failed IFRAO clock-provider probe is not returned as failure
from the level-3s OF-population initcall, and it does not prevent the
population loop from reaching later root siblings. A hard probe error can
still leave no published provider for later USB consumer lookup; a
`-EPROBE_DEFER` result can enter the driver-core retry path. This does not
establish which result occurred or when a retry completed. It also does not
claim that a clock
lookup error reaches `ssusb_host_init()`: MTU3 may hit its own earlier
mandatory clock lookup, and each consumer return path is separate.

One possible provider-add rollback subpath can be excluded for the captured
factory tree. The exact IFRAO `of_clk_add_provider()` call passes the node and
the Image's `of_clk_set_defaults(node, true)` checks assigned parents/rates
before it returns. A complete property-name search of the authenticated
base+DTBO FDT (SHA-256 above; retained decompilation SHA-256
`46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`) finds
no `assigned-clocks`, `assigned-clock-parents`, or `assigned-clock-rates`
properties anywhere. The stock base FDT also has none; exact artifact hashes
and provenance are recorded in
`of-clk-set-defaults-image-source-review-20261211.md`. Therefore the defaults
passes have no entries on this captured tree and cannot trigger provider
rollback here. Provider-record allocation failure (`-ENOMEM`) or an earlier
IFRAO setup/probe error remains possible. This is limited to the captured
factory FDT input, not a later LK mutation.

## Limits

This narrows the source-supported reasons for a missing ID-51 clock provider;
it does not establish that initcalls ran, the FDT node was populated by LK,
the provider probe completed, ID 51 registered, or a particular xHCI lookup
returned `-EPROBE_DEFER` or `-ENOENT`. The authenticated FDT is the captured
base+overlay input, not a reconstruction of a later #103-mutated FDT. No
source discrepancy or patch was found. Static only; no build, test, config
generation, device access, boot, or flash.
