# Factory MTU3 host init → OF-created xHCI child — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Authenticated base-plus-overlay FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.  
Active sources: `drivers/usb/mtu3/mtu3_host.c` SHA-256 `8a741e7b432181a9fd45ab334655811ffc5d726d1eb5cdd132066452ac95bb77`; `drivers/of/platform.c` SHA-256 `78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`; `drivers/of/base.c` SHA-256 `714fcb01b76383c5a157f7973372367abbd28f0cee06fc34cec3c80a5ec50440`.

## Evidence facets

Reused the retained factory listings/pseudocode for `ssusb_host_init()`,
`of_platform_populate()` and `of_platform_bus_create()`, the existing
`of_device_alloc()` and `of_platform_device_create_pdata()` reviews, and the
authenticated factory merged FDT. No new Ghidra export was needed.

| Factory function | Image VA | Retained evidence / selected edge |
|---|---:|---|
| `ssusb_host_init` | `0xffffff8008ca533c` | Saved raw listing; call at `0xffffff8008ca53d8` passes `(MTU3 node, NULL matches, NULL lookup, MTU3 device)` to `of_platform_populate` |
| `of_platform_populate` | `0xffffff8008e73320` | Saved raw listing; with non-NULL root it pauses supplier sync-state, iterates direct children with `strict=true`, ignores each child-create result, resumes sync-state and returns 0 |
| `of_platform_bus_create` | `0xffffff8008e72dcc` | Raw listing and Ghidra pseudocode present; strict-compatible, skip-table and already-populated gates, device-create call, NULL-match return and recursive-child route are distinguishable |
| `of_platform_device_create_pdata` | `0xffffff8008e72bb8` | Raw listing present; adds MSI/reserved-memory setup and calls `of_device_add`; no standalone pseudocode/xref export is needed for this caller/FDT join |
| `of_device_alloc` | `0xffffff8008e728b0` | Existing Image/source review covers address/IRQ resources, `0x60` resource stride and device parent/node/fwnode construction |

## Factory child input and branch

The authenticated factory FDT has one enabled direct child under
`/usb0@11201000`: `/usb0@11201000/xhci0@11200000`, compatible
`mediatek,mtk-xhci`. Its `reg` is `<0 0x11200000 0 0x1000>`, its interrupt is
`<0 0x81 4>`, and its only clock is `sys_ck=<0x45 0x33>`. The parent has an
empty `ranges`. The xHCI child has no child nodes.

On the factory OTG probe route, `mtu3_probe()` calls `ssusb_host_init()` before
`ssusb_otg_switch_init()`. `ssusb_host_init()` passes the non-NULL MTU3 OF node
and NULL match/auxdata tables to `of_platform_populate()`. The wrapper calls
`of_platform_bus_create(xhci_node, NULL, NULL, mtu3_dev, true)` for this child.
The child has `compatible`, is not the PrimeCell case, and the saved skip-table
review does not select this node. When it is not already marked populated,
factory `of_platform_bus_create()` calls
`of_platform_device_create_pdata(xhci_node, NULL, NULL, mtu3_dev)` at
`0xffffff8008e730c8`. The helper allocates a platform device and constructs
the node's one translated MEM resource and one IRQ resource, then calls
`of_device_add()`; active source has the same helper ordering. Because the
caller passes `matches=NULL`, the subsequent Image call
`of_match_node(NULL, xhci_node)` returns NULL, so this call does not recurse
into children. `of_platform_populate()` ignores the per-child helper return
and returns success for the non-NULL root, matching active
`drivers/of/platform.c:466–490` and `drivers/of/base.c:1063–1102`.

This has a specific caller-level consequence: an xHCI child allocation or
`device_add()` error does not become an `ssusb_host_init()` error through
`of_platform_populate()`. Device creation, supplier-link readiness, the
platform probe, and any deferred retry remain separate later gates. The same
Image/source/FDT composition connects to the already reviewed
`xhci_mtk_probe()` report; it does not assert child binding or probe success.

## Limits

This closes the factory host-init → direct-child OF creation arguments and
the NULL-match/non-recursion plus ignored-child-error edge at bounded static
scope. It does not prove runtime device allocation/registration, parent-child
population at boot, supplier ordering outcome, xHCI probe/defer/retry, or
hardware/ACM behavior. The factory base-plus-overlay FDT is not claimed to be
the final LK-mutated tree for every boot; no attempt #103 evidence is used.
No source discrepancy or patch was found. Static only; no build, test, config
generation, device action, boot, or flash.
