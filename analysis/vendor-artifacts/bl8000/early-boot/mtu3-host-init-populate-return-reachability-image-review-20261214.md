# MTU3 host-init return reachability through OF population — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Evidence

- `ssusb_host_init` VA `0xffffff8008ca533c`; raw listing
  `ssusb-host-init-image-disassembly-20261211.s`, SHA-256
  `023306acc3c7cc73cede144ead99ebe302abb37af90c01a089043f94c861079e`.
- `of_platform_populate` VA `0xffffff8008e73320`; raw listing
  `of-platform-populate-stock-disassembly-20261202.s`, SHA-256
  `b3ddd612601cdb4d2a517fdd9dd8985f0934339e50544c8ed110a85c677889d2`.
- `mtu3_probe` direct callsites and `node = pdev->dev.of_node` are in the
  saved complete `mtu3-probe.s` / pseudocode. In the authenticated factory
  merged FDT (`factory-usb-fdt-resource-closure-20261211.md`, SHA-256
  `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`),
  `/usb0@11201000` is a `mediatek,mtu3` node with `dr_mode = "otg"`.
- Active source hashes: `drivers/usb/mtu3/mtu3_host.c`
  `8a741e7b432181a9fd45ab334655811ffc5d726d1eb5cdd132066452ac95bb77`;
  `drivers/of/platform.c`
  `78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`;
  `drivers/usb/mtu3/mtu3_plat.c`
  `dc10f5918fffe63d9b73f45a9cbbf17b7982d5e82e0526601b1c87d01b04c35a`.

Evidence-facet check: raw instructions are retained for both Image functions;
the complete probe pseudocode/raw listing establishes the direct caller and
argument. The selected return branch needs no table or new pseudocode/xref
export. No new Ghidra request was made.

## Factory call and return path

On the authenticated OTG route, `mtu3_probe` passes its `node` (loaded from
`pdev->dev.of_node`) to `ssusb_host_init()` at Image VA
`0xffffff8008ca325c`. `ssusb_host_init` calls `of_platform_populate()` at
`0xffffff8008ca53d8` with `(parent_dn, NULL, NULL, parent_dev)`. Its
nonzero-result branch logs and returns the status; its success branch logs
registration success and returns zero.

The factory `of_platform_populate()` only returns `-EINVAL` if its root is
NULL and resolving `/` also fails. With a non-NULL root, it pauses supplier
sync-state, iterates the root's children while ignoring each
`of_platform_bus_create()` return, resumes supplier sync-state, marks the root
`OF_POPULATED_BUS`, drops the root reference and returns zero. This matches
the active `drivers/of/platform.c:466–490`; the child-recursion review also
confirms that recursive child errors do not stop sibling iteration.

In active `ssusb_host_init()`, `ssusb_host_setup()` is a `void` helper and
does not provide an error result. `of_platform_populate()` is the only return
status tested by `ssusb_host_init()`. For the non-NULL OF node supplied by
the authenticated factory MTU3 path, `ssusb_host_init()` therefore returns
zero even if one or more nested child creation calls return errors. The
`mtu3_probe()` `failed to initialize host` branch is not reachable through a
child-population error on this input. This is a static return-path result,
not evidence that host child devices successfully bound or probed.

## Correction to the earlier conditional unwind note

`mtu3-probe-host-init-error-unwind-review-20261211.md` documented that a
hypothetical `of_platform_populate()` error after optional VBUS enable would
reach caller cleanup without `ssusb_host_exit()`. That caller CFG remains
correct, but the proposed child-population-error trigger is not reachable
through the factory `of_platform_populate()` implementation for this
non-NULL root: child-helper results are ignored and the wrapper returns zero.
The only generic error in the checked wrapper is missing root resolution for
a NULL input, which is not the authenticated factory call. Thus the earlier
conditional VBUS leak scenario is not supported as a factory child-probe
failure path and must not be used to explain a boot.

## Limits

This establishes error-return reachability only. `of_platform_populate()`
returning zero does not establish successful child allocation, driver probe,
supplier binding, xHCI operation, or runtime USB enumeration. Exact #103
behavior is not inferred. No source patch, build, test, config generation,
device operation, boot, or flash was performed.

## Clarification — child creation error versus xHCI driver probe error

These are separate stages. `of_platform_bus_create()` creates/registers a
platform child from the DT node; the platform driver's xHCI `probe()` is a
later driver-binding operation. A failed child creation can make
`of_platform_bus_create()` return early, but the reviewed factory
`of_platform_populate()` ignores the per-child return and returns zero for the
non-NULL MTU3 root. Consequently, neither a child-creation error on this path
nor a later xHCI probe error explains `ssusb_host_init()` returning nonzero
and triggering MTU3's `failed to initialize host` log. This conclusion is
about this exact factory caller/wrapper path; it does not prove child creation,
xHCI binding, or operation succeeded. The xHCI probe may independently fail
after a child device exists, without that failure propagating through this
MTU3 return value.

## Return-value ownership clarification

In the same factory `ssusb_host_init()` body, the return from
`ssusb_host_enable()` is discarded; that helper can return a clock-readiness
error. The return from `ssusb_set_vbus(..., 1)` is also discarded. Neither
value reaches `ssusb_host_init()`'s `ret` test. Its only checked status is the
return from `of_platform_populate()`. Thus the caller's `failed to initialize
host` log describes a nonzero result from that wrapper, not a failed
`ssusb_host_enable()`, failed VBUS enable, or xHCI child-driver `probe()`.

For the factory call, the MTU3 OF node is non-NULL. The reviewed factory
`of_platform_populate()` returns zero for that root after ignoring individual
child-create results. Consequently, this specific caller/log branch is not
reachable through those child failures in the authenticated factory
Image/FDT path. This remains a source/control-flow conclusion: it does not
prove that clock checks, VBUS, child creation, xHCI binding, or host hardware
worked at runtime, and it does not identify a different final LK-mutated FDT.
