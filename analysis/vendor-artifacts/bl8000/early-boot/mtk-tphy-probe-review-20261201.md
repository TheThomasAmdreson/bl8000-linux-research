# BL8000 MTK T-PHY probe review

Stock Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Symbol: `mtk_tphy_probe$0ae67f2d6b707bc6d41bca9e28dbff1d`, Image `0x605780..0x605b40`  
Listing: `early-boot/tphy-probe.s`  
Source: `sources/linux-4.19.191-stock-reconstruction/drivers/phy/mediatek/phy-mtk-tphy.c`

## Reconstructed call/data contract

`mtk_tphy_probe(pdev)` uses `dev=&pdev->dev`, `np=dev->of_node`; allocates a zeroed `struct mtk_tphy`; obtains match data and returns `-EINVAL` if absent; counts direct child nodes; allocates `phys[]`; stores drvdata; optionally maps SIF resource 0 only for V1; obtains optional `u3phya_ref` clock (propagates `-EPROBE_DEFER`, otherwise stores NULL); defaults slew calibration inputs then reads optional `mediatek,src-ref-clk-mhz` and `mediatek,src-coef`; iterates child PHY nodes, allocating an instance, creating a PHY with `mtk_tphy_ops`, reading/mapping child resource 0, setting instance index and drvdata, and obtaining per-instance `ref` clock only if shared `u3phya_ref` is absent. It then creates diagnostic proc entries and registers `mtk_phy_xlate` as the OF PHY provider. The current reconstructed C follows this order and the stock-allocated structure offsets recorded in source comments (`tphy.phys +0x20`, `nphys +0x28`, `root +0x38`; instance `phy +0`, `port_base +8`, `ref_clk +0x10`, `index +0x38`, `type +0x3c`).

## Static review findings

- Image passes size `0x40` and `0x70` to direct `devm_kmalloc` calls at `0x80beb0`; the call arguments set `__GFP_ZERO` (`0x8000`, restored header value), so both the controller and each instance are zero-initialized by the allocator path. `devm_kmalloc` identity comes from exact Image KALLSYMS lookup (Image offset `0x80beb0`); this replaces the earlier uncertainty about zero-init. The current reconstructed structures calculate to those sizes, and their documented member offsets match observed stock accesses. The exact higher-level helper wrapper source/allocator implementation is still a separate source-parity item.
- The child loop stores the instance into `phys[port]`, creates the PHY on the child node, maps address resource 0, stores `phy`, `index=port`, and `phy_set_drvdata`, then increments port. The per-instance clock is skipped when shared `u3phya_ref` is non-NULL. Source uses this ordering.
- Stock proc creation calls create `mtk_usb`, then `mtk_usb/usb-phy0`; failure of the second is non-fatal and logged. The first return is ignored. Current source represents the same behavior.
- Provider registration is last; `PTR_ERR_OR_ZERO` behavior is represented by source's `return PTR_ERR_OR_ZERO(provider)`.
- Error paths return allocation, resource, PHY creation, and clock errors. The explicit source `of_node_put(child_np)` cleanup is compiled away for this stock configuration because `CONFIG_OF_DYNAMIC` is unset; the `of_node_put()` declaration in `include/linux/of.h` is then an empty inline stub. Thus the immediate error branches to the epilogue are consistent with the reconstructed C and do not imply a missing runtime release call.

### Child-node cleanup and stack-canary edge (2026-12-02)

In the probe listing, all child-loop failures branch to the common epilogue at
`0x605a30`; there is no call to an OF release helper. The separate call at
`0x605b20` is reached only when the stack guard comparison at `0x605a3c`
fails. Exact kallsyms resolves it to `__stack_chk_fail` at Image offset
`0x001acdd8` (CFI thunk at `0x011ea304`), not `of_node_put`.

The captured factory config has no `CONFIG_OF_DYNAMIC` setting, and the
reconstructed 4.19 header makes `of_node_put()` an empty inline function when
that option is disabled. The Image KALLSYMS also has no `of_node_put` entry.
Accordingly, the explicit `of_node_put(child_np)` in the C cleanup label
produces no call/instructions in this build. `of_get_next_child` itself is
called at `0xdefee0` (exact Image KALLSYMS), while its internal `of_node_get`
and `of_node_put` calls likewise reduce to identity/no-op refcount helpers for
this configuration. This closes the apparent cleanup discrepancy for the
captured stock build; it does not claim dynamic-node refcount behavior for a
different config.

### Probe diagnostic severity correction (2026-12-02)

The exact string `failed to creat usb-phy0  dir` is at Image offset
`0x1886404`. Probe instruction `0x605a98..0x605aa0` passes that string and the
device pointer to exact kallsyms target `_dev_info` at `0x7fe1d8`; it is not a
`dev_err` call. The reconstruction now uses `dev_info()` for this non-fatal
second proc-directory creation failure, matching the observed helper and
preserving the exact stock spelling (including its double space).

### Exact child-loop diagnostic callsites (2026-12-02)

The saved `tphy-probe.s` listing confirms these messages are emitted through
`_dev_err` at Image offset `0x802708`. Register setup also confirms which
arguments reach the formatted `%d` fields.

| Image callsite | Image string offset | Failure and argument | Reconstructed source |
|---:|---:|---|---|
| `0x605a20` | `0x172cf8d` `failed to get ref_clk(id-%d)` | Per-instance `devm_clk_get(..., "ref")` error; `w23 + 1` is passed as the displayed index because `port` was incremented after instance setup | `dev_err(dev, ..., port)` |
| `0x605ad4` | `0x17b3907` `failed to create phy` | `devm_phy_create()` returned an error pointer; error value is preserved from `PTR_ERR(phy)` | `dev_err(dev, ...); retval = PTR_ERR(phy);` |
| `0x605af0` | `0x18f88ba` `failed to get address resource(id-%d)` | `of_address_to_resource(child_np, 0, ...)` failed; `w23` (current child index) is passed | `dev_err(dev, ..., port)` |
| `0x605b08` | `0x1812993` `failed to remap phy regs` | `devm_ioremap_resource()` returned an error pointer; `PTR_ERR(port_base)` is returned | `dev_err(dev, ...); retval = PTR_ERR(instance->port_base);` |
| `0x605a98` | `0x1886404` `failed to creat usb-phy0  dir` | Second proc directory creation failed; non-fatal and logged through `_dev_info` at `0x7fe1d8` | `dev_info(dev, ...);` |

For the address-resource diagnostic, assembly passes `w23` before the
increment at `0x605b0c`; for the per-instance clock diagnostic it passes
`w23 + 1` at `0x605a14`, after the successful PHY setup increment. These
distinguish the two displayed port indices and match the current loop order.

### Clock acquisition helper and error contract (2026-12-02)

Exact Image KALLSYMS resolves the shared-clock call at probe `0x6058dc` to
`devm_clk_get_optional` (Image offset `0x62e180`), and the per-instance clock
call at `0x605a00` to mandatory `devm_clk_get` (`0x62e0dc`). The shared helper
returns NULL for an absent `u3phya_ref`; its error branch otherwise returns
the original error pointer value from probe. The child `ref` helper logs and
returns any error, as shown by the branch to `0x605a20` and the saved
`PTR_ERR()` value.

The prior reconstruction called `devm_clk_get()` for the shared clock and
converted every error except `-EPROBE_DEFER` into NULL. That was broader than
the Image contract and could mask provider failures such as `-EINVAL` or
`-EIO`. The source now calls `devm_clk_get_optional()` and returns
`PTR_ERR(u3phya_ref)` for every remaining error, matching the API contract
implemented in this reconstructed 4.19 tree and used by stock Image. The
captured live DT has the shared clock, so its normal path still skips each
child's mandatory `ref` lookup; that capture is not attributed to attempt
#103.

### Diagnostic proc tree and provider registration (2026-12-02)

The success tail at `0x605a68..0x605aa0` calls `proc_mkdir` twice (exact Image
KALLSYMS target `0x424d60`): first for `mtk_usb` with a NULL parent and ignored
return, then for `mtk_usb/usb-phy0`, also with a NULL parent, storing the
second return at controller offset `+0x38`. Only failure of the second call
emits the previously inventoried non-fatal `_dev_info` message. The remove
callback is independently recorded at `0x605b24`; it removes the saved `+0x38`
entry. In 4.19, `proc_remove(de)` explicitly checks `if (de)` before removing
the subtree, so the non-fatal NULL-root case is safe. The first `mtk_usb`
entry is not stored or explicitly removed by this callback; this is also how
the stock code behaves.

Provider registration at `0x605ab8` targets exact KALLSYMS symbol
`__devm_of_phy_provider_register` (`0x6054f8`). Arguments are `dev`, NULL
children, NULL built-in owner, and the CFI entry for `mtk_phy_xlate`. In the
4.19 wrapper, NULL children select `dev->of_node`; registration failure
returns an error pointer and frees the temporary devres allocation, while
success registers a managed provider. The caller's `0x605abc..0x605ac0`
sequence implements `PTR_ERR_OR_ZERO`, preserving a provider error code and
returning zero on success. This matches `devm_of_phy_provider_register()` and
`PTR_ERR_OR_ZERO(provider)` in the reconstruction. Provider registration is
the final probe operation; no later probe step can overwrite its result.

### Exact OF compatible table and match data

Direct Image inspection resolves KALLSYMS `mtk_tphy_id_table` at runtime VA
`0xffffff8009a51160` / Image offset `0x019d1160`. Each `of_device_id` record
has stride `0xc8`, `compatible` at `+0x40`, and `data` at `+0xc0`. The five
entries and data pointers are:

| Entry | Compatible | `.data` pointer | Decoded pdata (`avoid_rx_sen_degradation`, `version`) |
|---:|---|---:|---|
| 0 | `mediatek,mt2701-u3phy` | `0xffffff8009a51c18` | `(false, 1 / V1)` |
| 1 | `mediatek,mt2712-u3phy` | `0xffffff8009a51c20` | `(false, 2 / V2)` |
| 2 | `mediatek,mt8173-u3phy` | `0xffffff8009a51c28` | `(true, 1 / V1)` |
| 3 | `mediatek,generic-tphy-v1` | `0xffffff8009a51c18` | `(false, 1 / V1)` |
| 4 | `mediatek,generic-tphy-v2` | `0xffffff8009a51c20` | `(false, 2 / V2)` |

The next record is zeroed. The three pdata objects contain 32-bit values
`{0,1}`, `{0,2}`, and `{1,1}` respectively, matching the reconstructed enum,
initializers, compatible order, aliases, and null terminator. The live stock DT
capture's `mediatek,generic-tphy-v2` therefore selects the second pdata object
and V2 bank path. This closes static compatible-table/match-data parity; it
does not tie the separate live-DT capture to the exact #103 LK handoff.

## Stock live-DT cross-check

`diagnostics/hardware/device-tree-live.dts` SHA-256 `98929fe92be126321e4df6bd0e2ec4c9d674beabf5ff1b0a57bb6930d2e4e9e4` identifies the live Android stock PHY tree (the matching captured DTB SHA-256 is `44f29a20fca188932955bf6db6ec6699462e32cd5aaf40ea0cc809b2f254d854`). It selects `mediatek,generic-tphy-v2`, has the shared `u3phya_ref` clock, and has no parent `reg` resource. This is consistent with probe's conditional SIF mapping being skipped and shared-clock mode being enabled. Its USB2 child resource is base `0x11e40000`, size `0x700`; USB3 child is base `0x11e40700`, size `0x900`. SSUSB requests USB2 type 3 and USB3 type 4 (`phys = <0xcb 0x03 0xd0 0x04>`). Thus xlate chooses V2 USB2 banks at child offsets `misc=0`, `fmreg=0x100`, `com=0x300`, and V2 USB3 banks at offsets `spllc=0`, `chip=0x100`, `phyd=0x200`, `phya=0x400`; each child clock request is skipped because the shared clock was acquired. The exact captured stock config (`diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`) enables `CONFIG_PHY_MTK_TPHY=y`, `CONFIG_USB_MTU3=y`, `CONFIG_USB_MTU3_DUAL_ROLE=y`, `CONFIG_USB_GADGET=y`, `CONFIG_USB_F_ACM=y`, `CONFIG_USB_CONFIGFS_ACM=y`, `CONFIG_USB_ROLE_SWITCH=y`, and `CONFIG_EXTCON=y`. Together, Image, config, and this DT snapshot establish that these components are built in and the V2 dual-role USB PHY/controller topology is present in this captured stock Android system. The live Android capture is not yet cryptographically tied to the exact factory boot_a + LK + runtime session used for #103, so it cannot establish #103's exact FDT contents.

## Remaining parity questions

The later section “Static source-semantic closure of `mtk_tphy_probe` —
2026-12-05” supersedes the earlier open checklist: static source semantics of
the complete probe body are closed for the reviewed 4.19 configuration. The
captured live Android DT selects V2 and resolves the SIF/child-resource
question for that capture, but it is not tied to the exact factory boot_a,
LK and runtime session used for #103. Remaining gaps are exact #103 final-FDT and
provider-list identity, runtime supplier/probe success attribution, and
complete parity of the callees outside the probe body (including the separate
`devm_ioremap_resource` and clock-provider implementations). The child
iteration reference cleanup discrepancy is explained by the captured config's
disabled `CONFIG_OF_DYNAMIC`. No build, tests, device operation, boot, or
flash was performed.

The shared `u3phya_ref` timing relative to the later `of_fixed_clk_driver_init`
is clarified in `usb-clock-phy-init-order-review-20261202.md`: the fixed-clock
has an early `CLK_OF_DECLARE` setup through ARM64 `time_init()->of_clk_init()`.
Thus the level-6 platform initcall order alone does not establish an initial
T-PHY clock defer. Runtime provider success and exact #103 FDT remain open.

### Superseding allocator-path closure (2026-12-05)

Rechecked the probe's two allocator callsites against the full bounded Image
listing `tphy-probe.s` (SHA-256
`19ee24863dcad585b2b9a9b855f7ebe3571b2b3626d5d2043c037d084c71889e`):
`0x6057bc` passes 0x40 bytes and flags `0x6080c0`; `0x605840` passes
`nphys * 8` and the same flags to the exact `devm_kmalloc` target at
`0x80beb0`. In the active 4.19 header (`device.h`, SHA-256
`d20b16faf82c3fc0d57453bd48d09472bfa5a9b7528b82dbff00085044f03d30`),
`devm_kzalloc` is inline `devm_kmalloc(size, gfp | __GFP_ZERO)`, and
`devm_kcalloc` checks multiplication overflow then uses
`devm_kmalloc(bytes, flags | __GFP_ZERO)`. `GFP_KERNEL | __GFP_ZERO` resolves
to the observed `0x6080c0`; the stock allocations therefore correspond to the
source's zeroed 0x40-byte controller and zeroed pointer array. The implementation
in `drivers/base/devres.c` SHA-256
`06edb67a655045dd2a958f621756c3a9f5994f86aa73b98e1734f311d782bbdb`
passes that mask to `alloc_dr`, which owns the managed allocation. This closes
the previously open allocation wrapper/flag question for these probe sites.
It does not close all devres API parity, other probe error branches, or exact
#103 FDT/provider state; the broader “probe is not closed” status remains.

### Exact slew-property helper and destination cross-check (2026-12-04)

The two calls in the probe at Image offsets `0x605914` and `0x60592c` target
`device_property_read_u32_array`, exact KALLSYMS VA
`0xffffff800888d814` (Image offset `0x80d814`). Both pass `nval=1`. The first
uses property `mediatek,src-ref-clk-mhz` and destination `tphy+0x2c`; the
second uses `mediatek,src-coef` and destination `tphy+0x30`. Before those
calls, the Image stores defaults 26 and 28 into those adjacent words. The
return values are ignored, so absent/unreadable optional properties leave the
defaults in place. This matches `device_property_read_u32()` in
`include/linux/property.h`, which is an inline wrapper around the one-element
u32-array call, and the current `src_ref_clk`/`src_coef` member layout and
defaults in `phy-mtk-tphy.c`. Source line 1920-1922 also confirms the return
values are intentionally ignored. This closes helper identity, count,
property/destination mapping and default-preservation semantics for these two
probe calls; it does not close the remaining probe branches or runtime #103
FDT attribution.

### Probe device-name write parity correction (2026-12-03)

The Image call at `0x605854` resolves to `device_rename` (`0xffffff80088818f4`).
Its arguments are the device at `pdev+0x10` and the name pointer from
`dev->of_node->name`. Immediately after the return, the Image tests `w0` and
continues to the next probe operation; there is no subsequent store to
`platform_device.name`. The candidate had added
`pdev->name = pdev->dev.kobj.name` after rename, based on a separate MTU3
source restoration. That write was not supported by this T-PHY Image span and
has now been removed from `phy-mtk-tphy.c`. The Image-confirmed
`device_rename()` call and non-fatal `dev_info("failed to rename")` handling
remain. This narrows the candidate to observed behavior; no build or runtime
validation was performed.

### Static source-semantic closure of `mtk_tphy_probe` — 2026-12-05

Revisited the probe's previously open checklist against the complete Image
span `0x605780..0x605b20` and the current source after the resource, allocator,
clock, child-cleanup, diagnostics, proc-tree, provider-registration, compatible-
table, and property-default reviews recorded above. The source now represents
the observed allocation sizes/zeroing, match-data failure, child count and
array, rename behavior, optional V1 SIF mapping, shared-clock error handling,
slew defaults/reads, child creation/resource mapping/indexing/clock fallback,
all inventoried diagnostic/error branches, nonfatal proc creation, and final
managed provider registration/return propagation. No source-semantic mismatch
remains in this probe body for the reviewed 4.19 configuration. The
`devm_ioremap_resource` callee itself has a separate bounded Image/source
review; its lower page-table helpers are outside this closure.

This closes static source semantics of `mtk_tphy_probe`, not runtime success of
the provider or identity of the exact FDT handed to #103. The saved live DT and
the archived #103 build-output DTB are not proven identical to the final LK
handoff, and the original flashed #103 image is not retained by its recorded
hash. Thus first-lookup defer attribution remains unresolved. No build, test,
boot, flash, or device operation was performed.
