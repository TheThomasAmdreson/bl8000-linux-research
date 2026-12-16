# MTU3 factory resource, provider, and defer graph

Date: 2026-12-11  
Authority: factory Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; authenticated
base-plus-DTBO FDT SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.  
Reviewed listing: `mtu3-probe.s`, SHA-256
`f993ea37dc75de5623361ac4fb948022a6acc7f039c2eea7e15b1dc6b43df07d`.  
Active sources: `drivers/usb/mtu3/mtu3_plat.c`, SHA-256
`b50e531adfcc4def582a4f76de03668648c5af91e5ae5a7a9d5c009170b9ad9f`, and
`mtu3_dr.c`, SHA-256
`ee9bfdd1e5823bc1a23470fb5404141f5aaf242edc4d9919197aecc024bdab51`.

## Factory consumer inputs

The authenticated merged FDT's `/usb0@11201000` has `dr_mode="otg"`,
`maximum-speed="super-speed"`, `usb-role-switch`, `mediatek,usb3-drd`,
`phys = <0xcb 3 0xd0 4>`, and four clocks named `sys_ck`, `ref_ck`, `dma_ck`,
and `host_ck`. The PHY specifiers name enabled direct children of the enabled
`mediatek,generic-tphy-v2` provider. Its `u3phya_ref` input is the early
26-MHz fixed-clock provider. The node has neither `vusb33-supply` nor
`vbus-supply`; it has no `extcon` property.

The two PHY entries mean stock `num_phys == 2`: index 0 is USB2/type 3 and
index 1 USB3/type 4. The MTU3 property reader's non-obvious assignments for
`clk-mgr`, `spm-mgr`, and `noise-still-tr` remain as decoded in
`mtu3-probe-property-field-mapping-20261201.md`; do not normalize them from
their names.

## Acquisition and failure order

The inlined factory `mtu3_probe` resource path and active reconstruction agree
on this order:

1. `devm_regulator_get("vusb33")`; any error pointer aborts probe.
2. Mandatory `devm_clk_get("sys_ck")`; then optional gets for `ref_ck`,
   `mcu_ck`, `dma_ck`, and `host_ck`. Optional absence (`-ENOENT`) becomes
   NULL; other errors, including defer, propagate. The FDT supplies all these
   except `mcu_ck`. `clk_prepare()` and `clk_enable()` in this 4.19 tree both
   return success for a NULL clock, so the absent optional `mcu_ck` does not
   itself break the later ordered clock-enable sequence.
3. Count `phys` with `of_count_phandle_with_args`; a positive count allocates
   the pointer array. A nonpositive result is represented as zero PHYs, as in
   the factory branch. For the authenticated stock FDT, the count is two.
4. Fetch each PHY with `devm_of_phy_get_by_index()` in index order. This is
   the first PHY-provider edge and the first point after all earlier resource
   acquisitions where a missing PHY provider can return `-EPROBE_DEFER`.
   It is **not** the first possible missing-supplier defer in the whole probe:
   the preceding named clock requests can also propagate `-EPROBE_DEFER`.
   T-PHY registers the generic PHY provider at the successful tail of its own
   probe; its separate `u3phya_ref` clock edge is not the same dependency.
5. Map the named `ippc` resource, then read the vendor booleans, parse
   `dr_mode`, and, for host-capable modes, parse wakeup data and acquire
   `vbus`. The absent supply can resolve to the regulator core's dummy
   regulator on a populated DT; it is not inherently a provider defer.
6. With OTG and `usb-role-switch` enabled, register the role switch and issue
   the initial `USB_ROLE_NONE` reconciliation. Because `extcon` is absent,
   MTU3 does not request or register an extcon provider on this stock route.

Once resource acquisition succeeds, probe enables runtime PM, enables
regulator/clock/PHY resources, resets IPPC, initializes gadget then host, and
initializes the OTG role switch. The exact stock startup transition from its
host-seeded state through initial NONE is separately documented in
`mtu3-stock-otg-initial-role-none-path-review-20261211.md`.

## What this graph establishes

For the authenticated base-plus-overlay FDT, the static phandle and clock-ID
edges resolve to the documented providers, the optional missing `mcu_ck` has
a successful NULL-clock path, and the missing Linux supply mappings do not by
themselves imply provider defer. The later focused `sys_ck` report closes the
first missing-clock-provider defer edge: `sys_ck` is mandatory and precedes
`ref_ck`, `dma_ck`, `host_ck`, and PHY lookup. Those later named clock gets
also propagate provider defer; absent `mcu_ck` alone maps `-ENOENT` to NULL.
After all prior gets return normally, PHY index 0 is the first PHY-provider
lookup and a missing provider there defers MTU3. The #103 log's PHY0 defer and
later retry remain historical runtime observations; they do not prove that
run's exact final FDT/provider state and are not an audit gate. Its archived
candidate is USB2-only and is not substituted here.

This closes a bounded consumer-side DT/resource ordering pass, not successful
runtime provider probes, final LK FDT identity, compiler-byte parity, physical
rail state, or the overall USB/loading audit. Keep the two-PHY/superspeed
factory route distinct from #103's historical USB2 ACM result. No build,
test, config generation, phone operation, boot, or flash was performed.

## Call-edge supplement — 2026-12-12

`mtu3-phy-lookup-call-edge-review-20261212.md` records the exact saved
`mtu3_probe` call site (`0xffffff8008ca2e44`): index 0 is requested first,
with the MTU3 device and node, and an error pointer enters the PHY-get failure
path. It separately inventories raw instructions, partial xref evidence,
missing standalone pseudocode, and the supporting FDT data. The first call
maps to USB2 phandle `0xcb` in the authenticated factory FDT. This does not
resolve why #103's first lookup deferred.

The generic PHY owner check is already complete. Its #103 implication remains
conditional on whether the archived #103 config matches the loaded kernel;
the exact final LK FDT, provider-list state at first lookup, and first numeric
errno are still missing. No source correction was supported by this pass.

## Population-time dispatch versus MTU3 resource attempt — 2026-12-13

The fw_devlink pause/retry edge is now checked against the exact Image and
active source in `fw-devlink-resume-image-source-review-20261213.md`. During
OF population, `device_add()` can call `bus_probe_device()` while fw_devlink
is paused, but its mandatory-supplier wait makes `really_probe()` return
`-EPROBE_DEFER` from `device_links_check_suppliers()` before the MTU3 driver
callback is entered. When the population pause ends, `fw_devlink_resume()`
adds missing supplier links and re-dispatches those devices through
`bus_probe_device()` outside its mutex. This is separate from the later
deferred-probe worker queue, which retries a driver callback that itself
returned `-EPROBE_DEFER` after releasing devres; see
`really-probe-image-source-review-20261212.md`,
`mtu3-deferred-probe-devres-unwind-image-source-review-20261213.md`, and
`deferred-probe-worker-image-source-review-20261213.md`.

Therefore the following resource order applies only after the actual MTU3
`mtu3_probe()` callback begins: `vusb33`, mandatory `sys_ck`, optional
`ref_ck`, absent optional `mcu_ck`, `dma_ck`, `host_ck`, then PHY index 0 and
index 1. The authenticated factory FDT maps `sys_ck` `<0x45 0x24>` to IFRAO
ID 36 `ifrao_ssusb`; PHY index 0 is `<0xcb 3>` (USB2/type 3) and index 1 is
`<0xd0 4>` (USB3/type 4). `sys_ck` is the first clock-provider lookup in the
callback order that can return `-EPROBE_DEFER`; a missing provider at PHY
index 0 can defer only after the earlier resource requests pass. The exact
provider binding/slot and first runtime errno remain unknown. No #103 log,
FDT attribution or runtime state is used to establish this source-order
conclusion.

The `of_devlink` condition on supplier-link generation is refined by
`of-devlink-default-captured-bootargs-image-review-20261213.md`: the factory
Image's byte is nonzero and the authenticated base+DTBO plus same-run
2026-11-25 post-LK FDT bootargs contain no `of_devlink` override token. The
captured autoconf selects the bootloader command line and does not force or
extend the built-in string, but is not cryptographically bound to the Image.
This supports the enabled default for those captured inputs; it is not proof
that the link or provider existed at runtime. The exact #103 final LK FDT and
provider-list state remain historical attribution questions, not gates for
the factory Image/source comparison.
