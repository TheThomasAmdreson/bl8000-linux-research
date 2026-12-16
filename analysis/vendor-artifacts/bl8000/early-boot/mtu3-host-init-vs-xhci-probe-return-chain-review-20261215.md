# MTU3 host-init versus xHCI probe return chain

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Scope: static return-flow clarification; no new Ghidra export was required.

## Evidence reused

- `ssusb_host_init` at `0xffffff8008ca533c`, called from the OTG branch of
  `mtu3_probe` at `0xffffff8008ca325c`; its `of_platform_populate()` call is
  at `0xffffff8008ca53d8`. The raw Image listing and branch comparison are in
  `mtu3-host-init-populate-return-reachability-image-review-20261214.md`.
- Factory `of_platform_populate` at `0xffffff8008e73320`; saved raw listing
  and active-source comparison are in the same report.
- Factory `device_add` at `0xffffff800887fad0`; its fw_devlink and
  `bus_probe_device()` dispatch branches are retained in
  `device-add-fw-devlink-before-probe-image-source-review-20261212.md`.
- Factory `of_platform_device_create_pdata` at
  `0xffffff8008e72bb8`; its `device_add` failure cleanup and the separation
  from driver-core deferred probing are recorded in
  `of-platform-device-create-add-failure-image-source-review-20261214.md`.
- The exact xHCI driver's `prevent_deferred_probe` field is zero; if its
  callback returns `-EPROBE_DEFER`, the platform wrapper preserves that value
  and driver core can queue it. This is conditional policy, not an observed
  probe or retry. See `xhci-platform-probe-defer-policy-image-source-review-20261215.md`.

## Return ownership, stage by stage

1. `mtu3_probe()` tests the integer returned by `ssusb_host_init()`. The
   `failed to initialize host` message is therefore owned by that checked
   return.
2. In the reviewed factory implementation, `ssusb_host_init()` checks only
   the return from `of_platform_populate()`. The helper returns `-EINVAL` if
   it cannot obtain a root node. For the authenticated, non-NULL MTU3 node,
   it iterates children, ignores each `of_platform_bus_create()` result, and
   returns zero. Thus a per-child creation failure does not explain that
   MTU3 error branch for this factory input. The final LK-mutated #103 FDT is
   not substituted for the authenticated base+overlay input.
3. If OF child creation reaches `device_add()`, that function performs
   registration and then calls `bus_probe_device(dev)`. `bus_probe_device()`
   has a `void` return type. `device_add()` does not assign a probe result to
   its own `error` variable after that dispatch; its return value reflects
   device registration. A synchronous probe can therefore run during the
   call without its error becoming the `device_add()` result.
4. If `device_add()` itself fails, OF creation cleans up and returns NULL;
   `of_platform_populate()` still ignores that child's return on this
   non-NULL-root path. If registration succeeds but xHCI probe later returns
   `-EPROBE_DEFER`, the xHCI wrapper preserves it and driver core may queue a
   later attempt. Neither result propagates through this `MTU3 host_init →
   of_platform_populate` return chain.

## Conclusion and limits

The phrase “child creation failure does not explain `failed to initialize
host`” is established by the return values crossing the exact caller chain:
child helper errors are ignored by `of_platform_populate()`, and probe errors
are not returned by the void `bus_probe_device()` dispatch. The evidence does
not prove that the xHCI child was created, that a probe ran, that it bound or
worked, or that a deferred retry was queued or succeeded. It also does not
identify the first runtime defer or the final #103 FDT/provider state.

Active-source hashes at review time: `drivers/base/core.c`
`6d6d986d5c6cc92e1cbdc39d9a7e53bd28e85680a9633753802c5e3d7d24c21a`,
`drivers/base/bus.c`
`69027f3878a9b8e382bd00d8df95fcfd4ff5b30eee18de90254cdfe2eaad4add`,
`drivers/base/platform.c`
`a93d022205066fb569b9cb2fad095179238a0722f7f3ba1aa902edcac165cc9a`,
`drivers/of/platform.c`
`78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`, and
`drivers/usb/mtu3/mtu3_host.c`
`8a741e7b432181a9fd45ab334655811ffc5d726d1eb5cdd132066452ac95bb77`.
No source discrepancy or patch was found. No build, test, config generation,
device operation, boot or flash was performed.
